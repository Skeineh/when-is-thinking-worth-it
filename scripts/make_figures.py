"""Figures A, B and D (decided by the user 2026-11-30). Logged data only.

A  Accuracy vs average total tokens, one panel per dataset. Each panel has 8 points: 4 modes x
   2 precisions. The 4 modes of one precision are joined by a line (8-bit black solid, filled
   markers; 4-bit grey dashed, hollow markers). Mode = marker shape + text label. Error bars =
   bootstrap 95% CIs (accuracy vertical, tokens horizontal) from results/bootstrap_configs.csv.
   x is on a log scale because average tokens range from 28 to 11,570.
B  "Solved within T tokens": for every token amount T, the share of ALL questions that a mode
   answered correctly using at most T total tokens. One line per mode; one panel per dataset; one
   figure per precision. Each line ends at that mode's accuracy. Shows how quickly each mode earns
   its score and how much of Extended's score needs very long answers.
D  Figure A split by difficulty: MATH-500 Levels 1-5 and LiveCodeBench easy / medium / hard.
   Error bars = bootstrap 95% CIs within each group (same method and seed as bootstrap_ci.py).

Colours (dataviz reference palette, adjacent-pair validated for lines): Off #2a78d6,
NoThinking #eb6834, Limited #1baf7a, Extended #eda100; every line is also labelled directly.

Writes PNG and PDF files to results/figures/.
Run:  .venv\\Scripts\\python.exe scripts\\make_figures.py
"""

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.transforms as mtransforms
import numpy as np
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "figures"
SEED, B = 1617633429, 10_000
DATASETS = [("amc23", "AMC 2023 (n = 40)"), ("aime25", "AIME 2025 (n = 30)"), ("math500", "MATH-500 (n = 500)"),
            ("gpqa", "GPQA-Diamond (n = 198)"), ("lcb", "LiveCodeBench (n = 276)")]
NAMES = {"amc23": "AMC 2023", "aime25": "AIME 2025", "math500": "MATH-500", "gpqa": "GPQA-Diamond",
         "lcb": "LiveCodeBench"}
PRECISIONS = ("Q8_0", "Q4_K_M")
PREC_LABEL = {"Q8_0": "8-bit (Q8_0)", "Q4_K_M": "4-bit (Q4_K_M)"}
MODES = ("Off", "NoThinking", "Limited", "Extended")
MARKER = {"Off": "o", "NoThinking": "s", "Limited": "^", "Extended": "D"}
COLOR = {"Off": "#2a78d6", "NoThinking": "#eb6834", "Limited": "#1baf7a", "Extended": "#eda100"}
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e6e5e0"
PREC_STYLE = {"Q8_0": dict(color=INK, ls="-", mfc=INK), "Q4_K_M": dict(color="#8a8984", ls="--", mfc="white")}

plt.rcParams.update({"font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.facecolor": "white", "savefig.dpi": 200})


def read_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").split("\n") if l.strip()]


def load(ds):
    return {(p, m): read_jsonl(ROOT / "runs" / f"main-{ds}-{p}-{m}" / "results.jsonl")
            for p in PRECISIONS for m in MODES}


def boot(rows):
    """Accuracy and average total tokens with percentile-bootstrap 95% CIs."""
    c = np.array([r["status"] == "correct" for r in rows], float)
    t = np.array([r["total_tokens"] for r in rows], float)
    idx = np.random.default_rng(SEED).integers(0, len(rows), size=(B, len(rows)))
    a_lo, a_hi = np.percentile(c[idx].mean(1) * 100, [2.5, 97.5])
    t_lo, t_hi = np.percentile(t[idx].mean(1), [2.5, 97.5])
    return c.mean() * 100, (a_lo, a_hi), t.mean(), (t_lo, t_hi)


def grid(ax):
    ax.grid(True, which="major", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def log_x(ax):
    """Log x axis with plain tick labels: 1-2-5 steps on a short axis, powers of ten on a long one."""
    ax.set_xscale("log")
    lo, hi = ax.get_xlim()
    subs = (1, 2, 5) if np.log10(hi / lo) < 1.6 else (1,)
    ax.xaxis.set_major_locator(LogLocator(base=10, subs=subs))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    ax.xaxis.set_minor_formatter(NullFormatter())


# where each mode's name goes, relative to its 8-bit point: (dx, dy in points, ha, va)
LABEL_POS = {"Off": (-7, -7, "right", "top"), "NoThinking": (0, 10, "center", "bottom"),
             "Limited": (8, -8, "left", "top"), "Extended": (-9, 7, "right", "bottom")}


def end_labels(ax, ends, min_gap=7.0):
    """Line-end labels in a column just right of the plot, pushed apart so they never overlap.
    ends = [(y, text)]; y in data units (percent)."""
    ends = sorted(ends)
    ys = [y for y, _ in ends]
    for i in range(1, len(ys)):                 # push up
        ys[i] = max(ys[i], ys[i - 1] + min_gap)
    over = ys[-1] - 100 if ys and ys[-1] > 100 else 0
    ys = [y - over for y in ys]                  # shift down if the top went past 100
    for i in range(len(ys) - 2, -1, -1):        # keep the gaps after shifting
        ys[i] = min(ys[i], ys[i + 1] - min_gap)
    tr = mtransforms.blended_transform_factory(ax.transAxes, ax.transData)
    for y, (_, text) in zip(ys, ends):
        ax.text(1.02, y, text, transform=tr, fontsize=8.5, color=INK2, va="center", ha="left", clip_on=False)


def cost_panel(ax, stats, title, label_modes=True):
    """stats[(p, m)] = (acc, (lo, hi), tok, (lo, hi))"""
    for p in PRECISIONS:
        st = PREC_STYLE[p]
        xs = [stats[(p, m)][2] for m in MODES]
        ys = [stats[(p, m)][0] for m in MODES]
        ax.plot(xs, ys, color=st["color"], ls=st["ls"], lw=1.5, zorder=2)
        for m in MODES:
            acc, (alo, ahi), tok, (tlo, thi) = stats[(p, m)]
            ax.errorbar(tok, acc, yerr=[[acc - alo], [ahi - acc]], xerr=[[tok - tlo], [thi - tok]],
                        fmt="none", ecolor=st["color"], elinewidth=0.9, capsize=0, alpha=0.6, zorder=1)
            ax.plot(tok, acc, MARKER[m], ms=7, mec=st["color"], mfc=st["mfc"], mew=1.4, zorder=3)
    if label_modes:   # label the 8-bit points with the mode name
        for m in MODES:
            acc, _, tok, _ = stats[("Q8_0", m)]
            dx, dy, ha, va = LABEL_POS[m]
            ax.annotate(m, (tok, acc), xytext=(dx, dy), textcoords="offset points", fontsize=8.5,
                        color=INK2, ha=ha, va=va)
    log_x(ax)
    ax.set_title(title, fontsize=10.5, color=INK, loc="left")
    grid(ax)


def legend_panel(ax, extra=""):
    ax.axis("off")
    h = [plt.Line2D([], [], color=INK, ls="-", marker="o", mfc=INK, mec=INK, label=PREC_LABEL["Q8_0"]),
         plt.Line2D([], [], color=MUTED, ls="--", marker="o", mfc="white", mec=MUTED, label=PREC_LABEL["Q4_K_M"])]
    h += [plt.Line2D([], [], ls="none", marker=MARKER[m], color=INK2, mfc="white", label=m) for m in MODES]
    ax.legend(handles=h, loc="center left", frameon=False, fontsize=10, title=extra or None)


def figure_a(all_runs):
    boots = {(r["dataset"], r["precision"], r["mode"]): r
             for r in csv.DictReader((ROOT / "results" / "bootstrap_configs.csv").open(encoding="utf-8"))}
    fig, axes = plt.subplots(2, 3, figsize=(13, 8))
    for ax, (ds, title) in zip(axes.flat, DATASETS):
        stats = {}
        for p in PRECISIONS:
            for m in MODES:
                r = boots[(NAMES[ds], p, m)]
                stats[(p, m)] = (float(r["accuracy"]), (float(r["acc_lo"]), float(r["acc_hi"])),
                                 float(r["avg_tokens"]), (float(r["tok_lo"]), float(r["tok_hi"])))
        cost_panel(ax, stats, title)
        ax.set_xlabel("Average total tokens per question (log scale)")
        ax.set_ylabel("Accuracy, pass@1 (%)")
    legend_panel(axes.flat[5], "Error bars: bootstrap 95% CI")
    fig.suptitle("Figure A. Accuracy vs. cost: every mode and precision", x=0.01, ha="left", fontsize=13, color=INK)
    fig.tight_layout()
    save(fig, "figA_accuracy_vs_tokens")


def figure_b(all_runs):
    for p in PRECISIONS:
        fig, axes = plt.subplots(2, 3, figsize=(14.5, 8))
        for ax, (ds, title) in zip(axes.flat, DATASETS):
            runs = all_runs[ds]
            n = len(runs[(p, "Off")])
            ends = []
            for m in MODES:
                tok = np.sort([r["total_tokens"] for r in runs[(p, m)] if r["status"] == "correct"])
                xs = np.concatenate([[10], tok, [20_000]])
                ys = np.concatenate([[0], np.arange(1, len(tok) + 1) / n * 100])
                ys = np.concatenate([ys, [ys[-1]]])   # flat line to the right edge after the last answer
                ax.step(xs, ys, where="post", color=COLOR[m], lw=2)
                ends.append((ys[-1], f"{m} {ys[-1]:.1f}%"))
            end_labels(ax, ends)
            ax.set_xscale("log")
            ax.set_xlim(10, 20_000)
            log_x(ax)
            ax.set_ylim(0, 100)
            ax.set_title(title, fontsize=10.5, color=INK, loc="left")
            ax.set_xlabel("Token amount T (total tokens, log scale)")
            ax.set_ylabel("Answered correctly within T tokens (%)")
            grid(ax)
        ax = axes.flat[5]
        ax.axis("off")
        ax.legend(handles=[plt.Line2D([], [], color=COLOR[m], lw=2, label=m) for m in MODES],
                  loc="center left", frameon=False, fontsize=10,
                  title="Share of ALL questions answered\ncorrectly using at most T tokens")
        fig.suptitle(f"Figure B. How fast each mode earns its score: {PREC_LABEL[p]}", x=0.01, ha="left",
                     fontsize=13, color=INK)
        fig.tight_layout(w_pad=6)
        save(fig, f"figB_solved_within_T_{'8bit' if p == 'Q8_0' else '4bit'}")


def figure_d(all_runs):
    groups = [("math500", "level", [1, 2, 3, 4, 5], "MATH-500 Level {}", "figD_math500_by_level"),
              ("lcb", "difficulty", ["easy", "medium", "hard"], "LiveCodeBench {}", "figD_lcb_by_difficulty")]
    for ds, key, vals, fmt_title, fname in groups:
        runs = all_runs[ds]
        cols = 3 if len(vals) == 5 else 4     # MATH: 2 x 3 grid; LCB: one row, legend at the end
        rows_n = int(np.ceil((len(vals) + 1) / cols))
        fig, axes = plt.subplots(rows_n, cols, figsize=(13 if cols == 3 else 16, 4 * rows_n), sharey=True,
                                 squeeze=False)
        for ax, v in zip(axes.flat, vals):
            stats = {}
            for p in PRECISIONS:
                for m in MODES:
                    sub = [r for r in runs[(p, m)] if r["meta"][key] == v]
                    stats[(p, m)] = boot(sub)
            n = len([r for r in runs[("Q8_0", "Off")] if r["meta"][key] == v])
            cost_panel(ax, stats, fmt_title.format(v) + f" (n = {n})")
            ax.set_xlabel("Average total tokens per question (log scale)")
            ax.set_ylabel("Accuracy, pass@1 (%)")
            ax.yaxis.set_tick_params(labelleft=True)
        for ax in list(axes.flat)[len(vals):]:
            ax.axis("off")
        legend_panel(list(axes.flat)[len(vals)], "Error bars: bootstrap 95% CI")
        what = "MATH difficulty level" if ds == "math500" else "LiveCodeBench difficulty"
        fig.suptitle(f"Figure D. Accuracy vs. cost by {what}", x=0.01, ha="left", fontsize=13, color=INK)
        fig.tight_layout()
        save(fig, fname)


def figure_1_teaser():
    """Figure 1 of the report: a one-column (3.5 in) version of Figure A for three benchmarks, one per
    task type (math, science, code). Same data, encoding and error bars as Figure A."""
    boots = {(r["dataset"], r["precision"], r["mode"]): r
             for r in csv.DictReader((ROOT / "results" / "bootstrap_configs.csv").open(encoding="utf-8"))}
    with plt.rc_context({"font.size": 7, "axes.titlesize": 7.5, "axes.labelsize": 7,
                         "xtick.labelsize": 6.5, "ytick.labelsize": 6.5}):
        fig, axes = plt.subplots(1, 3, figsize=(3.5, 1.85))
        for ax, (ds, title) in zip(axes, [("math500", "MATH-500"), ("gpqa", "GPQA-Diamond"),
                                          ("lcb", "LiveCodeBench")]):
            for p in PRECISIONS:
                st_ = PREC_STYLE[p]
                pts = [(float(boots[(NAMES[ds], p, m)]["avg_tokens"]), float(boots[(NAMES[ds], p, m)]["accuracy"]),
                        float(boots[(NAMES[ds], p, m)]["acc_lo"]), float(boots[(NAMES[ds], p, m)]["acc_hi"]), m)
                       for m in MODES]
                ax.plot([x for x, *_ in pts], [y for _, y, *_ in pts], color=st_["color"], ls=st_["ls"], lw=1, zorder=2)
                for x, y, lo, hi, m in pts:
                    ax.errorbar(x, y, yerr=[[y - lo], [hi - y]], fmt="none", ecolor=st_["color"], elinewidth=0.6,
                                alpha=0.6, zorder=1)
                    ax.plot(x, y, MARKER[m], ms=4, mec=st_["color"], mfc=st_["mfc"], mew=0.9, zorder=3)
            ax.set_xscale("log")
            lo, hi = ax.get_xlim()
            ax.xaxis.set_major_locator(LogLocator(base=10, subs=(1, 5) if np.log10(hi / lo) < 1.6 else (1,)))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1000:g}k" if v >= 1000 else f"{v:.0f}"))
            ax.xaxis.set_minor_formatter(NullFormatter())
            ax.set_title(title, color=INK, pad=3)
            ax.grid(True, which="major", color=GRID, lw=0.6)
            ax.set_axisbelow(True)
            ax.tick_params(length=2, pad=1.5)
        axes[0].set_ylabel("Accuracy (%)")
        axes[1].set_xlabel("Average tokens per question (log scale)", labelpad=2)
        h = [plt.Line2D([], [], ls="none", marker=MARKER[m], color=INK2, mfc="white", ms=4, label=m) for m in MODES]
        h += [plt.Line2D([], [], color=INK, ls="-", lw=1, label="8-bit"),
              plt.Line2D([], [], color=MUTED, ls="--", lw=1, label="4-bit")]
        fig.legend(handles=h, loc="lower center", ncol=6, frameon=False, fontsize=6.5, handletextpad=0.3,
                   columnspacing=0.8, bbox_to_anchor=(0.5, 0.0))
        fig.tight_layout(rect=(0, 0.09, 1, 1), w_pad=0.6)
        save(fig, "fig1_teaser")


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    # paper versions: the same figure without the "Figure X." title (the paper's caption replaces it)
    if fig._suptitle is not None:
        fig._suptitle.set_visible(False)
    (OUT / "paper").mkdir(exist_ok=True)
    fig.savefig(OUT / "paper" / f"{name}.png", bbox_inches="tight")
    fig.savefig(OUT / "paper" / f"{name}.pdf", bbox_inches="tight")
    plt.close(fig)
    print("Wrote", (OUT / f"{name}.png").relative_to(ROOT))


if __name__ == "__main__":
    all_runs = {ds: load(ds) for ds, _ in DATASETS}
    figure_a(all_runs)
    figure_b(all_runs)
    figure_d(all_runs)
    figure_1_teaser()
