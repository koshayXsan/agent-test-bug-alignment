# Step 5.1 (RQ1, RQ2): testing patterns and tested components in the June 2025 framework test sample.
# Input: data/3_label/tests_2025_labeled.xlsx. Output: data/5_results/patterns.csv, components.csv.
# Run from the project root: python3 scripts/5_results/1_rq1_rq2_tests.py
import csv
from collections import Counter
from pathlib import Path
import sys
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[2]
SHEET = ROOT / "data/3_label/tests_2025_labeled.xlsx"
OUT = ROOT / "data/5_results"
OUT.mkdir(exist_ok=True)
for name in ("patterns.csv", "components.csv"):
    if (OUT / name).exists():
        sys.exit(f"Stopped: data/5_results/{name} already exists. Nothing written.")

PAPER = {"Parameterized Testing": 28.7, "Test Double": 23.9, "Hyperparameter Control": 0.5,
         "Assertion Based Testing": 81.5, "DeepEval": 0.0, "Membership Testing": 15.9,
         "Mock Assertion": 14.5, "Negative Test": 27.4, "Snapshot Testing": 5.3, "Value Range Analysis": 3.5}

ws = load_workbook(SHEET)["Labels"]
header = [c.value for c in ws[1]]
rows = [dict(zip(header, r)) for r in ws.iter_rows(min_row=2, values_only=True) if r[0] is not None]
n = len(rows)

pattern_counts = Counter(p for r in rows for p in PAPER if r[p] == "Y")
component_counts = Counter(r["Component"] for r in rows)

print(f"RQ1 - Testing patterns ({n} framework tests)\n")
print(f"{'Pattern':26} {'Ours':>7} {'Paper':>7} {'Diff':>7}")
with open(OUT / "patterns.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["pattern", "ours_pct", "paper_pct"])
    for p, paper in PAPER.items():
        ours = 100 * pattern_counts[p] / n
        w.writerow([p, round(ours, 1), paper])
        print(f"{p:26} {ours:6.1f}% {paper:6.1f}% {ours - paper:+6.1f}")

print(f"\nRQ2 - Components under test\n")
with open(OUT / "components.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["component", "count", "pct"])
    for comp, c in component_counts.most_common():
        w.writerow([comp, c, round(100 * c / n, 1)])
        print(f"{comp:24} {c:4} {100 * c / n:6.1f}%")

print(f"\nSaved patterns.csv and components.csv in {OUT.relative_to(ROOT)}/")
