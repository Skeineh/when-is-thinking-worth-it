"""Cross-dataset summary: every comparison on every dataset in one table (user, 2026-12-02).

For each comparison (the 16 McNemar pairs per dataset), one cell per dataset: the accuracy difference
X - Y in percentage points, and the verdict from McNemar (p < 0.05, the version decided 2026-11-30:
chi-square for MATH-500 / GPQA / LiveCodeBench, exact for AMC / AIME; no correction):
  "better"  = X is significantly more accurate than Y
  "worse"   = X is significantly less accurate than Y
  "same"    = no significant difference
Also the cost ratio X / Y in average total tokens, from summary.csv.
Reads results/<ds>/mcnemar.csv and summary.csv (run summarize_study.py first).
Writes results/cross_dataset.md and cross_dataset.csv.
Run:  .venv\\Scripts\\python.exe scripts\\cross_dataset.py
"""

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "results"
DATASETS = [("amc23", "AMC 2023"), ("aime25", "AIME 2025"), ("math500", "MATH-500"),
            ("gpqa", "GPQA"), ("lcb", "LiveCodeBench")]
MODES = ("Off", "NoThinking", "Limited", "Extended")
PREC = {"Q8_0": "8-bit", "Q4_K_M": "4-bit"}

# (X, Y) shown as "X vs Y": the more-thinking mode first; for precision, 4-bit vs 8-bit
COMPARISONS = [((p, x), (p, y)) for p in PREC for x, y in
               [("Extended", "NoThinking"), ("Extended", "Off"), ("Extended", "Limited"),
                ("Limited", "NoThinking"), ("Limited", "Off"), ("NoThinking", "Off")]]
COMPARISONS += [(("Q4_K_M", m), ("Q8_0", m)) for m in MODES]


def main():
    mc, tok = {}, {}
    for ds, _ in DATASETS:
        for r in csv.DictReader((R / ds / "mcnemar.csv").open(encoding="utf-8")):
            mc[(ds, r["a"], r["b"])] = r
        for r in csv.DictReader((R / ds / "summary.csv").open(encoding="utf-8")):
            tok[(ds, r["precision"], r["mode"])] = float(r["avg_total_tokens"])
    rows = []
    for x, y in COMPARISONS:
        label = (f"{x[1]} vs {y[1]} ({PREC[x[0]]})" if x[0] == y[0] else f"{x[1]}: 4-bit vs 8-bit")
        cells = {}
        for ds, _ in DATASETS:
            kx, ky = f"{x[0]} {x[1]}", f"{y[0]} {y[1]}"
            r = mc.get((ds, kx, ky)) or mc.get((ds, ky, kx))
            flip = (r["a"] != kx)
            acc_x = float(r["acc_b"] if flip else r["acc_a"]) * 100
            acc_y = float(r["acc_a"] if flip else r["acc_b"]) * 100
            p = float(r["p"])
            d = acc_x - acc_y
            verdict = ("better" if d > 0 else "worse") if p < 0.05 else "same"
            cells[ds] = {"diff": d, "p": p, "verdict": verdict, "test": r["test"],
                         "cost_ratio": tok[(ds,) + x] / tok[(ds,) + y]}
        rows.append((label, cells))

    with (R / "cross_dataset.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["comparison", "dataset", "diff_points", "p", "test", "verdict", "token_ratio"])
        for label, cells in rows:
            for ds, name in DATASETS:
                c = cells[ds]
                w.writerow([label, name, f"{c['diff']:.1f}", f"{c['p']:.6f}", c["test"], c["verdict"], f"{c['cost_ratio']:.2f}"])

    head = "| Comparison (X vs Y) | " + " | ".join(n for _, n in DATASETS) + " | Better / same / worse |"
    sep = "|---|" + "---|" * (len(DATASETS) + 1)
    L = ["# Every comparison on every dataset", "",
         "Built by `scripts/cross_dataset.py` from each dataset's `mcnemar.csv` and `summary.csv`. Each cell: "
         "**verdict**, then X − Y in accuracy points, then (in brackets) how many times more tokens X used than Y. "
         "Verdict from McNemar at p < 0.05 (χ² for MATH-500 / GPQA / LiveCodeBench, exact for AMC / AIME; no "
         "correction): **better** / **worse** = X is significantly more / less accurate than Y; same = no "
         "significant difference.", "", head, sep]
    for label, cells in rows:
        counts = [sum(c["verdict"] == v for c in cells.values()) for v in ("better", "same", "worse")]
        out = []
        for ds, _ in DATASETS:
            c = cells[ds]
            v = f"**{c['verdict']}**" if c["verdict"] != "same" else "same"
            out.append(f"{v} {c['diff']:+.1f} ({c['cost_ratio']:.1f}×)")
        L.append(f"| {label} | " + " | ".join(out) + f" | {counts[0]} / {counts[1]} / {counts[2]} |")
    (R / "cross_dataset.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("Wrote results/cross_dataset.md and .csv")


if __name__ == "__main__":
    main()
