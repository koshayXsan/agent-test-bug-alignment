# Step 2.3: draw the November 2026 test sample (384) and write its blank label sheet.
# Input: tests.db. Output: data/2_sample/tests_2026_blank.xlsx.
# Run from the project root: python3 scripts/2_sample/3_sample_tests_2026.py
import math
import random
import sqlite3
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

con = sqlite3.connect("data/1_collect/tests.db")

COMPONENTS = ["Belief Base", "Trigger", "Context", "Plan Body", "Communicative Action",
              "Resource Artifact", "Coordination Artifact", "Boundary Artifact", "Registry",
              "Observable Property", "Role", "Groups", "Constitutive Entity"]

by_repo = {}
for test_id, repo in con.execute("SELECT id, repo FROM tests_now"):
    by_repo.setdefault(repo, []).append(test_id)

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

con.execute("DROP TABLE IF EXISTS now_sample")
con.execute("CREATE TABLE now_sample (test_id INTEGER PRIMARY KEY)")
con.executemany("INSERT INTO now_sample VALUES (?)", [(t,) for t in picked])
con.commit()

wb = Workbook()
ws = wb.active
ws.title = "Labels"
ws.append(["test_id", "repo", "file", "source", "Component", "notes"])
for c in ws[1]:
    c.font = Font(bold=True)
rows = con.execute("""SELECT t.id, t.repo, t.file, t.source FROM now_sample s
                      JOIN tests_now t ON t.id = s.test_id ORDER BY t.id""").fetchall()
for r in rows:
    ws.append(list(r) + ["", ""])

dv = DataValidation(type="list", formula1='"' + ",".join(COMPONENTS) + '"', allow_blank=True)
ws.add_data_validation(dv)
dv.add(f"E2:E{len(rows) + 1}")
ws.column_dimensions["D"].width = 100
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "B2"
wb.save("data/2_sample/tests_2026_blank.xlsx")
print(f"\nWrote data/2_sample/tests_2026_blank.xlsx with {len(rows)} tests")