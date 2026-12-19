# Step 4.1: build the blind human-check sheet (60 tests, 80 bug-fix commits) and the AI answer key.
# Skips every item a human saw in the earlier check (round1/) and the two worked examples in the rater guide.
# Input: data/3_label/*_labeled.xlsx, data/4_validate/round1/ai_key_*.xlsx. Output: data/4_validate/blind_sheet.xlsx, ai_key.xlsx.
# Run from the project root: python3 scripts/4_validate/1_blind_sheet.py
import random
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
OUT = DATA / "4_validate"
SEED = 543
N_TESTS = 30            # per date
N_REAL, N_NOT = 32, 8   # per period, by round-2 AI label
EXAMPLES = {5509, 7364}  # worked examples in the rater instructions

COMPONENTS = ["Belief Base", "Trigger", "Context", "Plan Body", "Communicative Action", "Resource Artifact",
              "Coordination Artifact", "Boundary Artifact", "Registry", "Observable Property", "Role",
              "Groups", "Constitutive Entity"]
MAX_CELL = 32000

targets = [OUT / "blind_sheet.xlsx", OUT / "ai_key.xlsx"]
existing = [p.name for p in targets if p.exists()]
if existing:
    sys.exit(f"Stopped: {', '.join(existing)} already exist in data/4_validate/. Nothing written.")

L = DATA / "3_label"
t25 = pd.read_excel(L / "tests_2025_labeled.xlsx", sheet_name="Labels")
t26 = pd.read_excel(L / "tests_2026_labeled.xlsx", sheet_name="Labels")
b25 = pd.read_excel(L / "bugs_2025_labeled.xlsx", sheet_name="Labels")
b26 = pd.read_excel(L / "bugs_2026_labeled.xlsx", sheet_name="Labels")

# items already seen by a human in round 1
k25 = pd.read_excel(OUT / "round1/ai_key_2025.xlsx", sheet_name=None)
k26 = pd.read_excel(OUT / "round1/ai_key_bugs2026.xlsx", sheet_name="Bugs")
kt = k25["Tests"]
seen_t25 = set(kt.loc[kt["snapshot"] == "June 2025", "test_id"])
seen_t26 = set(kt.loc[kt["snapshot"] == "Nov 2026", "test_id"])
seen_b25 = set(k25["Bugs"]["bug_id"]) | EXAMPLES
seen_b26 = set(k26["bug_id"]) | EXAMPLES

rng = random.Random(SEED)


def pick_tests(df, seen, n, label):
    pool = sorted(df.index[~df["test_id"].isin(seen)])
    out = df.loc[sorted(rng.sample(pool, n))].copy()
    out["period"] = label
    return out


def pick_bugs(df, seen, label):
    free = ~df["bug_id"].isin(seen)
    real = df["notes"].isna()
    idx = rng.sample(sorted(df.index[free & real]), N_REAL) + rng.sample(sorted(df.index[free & ~real]), N_NOT)
    out = df.loc[idx].copy()
    out["period"] = label
    return out


tests = pd.concat([pick_tests(t25, seen_t25, N_TESTS, "June 2025"),
                   pick_tests(t26, seen_t26, N_TESTS, "Nov 2026")], ignore_index=True)
tests = tests.sample(frac=1, random_state=SEED).reset_index(drop=True)
tests["item_id"] = [f"T{i:02d}" for i in range(1, len(tests) + 1)]

bugs = pd.concat([pick_bugs(b25, seen_b25, "up to June 2025"),
                  pick_bugs(b26, seen_b26, "June 2025 to Nov 2026")], ignore_index=True)
bugs = bugs.sample(frac=1, random_state=SEED).reset_index(drop=True)
bugs["item_id"] = [f"B{i:02d}" for i in range(1, len(bugs) + 1)]

# safety checks: nothing a human already saw
assert not (set(tests.loc[tests.period == "June 2025", "test_id"]) & seen_t25)
assert not (set(tests.loc[tests.period == "Nov 2026", "test_id"]) & seen_t26)
assert not (set(bugs.loc[bugs.period == "up to June 2025", "bug_id"]) & seen_b25)
assert not (set(bugs.loc[bugs.period == "June 2025 to Nov 2026", "bug_id"]) & seen_b26)


def clip(x):
    s = "" if pd.isna(x) else str(x)
    return s if len(s) <= MAX_CELL else s[:MAX_CELL] + "\n... [cut: too long for one Excel cell]"


def style(ws, widths):
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDE7F3")
    ws.freeze_panes = "B2"
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")


wb = Workbook()
info = wb.active
info.title = "README"
for line in [
    "Blind labeling sheet (round 2). Label every row on your own. Do not look at any AI labels or other label sheets.",
    "Use the codebook (rater_guide_r2.pdf). Pick values from the dropdowns only.",
    "Tests sheet: pick exactly ONE Component for each test.",
    "Bugs sheet: first answer 'Real bug fix?' (Yes/No) from the message and diff.",
    "  If Yes, pick ONE Component: the component the FIXED code belongs to. If No, leave Component empty.",
    "Use the notes column if unsure. Save the file as blind_r2_rater.xlsx when done.",
]:
    info.append([line])
info.column_dimensions["A"].width = 130

ws = wb.create_sheet("Tests")
ws.append(["item_id", "repo", "file", "source", "Component", "notes"])
for _, r in tests.iterrows():
    ws.append([r["item_id"], r["repo"], r["file"], clip(r["source"]), "", ""])
dv = DataValidation(type="list", formula1='"' + ",".join(COMPONENTS) + '"', allow_blank=True)
ws.add_data_validation(dv)
dv.add(f"E2:E{len(tests) + 1}")
style(ws, {"A": 8, "B": 24, "C": 30, "D": 90, "E": 22, "F": 30})

wsb = wb.create_sheet("Bugs")
wsb.append(["item_id", "repo", "sha", "message", "files", "diff", "Real bug fix?", "Component", "notes"])
for _, r in bugs.iterrows():
    wsb.append([r["item_id"], r["repo"], r["sha"], clip(r["message"]), clip(r["files"]), clip(r["diff"]), "", "", ""])
yn = DataValidation(type="list", formula1='"Yes,No"', allow_blank=True)
cb = DataValidation(type="list", formula1='"' + ",".join(COMPONENTS) + '"', allow_blank=True)
wsb.add_data_validation(yn)
wsb.add_data_validation(cb)
yn.add(f"G2:G{len(bugs) + 1}")
cb.add(f"H2:H{len(bugs) + 1}")
style(wsb, {"A": 8, "B": 24, "C": 12, "D": 45, "E": 35, "F": 90, "G": 14, "H": 22, "I": 30})
wb.save(OUT / "blind_sheet.xlsx")

key_tests = pd.DataFrame({"item_id": tests["item_id"], "period": tests["period"], "test_id": tests["test_id"],
                          "repo": tests["repo"], "AI Component": tests["Component"]})
key_bugs = pd.DataFrame({"item_id": bugs["item_id"], "period": bugs["period"], "bug_id": bugs["bug_id"],
                         "repo": bugs["repo"], "sha": bugs["sha"],
                         "AI Real bug fix?": ["Yes" if pd.isna(n) else "No" for n in bugs["notes"]],
                         "AI Component": bugs["Component"].fillna("")})
with pd.ExcelWriter(OUT / "ai_key.xlsx") as xw:
    key_tests.to_excel(xw, sheet_name="Tests", index=False)
    key_bugs.to_excel(xw, sheet_name="Bugs", index=False)

print(f"Seed {SEED}")
print("Tests:", tests["period"].value_counts().to_dict(), "-> T01-T%02d" % len(tests))
print("Bugs:", bugs.groupby(["period"])["notes"].apply(lambda s: f"{s.isna().sum()} AI-real + {s.notna().sum()} AI-not").to_dict(),
      "-> B01-B%02d" % len(bugs))
print("Wrote data/4_validate/blind_sheet.xlsx (no AI labels) and ai_key.xlsx")
