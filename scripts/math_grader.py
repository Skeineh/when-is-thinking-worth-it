"""Math grader for MATH-500, AMC 2023 and AIME 2025: Math-Verify.

The same code the mini pilot used (scripts/run_pilot.py), moved here so the
full-study runner can share it. Math-Verify (PyPI math-verify 0.9.0, chosen by
the user) runs in a separate process with a 20 s limit, because its own
timeout uses a Unix-only signal and silently returns nothing on Windows.
"""

import concurrent.futures as cf
import signal


def _ignore_ctrl_c():
    """Worker processes ignore Ctrl+C; the runner itself handles it and shuts the
    pool down (otherwise the idle worker prints a harmless KeyboardInterrupt traceback)."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def _grade_worker(gold: str, answer_text: str):
    import logging
    logging.disable(logging.WARNING)  # hides Math-Verify's "timeout is disabled" notice (we time out ourselves)
    from math_verify import parse, verify  # imported inside the worker process
    g = parse(f"${gold}$", parsing_timeout=None)
    p = parse(answer_text, parsing_timeout=None)
    if not p:
        return "unparseable", None
    ok = bool(g) and verify(g, p, timeout_seconds=None)
    return ("correct" if ok else "wrong"), str(p[-1])


class MathGrader:
    def __init__(self):
        self.pool = cf.ProcessPoolExecutor(max_workers=1, initializer=_ignore_ctrl_c)

    def grade(self, gold: str, answer_text: str):
        """Returns (status, extracted): status is correct / wrong / unparseable."""
        if not answer_text:
            return "unparseable", None
        try:
            return self.pool.submit(_grade_worker, gold, answer_text).result(timeout=20)
        except cf.TimeoutError:
            self.pool.shutdown(wait=False, cancel_futures=True)
            self.pool = cf.ProcessPoolExecutor(max_workers=1, initializer=_ignore_ctrl_c)
            return "unparseable", "GRADER_TIMEOUT"

    def close(self):
        self.pool.shutdown(wait=False, cancel_futures=True)
