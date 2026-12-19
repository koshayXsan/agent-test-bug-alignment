# Step 1.8: record the exact commit of every framework at both snapshots, so others can check out the same code.
# June 2025 = last commit on the default branch before 14 June 2025 (as in step 1.2; ii-agent needs --all);
# November 2026 = the commit repos/ were moved to in step 1.7.
# Input: repos/. Output: data/1_collect/framework_commits.csv (steps 1.2 and 1.7 use it when it exists).
# Run from the project root: python3 scripts/1_collect/8_record_commits.py
import csv
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/1_collect/framework_commits.csv"
if OUT.exists():
    sys.exit("Stopped: data/1_collect/framework_commits.csv already exists. Nothing written.")
SNAPSHOT = "2025-06-14T23:59:59Z"
rows = []
for d in sorted(p for p in (ROOT / "repos").iterdir() if (p / ".git").exists()):
    g = lambda *a: subprocess.run(["git", *a], cwd=d, capture_output=True, text=True).stdout.strip()
    old = g("rev-list", "-1", f"--before={SNAPSHOT}", "HEAD") or g("rev-list", "-1", f"--before={SNAPSHOT}", "--all")
    new = g("rev-parse", "HEAD")
    rows.append({"repo": d.name.replace("__", "/", 1),
                 "commit_jun2025": old, "date_jun2025": g("log", "-1", "--format=%cs", old),
                 "commit_nov2026": new, "date_nov2026": g("log", "-1", "--format=%cs", new)})
with open(OUT, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"Wrote {len(rows)} frameworks to data/1_collect/framework_commits.csv")
