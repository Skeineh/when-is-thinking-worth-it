"""Extra breakdowns for the results overview (read-only).

LCB accuracy by difficulty, and Extended accuracy split by
'thinking finished' vs 'cut at the 12,288 cap', per dataset x precision.
Prints counts only (never question text).
"""
import json
from collections import defaultdict
from pathlib import Path

RUNS = Path(r"D:\Adv LLM Project\runs")
PRECS = ["Q8_0", "Q4_K_M"]
MODES = ["Off", "NoThinking", "Limited", "Extended"]


def read(run):
    rows = []
    for line in (RUNS / run / "results.jsonl").read_text(encoding="utf-8").split("\n"):
        if line.strip():
            rows.append(json.loads(line))
    return rows


out = {"lcb_difficulty": {}, "extended_split": {}}

for p in PRECS:
    for m in MODES:
        rows = read(f"main-lcb-{p}-{m}")
        d = defaultdict(lambda: [0, 0])
        for r in rows:
            k = r["meta"]["difficulty"]
            d[k][1] += 1
            d[k][0] += r["status"] == "correct"
        out["lcb_difficulty"][f"{p} {m}"] = {k: d[k] for k in ("easy", "medium", "hard")}

for ds in ["amc23", "aime25", "math500", "gpqa", "lcb"]:
    for p in PRECS:
        rows = read(f"main-{ds}-{p}-Extended")
        fin = [r for r in rows if not r["cap_hit"]]
        cut = [r for r in rows if r["cap_hit"]]
        out["extended_split"][f"{ds} {p}"] = {
            "finished": [sum(r["status"] == "correct" for r in fin), len(fin)],
            "cut": [sum(r["status"] == "correct" for r in cut), len(cut)],
        }

print(json.dumps(out, indent=1))
