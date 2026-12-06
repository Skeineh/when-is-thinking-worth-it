"""Figures of the 10-page paper (draft v3, 2026-12-03): results/figures/paper_v3/ (PNG 250 dpi and PDF).

  pipeline    how one question goes through the system (drawn, no data)
  acc_tokens  accuracy vs average total tokens, all five benchmarks, bootstrap 95% CIs (main comparison)
  difficulty  accuracy by MATH-500 level and LiveCodeBench difficulty
  seeds       AIME 2025: problems solved with each of the three seeds, and pass@k (unbiased estimator)
Same data, colours and marks as make_report_figures.py.
Run:  .venv\\Scripts\\python.exe scripts\\make_paper_figures.py
"""
from math import comb

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

import make_report_figures as m

OUT = m.R / "figures" / "paper_v3"
PRECS, MODES = m.PRECISIONS, m.MODES
plt.rcParams.update({"savefig.dpi": 250})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    for ext in ("svg", "pdf", "png"):                     # the Word file embeds the SVG (vector), PNG is the fallback
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("Wrote", name)


TINT = {"Off": "#e6effb", "NoThinking": "#fdeae2", "Limited": "#e0f5ec", "Extended": "#fdf3d9"}


def mode_handles(line=True):
    return [plt.Line2D([], [], color=m.COLOR[k], marker=m.MARKER[k], lw=2 if line else 0, ms=8, label=k) for k in MODES]


def prec_handles():
    return [plt.Line2D([], [], color=m.INK2, ls="-", lw=1.8, marker="o", ms=7, mfc=m.INK2, label="8-bit (solid, filled)"),
            plt.Line2D([], [], color=m.INK2, ls="--", lw=1.8, marker="o", ms=7, mfc="white", label="4-bit (dashed, hollow)")]


def pipeline():
    fig, ax = plt.subplots(figsize=(10.4, 4.3))
    ax.set_xlim(0, 104)
    ax.set_ylim(-1.2, 42)
    ax.axis("off")

    def box(x, y, w, h, text, fc="white", ec=m.INK2, fs=11, weight="normal"):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=1.0", fc=fc, ec=ec, lw=1.3))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=m.INK, weight=weight, linespacing=1.25)

    def arrow(p, q, text=None, dx=0.0, dy=1.2, color=m.INK2, ha="center"):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=13, lw=1.4, color=color, shrinkA=0, shrinkB=0))
        if text:
            ax.text((p[0] + q[0]) / 2 + dx, (p[1] + q[1]) / 2 + dy, text, ha=ha, va="center", fontsize=9.5, color=m.INK2)

    box(0.5, 17, 13, 9, "Question\n+ prompt of\nthe mode", fc="#f3f3f1")
    ys = {"Off": 37, "NoThinking": 28, "Limited": 12, "Extended": 3}
    txt = {"Off": "Off\nempty thinking block", "NoThinking": "NoThinking\nblock says “finished”",
           "Limited": "Limited\nthinks up to b tokens", "Extended": "Extended\nup to 12,288 tokens"}
    for k in MODES:
        box(19.5, ys[k] - 3.2, 22, 6.8, txt[k], fc=TINT[k], ec=m.COLOR[k], fs=10.5)
        arrow((14, 21.5), (19.1, ys[k]))
    box(47, 1.5, 23, 12.5, "Was the thinking cut?\nYes: close the block and\nappend “Final Answer:”\nNo: go straight on", fc="#fdf6e3", fs=10.5)
    arrow((42, 12), (46.6, 10))
    arrow((42, 3), (46.6, 5))
    box(73, 17, 13, 9, "Answer call\n≤ 4,096\ntokens", fc="#f3f3f1")
    arrow((42, 37), (72.8, 26))
    arrow((42, 28), (72.6, 22.5))
    arrow((70.4, 11), (76, 16.6))
    box(90.5, 25, 13, 8, "Grader\nright / wrong", fc="#f3f3f1", fs=10.5)
    box(90.5, 9, 13, 8.5, "Log\ntokens, time,\nmemory", fc="#f3f3f1", fs=10.5)
    arrow((86.4, 23), (90.1, 28))
    arrow((86.4, 19.5), (90.1, 14))
    ax.add_patch(FancyArrowPatch((30.5, 24.4), (30.5, 16.2), arrowstyle="-|>", mutation_scale=13, lw=1.4, ls="--", color=m.COLOR["NoThinking"]))
    ax.text(32, 20.2, "sets the budget:\nb = ⌊0.9 × NoThinking’s average tokens⌋", fontsize=10, color=m.INK2, ha="left", va="center")
    save(fig, "pipeline")


def acc_tokens():
    fig, axes = plt.subplots(2, 3, figsize=(10.4, 7.3))
    where = {"math500": (-12, -34, "right"), "amc23": (-14, -30, "right"), "aime25": (-30, 34, "right"),
             "gpqa": (-16, 4, "right"), "lcb": (-16, 4, "right")}
    for ax, (ds, name) in zip(axes.flat, m.DS):
        data = {(p, k): m.boot(m.runs(ds, p, k)) for p in PRECS for k in MODES}
        for p in PRECS:
            solid = p == "Q8_0"
            ax.plot([data[(p, k)][2] for k in MODES], [data[(p, k)][0] for k in MODES], color="#8f8e88" if solid else "#b9b8b2",
                    ls="-" if solid else "--", lw=1.5, zorder=1)
            for k in MODES:
                acc, (alo, ahi), tok, (tlo, thi) = data[(p, k)]
                ax.errorbar(tok, acc, yerr=[[acc - alo], [ahi - acc]], xerr=[[tok - tlo], [thi - tok]], fmt="none",
                            ecolor=m.COLOR[k], elinewidth=1.4, alpha=0.55, zorder=2)
                ax.plot(tok, acc, m.MARKER[k], ms=9, mec=m.COLOR[k], mfc=m.COLOR[k] if solid else "white", mew=1.8, zorder=3 + solid)
        ax.set_xscale("log")
        lo, hi = ax.get_xlim()
        ax.set_xlim(lo * 0.85, hi * 1.15)
        ax.xaxis.set_major_locator(m.LogLocator(base=10, subs=(1,) if ds == "gpqa" else (1, 2, 5)))
        ax.xaxis.set_major_formatter(m.FuncFormatter(lambda v, _: f"{v / 1000:g}k" if v >= 1000 else f"{v:g}"))
        ax.xaxis.set_minor_formatter(m.NullFormatter())
        ax.set_title(f"{name} (n = {len(m.runs(ds, 'Q8_0', 'Off'))})", loc="left", color=m.INK)
        ax.set_xlabel("Average total tokens (log scale)")
        ax.set_ylabel("Accuracy (%)")
        m.grid(ax)
        e, n = data[("Q8_0", "Extended")], data[("Q8_0", "NoThinking")]
        dx, dy, ha = where[ds]
        ax.annotate(f"8-bit Extended vs NoThinking:\n{e[0] - n[0]:+.1f} points, {e[2] / n[2]:.1f}× tokens".replace("-", "−", 0),
                    (0.03, 0.97), xycoords="axes fraction", ha="left", va="top", fontsize=9.3, color=m.INK2,
                    bbox=dict(fc="white", ec="#dddcd6", lw=0.8, pad=2.5), zorder=6)
        y0, y1 = ax.get_ylim()
        ax.set_ylim(y0, y1 + 0.24 * (y1 - y0))
        if ds == "gpqa":
            ax.set_ylim(20, ax.get_ylim()[1])
            ax.axhline(25, color=m.INK2, lw=1.1, ls=":")
            ax.text(0.98, 25.4, "guessing: 25%", transform=ax.get_yaxis_transform(), ha="right", va="bottom", fontsize=9.3, color=m.INK2)
        ax.yaxis.set_major_locator(plt.MaxNLocator(6, integer=True, steps=[1, 2, 5, 10]))
        ax.set_yticks([v for v in ax.get_yticks() if v <= 100])
    ax = axes.flat[5]
    ax.axis("off")
    ax.legend(handles=mode_handles(False) + prec_handles(), loc="center", fontsize=11.5, frameon=True, framealpha=1, edgecolor="#dddcd6",
              title="Setting and precision", title_fontsize=11.5, borderpad=1.0, labelspacing=0.7)
    fig.tight_layout(h_pad=1.6, w_pad=1.2)
    save(fig, "acc_tokens")


def difficulty():
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.6), gridspec_kw={"width_ratios": [5, 3.8]})
    for row, p in zip(axes, PRECS):
        for ax, (ds, key, vals, title) in zip(row, (
                ("math500", "level", [1, 2, 3, 4, 5], "MATH-500"), ("lcb", "difficulty", ["easy", "medium", "hard"], "LiveCodeBench"))):
            ends = []
            for k in MODES:
                rows = m.runs(ds, p, k)
                y = [100 * np.mean([r["status"] == "correct" for r in rows if r["meta"][key] == v]) for v in vals]
                ax.plot(range(len(vals)), y, color=m.COLOR[k], marker=m.MARKER[k], ms=8, mfc=m.COLOR[k], mec="white", mew=1.0, lw=2.2)
                ends.append([y[-1], y[-1]])
            order = sorted(ends, key=lambda e: e[0])
            for i in range(1, len(order)):                      # keep the end labels at least 6.5 points apart
                order[i][1] = max(order[i][1], order[i - 1][1] + 6.5)
            for true, pos in ends:
                ax.text(len(vals) - 1 + 0.10, pos, f"{true:.0f}%", va="center", ha="left", fontsize=10, color=m.INK)
            n = [sum(r["meta"][key] == v for r in m.runs(ds, "Q8_0", "Off")) for v in vals]
            ax.set_xticks(range(len(vals)))
            ax.set_xticklabels([f"{'Level ' if key == 'level' else ''}{v}\n(n = {c})" for v, c in zip(vals, n)])
            ax.set_xlim(-0.2, len(vals) - 1 + (0.45 if len(vals) > 3 else 0.32))
            ax.set_ylim(0, 105)
            ax.set_yticks(range(0, 101, 20))
            ax.set_ylabel("Accuracy (%)")
            ax.set_title(f"{title}, {'8-bit' if p == 'Q8_0' else '4-bit'}", loc="left", color=m.INK)
            m.grid(ax, axis="y")
    fig.legend(handles=mode_handles(), loc="lower center", ncol=4, frameon=False, fontsize=11.5, bbox_to_anchor=(0.5, -0.035))
    fig.tight_layout(rect=(0, 0.03, 1, 1), h_pad=1.4, w_pad=1.4)
    save(fig, "difficulty")


def seeds():
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.4), gridspec_kw={"width_ratios": [1.3, 1]})
    ax = axes[0]
    shape = ("o", "s", "^")
    for p in PRECS:
        for mi, k in enumerate(MODES):
            v = [100 * np.mean([r["status"] == "correct" for r in m.runs("aime25", p, k, s)]) for s in ("", "-s2", "-s3")]
            x = mi + (-0.2 if p == "Q8_0" else 0.2)
            ax.add_patch(plt.Rectangle((x - 0.17, 0), 0.34, 76, fc=TINT[k], ec="none", alpha=0.45 if p == "Q8_0" else 0.2, zorder=0))
            ax.hlines(np.mean(v), x - 0.16, x + 0.16, color=m.COLOR[k], lw=2.6, zorder=2)
            for j in range(3):
                ax.plot(x + (j - 1) * 0.09, v[j], shape[j], ms=8, mfc=m.COLOR[k] if p == "Q8_0" else "white", mec=m.COLOR[k], mew=1.6, zorder=3)
            ax.text(x, max(v) + 2.8, f"{np.mean(v):.0f}%", ha="center", va="bottom", fontsize=9.5, color=m.INK)
            ax.text(x, -2.2, "8-bit" if p == "Q8_0" else "4-bit", ha="center", va="top", fontsize=9.3, color=m.INK2)
    ax.set_xticks(range(4))
    ax.set_xticklabels(MODES)
    ax.tick_params(axis="x", length=0, pad=19)
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(0, 76)
    ax.set_ylabel("Accuracy on AIME 2025 (%)")
    ax.set_title("Three runs per setting, one per seed", loc="left", color=m.INK)
    h = [plt.Line2D([], [], ls="none", marker=shape[j], ms=8, mfc=m.INK2, mec=m.INK2, label=f"seed {j + 1}") for j in range(3)]
    h += [plt.Line2D([], [], color=m.INK2, lw=2.6, label="mean of the three")]
    ax.legend(handles=h, loc="upper left", frameon=False, fontsize=10)
    m.grid(ax, axis="y")
    ax = axes[1]
    for p in PRECS:
        for k in MODES:
            sm = [{r["qid"]: r["status"] == "correct" for r in m.runs("aime25", p, k, s)} for s in ("", "-s2", "-s3")]
            y = [100 * np.mean([1 - comb(3 - sum(s[q] for s in sm), j) / comb(3, j) for q in sm[0]]) for j in (1, 2, 3)]
            ax.plot([1, 2, 3], y, color=m.COLOR[k], ls="-" if p == "Q8_0" else "--", marker=m.MARKER[k], ms=8,
                    mfc=m.COLOR[k] if p == "Q8_0" else "white", mec=m.COLOR[k], mew=1.6, lw=2.1)
    ax.set_xticks([1, 2, 3])
    ax.set_xlabel("k (tries per problem)")
    ax.set_ylabel("pass@k on AIME 2025 (%)")
    ax.set_ylim(0, 76)
    ax.set_title("Solved at least once in k tries", loc="left", color=m.INK)
    m.grid(ax, axis="y")
    fig.legend(handles=mode_handles() + prec_handles(), loc="lower center", ncol=6, frameon=False, fontsize=10, bbox_to_anchor=(0.5, -0.06), columnspacing=1.2)
    fig.tight_layout(rect=(0, 0.03, 1, 1), w_pad=1.6)
    save(fig, "seeds")


if __name__ == "__main__":
    pipeline()
    acc_tokens()
    difficulty()
    seeds()
