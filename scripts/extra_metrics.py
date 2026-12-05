"""Extra metrics computed from logged data only (no model runs).

1. Efficiency (METRICS.md, "Efficiency"): for every pair of modes within one dataset x precision,
   accuracy gained per extra 1,000 tokens and per extra second:
       (acc A - acc B) / ((mean total tokens A - B) / 1000)
       (acc A - acc B) / (mean wall_s A - B)
   A = the more expensive mode of the pair (more mean total tokens), B = the cheaper one.
   Accuracy is in percentage points. Read from results/<ds>/summary.csv
   (run summarize_study.py first).
   -> results/efficiency.md, results/efficiency.csv

2. Answer-diversity entropy on AIME 2025 (Ma et al. 2025, Sec. 3): for each question, the
   distribution of the final answers over the 3 samples (seeds 539780188, 378828556, 470842607);
   H = -sum p_i log p_i over the unique answers; summarized as mean and SD across the 30 questions.
   "Unique answer" = the grader's extracted answer string with surrounding spaces removed (Ma does
   not say how answers are matched). Ma does not state the log base, so both bits (log2) and nats
   (ln) are given. With 3 samples, H is 0 (all equal), 0.918 bits (two equal) or 1.585 bits (all
   different); not comparable to Ma's values, which use many more samples.
   -> results/aime25/entropy.md, results/aime25/entropy.csv
   Reported in BITS (user, 2026-12-02); the csv also keeps nats.

3. Memory (user, 2026-11-30: report both). Measured = nvidia-smi whole-GPU memory, polled every
   second (`peak_vram_mib` per question): llama-server reserves the full 17,408-token KV cache at
   start, so it is about the same in every mode. Computed = the KV cache actually filled by one
   question: `kv_tokens_used` (prompt + generated + appended tokens) x 144 KiB per token
   (576 MiB / 4,096 tokens, ENVIRONMENT.md load test). Labelled as calculated, not measured.
   -> results/memory.md, results/memory.csv

Run:  .venv\\Scripts\\python.exe scripts\\extra_metrics.py
"""

import csv
import json
import statistics as st
from collections import Counter
from math import log, log2
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "results"
DATASETS = [("amc23", "AMC 2023"), ("aime25", "AIME 2025"), ("math500", "MATH-500"),
            ("gpqa", "GPQA-Diamond"), ("lcb", "LiveCodeBench")]
PRECISIONS = ("Q8_0", "Q4_K_M")
MODES = ("Off", "NoThinking", "Limited", "Extended")


def read_jsonl(path):
    # split on "\n" only: a GPQA question contains U+2028, which str.splitlines() would split on
    return [json.loads(l) for l in path.read_text(encoding="utf-8").split("\n") if l.strip()]


def efficiency():
    out = []
    for ds, name in DATASETS:
        rows = {(r["precision"], r["mode"]): r
                for r in csv.DictReader((R / ds / "summary.csv").open(encoding="utf-8"))}
        for p in PRECISIONS:
            for i, m1 in enumerate(MODES):
                for m2 in MODES[i + 1:]:
                    x, y = rows[(p, m1)], rows[(p, m2)]
                    a, b = (x, y) if float(x["avg_total_tokens"]) > float(y["avg_total_tokens"]) else (y, x)
                    d_acc = (float(a["accuracy"]) - float(b["accuracy"])) * 100
                    d_tok = float(a["avg_total_tokens"]) - float(b["avg_total_tokens"])
                    d_s = float(a["avg_wall_s"]) - float(b["avg_wall_s"])
                    out.append({"dataset": name, "precision": p,
                                "expensive": a["mode"], "cheap": b["mode"],
                                "acc_expensive": float(a["accuracy"]) * 100, "acc_cheap": float(b["accuracy"]) * 100,
                                "d_acc_points": d_acc, "d_tokens": d_tok, "d_seconds": d_s,
                                "points_per_1k_tokens": d_acc / (d_tok / 1000) if d_tok else None,
                                "points_per_second": d_acc / d_s if d_s else None})
    with (R / "efficiency.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    L = ["# Efficiency: accuracy gained per extra 1,000 tokens and per extra second", "",
         "Built by `scripts/extra_metrics.py` from `results/<dataset>/summary.csv`. For each pair of modes "
         "(same dataset and precision): extra accuracy of the more expensive mode, in percentage points, "
         "divided by its extra average tokens (per 1,000) or extra average seconds per question. "
         "Negative = the more expensive mode is LESS accurate. When the extra cost is small, the ratio "
         "can be large, so read it together with the two differences.", "",
         "| Dataset | Precision | More expensive | Cheaper | Acc | Extra accuracy (points) | Extra tokens | "
         "Extra s / q | Points per 1k tokens | Points per second |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in out:
        L.append(f"| {r['dataset']} | {r['precision']} | {r['expensive']} | {r['cheap']} | "
                 f"{r['acc_expensive']:.1f} vs {r['acc_cheap']:.1f}% | {r['d_acc_points']:+.1f} | "
                 f"{r['d_tokens']:,.0f} | {r['d_seconds']:.1f} | {r['points_per_1k_tokens']:+.2f} | "
                 f"{r['points_per_second']:+.3f} |")
    (R / "efficiency.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote results/efficiency.md, .csv ({len(out)} pairs)")


def entropy():
    out = []
    for p in PRECISIONS:
        for m in MODES:
            samples = []
            for s in ("", "-s2", "-s3"):
                samples.append({r["qid"]: r for r in read_jsonl(ROOT / "runs" / f"main-aime25-{p}-{m}{s}" / "results.jsonl")})
            qids = [q for q in samples[0] if all(q in x for x in samples)]
            hb, hn, n_unique = [], [], []
            for q in qids:
                c = Counter((x[q].get("extracted") or "").strip() for x in samples)
                n = sum(c.values())
                ps = [v / n for v in c.values()]
                hb.append(-sum(pi * log2(pi) for pi in ps))
                hn.append(-sum(pi * log(pi) for pi in ps))
                n_unique.append(len(c))
            out.append({"precision": p, "mode": m, "questions": len(qids), "samples": 3,
                        "mean_bits": st.mean(hb), "sd_bits": st.stdev(hb),
                        "mean_nats": st.mean(hn), "sd_nats": st.stdev(hn),
                        "q_all_same": n_unique.count(1), "q_two_same": n_unique.count(2),
                        "q_all_different": n_unique.count(3)})
    with (R / "aime25" / "entropy.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    L = ["# AIME 2025: answer-diversity entropy (3 samples per question)", "",
         "Built by `scripts/extra_metrics.py`. Definition from Ma et al. (2025, Sec. 3): per question, "
         "H = −Σ pᵢ log pᵢ over the unique final answers of its samples; then mean (± SD) over the 30 "
         "questions. Higher = more diverse answers. Unique answer = the extracted answer string. Ma does not "
         "state the log base, so both are shown. With 3 samples, H per question can only be 0 (all 3 the "
         "same), 0.918 bits (two the same) or 1.585 bits (all different), so these values are not comparable "
         "to Ma's, which use many more samples. Reported in bits (log base 2; decided 2026-12-02); "
         "`entropy.csv` also has nats.", "",
         "| Precision | Mode | Mean H, bits (± SD) | All 3 same | Two same | All different |",
         "|---|---|---|---|---|---|"]
    for r in out:
        L.append(f"| {r['precision']} | {r['mode']} | {r['mean_bits']:.3f} (± {r['sd_bits']:.3f}) | "
                 f"{r['q_all_same']} | {r['q_two_same']} | {r['q_all_different']} |")
    (R / "aime25" / "entropy.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("Wrote results/aime25/entropy.md, .csv")


KIB_PER_TOKEN = 576 * 1024 / 4096   # = 144 KiB (ENVIRONMENT.md load test)


def memory():
    out = []
    for ds, name in DATASETS:
        for p in PRECISIONS:
            for m in MODES:
                rows = read_jsonl(ROOT / "runs" / f"main-{ds}-{p}-{m}" / "results.jsonl")
                kv = [r["kv_tokens_used"] * KIB_PER_TOKEN / 1024 for r in rows]   # MiB
                # questions shorter than the 1 s polling interval can have no reading (None): skipped
                vram = [r["peak_vram_mib"] for r in rows if r["peak_vram_mib"] is not None]
                out.append({"dataset": name, "precision": p, "mode": m, "n": len(rows),
                            "n_with_reading": len(vram),
                            "measured_median_mib": st.median(vram), "measured_max_mib": max(vram),
                            "kv_mean_mib": st.mean(kv), "kv_median_mib": st.median(kv), "kv_max_mib": max(kv)})
    with (R / "memory.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    L = ["# GPU memory: measured vs. computed KV cache", "",
         "Built by `scripts/extra_metrics.py`. Two different numbers, both reported:", "",
         "- **Measured** (nvidia-smi, whole GPU, polled every second; per question the highest reading, then "
         "the median and the highest over the run). llama-server reserves its full 17,408-token KV cache when it "
         "starts, so this is the memory the configuration NEEDS, and it hardly changes between modes. It is "
         "whole-GPU memory, so other programs can add to it (e.g. the 7,084 MiB brief spike in 8-bit GPQA Extended).",
         "- **Computed KV** (calculated, not measured): the part of that cache one question actually fills = "
         "`kv_tokens_used` (prompt + generated + appended tokens) × 144 KiB per token (576 MiB / 4,096 tokens, "
         "ENVIRONMENT.md load test). This is what differs between modes.", "",
         "21 very short MATH-500 answers (under 1 s; 19 in 8-bit Off, 2 in 8-bit NoThinking) ended before the "
         "first 1-second memory reading, so they have no measured value and are left out of the measured "
         "columns (`n_with_reading` in memory.csv).", "",
         "| Dataset | Precision | Mode | Measured, median (MiB) | Measured, max (MiB) | Computed KV, mean (MiB) | "
         "Computed KV, median | Computed KV, max |", "|---|---|---|---|---|---|---|---|"]
    for r in out:
        L.append(f"| {r['dataset']} | {r['precision']} | {r['mode']} | {r['measured_median_mib']:,.0f} | "
                 f"{r['measured_max_mib']:,.0f} | {r['kv_mean_mib']:,.0f} | {r['kv_median_mib']:,.0f} | "
                 f"{r['kv_max_mib']:,.0f} |")
    (R / "memory.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("Wrote results/memory.md, .csv")


if __name__ == "__main__":
    efficiency()
    entropy()
    memory()
