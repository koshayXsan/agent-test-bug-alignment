# Step 5.2 (RQ1, RQ2): testing patterns and tested components in the application sample, next to the frameworks.
# Input: data/3_label/apps_2025_labeled.xlsx, tests_2025_labeled.xlsx. Output: data/5_results/apps_patterns.csv, apps_components.csv.
# Run from the project root: python3 scripts/5_results/2_rq1_rq2_apps.py
import pandas as pd
import sys
from pathlib import Path

PATTERNS = ["Parameterized Testing", "Test Double", "Hyperparameter Control",
            "Assertion Based Testing", "DeepEval", "Membership Testing",
            "Mock Assertion", "Negative Test", "Snapshot Testing", "Value Range Analysis"]

PAPER_APPS = {"Parameterized Testing": 26.1, "Test Double": 20.5, "Hyperparameter Control": 0.8,
              "Assertion Based Testing": 72.9, "DeepEval": 1.1, "Membership Testing": 21.6,
              "Mock Assertion": 10.0, "Negative Test": 22.9, "Snapshot Testing": 0.5,
              "Value Range Analysis": 6.0}

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/5_results"
for name in ("apps_patterns.csv", "apps_components.csv"):
    if (OUT / name).exists():
        sys.exit(f"Stopped: data/5_results/{name} already exists. Nothing written.")
apps = pd.read_excel(ROOT / "data/3_label/apps_2025_labeled.xlsx", sheet_name="Labels")
fw = pd.read_excel(ROOT / "data/3_label/tests_2025_labeled.xlsx", sheet_name="Labels")
apps_clean = apps[apps["notes"].isna()]

def pct(df, col):
    return round(100 * (df[col] == "Y").sum() / len(df), 1)

rows = []
for p in PATTERNS:
    rows.append([p, pct(fw, p), pct(apps, p), pct(apps_clean, p), PAPER_APPS[p]])
t = pd.DataFrame(rows, columns=["Pattern", "Frameworks (ours)", "Apps (ours)",
                                "Apps no vendored (ours)", "Apps (paper)"])
print(f"Apps: {len(apps)} tests, {len(apps) - len(apps_clean)} vendored library tests\n")
print(t.to_string(index=False))
t.to_csv(OUT / "apps_patterns.csv", index=False)

c = pd.DataFrame({"Frameworks %": (fw["Component"].value_counts(normalize=True) * 100).round(1),
                  "Apps %": (apps["Component"].value_counts(normalize=True) * 100).round(1)}).fillna(0)
c = c.sort_values("Apps %", ascending=False)
print("\n", c.to_string())
c.to_csv(OUT / "apps_components.csv")

print("\nSaved apps_patterns.csv and apps_components.csv in data/5_results/")
