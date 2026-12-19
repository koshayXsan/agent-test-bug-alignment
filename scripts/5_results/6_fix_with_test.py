# Step 5.6: share of ALL mined bug-fix commits that changed a test file, by period (2020-22 to 2026).
# 2025 is split at the June 2025 snapshot: H1 = table bugs (up to 14 June), H2 = table bugs_now.
# Input: data/1_collect/tests.db (tables bugs, bugs_now). Output: data/5_results/fix_with_test_by_period.csv.
# Run from the project root: python3 scripts/5_results/6_fix_with_test.py
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/5_results/fix_with_test_by_period.csv"
if OUT.exists():
    sys.exit("Stopped: data/5_results/fix_with_test_by_period.csv already exists. Nothing written.")
con = sqlite3.connect(f"file:{ROOT / 'data/1_collect/tests.db'}?mode=ro", uri=True)
rows = []
for table in ("bugs", "bugs_now"):
    for date, has_test in con.execute(f"SELECT date, has_test FROM {table}"):
        y = int(date[:4])
        if y < 2023:
            p = "2020-22"
        elif y < 2025:
            p = str(y)
        elif y == 2025:
            p = "2025 H1" if table == "bugs" else "2025 H2"
        else:
            p = "2026"
        rows.append((p, has_test))
d = pd.DataFrame(rows, columns=["period", "has_test"])
t = d.groupby("period")["has_test"].agg(commits="size", with_test="sum").reset_index()
t["with_test_pct"] = (100 * t["with_test"] / t["commits"]).round(1)
t = t.set_index("period").loc[["2020-22", "2023", "2024", "2025 H1", "2025 H2", "2026"]].reset_index()
t.to_csv(OUT, index=False)
print(t.to_string(index=False))
print("\nSaved data/5_results/fix_with_test_by_period.csv")
