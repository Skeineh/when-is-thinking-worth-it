"""Summarize the finished full-study runs of one dataset into results/<dataset>/.

Reads runs/main-<dataset>-<precision>-<mode>/results.jsonl (the raw record) and
writes:
  summary.md          tables for the paper / GitHub (Markdown)
  summary.csv         one row per configuration (8 rows)
  per_question.csv    one row per question: status and tokens in every configuration
                      (question ids only: no question text, so it is safe for GPQA too)
  mcnemar.csv         paired comparisons on the same questions

McNemar (decided by the user 2026-11-30, as on the deck's McNemar slide):
χ² = (n₁₀ − n₀₁)² / (n₁₀ + n₀₁), 1 degree of freedom, no continuity correction,
for MATH-500, GPQA and LiveCodeBench; the exact binomial version for the small
sets (AMC 2023, AIME 2025). No multiple-comparison correction. mcnemar.csv keeps
both p-values; "p" is the one reported. Bootstrap CIs are not computed yet
(method not decided). Everything can be recomputed from the raw runs.

Run:  .venv\\Scripts\\python.exe scripts\\summarize_study.py amc23
"""

import csv
import json
import statistics as st
import sys
from math import comb, erfc, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PRECISIONS = ("Q8_0", "Q4_K_M")
MODES = ("Off", "NoThinking", "Limited", "Extended")


def load(ds, prec, mode, sample=1):
    d = ROOT / "runs" / f"main-{ds}-{prec}-{mode}{f'-s{sample}' if sample > 1 else ''}"
    res = d / "results.jsonl"
    if not res.exists():
        return None, None
    cfg = json.loads((d / "run_config.json").read_text(encoding="utf-8"))
    # split on "\n" only (str.splitlines() also splits on U+2028, which GPQA text contains)
    rows = [json.loads(x) for x in res.read_text(encoding="utf-8").split("\n") if x.strip()]
    return rows, cfg


def mean(v):
    v = [x for x in v if x is not None]
    return st.mean(v) if v else None


def exact_mcnemar(n10, n01):
    n = n10 + n01
    if n == 0:
        return 1.0
    k = min(n10, n01)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


# Small sets use the exact version (deck's McNemar slide: "Small sets (AIME 30, AMC 40): exact version").
EXACT_DATASETS = ("amc23", "aime25")


def chi2_mcnemar(n10, n01):
    """χ² = (n10 - n01)² / (n10 + n01), 1 df, no continuity correction (the deck's formula)."""
    n = n10 + n01
    if n == 0:
        return 0.0, 1.0
    x = (n10 - n01) ** 2 / n
    return x, erfc(sqrt(x / 2))   # survival function of χ² with 1 df


def config_row(prec, mode, rows, cfg):
    n = len(rows)
    c = sum(r["status"] == "correct" for r in rows)
    tt = [r["total_tokens"] for r in rows]
    return {
        "precision": prec, "mode": mode, "n": n, "complete": n == cfg["n_questions"],
        "correct": c, "accuracy": c / n,
        "unparseable": sum(r["status"] == "unparseable" for r in rows),
        "grader_error": sum(r["status"] == "grader_error" for r in rows),
        "thinking_budget": cfg["thinking_cap"] if mode == "Limited" else None,
        "avg_thinking_tokens": mean(r["thinking_tokens"] for r in rows),
        "avg_answer_tokens": mean(r["answer_tokens"] for r in rows),
        "avg_total_tokens": mean(tt), "median_total_tokens": st.median(tt), "max_total_tokens": max(tt),
        "thinking_cut": sum(bool(r["cap_hit"]) for r in rows),
        "answer_cap_hits": sum(bool(r["answer_cap_hit"]) for r in rows),
        "avg_wall_s": mean(r["wall_s"] for r in rows), "total_wall_h": sum(r["wall_s"] for r in rows) / 3600,
        "avg_tok_per_s": mean(r["tok_per_s"] for r in rows),
        "peak_vram_mib": max((r["peak_vram_mib"] or 0) for r in rows),
        "max_gpu_temp_c": max((r["gpu"].get("temp_max_c") or 0) for r in rows),
        "avg_gpu_energy_kj_est": (mean(r["gpu"].get("gpu_energy_j_est") for r in rows) or 0) / 1000,
    }


def fmt(v, nd=1):
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:,.{nd}f}"
    return f"{v:,}" if isinstance(v, int) else str(v)


RUN_ORDER = {("Q8_0", "NoThinking"): 1, ("Q8_0", "Off"): 2, ("Q8_0", "Extended"): 3, ("Q8_0", "Limited"): 4,
             ("Q4_K_M", "NoThinking"): 5, ("Q4_K_M", "Off"): 6, ("Q4_K_M", "Extended"): 7, ("Q4_K_M", "Limited"): 8}


def console_line(n_done, n_total, r, left_h):
    """The same per-question line the runner prints."""
    return (f"  {n_done}/{n_total} {r['qid'][:22]:<22} {r['status']:<11} "
            f"think {r['thinking_tokens']:>5} + answer {r['answer_tokens']:>4} = {r['total_tokens']:>5} tok  "
            f"{r['wall_s']:6.1f}s  {r['tok_per_s'] or 0:5.1f} tok/s  GPU {r['gpu'].get('temp_max_c')}C"
            f"{'  [CUT]' if r['cap_hit'] else ''}{'  [ANSWER CAP]' if r['answer_cap_hit'] else ''}"
            f"   ~{(f'{left_h:.1f} h' if left_h >= 1 else f'{left_h * 60:.0f} min')} left")


def write_console_logs(ds):
    """results/console_logs/<ds>/<n>-<precision>-<mode>.md: each run's console output, rebuilt
    line for line from results.jsonl and run_config.json (for runs too long to screenshot)."""
    out = ROOT / "results" / "console_logs" / ds
    written = []
    for (prec, mode), order in RUN_ORDER.items():
        for sample in (1, 2, 3):
            rows, cfg = load(ds, prec, mode, sample)
            if not rows:
                continue
            n = cfg["n_questions"]
            sessions = cfg.get("sessions", [])
            starts = [sess["n_done_before"] for sess in sessions] or [0]
            L = [f"# Console log: {cfg['run_id']}", "",
                 f"{len(rows)} of {n} questions done. Rebuilt from `runs/{cfg['run_id']}/results.jsonl` by "
                 "`scripts/summarize_study.py`: the same lines the runner printed (the time-left estimate is "
                 "recomputed the same way). Sessions = separate starts of the same command (stop and resume).", ""]
            if mode == "Limited":
                L += [f"Limited thinking budget = {cfg['thinking_cap']} tokens (from {cfg['limited_budget_source_run']})", ""]
            for i, start in enumerate(starts):
                end = starts[i + 1] if i + 1 < len(starts) else len(rows)
                chunk = rows[start:end]
                when = sessions[i]["started"] if i < len(sessions) else "?"
                L += [f"## Session {i + 1} (started {when}): {start} done, {n - start} to go", "", "```"]
                walls = []
                for k, r in enumerate(chunk):
                    walls.append(r["wall_s"])
                    left = (n - start - k - 1) * (sum(walls) / len(walls)) / 3600
                    L.append(console_line(start + k + 1, n, r, left))
                L += ["```", ""]
            if len(rows) == n:
                L.append("Done.")
            else:
                L.append(f"**Not finished:** stopped after {len(rows)} of {n}. Rerun the same command to continue.")
            out.mkdir(parents=True, exist_ok=True)
            name = f"{order}-{prec}-{mode}{f'-s{sample}' if sample > 1 else ''}.md"
            (out / name).write_text("\n".join(L) + "\n", encoding="utf-8")
            written.append(name)
    return written


def passk_section(ds):
    """pass@k from samples 1-3 (sample 1 = the pass@1 run). Two versions:
    'first k': correct if any of the first k samples is correct;
    'unbiased': Chen et al. 2021 estimator 1 - C(n-c, k)/C(n, k) with all n samples
    (Ma reports the unbiased estimator). Only questions present in all samples count."""
    from math import comb
    L, rows_out = [], []
    for p in PRECISIONS:
        for m in MODES:
            runs = [load(ds, p, m, k)[0] for k in (1, 2, 3)]
            have = [r for r in runs if r]
            if len(have) < 2:
                continue
            maps = [{r["qid"]: r for r in rr} for rr in have]
            qids = [q for q in maps[0] if all(q in mp for mp in maps)]
            n = len(maps)
            ok = {q: [mp[q]["status"] == "correct" for mp in maps] for q in qids}
            first = {k: sum(any(v[:k]) for v in ok.values()) / len(qids) for k in range(1, n + 1)}
            unb = {k: sum(1 - comb(n - sum(v), k) / comb(n, k) for v in ok.values()) / len(qids) for k in range(1, n + 1)}
            toks = [mean(mp[q]["total_tokens"] for q in qids) for mp in maps]
            rows_out.append((p, m, n, len(qids), first, unb, toks))
    if not rows_out:
        return L
    L += ["", "## pass@k (samples 1-3: same questions and settings, different seeds)", "",
          "'first k' = correct in at least one of the first k samples; 'unbiased' = the Chen et al. (2021) "
          "estimator over all samples, as in Ma. Average tokens are per sample.", "",
          "| Precision | Mode | Samples | n | pass@1 (sample 1) | pass@2 first 2 | pass@3 first 3 | "
          "pass@1 unbiased | pass@2 unbiased | Avg tokens per sample |", "|---|---|---|---|---|---|---|---|---|---|"]
    for p, m, n, nq, first, unb, toks in rows_out:
        f2 = f"{first[2]:.1%}" if 2 in first else "–"
        f3 = f"{first[3]:.1%}" if 3 in first else "–"
        u2 = f"{unb[2]:.1%}" if 2 in unb else "–"
        L.append(f"| {p} | {m} | {n} | {nq} | {first[1]:.1%} | {f2} | {f3} | {unb[1]:.1%} | {u2} | "
                 + " / ".join(f"{t:,.0f}" for t in toks) + " |")
    return L


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 1
    ds = sys.argv[1]
    out = ROOT / "results" / ds
    out.mkdir(parents=True, exist_ok=True)
    logs = write_console_logs(ds)
    runs, summary = {}, []
    for p in PRECISIONS:
        for m in MODES:
            rows, cfg = load(ds, p, m)
            if rows:
                runs[(p, m)] = {r["qid"]: r for r in rows}
                summary.append(config_row(p, m, rows, cfg))
    if not summary:
        print(f"No finished runs for {ds}.")
        return 1

    with (out / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)

    keys = list(runs)
    qids = list(next(iter(runs.values())))
    with (out / "per_question.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        level = any("level" in (runs[keys[0]][q].get("meta") or {}) for q in qids)
        w.writerow(["qid"] + (["level"] if level else []) +
                   [f"{p}_{m}_{x}" for p, m in keys for x in ("status", "total_tokens", "cut")])
        for q in qids:
            meta = runs[keys[0]][q].get("meta") or {}
            w.writerow([q] + ([meta.get("level")] if level else []) +
                       [v for k in keys for v in ((runs[k][q]["status"], runs[k][q]["total_tokens"],
                                                   int(bool(runs[k][q]["cap_hit"]))) if q in runs[k] else ("", "", ""))])

    pairs = [((p, a), (p, b)) for p in PRECISIONS for i, a in enumerate(MODES) for b in MODES[i + 1:]]
    pairs += [(("Q8_0", m), ("Q4_K_M", m)) for m in MODES]
    mc = []
    for a, b in pairs:
        if a in runs and b in runs:
            A, B = runs[a], runs[b]
            common = [q for q in A if q in B]
            n10 = sum(A[q]["status"] == "correct" and B[q]["status"] != "correct" for q in common)
            n01 = sum(A[q]["status"] != "correct" and B[q]["status"] == "correct" for q in common)
            chi2, p_chi2 = chi2_mcnemar(n10, n01)
            p_exact = exact_mcnemar(n10, n01)
            test = "exact" if ds in EXACT_DATASETS else "chi2"
            mc.append({"a": f"{a[0]} {a[1]}", "b": f"{b[0]} {b[1]}", "n": len(common),
                       "acc_a": sum(A[q]["status"] == "correct" for q in common) / len(common),
                       "acc_b": sum(B[q]["status"] == "correct" for q in common) / len(common),
                       "n10_a_right_b_wrong": n10, "n01_a_wrong_b_right": n01,
                       "chi2": chi2, "p_chi2": p_chi2, "p_exact": p_exact,
                       "test": test, "p": p_exact if test == "exact" else p_chi2})
    if mc:   # needs at least two finished configurations
        with (out / "mcnemar.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(mc[0]))
            w.writeheader()
            w.writerows(mc)

    L = [f"# {ds}: results (pass@1, one answer per question)", "",
         "Generated by `scripts/summarize_study.py` from the raw runs in `runs/main-" + ds + "-*`. "
         "Settings: `configs/" + ds + ".json`.", "",
         "| Precision | Mode | Correct | Accuracy | Avg thinking | Avg answer | Avg total tokens | Thinking cut | "
         "Answer hit 4,096 | Avg time / q | tok/s | Peak VRAM (MiB) | Energy / q (kJ, est.) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in summary:
        mode = s["mode"] + (f" (budget {s['thinking_budget']})" if s["thinking_budget"] else "")
        L.append(f"| {s['precision']} | {mode} | {s['correct']}/{s['n']} | {s['accuracy']:.1%} | "
                 f"{fmt(s['avg_thinking_tokens'], 0)} | {fmt(s['avg_answer_tokens'], 0)} | {fmt(s['avg_total_tokens'], 0)} | "
                 f"{s['thinking_cut']} | {s['answer_cap_hits']} | {s['avg_wall_s']:.1f} s | {s['avg_tok_per_s']:.1f} | "
                 f"{s['peak_vram_mib']:,.0f} | {s['avg_gpu_energy_kj_est']:.2f} |")
    if any(not s["complete"] for s in summary):
        L += ["", "**Some runs are not complete yet** (`complete` = False in summary.csv)."]
    if any(s["unparseable"] or s["grader_error"] for s in summary):
        L += ["", "Unparseable / grader errors: " + ", ".join(
            f"{s['precision']} {s['mode']}: {s['unparseable']}/{s['grader_error']}" for s in summary)]
    L += ["", "Thinking cut = thinking reached the Limited budget or the 12,288 Extended cap "
              "(Ma's budget forcing then appended the answer prefix).", "",
          "## Paired comparisons (same questions)", "",
          ("McNemar, exact binomial version (small set): p = 2 · P(X ≤ min(n₁₀, n₀₁)), X ~ Binomial(n₁₀ + n₀₁, ½). "
           if ds in EXACT_DATASETS else
           "McNemar, χ² = (n₁₀ − n₀₁)² / (n₁₀ + n₀₁), 1 degree of freedom (χ² > 3.84 means p < 0.05). ")
          + "No multiple-comparison correction. n₁₀ = first right & second wrong; n₀₁ = the reverse.", "",
          "| A | B | Acc A | Acc B | n₁₀ | n₀₁ | χ² | p |", "|---|---|---|---|---|---|---|---|"]
    for r in mc:
        L.append(f"| {r['a']} | {r['b']} | {r['acc_a']:.1%} | {r['acc_b']:.1%} | {r['n10_a_right_b_wrong']} | "
                 f"{r['n01_a_wrong_b_right']} | {r['chi2']:.2f} | {r['p']:.4f} |")
    if any("level" in (runs[keys[0]][q].get("meta") or {}) for q in qids):
        L += ["", "## Accuracy by MATH level", "", "| Precision | Mode | " +
              " | ".join(f"L{i}" for i in range(1, 6)) + " |", "|---|---|" + "---|" * 5]
        for k in keys:
            cells = []
            for lv in range(1, 6):
                qs = [r for r in runs[k].values() if (r.get("meta") or {}).get("level") == lv]
                cells.append(f"{sum(r['status'] == 'correct' for r in qs)}/{len(qs)}" if qs else "–")
            L.append(f"| {k[0]} | {k[1]} | " + " | ".join(cells) + " |")
    if any("difficulty" in (runs[keys[0]][q].get("meta") or {}) for q in qids):   # LiveCodeBench
        diffs = ("easy", "medium", "hard")
        L += ["", "## Accuracy by LiveCodeBench difficulty", "",
              "| Precision | Mode | " + " | ".join(diffs) + " |", "|---|---|" + "---|" * len(diffs)]
        for k in keys:
            cells = []
            for d in diffs:
                qs = [r for r in runs[k].values() if (r.get("meta") or {}).get("difficulty") == d]
                c = sum(r["status"] == "correct" for r in qs)
                cells.append(f"{c}/{len(qs)} ({c / len(qs):.1%})" if qs else "–")
            L.append(f"| {k[0]} | {k[1]} | " + " | ".join(cells) + " |")
    allwrong = [q for q in qids if all(q in runs[k] and runs[k][q]["status"] != "correct" for k in keys)]
    L += ["", f"Wrong in all {len(keys)} configurations: {len(allwrong)} questions" +
          (": " + ", ".join(allwrong) if 0 < len(allwrong) <= 15 else " (see per_question.csv)" if allwrong else "")]
    if logs:
        L += ["", "## Console logs", ""] + [f"- [{x[:-3]}](../console_logs/{ds}/{x})" for x in logs]
    L += passk_section(ds)
    shots = ROOT / "results" / "screenshots" / ds
    if shots.exists():
        L += ["", "## Console screenshots", ""] + [f"- [{p.stem}](../screenshots/{ds}/{p.name})"
                                                  for p in sorted(shots.iterdir())]
    (out / "summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}: summary.md, summary.csv, per_question.csv, mcnemar.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
