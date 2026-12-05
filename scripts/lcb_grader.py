"""LiveCodeBench grader for Windows (stdin problems only).

Follows the official LiveCodeBench grader (github.com/LiveCodeBench/LiveCodeBench,
commit 28fef95e, MIT licence) as closely as Windows allows:

  * code = the LAST ``` fenced block of the answer (official extract_code);
    fewer than 2 fence lines -> no code -> wrong
  * tests = public + private test cases, in that order
  * each test: 6 s limit (official default); the generation is correct only if
    ALL tests pass; grading stops at the first failure
  * output check, result codes, and the code wrapping: the official logic,
    copied into lcb_child.py
  * global limit per generation: (6 + 1) x number of tests + 5 s (official)

The one change: the official grader times tests with signal.alarm (Unix only).
Here each generation runs in its own child process (lcb_child.py) that reports
when each test begins; this process kills it if a test runs past the limit.

NOT A SECURITY SANDBOX (the official grader says the same about itself): the
model's code runs on this laptop as your user. Extra precautions on top of the
official ones: a fresh empty temp folder as the working folder, Python's
isolated mode (-I), and a minimal set of environment variables.

Result codes (official): True = pass, -1 = global timeout, -2 = wrong answer,
-3 = time limit exceeded, -4 = runtime / compile error.

Self-test (no model needed):  .venv\\Scripts\\python.exe scripts\\lcb_grader.py --selftest
"""

import argparse
import base64
import json
import os
import pickle
import subprocess
import sys
import tempfile
import time
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LCB_FILES = [ROOT / "data" / "livecodebench_v2" / "test.jsonl",
             ROOT / "data" / "livecodebench_v2" / "test2.jsonl"]   # release_v2 = both files
CHILD = Path(__file__).resolve().parent / "lcb_child.py"
TIMEOUT_S = 6                                                     # official default
POLL_S = 0.02


# ------------------------------------------------------------------ dataset

def _decode_private(s: str):
    """Official decoding (lcb_runner/benchmarks/code_generation.py): plain JSON,
    else base64 -> zlib -> pickle -> JSON. pickle is only run on the pinned
    official dataset file (data/manifest.json has its SHA-256)."""
    try:
        return json.loads(s)
    except Exception:
        return json.loads(pickle.loads(zlib.decompress(base64.b64decode(s.encode("utf-8")))))


def load_stdin_index():
    """The 276 stdin problems of release_v2 (official rule: no func_name in metadata),
    in file order, WITHOUT their tests (the files are 1.9 GB; tests are loaded one
    problem at a time with load_tests). Each: question_id, platform, difficulty,
    contest_date, question_title, question_content, n_public, and where its row is."""
    out = []
    for f in LCB_FILES:
        with f.open("rb") as fh:
            while True:
                offset = fh.tell()
                line = fh.readline()
                if not line:
                    break
                r = json.loads(line)
                if json.loads(r["metadata"]).get("func_name") is not None:
                    continue
                p = {k: r[k] for k in ("question_id", "platform", "difficulty", "contest_date",
                                       "question_title", "question_content")}
                p["n_public"] = len(json.loads(r["public_test_cases"]))
                p["_file"], p["_offset"] = str(f), offset
                out.append(p)
    return out


def load_tests(p: dict) -> dict:
    """Adds inputs/outputs (public + private, official order) to an index entry."""
    with open(p["_file"], "rb") as fh:
        fh.seek(p["_offset"])
        r = json.loads(fh.readline())
    assert r["question_id"] == p["question_id"]
    tests = json.loads(r["public_test_cases"]) + _decode_private(r["private_test_cases"])
    return {**p, "inputs": [t["input"] for t in tests], "outputs": [t["output"] for t in tests]}


def load_stdin_problems():
    """All 276 with tests (used by the self-test)."""
    return [load_tests(p) for p in load_stdin_index()]


# ------------------------------------------------------------------ extraction

def extract_code(model_output: str) -> str:
    """Official extract_code, default branch (chat models), verbatim logic."""
    outputlines = model_output.split("\n")
    indexlines = [i for i, line in enumerate(outputlines) if "```" in line]
    if len(indexlines) < 2:
        return ""
    return "\n".join(outputlines[indexlines[-2] + 1: indexlines[-1]])


# ------------------------------------------------------------------ running

def run_tests(code: str, inputs: list, outputs: list, timeout: int = TIMEOUT_S):
    """Returns (results, meta) like the official check_correctness."""
    n = len(inputs)
    global_limit = (timeout + 1) * n + 5
    # ignore_cleanup_errors: Windows sometimes still holds a just-killed child's files
    # for a moment (seen once in testing: WinError 32); a leftover temp folder is harmless.
    with tempfile.TemporaryDirectory(prefix="lcb_", ignore_cleanup_errors=True) as tmp:
        job, prog, err = Path(tmp, "job.json"), Path(tmp, "progress.jsonl"), Path(tmp, "stderr.txt")
        job.write_text(json.dumps({"code": code, "inputs": inputs, "outputs": outputs}), encoding="utf-8")
        env = {k: os.environ[k] for k in ("SYSTEMROOT", "TEMP", "TMP") if k in os.environ}
        with err.open("w", encoding="utf-8") as errf:
            proc = subprocess.Popen([sys.executable, "-I", str(CHILD), str(job), str(prog)],
                                    cwd=tmp, env=env, stdin=subprocess.DEVNULL,
                                    stdout=subprocess.DEVNULL, stderr=errf,
                                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            t0 = time.monotonic()
            current, began, buf, done, passed = None, None, "", None, []
            with_handle = None
            try:
                while True:
                    if with_handle is None and prog.exists():
                        with_handle = prog.open(encoding="utf-8")
                    if with_handle is not None:
                        buf += with_handle.read()
                        while "\n" in buf:
                            line, buf = buf.split("\n", 1)
                            ev = json.loads(line)
                            if ev["ev"] == "begin":
                                current, began = ev["i"], time.monotonic()
                            elif ev["ev"] == "end":
                                passed.append(True)
                                current = None
                            elif ev["ev"] == "done":
                                done = ev
                    if done is not None:
                        break
                    now = time.monotonic()
                    if current is not None and now - began > timeout:
                        proc.kill()
                        if current == "compile":   # official: timeout while compiling -> [-4]
                            return [-4], {"error_code": -4, "error_message": "Error during testing: compile timeout"}
                        return passed + [-3], {"error_code": -3, "error_message": "Time Limit Exceeded",
                                               "test_index": current}
                    if now - t0 > global_limit:
                        proc.kill()
                        return [-1] * n, {"error_message": "global timeout"}
                    if proc.poll() is not None and done is None:
                        # child died without reporting (e.g. hard crash): read the rest, else count as error
                        if with_handle is not None:
                            buf += with_handle.read()
                        if "\n" in buf or (with_handle is None and prog.exists()):
                            continue
                        return passed + [-4], {"error_code": -4, "error_message": "child process died",
                                               "exit_code": proc.returncode}
                    time.sleep(POLL_S)
            finally:
                if with_handle is not None:
                    with_handle.close()
                if proc.poll() is None:
                    proc.kill()
                proc.wait()
    if done["results"] is None:
        return [-4], {"error_code": -4, "error_message": done["meta"].get("error_message")}
    return done["results"], done["meta"]


def grade(answer_text: str, problem: dict, timeout: int = TIMEOUT_S) -> dict:
    """Grade one answer. answer_text must include any appended opening ``` (Ma's
    budget forcing for code), so the fences are complete."""
    code = extract_code(answer_text)
    if not code:
        return {"status": "wrong", "passed": False, "reason": "no code block", "results": [], "meta": {},
                "n_tests": len(problem["inputs"]), "code": ""}
    t = time.monotonic()
    results, meta = run_tests(code, problem["inputs"], problem["outputs"], timeout)
    ok = len(results) == len(problem["inputs"]) and all(r is True for r in results)
    return {"status": "correct" if ok else "wrong", "passed": ok, "results": results, "meta": meta,
            "n_tests": len(problem["inputs"]), "grade_s": time.monotonic() - t, "code": code}


# ------------------------------------------------------------------ self-test

def _selftest():
    probs = load_stdin_problems()
    print(f"stdin problems: {len(probs)}  (expected 276)")
    print(f"tests per problem: min {min(len(p['inputs']) for p in probs)}, "
          f"max {max(len(p['inputs']) for p in probs)}")
    p = next(x for x in probs if x["question_id"] == "abc301_a")
    print(f"\nabc301_a ({p['question_title']}): {len(p['inputs'])} tests")

    fence = "```"
    good = ("Here is the code.\n" + fence + "python\n"
            "def main():\n    n = int(input())\n    s = input().strip()\n"
            "    t, a = s.count('T'), s.count('A')\n"
            "    if t != a:\n        print('T' if t > a else 'A')\n"
            "    else:\n        print('T' if s[-1] == 'A' else 'A')\n"
            "main()\n" + fence)
    # (text, expected status, expected final result code; None = all tests pass / no code)
    cases = {
        "correct solution":            (good, "correct", None),
        "correct, __main__ block":     (good.replace("main()\n" + fence, "if __name__ == '__main__':\n    main()\n" + fence), "correct", None),
        "correct, sys.stdin.readline": (good.replace("int(input())", "int(__import__('sys').stdin.readline())"), "correct", None),
        "wrong answer":                (good.replace("'T' if t > a", "'A' if t > a"), "wrong", -2),
        "infinite loop (TLE)":         (fence + "python\nwhile True:\n    pass\n" + fence, "wrong", -3),
        "runtime error":               (fence + "python\nraise ValueError('boom')\n" + fence, "wrong", -4),
        "syntax error":                (fence + "python\ndef f(:\n" + fence, "wrong", -4),
        "no code fence":               ("print('T')", "wrong", None),
        "tries os.remove (blocked)":   (fence + "python\nimport os\nos.remove('x')\n" + fence, "wrong", -4),
    }
    bad = 0
    for name, (text, want, want_code) in cases.items():
        r = grade(text, p)
        res = r["results"]
        short = (f"{sum(x is True for x in res)} passed, then {[x for x in res if x is not True]}"
                 if res else r.get("reason", ""))
        last = res[-1] if res and res[-1] is not True else None
        ok = r["status"] == want and last == want_code
        flag = "ok " if ok else "BAD"
        bad += not ok
        print(f"  [{flag}] {name:<28} -> {r['status']:<7} {short}  "
              f"{r['meta'].get('error_message', '')[:60]}  ({r.get('grade_s', 0):.1f}s)")
    print("\nSELF-TEST", "PASSED" if bad == 0 else f"FAILED ({bad})")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    sys.exit(_selftest() if a.selftest else ap.print_help())
