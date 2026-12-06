"""Large, clear figures for the report (draft v2, user 2026-12-02: "figures should be bigger and clearer").
Same data and encoding as make_figures.py, but one figure per benchmark at full text width with larger
fonts, and a few new ones the per-benchmark sections need. No figure titles (the report's captions name
them). Writes PNG (200 dpi) and PDF to results/figures/report/.

Per benchmark <ds>:
  <ds>_acc_tokens   accuracy vs average total tokens, 4 settings x 2 precisions, bootstrap 95% CIs
  <ds>_solved       share of all questions answered correctly within T tokens; 8-bit and 4-bit panels
  <ds>_failures     wrong answers per configuration, split by main failure type (failure_per_answer.csv)
Also: math500_levels, lcb_difficulty (accuracy vs tokens per difficulty group), aime25_passk (pass@k for
k = 1..3, both estimators), cross_time (time per question), cross_memory (computed KV cache per question),
cross_acc_tokens (all five benchmarks).
Colours: settings use the dataviz reference palette as in make_figures.py; failure types use violet /
red / green / magenta (validated: adjacent CVD 7.2 with gaps and legend as the second cue).
Run:  .venv\\Scripts\\python.exe scripts\\make_report_figures.py
"""

import csv
import json
from math import comb
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "results"
OUT = R / "figures" / "report"
SEED, NBOOT = 1617633429, 10_000
DS = [("math500", "MATH-500"), ("amc23", "AMC 2023"), ("aime25", "AIME 2025"), ("gpqa", "GPQA-Diamond"),
      ("lcb", "LiveCodeBench")]
PRECISIONS = ("Q8_0", "Q4_K_M")
PREC_LABEL = {"Q8_0": "8-bit (Q8_0)", "Q4_K_M": "4-bit (Q4_K_M)"}
MODES = ("Off", "NoThinking", "Limited", "Extended")
MARKER = {"Off": "o", "NoThinking": "s", "Limited": "^", "Extended": "D"}
COLOR = {"Off": "#2a78d6", "NoThinking": "#eb6834", "Limited": "#1baf7a", "Extended": "#eda100"}
FAIL_COLOR = {"plain": "#6250d6", "cut_off": "#e34948", "loop": "#008300", "flip": "#e87ba4"}
FAIL_LABEL = {"plain": "Plain error", "cut_off": "Cut off", "loop": "Loop", "flip": "Answer flip"}
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e0"
PREC_STYLE = {"Q8_0": dict(color=INK, ls="-", mfc=INK), "Q4_K_M": dict(color=MUTED, ls="--", mfc="white")}

plt.rcParams.update({"font.size": 12, "axes.titlesize": 13, "axes.labelsize": 12, "xtick.labelsize": 11,
                     "ytick.labelsize": 11, "legend.fontsize": 11, "axes.edgecolor": MUTED,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 200,
                     "figure.facecolor": "white"})


def read_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").split("\n") if l.strip()]


def runs(ds, p, m, s=""):
    return read_jsonl(ROOT / "runs" / f"main-{ds}-{p}-{m}{s}" / "results.jsonl")


def boot(rows):
    c = np.array([r["status"] == "correct" for r in rows], float)
    t = np.array([r["total_tokens"] for r in rows], float)
    idx = np.random.default_rng(SEED).integers(0, len(rows), size=(NBOOT, len(rows)))
    a = c[idx].mean(1) * 100
    tt = t[idx].mean(1)
    return c.mean() * 100, np.percentile(a, [2.5, 97.5]), t.mean(), np.percentile(tt, [2.5, 97.5])


def log_x(ax):
    ax.set_xscale("log")
    lo, hi = ax.get_xlim()
    subs = (1, 3) if 1.0 < np.log10(hi / lo) < 2.3 else ((1, 2, 5) if np.log10(hi / lo) <= 1.0 else (1,))
    ax.xaxis.set_major_locator(LogLocator(base=10, subs=subs))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.xaxis.set_minor_formatter(NullFormatter())


def grid(ax, axis="both"):
    ax.grid(True, which="major", axis=axis, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


LABEL_POS = {"Off": (-9, -9, "right", "top"), "NoThinking": (0, 12, "center", "bottom"),
             "Limited": (10, -10, "left", "top"), "Extended": (-11, 9, "right", "bottom")}


def acc_tokens_panel(ax, groups, label=True, ms=9):
    """groups[(p, m)] = list of result rows."""
    for p in PRECISIONS:
        st = PREC_STYLE[p]
        pts = [(m,) + boot(groups[(p, m)]) for m in MODES]
        ax.plot([x[3] for x in pts], [x[1] for x in pts], color=st["color"], ls=st["ls"], lw=1.8, zorder=2)
        for m, acc, (alo, ahi), tok, (tlo, thi) in pts:
            ax.errorbar(tok, acc, yerr=[[acc - alo], [ahi - acc]], xerr=[[tok - tlo], [thi - tok]], fmt="none",
                        ecolor=st["color"], elinewidth=1.1, alpha=0.6, zorder=1)
            ax.plot(tok, acc, MARKER[m], ms=ms, mec=st["color"], mfc=st["mfc"], mew=1.6, zorder=3)
            if label and p == "Q8_0":
                dx, dy, ha, va = LABEL_POS[m]
                ax.annotate(m, (tok, acc), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                            fontsize=11, color=INK2)
    log_x(ax)
    grid(ax)


def prec_mode_legend(ax_or_fig, loc="lower right", **kw):
    h = [plt.Line2D([], [], color=INK, ls="-", marker="o", mfc=INK, mec=INK, lw=1.8, label="8-bit (Q8_0)"),
         plt.Line2D([], [], color=MUTED, ls="--", marker="o", mfc="white", mec=MUTED, lw=1.8, label="4-bit (Q4_K_M)")]
    h += [plt.Line2D([], [], ls="none", marker=MARKER[m], color=INK2, mfc="white", ms=8, label=m) for m in MODES]
    opts = dict(frameon=True, framealpha=0.95, edgecolor=GRID)
    opts.update(kw)
    return ax_or_fig.legend(handles=h, loc=loc, **opts)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    print("Wrote", (OUT / f"{name}.png").relative_to(ROOT))


def fig_acc_tokens(ds, name, data):
    fig, ax = plt.subplots(figsize=(8.0, 4.9))
    acc_tokens_panel(ax, data, label=False)   # the legend names the settings; labels overlapped
    ax.set_xlabel("Average total tokens per question (log scale)")
    ax.set_ylabel("Accuracy, pass@1 (%)")
    prec_mode_legend(ax, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=6, frameon=False)
    save(fig, f"{ds}_acc_tokens")


def fig_solved(ds, name, data):
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.4), sharey=True)
    n = len(data[("Q8_0", "Off")])
    for ax, p in zip(axes, PRECISIONS):
        ends = []
        for m in MODES:
            tok = np.sort([r["total_tokens"] for r in data[(p, m)] if r["status"] == "correct"])
            xs = np.concatenate([[10], tok, [20_000]])
            ys = np.concatenate([[0], np.arange(1, len(tok) + 1) / n * 100])
            ys = np.concatenate([ys, [ys[-1]]])
            ax.step(xs, ys, where="post", color=COLOR[m], lw=2.4, label=m)
            ends.append((ys[-1], m))
        ax.set_xscale("log")
        ax.set_xlim(10, 20_000)
        log_x(ax)
        ax.set_ylim(0, 100)
        ax.set_title(PREC_LABEL[p], loc="left", color=INK)
        ax.set_xlabel("Token amount T (total tokens, log scale)")
        grid(ax)
    axes[0].set_ylabel("Answered correctly within T tokens (%)")
    axes[0].legend(loc="upper left", frameon=True, framealpha=0.95, edgecolor=GRID)
    fig.tight_layout(w_pad=1.5)
    save(fig, f"{ds}_solved")


def fig_failures(ds, name, fl):
    rows = [(p, m) for p in PRECISIONS for m in MODES]
    fig, ax = plt.subplots(figsize=(8.2, 4.3))
    ys = np.arange(len(rows))[::-1]
    for y, (p, m) in zip(ys, rows):
        w = [a for a in fl if a["dataset"] == name and a["precision"] == p and a["mode"] == m and a["status"] != "correct"]
        left = 0
        for k in ("plain", "cut_off", "loop", "flip"):
            v = sum(a["label"] == k for a in w)
            if v:
                ax.barh(y, v, left=left, color=FAIL_COLOR[k], edgecolor="white", linewidth=1.5, height=0.72)
                if v >= max(4, 0.06 * max(1, len(w))):
                    ax.text(left + v / 2, y, str(v), ha="center", va="center", fontsize=10, color="white")
            left += v
        ax.text(left + 0.5, y, f" {len(w)}", va="center", fontsize=10.5, color=INK2)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{'8-bit' if p == 'Q8_0' else '4-bit'} {m}" for p, m in rows])
    ax.set_xlabel("Wrong answers (number), split by main failure type")
    grid(ax, axis="x")
    ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, color=FAIL_COLOR[k], label=FAIL_LABEL[k])
                       for k in ("plain", "cut_off", "loop", "flip")], loc="lower center",
              bbox_to_anchor=(0.5, 1.0), frameon=False, ncol=4)
    save(fig, f"{ds}_failures")


def fig_groups(ds, key, vals, title_fmt, fname, data):
    n = len(vals)
    if n > 3:                                      # five levels: two rows of three, legend in the sixth cell
        fig, axes = plt.subplots(2, 3, figsize=(9.6, 7.0), sharey=True)
        flat = list(axes.flat)
    else:
        fig, axes = plt.subplots(1, n, figsize=(9.6, 4.0), sharey=True)
        flat = list(axes)
    for ax, v in zip(flat, vals):
        groups = {(p, m): [r for r in data[(p, m)] if r["meta"][key] == v] for p in PRECISIONS for m in MODES}
        acc_tokens_panel(ax, groups, label=False, ms=8)
        ax.set_title(title_fmt.format(v).capitalize() + f" (n = {len(groups[('Q8_0', 'Off')])})", loc="left", color=INK)
        ax.set_xlabel("Avg. tokens (log)")
        ax.yaxis.set_tick_params(labelleft=True)
    if n > 3:
        for ax in axes[:, 0]:
            ax.set_ylabel("Accuracy (%)")
        flat[-1].axis("off")
        prec_mode_legend(flat[-1], loc="center", fontsize=12)
        fig.tight_layout()
    else:
        flat[0].set_ylabel("Accuracy (%)")
        prec_mode_legend(fig, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.06))
        fig.tight_layout(rect=(0, 0.08, 1, 1))
    save(fig, fname)


def fig_passk():
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.4), sharey=True)
    ks = [1, 2, 3]
    for ax, est in zip(axes, ("first", "unbiased")):
        for p in PRECISIONS:
            st = PREC_STYLE[p]
            for m in MODES:
                samples = [{r["qid"]: r["status"] == "correct" for r in runs("aime25", p, m, s)} for s in ("", "-s2", "-s3")]
                qids = list(samples[0])
                vals = []
                for k in ks:
                    if est == "first":
                        v = np.mean([any(sm[q] for sm in samples[:k]) for q in qids])
                    else:
                        v = np.mean([1 - (comb(3 - sum(sm[q] for sm in samples), k) / comb(3, k)) for q in qids])
                    vals.append(100 * v)
                ax.plot(ks, vals, color=COLOR[m], ls=st["ls"], marker=MARKER[m], ms=7, mfc=COLOR[m] if p == "Q8_0" else "white",
                        mec=COLOR[m], lw=2)
        ax.set_xticks(ks)
        ax.set_xlabel("k (samples per question)")
        ax.set_title("Any of the first k samples correct" if est == "first" else "Unbiased estimator (Chen et al.)",
                     loc="left", color=INK)
        grid(ax)
    axes[0].set_ylabel("pass@k on AIME 2025 (%)")
    h = [plt.Line2D([], [], color=COLOR[m], marker=MARKER[m], lw=2, label=m) for m in MODES]
    h += [plt.Line2D([], [], color=INK2, ls="-", lw=2, label="8-bit (solid)"),
          plt.Line2D([], [], color=INK2, ls="--", lw=2, label="4-bit (dashed)")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.08))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    save(fig, "aime25_passk")


def fig_cross_time():
    summ = {(ds, r["precision"], r["mode"]): r for ds, _ in DS for r in csv.DictReader((R / ds / "summary.csv").open(encoding="utf-8"))}
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.5), sharey=True)
    x = np.arange(len(DS))
    w = 0.2
    for ax, p in zip(axes, PRECISIONS):
        for i, m in enumerate(MODES):
            v = [float(summ[(ds, p, m)]["avg_wall_s"]) for ds, _ in DS]
            ax.bar(x + (i - 1.5) * w, v, width=w * 0.92, color=COLOR[m], label=m, edgecolor="white", linewidth=0.8)
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.set_xticks(x)
        ax.set_xticklabels([n.replace("-Diamond", "").replace("LiveCodeBench", "LCB").replace("-500", "-\n500").replace(" 20", "\n20") for _, n in DS])
        ax.set_title(PREC_LABEL[p], loc="left", color=INK)
        grid(ax, axis="y")
    axes[0].set_ylabel("Average time per question (s, log scale)")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(w_pad=1.5, rect=(0, 0.05, 1, 1))
    save(fig, "cross_time")


def fig_cross_memory():
    mem = {(r["dataset"], r["precision"], r["mode"]): r for r in csv.DictReader((R / "memory.csv").open(encoding="utf-8"))}
    names = {"math500": "MATH-500", "amc23": "AMC 2023", "aime25": "AIME 2025", "gpqa": "GPQA-Diamond", "lcb": "LiveCodeBench"}
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 4.5), sharey=True)
    x = np.arange(len(DS))
    w = 0.2
    for ax, p in zip(axes, PRECISIONS):
        for i, m in enumerate(MODES):
            v = [float(mem[(names[ds], p, m)]["kv_mean_mib"]) for ds, _ in DS]
            ax.bar(x + (i - 1.5) * w, v, width=w * 0.92, color=COLOR[m], label=m, edgecolor="white", linewidth=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels([n.replace("-Diamond", "").replace("LiveCodeBench", "LCB").replace("-500", "-\n500").replace(" 20", "\n20") for _, n in DS])
        ax.set_title(PREC_LABEL[p], loc="left", color=INK)
        grid(ax, axis="y")
    axes[0].set_ylabel("KV cache filled per question (MiB, mean)")
    h, lab = axes[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.04))
    fig.tight_layout(w_pad=1.5, rect=(0, 0.05, 1, 1))
    save(fig, "cross_memory")


def fig_cross_acc(all_data):
    fig, axes = plt.subplots(2, 3, figsize=(10.2, 7.0))
    for ax, (ds, name) in zip(axes.flat, DS):
        acc_tokens_panel(ax, all_data[ds], label=False, ms=7)
        ax.set_title(name, loc="left", color=INK)
        ax.set_xlabel("Avg. total tokens (log)")
        ax.set_ylabel("Accuracy (%)")
    ax = axes.flat[5]
    ax.axis("off")
    prec_mode_legend(ax, loc="center")
    fig.tight_layout()
    save(fig, "cross_acc_tokens")


if __name__ == "__main__":
    fl = list(csv.DictReader((R / "failures" / "failure_per_answer.csv").open(encoding="utf-8")))
    all_data = {}
    for ds, name in DS:
        data = {(p, m): runs(ds, p, m) for p in PRECISIONS for m in MODES}
        all_data[ds] = data
        fig_acc_tokens(ds, name, data)
        fig_solved(ds, name, data)
        fig_failures(ds, name, fl)
    fig_groups("math500", "level", [1, 2, 3, 4, 5], "Level {}", "math500_levels", all_data["math500"])
    fig_groups("lcb", "difficulty", ["easy", "medium", "hard"], "{}", "lcb_difficulty", all_data["lcb"])
    fig_passk()
    fig_cross_time()
    fig_cross_memory()
    fig_cross_acc(all_data)
