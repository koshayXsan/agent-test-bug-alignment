# Step 6.1: severity split and severity-weighted gap for both periods.
# Input: data/3_label/severity_*.csv, tests_*_labeled.xlsx, data/5_results/bugs_vs_tests_{2025,2026}.csv.
# Output: data/6_robustness/severity_by_component.csv, severity_gap.csv, severity_summary.csv. Needs scipy.
# Run from the project root: python3 scripts/6_robustness/1_severity_gap.py
from pathlib import Path
import sys

import pandas as pd
from scipy.stats import chi2_contingency

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = DATA

PERIODS = {
    "baseline": ("severity_2025.csv", "3_label/tests_2025_labeled.xlsx", "5_results/bugs_vs_tests_2025.csv"),
    "second": ("severity_2026.csv", "3_label/tests_2026_labeled.xlsx", "5_results/bugs_vs_tests_2026.csv"),
}


def safe_write(df, name):
    p = OUT / name
    if p.exists():
        sys.exit(f"Refusing to overwrite {p}")
    df.to_csv(p, index=False)
    print(f"wrote {p}")


split_rows, gap_rows, summary_rows = [], [], []
for period, (sev_file, test_file, rq3_file) in PERIODS.items():
    sev = pd.read_csv(DATA / "3_label" / sev_file)
    tests = pd.read_excel(DATA / test_file, sheet_name="Labels")
    rq3 = pd.read_csv(OUT / rq3_file).set_index("Component")
    assert sev["severity"].isin([1, 2, 3]).all()
    tcounts = tests["Component"].value_counts()
    # cross-check: bug and test shares must equal the RQ3 table
    for c, r in rq3.iterrows():
        assert round(100 * (sev["component"] == c).mean(), 1) == r["Bugs %"], (period, c, "bugs")
        assert round(100 * tcounts.get(c, 0) / len(tests), 1) == r["Tests %"], (period, c, "tests")

    tests_total = len(tests)
    sev_total = sev["severity"].sum()
    for c in rq3.index:
        r = {"Tests n": int(tcounts.get(c, 0))}
        s = sev[sev["component"] == c]["severity"]
        n = len(s)
        split_rows.append({
            "Period": period, "Component": c, "Bugs n": n,
            "Low (1)": int((s == 1).sum()), "Medium (2)": int((s == 2).sum()), "High (3)": int((s == 3).sum()),
            "High %": round(100 * (s == 3).mean(), 1) if n else 0.0,
            "Mean severity": round(s.mean(), 2) if n else 0.0,
        })
        bug_pct = 100 * n / len(sev)
        wbug_pct = 100 * s.sum() / sev_total
        test_pct = 100 * r["Tests n"] / tests_total
        gap_rows.append({
            "Period": period, "Component": c,
            "Bugs %": round(bug_pct, 1), "Weighted bugs %": round(wbug_pct, 1), "Tests %": round(test_pct, 1),
            # differences of the rounded shares, as in the RQ3 table
            "Gap": round(round(bug_pct, 1) - round(test_pct, 1), 1) + 0.0,
            "Weighted gap": round(round(wbug_pct, 1) - round(test_pct, 1), 1) + 0.0,
            "Change from weighting": round(round(wbug_pct, 1) - round(bug_pct, 1), 1) + 0.0,
            "Bugs n": n, "Severity sum": int(s.sum()), "Tests n": int(r["Tests n"]),
        })

    # does severity depend on component? (components with >= 5 fixes; low+medium vs high)
    big = sev.groupby("component").filter(lambda g: len(g) >= 5)
    table = pd.crosstab(big["component"], big["severity"] == 3)
    chi2, p, dof, exp = chi2_contingency(table)
    summary_rows.append({
        "Period": period, "Fixes": len(sev),
        "Low (1)": int((sev.severity == 1).sum()), "Medium (2)": int((sev.severity == 2).sum()),
        "High (3)": int((sev.severity == 3).sum()),
        "High %": round(100 * (sev.severity == 3).mean(), 1),
        "Mean severity": round(sev.severity.mean(), 2),
        "Largest weighted-gap change (pts)": max(abs(g["Change from weighting"]) for g in gap_rows if g["Period"] == period),
        "Chi2 high vs component": round(chi2, 1), "df": dof, "p": round(p, 4),
        "Cells expected < 5": int((exp < 5).sum()), "Cells": exp.size,
    })

safe_write(pd.DataFrame(split_rows), "6_robustness/severity_by_component.csv")
safe_write(pd.DataFrame(gap_rows), "6_robustness/severity_gap.csv")
safe_write(pd.DataFrame(summary_rows), "6_robustness/severity_summary.csv")
