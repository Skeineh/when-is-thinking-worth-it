"""Bootstrap 95% confidence intervals (decided by the user 2026-11-30).

Method: percentile bootstrap. For each dataset, draw 10,000 resamples of its questions WITH
replacement (each resample has as many questions as the dataset), recompute the statistic on each
resample, and take the 2.5th and 97.5th percentiles as the 95% CI.

- Per configuration: accuracy, average total tokens, average wall-clock seconds per question.
- Per pair (the same 16 pairs as the McNemar tables): the DIFFERENCE in accuracy (A - B), computed
  on the same resampled questions for both configurations, so the pairing is kept.

Seed 1617633429 (drawn 2026-11-30 with secrets.randbelow(2**31), like the study's other seeds).
Every dataset uses its own generator started from this seed, so results do not depend on the
order the datasets are processed in. Data: runs/main-<ds>-<precision>-<mode>/results.jsonl (pass@1).

Writes results/bootstrap.md, results/bootstrap_configs.csv, results/bootstrap_pairs.csv.
Run:  .venv\\Scripts\\python.exe scripts\\bootstrap_ci.py
"""

import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SEED = 1617633429
B = 10_000
DATASETS = [("amc23", "AMC 2023"), ("aime25", "AIME 2025"), ("math500", "MATH-500"),
            ("gpqa", "GPQA-Diamond"), ("lcb", "LiveCodeBench")]
PRECISIONS = ("Q8_0", "Q4_K_M")
MODES = ("Off", "NoThinking", "Limited", "Extended")


def read_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").split("\n") if l.strip()]


def ci(values):
    lo, hi = np.percentile(values, [2.5, 97.5])
    return float(lo), float(hi)


def main():
    conf_rows, pair_rows = [], []
    for ds, name in DATASETS:
        runs = {}
        for p in PRECISIONS:
            for m in MODES:
                rows = read_jsonl(ROOT / "runs" / f"main-{ds}-{p}-{m}" / "results.jsonl")
                runs[(p, m)] = {r["qid"]: r for r in rows}
        qids = list(runs[("Q8_0", "NoThinking")])
        assert all(set(r) == set(qids) for r in runs.values()), f"{ds}: question sets differ"
        n = len(qids)
        rng = np.random.default_rng(SEED)
        idx = rng.integers(0, n, size=(B, n))   # the same resamples for every configuration
        arrays = {}
        for k, rr in runs.items():
            correct = np.array([rr[q]["status"] == "correct" for q in qids], dtype=float)
            tokens = np.array([rr[q]["total_tokens"] for q in qids], dtype=float)
            wall = np.array([rr[q]["wall_s"] for q in qids], dtype=float)
            arrays[k] = correct
            acc_b = correct[idx].mean(axis=1) * 100
            tok_b = tokens[idx].mean(axis=1)
            wall_b = wall[idx].mean(axis=1)
            conf_rows.append({"dataset": name, "precision": k[0], "mode": k[1], "n": n,
                              "accuracy": correct.mean() * 100,
                              "acc_lo": ci(acc_b)[0], "acc_hi": ci(acc_b)[1],
                              "avg_tokens": tokens.mean(), "tok_lo": ci(tok_b)[0], "tok_hi": ci(tok_b)[1],
                              "avg_wall_s": wall.mean(), "wall_lo": ci(wall_b)[0], "wall_hi": ci(wall_b)[1]})
        pairs = [((p, a), (p, b)) for p in PRECISIONS for i, a in enumerate(MODES) for b in MODES[i + 1:]]
        pairs += [(("Q8_0", m), ("Q4_K_M", m)) for m in MODES]
        for a, b in pairs:
            d = arrays[a] - arrays[b]
            d_b = d[idx].mean(axis=1) * 100
            lo, hi = ci(d_b)
            pair_rows.append({"dataset": name, "a": f"{a[0]} {a[1]}", "b": f"{b[0]} {b[1]}",
                              "diff_points": d.mean() * 100, "lo": lo, "hi": hi,
                              "excludes_zero": lo > 0 or hi < 0})
    R = ROOT / "results"
    for fname, rows in (("bootstrap_configs.csv", conf_rows), ("bootstrap_pairs.csv", pair_rows)):
        with (R / fname).open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)

    L = ["# Bootstrap 95% confidence intervals (pass@1)", "",
         f"Built by `scripts/bootstrap_ci.py`. Percentile bootstrap: {B:,} resamples of each dataset's "
         f"questions with replacement, seed {SEED}. A CI is the range that holds the middle 95% of the "
         "resampled values: how much the number could move with a different set of questions of the same kind.",
         "", "## Per configuration", "",
         "| Dataset | Precision | Mode | Accuracy (95% CI) | Avg total tokens (95% CI) | Avg s / question (95% CI) |",
         "|---|---|---|---|---|---|"]
    for r in conf_rows:
        L.append(f"| {r['dataset']} | {r['precision']} | {r['mode']} | {r['accuracy']:.1f}% "
                 f"({r['acc_lo']:.1f}-{r['acc_hi']:.1f}) | {r['avg_tokens']:,.0f} ({r['tok_lo']:,.0f}-{r['tok_hi']:,.0f}) | "
                 f"{r['avg_wall_s']:.1f} ({r['wall_lo']:.1f}-{r['wall_hi']:.1f}) |")
    L += ["", "## Differences in accuracy (A − B, percentage points), same questions", "",
          "If the CI does not contain 0, the difference holds up under resampling.", "",
          "| Dataset | A | B | A − B | 95% CI | Excludes 0? |", "|---|---|---|---|---|---|"]
    for r in pair_rows:
        L.append(f"| {r['dataset']} | {r['a']} | {r['b']} | {r['diff_points']:+.1f} | "
                 f"{r['lo']:+.1f} to {r['hi']:+.1f} | {'yes' if r['excludes_zero'] else 'no'} |")
    (R / "bootstrap.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote results/bootstrap.md ({len(conf_rows)} configurations, {len(pair_rows)} pairs)")


if __name__ == "__main__":
    main()
