"""Build results/OVERVIEW.md: one table across every dataset summarized so far.

Reads results/<dataset>/summary.csv and mcnemar.csv (made by summarize_study.py),
so run `summarize_study.py <dataset>` first for any dataset with new runs.
Datasets without a summary yet are listed as not run.

Run:  .venv\\Scripts\\python.exe scripts\\build_overview.py
"""

import csv
from pathlib import Path

R = Path(__file__).resolve().parent.parent / "results"
DS = [("amc23", "AMC 2023", 40), ("aime25", "AIME 2025", 30), ("math500", "MATH-500", 500),
      ("gpqa", "GPQA-Diamond", 198), ("lcb", "LiveCodeBench", 276)]
MODES = ["Off", "NoThinking", "Limited", "Extended"]
PRECISIONS = ("Q8_0", "Q4_K_M")

rows, mc, present = {}, {}, []
for ds, name, n in DS:
    f = R / ds / "summary.csv"
    if not f.exists():
        continue
    present.append((ds, name, n))
    for r in csv.DictReader(open(f, encoding="utf-8")):
        rows[(ds, r["precision"], r["mode"])] = r
    g = R / ds / "mcnemar.csv"
    if g.exists():
        for r in csv.DictReader(open(g, encoding="utf-8")):
            mc[(ds, r["a"], r["b"])] = r


def acc(ds, p, m):
    r = rows.get((ds, p, m))
    if not r:
        return "not run"
    return f"{float(r['accuracy']):.1%}" + ("" if r["complete"] == "True" else f" ({r['n']} so far)")


def tok(ds, p, m):
    r = rows.get((ds, p, m))
    return f"{float(r['avg_total_tokens']):,.0f}" if r else "–"


L = ["# Results so far (pass@1, one answer per question)", "",
     "Built by `scripts/build_overview.py` from `results/<dataset>/summary.csv` (made by "
     "`scripts/summarize_study.py`). Per-dataset details, paired tests, pass@k and console logs are in "
     "each `results/<dataset>/` folder.", "",
     "## Accuracy", "", "| Dataset | n | Precision | Off | NoThinking | Limited | Extended |",
     "|---|---|---|---|---|---|---|"]
for ds, name, n in present:
    for p in PRECISIONS:
        L.append(f"| {name} | {n} | {p} | " + " | ".join(acc(ds, p, m) for m in MODES) + " |")
L += ["", "## Average total tokens per question", "",
      "| Dataset | Precision | Off | NoThinking | Limited | Extended |", "|---|---|---|---|---|---|"]
for ds, name, n in present:
    for p in PRECISIONS:
        L.append(f"| {name} | {p} | " + " | ".join(tok(ds, p, m) for m in MODES) + " |")
L += ["", "## Cost of each mode (average per question)", "",
      "| Dataset | Precision | Mode | Time | Energy (kJ, est.) | Thinking cut | Answer hit 4,096 |",
      "|---|---|---|---|---|---|---|"]
for ds, name, n in present:
    for p in PRECISIONS:
        for m in MODES:
            r = rows.get((ds, p, m))
            if r:
                L.append(f"| {name} | {p} | {m} | {float(r['avg_wall_s']):.0f} s | "
                         f"{float(r['avg_gpu_energy_kj_est']):.1f} | {r['thinking_cut']} | {r['answer_cap_hits']} |")
L += ["", "## Key paired comparisons (McNemar, no multiple-comparison correction)", "",
      "χ² version (1 df) for MATH-500, GPQA and LiveCodeBench; exact binomial version for the small sets "
      "(AMC 2023, AIME 2025), as on the deck's McNemar slide.", "",
      "| Dataset | A | B | Acc A | Acc B | A right, B wrong | A wrong, B right | Test | p |",
      "|---|---|---|---|---|---|---|---|---|"]
pairs = [("Q8_0 NoThinking", "Q8_0 Limited"), ("Q8_0 NoThinking", "Q8_0 Extended"), ("Q8_0 Off", "Q8_0 NoThinking"),
         ("Q4_K_M NoThinking", "Q4_K_M Limited"), ("Q4_K_M NoThinking", "Q4_K_M Extended"),
         ("Q4_K_M Off", "Q4_K_M NoThinking"),
         ("Q8_0 Off", "Q4_K_M Off"), ("Q8_0 NoThinking", "Q4_K_M NoThinking"),
         ("Q8_0 Limited", "Q4_K_M Limited"), ("Q8_0 Extended", "Q4_K_M Extended")]
for ds, name, n in present:
    for a, b in pairs:
        r = mc.get((ds, a, b))
        if r:
            L.append(f"| {name} | {a} | {b} | {float(r['acc_a']):.1%} | {float(r['acc_b']):.1%} | "
                     f"{r['n10_a_right_b_wrong']} | {r['n01_a_wrong_b_right']} | "
                     f"{'exact' if r['test'] == 'exact' else 'χ²'} | {float(r['p']):.4f} |")
missing = [name for ds, name, n in DS if (ds, name, n) not in present]
if missing:
    L += ["", "No runs summarized yet: " + ", ".join(missing) + "."]
L += ["", "pass@k (AIME 2025, 3 samples per question) is in `results/aime25/summary.md`.", "",
      "## More analyses (all computed from the same logged runs)", "",
      "| What | File | Made by |", "|---|---|---|",
      "| Every comparison on every dataset (better / same / worse) | `results/cross_dataset.md` | `scripts/cross_dataset.py` |",
      "| Bootstrap 95% confidence intervals | `results/bootstrap.md` | `scripts/bootstrap_ci.py` |",
      "| Efficiency: accuracy per extra 1k tokens and per second | `results/efficiency.md` | `scripts/extra_metrics.py` |",
      "| GPU memory: measured and computed KV cache | `results/memory.md` | `scripts/extra_metrics.py` |",
      "| AIME answer-diversity entropy (bits) | `results/aime25/entropy.md` | `scripts/extra_metrics.py` |",
      "| Failure types and tokens after the first correct answer | `results/failures/failure_types.md` | `scripts/failure_types.py` |",
      "| Figures A, B, D (accuracy vs cost, solved within T tokens, by difficulty) | `results/figures/` | `scripts/make_figures.py` |",
      "| MATH-500 by level / LiveCodeBench by difficulty | `results/math500/summary.md`, `results/lcb/summary.md` | `scripts/summarize_study.py` |"]
(R / "OVERVIEW.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"Wrote {R / 'OVERVIEW.md'} ({len(present)} datasets)")
