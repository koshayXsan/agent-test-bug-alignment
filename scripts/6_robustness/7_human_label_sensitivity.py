# Step 6.7: redo RQ3 with Rater 2's labels in place of the AI labels for the 80 checked commits.
# Input: data/4_validate/rater2_bugs.csv, ai_key.xlsx, data/3_label/*_labeled.xlsx.
# Output: data/6_robustness/sensitivity_summary.csv, sensitivity_components.csv. Needs scipy.
# Run from the project root: python3 scripts/6_robustness/7_human_label_sensitivity.py
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data"
OUT_C = D / "6_robustness/sensitivity_components.csv"
OUT_S = D / "6_robustness/sensitivity_summary.csv"
existing = [p.name for p in (OUT_C, OUT_S) if p.exists()]
if existing:
    sys.exit(f"Stopped: {', '.join(existing)} already exist. Nothing written.")

h = pd.read_csv(D / "4_validate/rater2_bugs.csv", dtype=str).fillna("")
k = pd.read_excel(D / "4_validate/ai_key.xlsx", sheet_name="Bugs")
v = h.merge(k[["item_id", "period", "bug_id"]], on="item_id", validate="one_to_one")
assert len(v) == 80

rows_c, rows_s = [], []
for period, y in [("up to June 2025", "2025"), ("June 2025 to Nov 2026", "2026")]:
    bugs = pd.read_excel(D / f"3_label/bugs_{y}_labeled.xlsx", sheet_name="Labels")
    tests = pd.read_excel(D / f"3_label/tests_{y}_labeled.xlsx", sheet_name="Labels")
    adj = bugs.copy()
    for _, r in v[v.period == period].iterrows():
        i = adj.index[adj["bug_id"] == int(r["bug_id"])]
        assert len(i) == 1
        if r["Real bug fix?"] == "Yes":
            adj.loc[i, "notes"], adj.loc[i, "Component"] = np.nan, r["Component"]
        else:
            adj.loc[i, "notes"], adj.loc[i, "Component"] = "NOT A BUG (human validation)", np.nan

    def rq3(b):
        real = b[b["notes"].isna()]
        t = pd.DataFrame({"Bugs %": (real["Component"].value_counts(normalize=True) * 100).round(1),
                          "Tests %": (tests["Component"].value_counts(normalize=True) * 100).round(1)}).fillna(0)
        t["Bugs - Tests"] = (t["Bugs %"] - t["Tests %"]).round(1)
        table = np.array([real["Component"].value_counts().reindex(t.index, fill_value=0).values,
                          tests["Component"].value_counts().reindex(t.index, fill_value=0).values])
        table = table[:, table.sum(axis=0) > 0]
        chi2, p, dof, _ = chi2_contingency(table)
        s = {"real_fixes": len(real), "fix_added_test_pct": round(100 * (real["has_test"] == "YES").mean(), 1),
             "chi2": round(chi2, 1), "df": dof, "p": p,
             "cramers_v": round(np.sqrt(chi2 / (table.sum() * (min(table.shape) - 1))), 2)}
        return t, s

    t0, s0 = rq3(bugs)
    t1, s1 = rq3(adj)
    side = t0[["Tests %", "Bugs %", "Bugs - Tests"]].join(t1[["Bugs %", "Bugs - Tests"]], lsuffix=" (AI)",
                                                           rsuffix=" (human on 40)", how="outer").fillna(0)
    side["Gap change"] = (side["Bugs - Tests (human on 40)"] - side["Bugs - Tests (AI)"]).round(1)
    side.insert(0, "period", period)
    rows_c.append(side.sort_values("Bugs - Tests (AI)", ascending=False))
    rows_s += [{"period": period, "version": "AI labels", **s0},
               {"period": period, "version": "human labels on the 40 blind items", **s1}]

c = pd.concat(rows_c)
c.index.name = "Component"
c.to_csv(OUT_C)
pd.DataFrame(rows_s).to_csv(OUT_S, index=False)
pd.set_option("display.width", 200)
print(pd.DataFrame(rows_s).to_string(index=False))
print("largest gap change:", c.groupby("period")["Gap change"].apply(lambda s: s.abs().max()).to_dict())
