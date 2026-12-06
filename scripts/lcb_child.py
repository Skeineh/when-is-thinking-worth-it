"""Runs ONE model-generated program against its test cases (LiveCodeBench, stdin
problems). Started by lcb_grader.py as a separate process; never run it by hand.

Everything below the line marked OFFICIAL is copied from the official
LiveCodeBench grader (github.com/LiveCodeBench/LiveCodeBench, commit 28fef95e,
lcb_runner/evaluation/testing_util.py, MIT licence, (c) 2024 LiveCodeBench).
The only change: the official code times each test with signal.alarm, which
does not exist on Windows. Here, this process writes "begin"/"end" lines for
each test to a progress file, and the parent process kills it when a test runs
longer than the time limit. Everything else (how the code is wrapped, how stdin
is faked, how output is compared, the result codes) is the official logic.

Usage (by lcb_grader.py only):  python -I lcb_child.py <job.json> <progress.jsonl>
"""

import ast
import json
import sys
import time
from decimal import Decimal
from io import StringIO
from types import ModuleType
from unittest.mock import mock_open, patch

# official: compute_code_generation_metrics.py sets this at import time
sys.set_int_max_str_digits(50000)

# ============================== OFFICIAL (verbatim) ==============================

import_string = "from string import *\nfrom re import *\nfrom datetime import *\nfrom collections import *\nfrom heapq import *\nfrom bisect import *\nfrom copy import *\nfrom math import *\nfrom random import *\nfrom statistics import *\nfrom itertools import *\nfrom functools import *\nfrom operator import *\nfrom io import *\nfrom sys import *\nfrom json import *\nfrom builtins import *\nfrom typing import *\nimport string\nimport re\nimport datetime\nimport collections\nimport heapq\nimport bisect\nimport copy\nimport math\nimport random\nimport statistics\nimport itertools\nimport functools\nimport operator\nimport io\nimport sys\nimport json\nsys.setrecursionlimit(50000)\n"


def truncatefn(s, length=300):
    if isinstance(s, str):
        pass
    else:
        s = str(s)
    if len(s) <= length:
        return s

    return s[: length // 2] + "...(truncated) ..." + s[-length // 2 :]


class Capturing(list):
    def __enter__(self):
        self._stdout = sys.stdout
        sys.stdout = self._stringio = StringIO()
        # Make closing the StringIO a no-op
        self._stringio.close = lambda x: 1
        return self

    def __exit__(self, *args):
        self.append(self._stringio.getvalue())
        del self._stringio  # free up some memory
        sys.stdout = self._stdout


class MockStdinWithBuffer:
    def __init__(self, inputs: str):
        self.inputs = inputs
        self._stringio = StringIO(inputs)
        self.buffer = MockBuffer(inputs)

    def read(self, *args):
        return self.inputs

    def readline(self, *args):
        return self._stringio.readline(*args)

    def readlines(self, *args):
        return self.inputs.split("\n")

    def __getattr__(self, name):
        # Delegate other attributes to StringIO
        return getattr(self._stringio, name)


class MockBuffer:
    def __init__(self, inputs: str):
        self.inputs = inputs.encode("utf-8")  # Convert to bytes

    def read(self, *args):
        # Return as byte strings that can be split
        return self.inputs

    def readline(self, *args):
        return self.inputs.split(b"\n")[0] + b"\n"


def clean_if_name(code: str) -> str:
    try:
        astree = ast.parse(code)
        last_block = astree.body[-1]
        if isinstance(last_block, ast.If):
            condition = last_block.test
            if ast.unparse(condition).strip() == "__name__ == '__main__'":
                code = (
                    ast.unparse(astree.body[:-1]) + "\n" + ast.unparse(last_block.body)  # type: ignore
                )
    except:
        pass

    return code


def make_function(code: str) -> str:
    try:
        import_stmts = []
        all_other_stmts = []
        astree = ast.parse(code)
        for stmt in astree.body:
            if isinstance(stmt, (ast.Import, ast.ImportFrom)):
                import_stmts.append(stmt)
            else:
                all_other_stmts.append(stmt)

        function_ast = ast.FunctionDef(
            name="wrapped_function",
            args=ast.arguments(
                posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[]
            ),
            body=all_other_stmts,
            decorator_list=[],
            lineno=-1,
        )
        main_code = (
            import_string
            + "\n"
            + ast.unparse(import_stmts)  # type: ignore
            + "\n"
            + ast.unparse(function_ast)  # type: ignore
        )
        return main_code
    except Exception as e:
        return code


def call_method(method, inputs):

    if isinstance(inputs, list):
        inputs = "\n".join(inputs)

    inputs_line_iterator = iter(inputs.split("\n"))

    # Create custom stdin mock with buffer support
    mock_stdin = MockStdinWithBuffer(inputs)

    @patch("builtins.open", mock_open(read_data=inputs))
    @patch("sys.stdin", mock_stdin)  # Use our custom mock instead of StringIO
    @patch("sys.stdin.readline", lambda *args: next(inputs_line_iterator))
    @patch("sys.stdin.readlines", lambda *args: inputs.split("\n"))
    @patch("sys.stdin.read", lambda *args: inputs)
    def _inner_call_method(_method):
        try:
            return _method()
        except SystemExit as e:
            pass
        finally:
            pass

    return _inner_call_method(method)


def get_function(compiled_sol, fn_name: str):  # type: ignore
    try:
        assert hasattr(compiled_sol, fn_name)
        return getattr(compiled_sol, fn_name)
    except Exception as e:
        return


def convert_line_to_decimals(line: str) -> tuple[bool, list[Decimal]]:
    try:
        decimal_line = [Decimal(elem) for elem in line.split()]
    except:
        return False, []
    return True, decimal_line


def get_stripped_lines(val: str):
    ## you don't want empty lines to add empty list after splitlines!
    val = val.strip()

    return [val_line.strip() for val_line in val.split("\n")]


def reliability_guard(maximum_memory_bytes=None):
    """Official: "This function is NOT a security sandbox." The memory branch
    (Unix `resource`) is never used by the official grader either."""
    import faulthandler
    faulthandler.disable()

    import builtins

    # builtins.exit = None
    builtins.quit = None

    import os

    os.environ["OMP_NUM_THREADS"] = "1"

    # Official: os.kill = None, os.system = None, ... for each name below.
    # WINDOWS CHANGE: only names that exist are set to None. On Windows, setting
    # a missing one (os.fork) creates it, and then `import random` (in
    # import_string) calls os.register_at_fork, which Windows lacks, so every
    # program would fail. On Linux all of these exist, so this is the same there.
    for _name in ("kill", "system", "putenv", "remove", "removedirs", "rmdir", "fchdir",
                  "setuid", "fork", "forkpty", "killpg", "rename", "renames", "truncate",
                  "replace", "unlink", "fchmod", "fchown", "chmod", "chown", "chroot",
                  "lchflags", "lchmod", "lchown", "getcwd", "chdir"):
        if hasattr(os, _name):
            setattr(os, _name, None)

    import shutil

    shutil.rmtree = None
    shutil.move = None
    shutil.chown = None

    import subprocess

    subprocess.Popen = None  # type: ignore

    builtins.help = None  # official: __builtins__["help"] = None (same effect when run as a module)

    sys.modules["ipdb"] = None
    sys.modules["joblib"] = None
    sys.modules["resource"] = None
    sys.modules["psutil"] = None
    sys.modules["tkinter"] = None

# ============================ end of OFFICIAL code ============================


def main():
    job = json.loads(open(sys.argv[1], encoding="utf-8").read())
    progress = open(sys.argv[2], "w", encoding="utf-8")   # opened BEFORE the guard

    def emit(obj):
        progress.write(json.dumps(obj) + "\n")
        progress.flush()

    code, inputs, outputs = job["code"], job["inputs"], job["outputs"]
    reliability_guard()

    # official grade_stdio, step by step; signal.alarm replaced by begin/end lines
    emit({"ev": "begin", "i": "compile", "t": time.time()})
    try:
        code = clean_if_name(code)
        code = make_function(code)
        tmp_sol = ModuleType("tmp_sol", "")
        exec(code, tmp_sol.__dict__)
        method = get_function(tmp_sol, "wrapped_function")
    except Exception as e:
        # official: an exception while compiling reaches run_test's handler -> [-4]
        emit({"ev": "done", "results": [-4], "meta": {"error_code": -4,
              "error_message": f"Error during testing: {e}"}})
        return
    if method is None:
        emit({"ev": "done", "results": None, "meta": {"error_message": "no wrapped_function"}})
        return

    all_results = []
    for idx, (gt_inp, gt_out) in enumerate(zip(inputs, outputs)):
        emit({"ev": "begin", "i": idx, "t": time.time()})
        with Capturing() as captured_output:
            try:
                call_method(method, gt_inp)
            except Exception as e:
                all_results.append(-4)
                emit({"ev": "done", "results": all_results, "meta": {
                    "error": repr(e), "error_code": -4, "error_message": "Runtime Error",
                    "inputs": truncatefn(gt_inp), "expected": truncatefn(gt_out)}})
                return
        prediction = captured_output[0]

        stripped_prediction_lines = get_stripped_lines(prediction)
        stripped_gt_out_lines = get_stripped_lines(gt_out)
        WA_send_args = {"output": truncatefn(prediction), "inputs": truncatefn(gt_inp),
                        "expected": truncatefn(gt_out), "error_code": -2}

        if len(stripped_prediction_lines) != len(stripped_gt_out_lines):
            all_results.append(-2)
            WA_send_args["error_message"] = "Wrong answer: mismatched output length"
            emit({"ev": "done", "results": all_results, "meta": WA_send_args})
            return

        failed = False
        for output_line_idx, (p_line, g_line) in enumerate(zip(stripped_prediction_lines, stripped_gt_out_lines)):
            WA_send_args["error_message"] = (
                f"Wrong answer at {output_line_idx=}: {truncatefn(p_line)} != {truncatefn(g_line)}")
            if p_line == g_line:                       # CASE 1: exact match
                continue
            ok_p, dec_p = convert_line_to_decimals(p_line)   # CASE 2: element-wise Decimal
            ok_g, dec_g = convert_line_to_decimals(g_line)
            if ok_p and ok_g and dec_p == dec_g:
                continue
            failed = True
            break
        if failed:
            all_results.append(-2)
            emit({"ev": "done", "results": all_results, "meta": WA_send_args})
            return
        all_results.append(True)
        emit({"ev": "end", "i": idx})

    emit({"ev": "done", "results": all_results, "meta": {}})


if __name__ == "__main__":
    main()
