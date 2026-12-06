"""Regrade finished GPQA answers with the current scripts/gpqa_grader.py.

Written 2026-11-25, when the user added the "Final Answer: \\boxed{X}" fallback.
The model's answers are not touched: only the grade fields (status, extracted,
parser) are recomputed from the logged text (appended + answer_text), exactly as
the runner grades. Each changed row keeps its old grade under "regrade".

Safety: the original file is copied to results.jsonl.before-regrade-<date> first,
and the script refuses to write if any row that already had a letter would change
(the fallbacks only run when the parsers before them find nothing).

Prints counts only, never question text (GPQA terms).

    .venv\\Scripts\\python.exe scripts\\regrade_gpqa.py            (check only)
    .venv\\Scripts\\python.exe scripts\\regrade_gpqa.py --write    (apply)
"""

import argparse
import json
import shutil
import sys
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpqa_grader  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TAG = f"regrade-{date.today().isoformat()}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="apply the new grades (after a backup)")
    a = ap.parse_args()
    examples = gpqa_grader.load()
    for res in sorted(ROOT.glob("runs/main-gpqa-*/results.jsonl")):
        text = res.read_text(encoding="utf-8")
        rows = [json.loads(x) for x in text.split("\n") if x.strip()]
        changed, problems, moves = 0, 0, Counter()
        for r in rows:
            ex = examples[int(r["qid"].split("-")[1])]
            g = gpqa_grader.grade((r.get("appended") or "") + r["answer_text"], ex)
            if (g["status"], g["extracted"], g["parser"]) == (r["status"], r.get("extracted"), r.get("parser")):
                continue
            if r["status"] != "unparseable":
                problems += 1            # an existing letter would change: never allowed
                continue
            r["regrade"] = {"tag": TAG, "old_status": r["status"], "old_extracted": r.get("extracted"),
                            "old_parser": r.get("parser")}
            r["status"], r["extracted"], r["parser"] = g["status"], g["extracted"], g["parser"]
            changed += 1
            moves[f"unparseable -> {g['status']} ({g['parser']})"] += 1
        print(f"{res.parent.name:30s} rows {len(rows)}  changed {changed}  {dict(moves)}"
              + (f"  REFUSED: {problems} existing grades would change" if problems else ""))
        if problems:
            return 1
        if a.write and changed:
            backup = res.with_name(f"results.jsonl.before-{TAG}")
            if not backup.exists():
                shutil.copy2(res, backup)
            res.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    if not a.write:
        print("\n(check only; run with --write to apply)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
