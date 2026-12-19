# Step 5.3 (RQ3, RQ4): bug-fix share vs test share per component (gap, fix-with-test, chi-square, Cramer's V)
# for both periods, and tested components at both snapshots; each for all frameworks and without the three largest.
# Input: data/3_label/{bugs,tests}_{2025,2026}_labeled.xlsx.
# Output: data/5_results/bugs_vs_tests_*.csv, components_over_time*.csv. Needs scipy.
# Run from the project root: python3 scripts/5_results/3_rq3_rq4_labels.py
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

ROOT = Path(__file__).resolve().parents[2]
L = ROOT / "data" / "3_label"
TOP3 = ["MervinPraison/PraisonAI", "agno-agi/agno", "pydantic/pydantic-ai"]

OUT = ROOT / "data" / "5_results"
NAMES = [f"bugs_vs_tests_{y}{s}.csv" for y in ("2025", "2026") for s in ("", "_no_top3")] + [
    "bugs_vs_tests_summary.csv", "components_over_time.csv", "components_over_time_no_top3.csv",
    "components_over_time_summary.csv"]
if any((OUT / n).exists() for n in NAMES):
    sys.exit("Stopped: some outputs already exist in data/5_results/. Nothing written.")
OUT.mkdir(parents=True, exist_ok=True)

read = lambda n: pd.read_excel(L / f"{n}_labeled.xlsx", sheet_name="Labels")
b25, b26, t25, t26 = read("bugs_2025"), read("bugs_2026"), read("tests_2025"), read("tests_2026")


def chi(counts2xk):
    table = np.asarray(counts2xk)
    table = table[:, table.sum(axis=0) > 0]
    chi2, p, dof, exp = chi2_contingency(table)
    v = np.sqrt(chi2 / (table.sum() * (min(table.shape) - 1)))
    return {"chi2": round(chi2, 1), "df": dof, "p": p, "cramers_v": round(v, 2),
            "cells_expected_lt5": int((exp < 5).sum()), "cells": exp.size}


def rq3(bugs, tests, period, subset):
    real = bugs[bugs["notes"].isna()]
    t = pd.DataFrame({
        "Bugs %": (real["Component"].value_counts(normalize=True) * 100).round(1),
        "Tests %": (tests["Component"].value_counts(normalize=True) * 100).round(1),
    }).fillna(0)
    t["Bugs - Tests"] = (t["Bugs %"] - t["Tests %"]).round(1)
    t["Fix added a test %"] = (real.groupby("Component")["has_test"]
                               .apply(lambda s: 100 * (s == "YES").mean()).round(1))
    t["Bugs n"] = real["Component"].value_counts()
    t["Tests n"] = tests["Component"].value_counts()
    t[["Bugs n", "Tests n"]] = t[["Bugs n", "Tests n"]].fillna(0).astype(int)
    t = t.sort_values("Bugs %", ascending=False)
    s = {"period": period, "subset": subset, "sampled_commits": len(bugs), "real_fixes": len(real),
         "not_bugs": len(bugs) - len(real), "tests": len(tests),
         "fix_added_test_n": int((real["has_test"] == "YES").sum()),
         "fix_added_test_pct": round(100 * (real["has_test"] == "YES").mean(), 1)}
    s.update(chi([t["Bugs n"].values, t["Tests n"].values]))
    return t, s


summ = []
for period, bugs, tests, tag in [("up to June 2025", b25, t25, "2025"), ("June 2025 to Nov 2026", b26, t26, "2026")]:
    for subset, f in [("all", ""), ("no top3", "_no_top3")]:
        bb, tt = (bugs, tests) if subset == "all" else (bugs[~bugs.repo.isin(TOP3)], tests[~tests.repo.isin(TOP3)])
        t, s = rq3(bb, tt, period, subset)
        t.to_csv(OUT / f"bugs_vs_tests_{tag}{f}.csv")
        summ.append(s)
pd.DataFrame(summ).to_csv(OUT / "bugs_vs_tests_summary.csv", index=False)

# RQ2 components (June 2025 tests) and RQ4 components over time
rq4 = []
for subset in ["all", "no top3"]:
    o, w = (t25, t26) if subset == "all" else (t25[~t25.repo.isin(TOP3)], t26[~t26.repo.isin(TOP3)])
    counts = pd.DataFrame({"June 2025": o["Component"].value_counts(),
                           "Nov 2026": w["Component"].value_counts()}).fillna(0).astype(int)
    c = pd.DataFrame({
        "June 2025 %": (100 * counts["June 2025"] / counts["June 2025"].sum()).round(1),
        "Nov 2026 %": (100 * counts["Nov 2026"] / counts["Nov 2026"].sum()).round(1),
    })
    c["Change"] = (c["Nov 2026 %"] - c["June 2025 %"]).round(1)
    c["June 2025 n"], c["Nov 2026 n"] = counts["June 2025"], counts["Nov 2026"]
    c = c.sort_values("Nov 2026 %", ascending=False)
    c.to_csv(OUT / ("components_over_time.csv" if subset == "all" else "components_over_time_no_top3.csv"))
    r = {"subset": subset, "june2025_tests": len(o), "nov2026_tests": len(w)}
    r.update(chi(counts.T.values))
    rq4.append(r)
pd.DataFrame(rq4).to_csv(OUT / "components_over_time_summary.csv", index=False)

pd.set_option("display.width", 220)
print(pd.DataFrame(summ).drop(columns=["p"]).to_string(index=False))
print(pd.DataFrame(rq4).drop(columns=["p"]).to_string(index=False))
print(f"Wrote {len(NAMES)} files to {OUT.relative_to(ROOT)}")
