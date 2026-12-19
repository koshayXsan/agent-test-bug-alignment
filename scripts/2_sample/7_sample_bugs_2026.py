# Step 2.7: sample candidate bug-fix commits from June 2025 to November 2026 and write the blank sheet.
# Input: tests.db table bugs_now, repos/. Output: data/2_sample/bugs_2026_blank.xlsx.
# Run from the project root: python3 scripts/2_sample/7_sample_bugs_2026.py
import math
import random
import sqlite3
import subprocess
import sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "repos"
OUT = ROOT / "data/2_sample/bugs_2026_blank.xlsx"
con = sqlite3.connect(ROOT / "data/1_collect/tests.db")

if con.execute("SELECT name FROM sqlite_master WHERE name='bug_now_sample'").fetchone() or OUT.exists():
    sys.exit("Stopped: bug_now_sample or data/2_sample/bugs_2026_blank.xlsx already exists. Nothing was changed.")

COMPONENTS = ["Belief Base", "Trigger", "Context", "Plan Body", "Communicative Action",
              "Resource Artifact", "Coordination Artifact", "Boundary Artifact", "Registry",
              "Observable Property", "Role", "Groups", "Constitutive Entity"]

by_repo = {}
for bug_id, repo in con.execute("SELECT id, repo FROM bugs_now"):
    by_repo.setdefault(repo, []).append(bug_id)

N = sum(len(v) for v in by_repo.values())
n0 = 1.96**2 * 0.5 * 0.5 / 0.05**2
n = math.ceil(n0 / (1 + (n0 - 1) / N))
print(f"Population N = {N}\nSample n = {n}\n")

raw = {r: n * len(ids) / N for r, ids in by_repo.items()}
alloc = {r: math.floor(x) for r, x in raw.items()}
for r in sorted(raw, key=lambda r: raw[r] - alloc[r], reverse=True)[:n - sum(alloc.values())]:
    alloc[r] += 1

rng = random.Random(42)
picked = []
for repo in sorted(by_repo, key=lambda r: -len(by_repo[r])):
    if alloc[repo]:
        picked += rng.sample(by_repo[repo], alloc[repo])
        print(f"  {repo:40} {len(by_repo[repo]):6} -> {alloc[repo]:3} sampled")
calibration = set(rng.sample(picked, round(0.15 * len(picked))))

con.execute("CREATE TABLE bug_now_sample (bug_id INTEGER PRIMARY KEY, calibration INTEGER)")
con.executemany("INSERT INTO bug_now_sample VALUES (?, ?)", [(b, int(b in calibration)) for b in picked])
con.commit()

wb = Workbook()
ws = wb.active
ws.title = "Labels"
ws.append(["bug_id", "repo", "sha", "calibration", "message", "files", "diff",
           "has_test", "Component", "notes"])
for c in ws[1]:
    c.font = Font(bold=True)

rows = con.execute("""SELECT b.id, b.repo, b.sha, s.calibration, b.message, b.files, b.has_test
                      FROM bug_now_sample s JOIN bugs_now b ON b.id = s.bug_id ORDER BY b.id""").fetchall()
for i, (bid, repo, sha, calib, msg, files, has_test) in enumerate(rows, 1):
    folder = REPOS / repo.replace("/", "__")
    diff = subprocess.run(["git", "show", "--format=", sha, "--"] + files.split("\n"),
                          cwd=folder, capture_output=True, text=True).stdout
    diff = "\n".join(diff.splitlines()[:80])
    ws.append([bid, repo, sha, "YES" if calib else "", msg, files, diff,
               "YES" if has_test else "", "", ""])
    if i % 25 == 0:
        print(f"  diffs: {i}/{len(rows)}")

comp = DataValidation(type="list", formula1='"' + ",".join(COMPONENTS) + '"', allow_blank=True)
ws.add_data_validation(comp)
comp.add(f"I2:I{len(rows) + 1}")
for col, w in {"E": 50, "F": 40, "G": 90}.items():
    ws.column_dimensions[col].width = w
for r in ws.iter_rows(min_row=2):
    for c in r:
        c.alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "B2"

wb.save(OUT)
empty = sum(1 for r in ws.iter_rows(min_row=2, values_only=True) if not r[6])
print(f"\nWrote {OUT.name}: {len(rows)} bugs ({len(calibration)} calibration); rows with empty diff: {empty}")
