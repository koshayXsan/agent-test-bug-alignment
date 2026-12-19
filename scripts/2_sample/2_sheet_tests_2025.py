# Step 2.2: write the blank label sheet for the June 2025 test sample.
# Input: tests.db. Output: data/2_sample/tests_2025_blank.xlsx.
# Run from the project root: python3 scripts/2_sample/2_sheet_tests_2025.py
import sqlite3
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
con = sqlite3.connect(ROOT / "data/1_collect/tests.db")

PATTERNS = ["Parameterized Testing", "Test Double", "Hyperparameter Control", "Assertion Based Testing",
            "DeepEval", "Membership Testing", "Mock Assertion", "Negative Test", "Snapshot Testing",
            "Value Range Analysis"]
COMPONENTS = ["Belief Base", "Trigger", "Context", "Plan Body", "Communicative Action", "Resource Artifact",
              "Coordination Artifact", "Boundary Artifact", "Registry", "Observable Property", "Role",
              "Groups", "Constitutive Entity"]

rows = con.execute("""SELECT t.id, t.repo, t.file, t.source, s.calibration
                      FROM sample s JOIN tests t ON t.id = s.test_id ORDER BY t.id""").fetchall()

wb = Workbook()
ws = wb.active
ws.title = "Labels"
ws.append(["test_id", "repo", "file", "calibration", "source"] + PATTERNS + ["SUT", "Component", "notes"])
for c in ws[1]:
    c.font = Font(bold=True)
for test_id, repo, file, source, calib in rows:
    ws.append([test_id, repo, file, "YES" if calib else "", source] + [""] * len(PATTERNS) + ["", "", ""])

last = len(rows) + 1
yes = DataValidation(type="list", formula1='"Y"', allow_blank=True)
comp = DataValidation(type="list", formula1='"' + ",".join(COMPONENTS) + '"', allow_blank=True)
ws.add_data_validation(yes)
ws.add_data_validation(comp)
yes.add(f"F2:O{last}")
comp.add(f"Q2:Q{last}")

ws.column_dimensions["E"].width = 90
for r in ws.iter_rows(min_row=2):
    r[4].alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "F2"

out = ROOT / "data/2_sample/tests_2025_blank.xlsx"
wb.save(out)
print(f"Wrote {out.name} with {len(rows)} tests ({sum(r[4] for r in rows)} calibration)")