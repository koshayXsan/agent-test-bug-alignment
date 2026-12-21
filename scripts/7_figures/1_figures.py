# Step 7.1: draw the six data figures of the paper from the CSVs in data/5_results.
# Output: data/7_figures/*.pdf and *.png.
# Run from the project root: python3 scripts/7_figures/1_figures.py
import logging
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

logging.getLogger("fontTools").setLevel(logging.ERROR)          # silence harmless font-subsetting notes
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)

ROOT = Path(__file__).resolve().parents[2]
RES = ROOT / "data" / "5_results"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "7_figures"   # optional output folder
OUT.mkdir(parents=True, exist_ok=True)

# style
# Colors have fixed meanings across all figures (colorblind-checked pair):
BLUE = "#257de0"    # tests: this study's tests, or the later (Nov 2026) snapshot of the tests
ORANGE = "#f47230"  # bug fixes
AQUA = "#00b894"    # applications (RQ2 only)
GRAY = "#a6a6a6"    # original study, or the earlier (Jun 2025) snapshot
INK = "#191919"     # text
INK2 = "#666666"    # secondary text
GRID = "#e6e6e6"

plt.rcParams.update({
    # cmr10 = Computer Modern, the paper's own font; it ships with matplotlib, so it works on any machine
    "font.family": "serif", "font.serif": ["cmr10"], "mathtext.fontset": "cm",
    "axes.unicode_minus": False, "axes.formatter.use_mathtext": True,
    "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8.5,
    "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#888888", "axes.linewidth": 0.6,
    "xtick.color": INK2, "ytick.color": INK, "xtick.major.width": 0.6, "ytick.major.size": 0,
    "axes.labelcolor": INK, "text.color": INK,
    "legend.frameon": False, "savefig.dpi": 300, "pdf.fonttype": 42,
})
FULL = 6.5   # text width of the paper in inches


def sgn(v):
    # signed value with a true minus sign (cmr10 has no U+2212, so use mathtext)
    return f"${v:+.1f}$"


def xgrid(ax):
    ax.xaxis.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", dpi=300)
    plt.close(fig)
    print(f"  wrote {name}.pdf / .png")


# RQ1
def fig_rq1():
    orig_fw = pd.read_csv(RES / "patterns.csv").set_index("pattern")
    apps = pd.read_csv(RES / "apps_patterns.csv").set_index("Pattern")
    order = orig_fw.sort_values("paper_pct").index.tolist()   # largest at top
    panels = [("Frameworks", orig_fw.loc[order, "ours_pct"], orig_fw.loc[order, "paper_pct"]),
              ("Applications", apps.loc[order, "Apps (ours)"], apps.loc[order, "Apps (paper)"])]
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 3.0), sharey=True)
    h = 0.38
    y = range(len(order))
    for ax, (name, ours, orig) in zip(axes, panels):
        ax.barh([i + h / 2 for i in y], orig, h, color=GRAY, label="Original study")
        ax.barh([i - h / 2 for i in y], ours, h, color=BLUE, label="This study")
        for i, (o, r) in enumerate(zip(ours, orig)):
            ax.text(o + 1, i - h / 2, f"{o:.1f}", va="center", fontsize=6.5, color=INK)
            ax.text(r + 1, i + h / 2, f"{r:.1f}", va="center", fontsize=6.5, color=INK2)
        ax.set_xlim(0, 100)
        ax.set_xlabel("% of sampled test functions")
        ax.text(0, 1.01, name, transform=ax.transAxes, fontsize=8.5, va="bottom")
        xgrid(ax)
    axes[0].set_yticks(list(y))
    axes[0].set_yticklabels(order)
    hd, lb = axes[0].get_legend_handles_labels()
    axes[1].legend(hd[::-1], lb[::-1], loc="lower right")
    fig.tight_layout()
    save(fig, "fig_rq1_patterns")


# RQ2
def fig_rq2():
    d = pd.read_csv(RES / "apps_components.csv").sort_values("Frameworks %")
    fig, ax = plt.subplots(figsize=(4.6, 3.5))
    h = 0.38
    y = range(len(d))
    ax.barh([i + h / 2 for i in y], d["Frameworks %"], h, color=BLUE, label="Frameworks (n = 374)")
    ax.barh([i - h / 2 for i in y], d["Apps %"], h, color=AQUA, label="Applications (n = 383)")
    for i, (f, a) in enumerate(zip(d["Frameworks %"], d["Apps %"])):
        ax.text(f + 0.6, i + h / 2, f"{f:.1f}", va="center", fontsize=6.5)
        ax.text(a + 0.6, i - h / 2, f"{a:.1f}", va="center", fontsize=6.5, color=INK2)
    ax.set_yticks(list(y))
    ax.set_yticklabels(d["Component"])
    ax.set_xlim(0, 50)
    ax.set_xlabel("% of sampled test functions")
    ax.legend(loc="lower right")
    xgrid(ax)
    fig.tight_layout()
    save(fig, "fig_rq2_components")


# RQ3 + Track
def fig_rq3():
    a = pd.read_csv(RES / "bugs_vs_tests_2025.csv").set_index("Component")
    b = pd.read_csv(RES / "bugs_vs_tests_2026.csv").set_index("Component")
    order = a.sort_values("Bugs - Tests").index.tolist()   # most under-tested at top
    na = int(a["Bugs n"].sum())
    nb = int(b["Bugs n"].sum())
    panels = [(f"(a) June 2025: {na} fixes up to June 2025, {int(a['Tests n'].sum())} tests", a),
              (f"(b) November 2026: {nb} fixes in 2025$\\endash$26, {int(b['Tests n'].sum())} tests", b)]
    # Gaps printed in bold and darker = "clear" gaps: 95% bootstrap interval excludes 0 under both the item and the
    # framework bootstrap, and at least five fixes (data/6_robustness/gap_ci.csv, scripts/6_robustness/8_gap_ci.py).
    ci = pd.read_csv(ROOT / "data" / "6_robustness" / "gap_ci.csv")
    ci = ci[(ci.subset == "all") & ci.ci_excludes_0 & ci.repo_ci_excludes_0 & (ci.fixes_n >= 5)]
    clear = [set(ci[ci.period == p].component) for p in ("up to June 2025", "June 2025 to Nov 2026")]
    fig, axes = plt.subplots(1, 2, figsize=(FULL, 3.6), sharey=True)
    for k, (ax, (title, d)) in enumerate(zip(axes, panels)):
        d = d.loc[order]
        for i, (comp, bug, test, gap) in enumerate(zip(d.index, d["Bugs %"], d["Tests %"], d["Bugs - Tests"])):
            ax.plot([test, bug], [i, i], color="#c8c8c8", linewidth=1.6, zorder=1, solid_capstyle="round")
            label = f"$\\mathbf{{{gap:+.1f}}}$" if comp in clear[k] else sgn(gap)   # clear gaps: bold and dark
            ax.text(41.5, i, label, va="center", ha="right", fontsize=6.8,
                    color=INK if comp in clear[k] else INK2)
        ax.scatter(d["Tests %"], range(len(d)), s=22, marker="s", color=BLUE, zorder=3,
                   edgecolor="white", linewidth=0.6, label="Share of tests")
        ax.scatter(d["Bugs %"], range(len(d)), s=26, marker="o", color=ORANGE, zorder=3,
                   edgecolor="white", linewidth=0.6, label="Share of bug fixes")
        ax.set_xlim(0, 42)
        ax.set_xlabel("% of component")
        ax.text(0, 1.01, title, transform=ax.transAxes, fontsize=7.5, va="bottom")
        ax.text(41.5, len(d) - 0.35, "gap", ha="right", va="bottom", fontsize=6.8, color=INK2)
        xgrid(ax)
    axes[0].set_yticks(range(len(order)))
    axes[0].set_yticklabels(order)
    axes[0].set_ylim(-0.7, len(order) - 0.1)
    hd, lb = axes[0].get_legend_handles_labels()
    fig.legend(hd, lb, loc="upper center", ncol=2, bbox_to_anchor=(0.55, 1.0), handletextpad=0.2)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    save(fig, "fig_rq3_alignment")


# RQ4 patterns + components (arrows)
# Same design for both RQ4 figures: gray dot = Jun 2025, blue dot = Nov 2026 (blue = the later
# snapshot of the test suite), dark-gray arrow from old to new. Arrow colour carries no meaning.
ARROW = "#555555"


def arrow_panels(panels, order, labels, xmax, xlabel, name, height):
    fig, axes = plt.subplots(1, 2, figsize=(FULL, height), sharey=True)
    for ax, (title, d) in zip(axes, panels):
        d = d.loc[order]
        for i, (s, e) in enumerate(zip(d["June 2025 %"], d["Nov 2026 %"])):
            if abs(e - s) >= 0.6:
                ax.annotate("", xy=(e, i), xytext=(s, i),
                            arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18",
                                            color=ARROW, linewidth=1.0, shrinkA=2.5, shrinkB=2.5))
            ax.text(xmax - 0.5, i, sgn(e - s), va="center", ha="right", fontsize=6.8,
                    color=INK if abs(e - s) >= 5 else INK2)
        ax.scatter(d["June 2025 %"], range(len(d)), s=18, color=GRAY, zorder=3, label="June 2025")
        ax.scatter(d["Nov 2026 %"], range(len(d)), s=22, color=BLUE, zorder=3, label="November 2026",
                   edgecolor="white", linewidth=0.5)
        ax.set_xlim(0, xmax)
        ax.set_xlabel(xlabel)
        ax.text(0, 1.01, title, transform=ax.transAxes, fontsize=7.5, va="bottom")
        ax.text(xmax - 0.5, len(d) - 0.35, "change", ha="right", va="bottom", fontsize=6.8, color=INK2)
        xgrid(ax)
    axes[0].set_yticks(range(len(order)))
    axes[0].set_yticklabels([labels.get(o, o) for o in order])
    axes[0].set_ylim(-0.7, len(order) - 0.1)
    hd, lb = axes[0].get_legend_handles_labels()
    fig.legend(hd, lb, loc="upper center", ncol=2, bbox_to_anchor=(0.55, 1.0), handletextpad=0.2)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    save(fig, name)


def fig_rq4_patterns():
    names = {"Test Double (mock)": "Generic mock", "Async test": "Asynchronous test",
             "Fake LLM (TestModel/FakeLLM)": "Fake LLM", "Parameterized Testing": "Parameterized",
             "Negative Test": "Negative test", "Snapshot Testing": "Snapshot",
             "Hyperparameter Control": "Hyperparameter control"}
    a = pd.read_csv(RES / "patterns_over_time.csv", index_col=0)
    b = pd.read_csv(RES / "patterns_over_time_no_top3.csv", index_col=0)
    a = a[(a["June 2025 %"] > 0) | (a["Nov 2026 %"] > 0)]   # all-zero rows are stated in the caption
    order = a.sort_values("Nov 2026 %").index.tolist()     # largest at top
    panels = [("(a) All 38 frameworks (13,836 / 150,982 tests)", a),
              ("(b) Without the three largest (10,727 / 63,050 tests)", b)]
    arrow_panels(panels, order, names, 41, "% of all test functions", "fig_rq4_patterns", 2.6)


def fig_rq4_components():
    a = pd.read_csv(RES / "components_over_time.csv").set_index("Component")
    b = pd.read_csv(RES / "components_over_time_no_top3.csv").set_index("Component")
    order = a.sort_values("Change").index.tolist()   # biggest gain at top
    panels = [("(a) All 38 frameworks (n = 374 / 384)", a),
              ("(b) Without the three largest (n = 290 / 161)", b)]
    arrow_panels(panels, order, {}, 42, "% of sampled test functions", "fig_rq4_components", 3.6)


# fix-with-test by period (table from scripts/5_results/6_fix_with_test.py)
def fig_fix_with_test(t):
    # The 96 commits before 2023 are too few to plot next to the others; they stay in the CSV
    # and are mentioned in the figure caption.
    t = t[t["period"] != "2020-22"].reset_index(drop=True)
    labels = {"2023": "2023", "2024": "2024", "2025 H1": "2025 to\n14 Jun",
              "2025 H2": "2025 from\n15 Jun", "2026": "2026 to\nNov"}
    fig, ax = plt.subplots(figsize=(4.0, 2.6))
    x = range(len(t))
    ax.bar(x, t["with_test_pct"], 0.62, color=ORANGE)   # orange = bug fixes
    for i, (v, n) in enumerate(zip(t["with_test_pct"], t["commits"])):
        ax.text(i, v + 1.5, f"{v:.1f}%", ha="center", fontsize=7)
        ax.text(i, 2.5, f"n = {n:,}", ha="center", fontsize=6.0, color="white")
    ax.axvline(2.5, color=INK2, linewidth=0.7, linestyle=(0, (3, 2)))
    ax.text(2.45, 88, "14 June\n2025", ha="right", va="top", fontsize=6.5, color=INK2)
    ax.set_xticks(list(x))
    ax.set_xticklabels([labels[p] for p in t["period"]])
    ax.tick_params(axis="x", length=0, pad=3)
    ax.set_ylim(0, 90)
    ax.set_ylabel("% of fix commits that change a test file")
    ax.yaxis.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)
    fig.tight_layout()
    save(fig, "fig_fix_with_test_by_period")


print(f"Writing figures to {OUT}")
fig_rq1()
fig_rq2()
fig_rq3()
fig_rq4_patterns()
fig_rq4_components()
fig_fix_with_test(pd.read_csv(RES / "fix_with_test_by_period.csv"))
print("Done: 6 figures.")
