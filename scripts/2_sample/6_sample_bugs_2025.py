# Step 2.6: sample candidate bug-fix commits up to June 2025 (stratified by framework) and write the blank sheet.
# Input: tests.db table bugs, repos/. Output: data/2_sample/bugs_2025_blank.xlsx.
# Run from the project root: python3 scripts/2_sample/6_sample_bugs_2025.py
import math
import random
import sqlite3
import subprocess
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "repos"
con = sqlite3.connect(ROOT / "data/1_collect/tests.db")

COMPONENTS = ["Belief Base", "Trigger", "Context", "Plan Body", "Communicative Action",
              "Resource Artifact", "Coordination Artifact", "Boundary Artifact", "Registry",
              "Observable Property", "Role", "Groups", "Constitutive Entity"]

by_repo = {}
for bug_id, repo in con.execute("SELECT id, repo FROM bugs"):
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

con.execute("DROP TABLE IF EXISTS bug_sample")
con.execute("CREATE TABLE bug_sample (bug_id INTEGER PRIMARY KEY, calibration INTEGER)")
con.executemany("INSERT INTO bug_sample VALUES (?, ?)", [(b, int(b in calibration)) for b in picked])
con.commit()

wb = Workbook()
ws = wb.active
ws.title = "Labels"
ws.append(["bug_id", "repo", "sha", "calibration", "message", "files", "diff",
           "has_test", "Component", "notes"])
for c in ws[1]:
    c.font = Font(bold=True)

rows = con.execute("""SELECT b.id, b.repo, b.sha, s.calibration, b.message, b.files, b.has_test
                      FROM bug_sample s JOIN bugs b ON b.id = s.bug_id ORDER BY b.id""").fetchall()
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

out = ROOT / "data/2_sample/bugs_2025_blank.xlsx"
wb.save(out)
print(f"\nWrote {out.name}: {len(rows)} bugs ({len(calibration)} calibration)")