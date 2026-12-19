# Step 6.3: combine severity, size and complexity into the weighted gap.
# Input: data/6_robustness/size_complexity_by_file.csv, severity_gap.csv.
# Output: data/6_robustness/size_complexity_by_component.csv, weighted_gap.csv.
# Run from the project root: python3 scripts/6_robustness/3_weighted_gap.py
from pathlib import Path
import sys
import pandas as pd

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
RES = ROOT / "data"
W_B = W_S = W_K = 1 / 3

def safe_write(df, name):
    p = RES / name
    if p.exists():
        sys.exit(f"Refusing to overwrite {p}")
    df.to_csv(p, index=False)
    print(f"wrote {p}")

files = pd.read_csv(RES / "6_robustness/size_complexity_by_file.csv")
sev = pd.read_csv(RES / "6_robustness/severity_gap.csv")
live = files[files.status != "deleted"]

comp_rows, gap_rows = [], []
for period in ["baseline", "second"]:
    f = live[live.period == period]
    per_file = f.groupby(["component", "repo", "path"], as_index=False)[["sloc", "cc"]].mean()
    shared = f.groupby(["repo", "path"]).component.nunique()
    by_c = per_file.groupby("component").agg(files=("path", "size"), sloc=("sloc", "sum"), cc=("cc", "sum"))
    per_fix = f.groupby(["component", "bug_id"]).sloc.sum().groupby("component").median()
    tot_s, tot_k = by_c.sloc.sum(), by_c.cc.sum()
    s = sev[sev.Period == period].set_index("Component")
    for c in s.index:
        n_files = int(by_c.files.get(c, 0)); sl = float(by_c.sloc.get(c, 0)); k = float(by_c.cc.get(c, 0))
        size_pct, cx_pct = 100 * sl / tot_s, 100 * k / tot_k
        comp_rows.append({
            "Period": period, "Component": c, "Bugs n": int(s.loc[c, "Bugs n"]),
            "Files touched": n_files, "SLOC": round(sl), "Cyclomatic complexity": round(k),
            "Size %": round(size_pct, 1), "Complexity %": round(cx_pct, 1),
            "Median SLOC touched per fix": round(float(per_fix.get(c, 0))),
        })
        bug_w, test = s.loc[c, "Weighted bugs %"], s.loc[c, "Tests %"]
        risk = W_B * bug_w + W_S * size_pct + W_K * cx_pct
        gap_rows.append({
            "Period": period, "Component": c, "Tests %": test,
            "Bugs %": s.loc[c, "Bugs %"], "Gap (RQ3)": s.loc[c, "Gap"],
            "Weighted bugs %": bug_w, "Size %": round(size_pct, 1), "Complexity %": round(cx_pct, 1),
            "Severity gap": s.loc[c, "Weighted gap"],
            "Size gap": round(round(size_pct, 1) - test, 1) + 0.0,
            "Complexity gap": round(round(cx_pct, 1) - test, 1) + 0.0,
            "Risk %": round(risk, 1), "Weighted gap": round(round(risk, 1) - test, 1) + 0.0,
        })
    print(period, "distinct code files:", len(shared), "| in more than one component:", int((shared > 1).sum()),
          "| total SLOC", round(tot_s), "| total CC", round(tot_k))

safe_write(pd.DataFrame(comp_rows), "6_robustness/size_complexity_by_component.csv")
safe_write(pd.DataFrame(gap_rows), "6_robustness/weighted_gap.csv")
