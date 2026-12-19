# Step 5.5 (RQ4): test growth per framework between the snapshots, and framework activity (date of last commit).
# Input: data/1_collect/tests.db (tables tests, tests_now), repos/ (at the November 2026 commits).
# Output: data/5_results/tests_per_framework.csv, framework_activity.csv.
# Run from the project root: python3 scripts/5_results/5_growth_activity.py
import sqlite3
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/5_results"
NAMES = ["tests_per_framework.csv", "framework_activity.csv"]
if any((OUT / n).exists() for n in NAMES):
    sys.exit("Stopped: outputs already exist in data/5_results/. Nothing written.")
# Letta moved its code out of the Python repository between the snapshots (checked by hand on GitHub).
STATUS = {"letta-ai/letta": "retired: code removed from main 2026-08-15, moved to letta-ai/letta-code (TypeScript)"}

con = sqlite3.connect(f"file:{ROOT / 'data/1_collect/tests.db'}?mode=ro", uri=True)
old = pd.read_sql("SELECT repo, COUNT(*) AS n FROM tests GROUP BY repo", con).set_index("repo").n
new = pd.read_sql("SELECT repo, COUNT(*) AS n FROM tests_now GROUP BY repo", con).set_index("repo").n
g = pd.DataFrame({"tests_2025": old, "tests_2026": new.reindex(old.index, fill_value=0)}).astype(int)
g["added"] = g.tests_2026 - g.tests_2025
g["growth_x"] = (g.tests_2026 / g.tests_2025).round(1)
g["share_2026_pct"] = (100 * g.tests_2026 / g.tests_2026.sum()).round(1)
g["status"] = [STATUS.get(r, "") for r in g.index]
g = g.sort_values("tests_2026", ascending=False)
g.index.name = "repo"
tot = pd.DataFrame([{"tests_2025": g.tests_2025.sum(), "tests_2026": g.tests_2026.sum(), "added": g.added.sum(),
                     "growth_x": round(g.tests_2026.sum() / g.tests_2025.sum(), 1), "share_2026_pct": 100.0,
                     "status": ""}], index=pd.Index(["TOTAL"], name="repo"))
pd.concat([g, tot]).to_csv(OUT / NAMES[0])
print(pd.concat([g, tot]).to_string())

rows = []
for d in sorted((ROOT / "repos").iterdir()):
    if (d / ".git").exists():
        last = subprocess.run(["git", "log", "-1", "--format=%cs"], cwd=d, capture_output=True, text=True).stdout.strip()
        group = ("active (Oct-Nov 2026)" if last >= "2026-10-01" else
                 "slowing (Jan-Sep 2026)" if last >= "2026-01-01" else "inactive (2025 or earlier)")
        rows.append({"repo": d.name.replace("__", "/", 1), "last_commit": last, "group": group,
                     "no_commits_after_2025_06_14": last <= "2025-06-14"})
a = pd.DataFrame(rows).sort_values("last_commit", ascending=False)
a.to_csv(OUT / NAMES[1], index=False)
print("\n", a.group.value_counts().to_string(), "\nno commits after 14 June 2025:", int(a.no_commits_after_2025_06_14.sum()))
print("\nSaved", ", ".join(NAMES), "in data/5_results/")
