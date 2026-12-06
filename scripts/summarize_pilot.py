"""Summarize the mini pilot from the raw results (no model needed).

For each precision x mode it takes the latest finished pilot run and writes:
  results/mini_pilot_summary.csv   one row per configuration
  results/mini_pilot_summary.md    the same as readable tables (overall + per MATH level)

PRELIMINARY: n = 10 questions per configuration. Token, time, speed and memory
numbers are real measurements; accuracy at n = 10 is NOT evidence (one question
= 10 points) and is labelled that way.

Run:  .venv\\Scripts\\python.exe scripts\\summarize_pilot.py
"""

import csv
import json
import statistics as st
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RUNS = ROOT / "runs"
OUT = ROOT / "results"
ORDER = ["Off", "NoThinking", "Limited", "Extended"]


def latest_runs():
    found = {}
    for d in sorted(RUNS.glob("pilot-*"), key=lambda p: p.stat().st_mtime):
        cfg, res = d / "run_config.json", d / "results.jsonl"
        if not (cfg.exists() and res.exists()):
            continue
        c = json.loads(cfg.read_text(encoding="utf-8"))
        rows = [json.loads(x) for x in res.read_text(encoding="utf-8").splitlines() if x.strip()]
        if len(rows) == c["n_questions"]:
            found[(c["precision"], c["mode"])] = (c, rows)  # later runs replace earlier ones
    return found


def mean(xs):
    xs = [x for x in xs if x is not None]
    return st.mean(xs) if xs else None


def main():
    runs = latest_runs()
    if not runs:
        print("No finished pilot runs yet.")
        return
    OUT.mkdir(exist_ok=True)
    table = []
    for (prec, mode), (c, rows) in sorted(runs.items(), key=lambda kv: (kv[0][0], ORDER.index(kv[0][1]))):
        n = len(rows)
        table.append({
            "precision": prec, "mode": mode, "n": n, "run_id": c["run_id"],
            "thinking_cap": c["thinking_cap"], "answer_cap": c["answer_cap"],
            "correct": sum(r["status"] == "correct" for r in rows),
            "unparseable": sum(r["status"] == "unparseable" for r in rows),
            "avg_thinking_tokens": mean(r["thinking_tokens"] for r in rows),
            "avg_answer_tokens": mean(r["answer_tokens"] for r in rows),
            "avg_total_tokens": mean(r["total_tokens"] for r in rows),
            "max_total_tokens": max(r["total_tokens"] for r in rows),
            "cap_hits": sum(r["cap_hit"] for r in rows),
            "answer_cap_hits": sum(r["answer_cap_hit"] for r in rows),
            "avg_wall_s": mean(r["wall_s"] for r in rows),
            "total_wall_s": sum(r["wall_s"] for r in rows),
            "avg_tok_per_s": mean(r["tok_per_s"] for r in rows),
            "peak_vram_mib": max(r["peak_vram_mib"] or 0 for r in rows),
            "vram_after_load_mib": c.get("vram_after_load_mib"),
            "by_level_avg_total_tokens": {lv: mean(r["total_tokens"] for r in rows if r["level"] == lv)
                                          for lv in range(1, 6)},
            "by_level_correct": {lv: sum(r["status"] == "correct" for r in rows if r["level"] == lv)
                                 for lv in range(1, 6)},
        })

    with (OUT / "mini_pilot_summary.csv").open("w", newline="", encoding="utf-8") as f:
        flat = [{k: (json.dumps(v) if isinstance(v, dict) else v) for k, v in t.items()} for t in table]
        w = csv.DictWriter(f, fieldnames=list(flat[0]))
        w.writeheader()
        w.writerows(flat)

    def f0(x):
        return "–" if x is None else f"{x:,.0f}"

    def f1(x):
        return "–" if x is None else f"{x:,.1f}"

    lines = ["# Mini pilot summary (PRELIMINARY)", "",
             "MATH-500, 10 questions (first 2 per level 1-5), one sample each. Tokens, time, speed "
             "and memory are real measurements. **Accuracy at n = 10 is not evidence** (one question = "
             "10 points).", "",
             "| Precision | Mode | Correct (n=10) | Avg thinking tok | Avg answer tok | Avg total tok | "
             "Cap hits | Avg time / q | Tokens/s | Peak VRAM (MiB) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for t in table:
        lines.append(f"| {t['precision']} | {t['mode']} | {t['correct']}/{t['n']} | {f0(t['avg_thinking_tokens'])} | "
                     f"{f0(t['avg_answer_tokens'])} | {f0(t['avg_total_tokens'])} | {t['cap_hits']} | "
                     f"{f1(t['avg_wall_s'])} s | {f1(t['avg_tok_per_s'])} | {f0(t['peak_vram_mib'])} |")
    lines += ["", "## Average total tokens by MATH level", "",
              "| Precision | Mode | L1 | L2 | L3 | L4 | L5 |", "|---|---|---|---|---|---|---|"]
    for t in table:
        lv = t["by_level_avg_total_tokens"]
        lines.append(f"| {t['precision']} | {t['mode']} | " + " | ".join(f0(lv[k]) for k in range(1, 6)) + " |")
    lines += ["", "Notes: Limited budget = 0.9 × NoThinking's average total tokens at the same precision. "
              "Extended thinking cap = 12,288; answer cap = 4,096. Peak VRAM is the whole GPU (includes Windows)."]
    (OUT / "mini_pilot_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print(f"\nWrote {OUT / 'mini_pilot_summary.csv'} and {OUT / 'mini_pilot_summary.md'}")


if __name__ == "__main__":
    main()
