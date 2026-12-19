# Step 6.6: put coverage beside the weighted gap (a discussion column, not a weight: 5 of 38 frameworks).
# Input: data/6_robustness/weighted_gap.csv, coverage_by_file.csv. Output: data/6_robustness/weighted_gap_coverage.csv.
# Run from the project root: python3 scripts/6_robustness/6_coverage_join.py
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "data/6_robustness"
OUT = D / "weighted_gap_coverage.csv"
if OUT.exists():
    sys.exit(f"Refusing to overwrite {OUT}")
wg = pd.read_csv(D / "weighted_gap.csv")
f = pd.read_csv(D / "coverage_by_file.csv")
f = f[f.at_snapshot]
# agno's Postgres/MySQL/Mongo/Firestore adapters need live database servers, which the offline run did not have
server = f.path.str.contains(r"agno/db/(?:postgres|mysql|mongo|firestore)/")
def pct(x):
    g = x.groupby("component")[["statements", "covered"]].sum()
    return (100 * g.covered / g.statements).round(1)
cov = pd.DataFrame({"Coverage files": f.groupby("component").path.nunique(),
                    "Line coverage %": pct(f),
                    "Line coverage % (excl. agno DB servers)": pct(f[~server])}).reset_index(names="Component")
out = wg.merge(cov, on="Component", how="left")
out.to_csv(OUT, index=False)
print(out[["Period", "Component", "Gap (RQ3)", "Weighted gap", "Coverage files", "Line coverage %",
           "Line coverage % (excl. agno DB servers)"]].to_string(index=False))
