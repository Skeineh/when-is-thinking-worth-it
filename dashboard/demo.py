"""Write a FAKE run so the dashboard can be tested without the model.

Everything this writes is placeholder text, marked "demo": true, and shown as
DEMO on the page. It is not data and must never be used as results. It also
uses no GPQA content: the GPQA demo uses a placeholder sentence.

Run:    .venv\\Scripts\\python.exe dashboard\\demo.py          (fake MATH-500 run)
        .venv\\Scripts\\python.exe dashboard\\demo.py --gpqa   (fake GPQA run, to test hiding)
        .venv\\Scripts\\python.exe dashboard\\demo.py --clean  (delete all demo runs)
"""

import argparse
import json
import random
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
WORDS = ("demo placeholder text not real model output lorem ipsum step check "
         "value compute again wait so therefore").split()


def emit(f, obj):
    f.write(json.dumps(obj) + "\n")
    f.flush()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gpqa", action="store_true")
    ap.add_argument("--clean", action="store_true")
    ap.add_argument("--questions", type=int, default=4)
    ap.add_argument("--rate", type=float, default=40.0, help="fake tokens per second")
    args = ap.parse_args()

    if args.clean:
        for d in RUNS.glob("_demo-*"):
            shutil.rmtree(d)
            print("deleted", d)
        return 0

    rng = random.Random(1)
    dataset = "gpqa" if args.gpqa else "math500"
    if dataset == "math500":
        lines = (ROOT / "data/math500/test.jsonl").read_text(encoding="utf-8").splitlines()
        problems = [json.loads(x) for x in lines[: args.questions]]
    else:
        problems = [{"problem": "PLACEHOLDER: not a GPQA question", "unique_id": f"demo-{i}",
                     "level": None, "subject": None} for i in range(args.questions)]

    run_dir = RUNS / f"_demo-{dataset}"
    if run_dir.exists():
        shutil.rmtree(run_dir)
    (run_dir / "live").mkdir(parents=True)
    budget = 120
    with (run_dir / "events.jsonl").open("w", encoding="utf-8") as ev:
        emit(ev, {"type": "run_start", "run_id": run_dir.name, "dataset": dataset,
                  "precision": "Q8_0", "mode": "Limited", "n_questions": len(problems),
                  "settings": {"budget": budget, "note": "DEMO - fake data"}, "demo": True,
                  "ts": time.time()})
        for i, p in enumerate(problems):
            emit(ev, {"type": "question_start", "idx": i, "qid": p.get("unique_id"),
                      "question_text": p["problem"],
                      "meta": {k: p[k] for k in ("level", "subject") if p.get(k) is not None},
                      "ts": time.time()})
            t0 = time.time()
            n_think = rng.randint(60, 200)
            cut = n_think > budget
            n_think = min(n_think, budget)
            n_ans = rng.randint(20, 50)
            with (run_dir / "live" / f"q{i}.jsonl").open("w", encoding="utf-8") as lv:
                for _ in range(n_think):
                    emit(lv, {"p": "thinking", "t": rng.choice(WORDS) + " "})
                    time.sleep(1 / args.rate)
                if cut:
                    emit(lv, {"cut": True, "at_tokens": budget, "appended": "</think>\n\nFinal Answer:"})
                for _ in range(n_ans - 1):
                    emit(lv, {"p": "answer", "t": rng.choice(WORDS) + " "})
                    time.sleep(1 / args.rate)
                emit(lv, {"p": "answer", "t": " $\\boxed{42}$"})
            wall = time.time() - t0
            emit(ev, {"type": "question_end", "idx": i,
                      "status": rng.choice(["correct", "wrong", "unparseable"]),
                      "extracted": "42", "gold": "DEMO", "thinking_tokens": n_think,
                      "answer_tokens": n_ans, "total_tokens": n_think + n_ans, "truncated": cut,
                      "wall_s": wall, "tok_per_s": (n_think + n_ans) / wall, "peak_vram_mib": None,
                      "ts": time.time()})
        emit(ev, {"type": "run_end", "ts": time.time()})
    print("wrote fake run", run_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
