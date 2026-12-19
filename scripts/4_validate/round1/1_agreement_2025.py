# Earlier check (round 1): Rater 1 vs AI labels on 60 tests and 40 bug-fix commits up to June 2025.
# Gives the pattern Jaccard (0.86) and the earlier kappas quoted in the paper.
# Input: data/4_validate/round1/blind_2025_rater1.xlsx, ai_key_2025.xlsx. Output: data/4_validate/round1/agreement_2025_*.csv.
# Run from the project root: python3 scripts/4_validate/round1/1_agreement_2025.py
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
VAL = ROOT / "data" / "4_validate" / "round1"
RES = ROOT / "data"
SEED, N_BOOT = 543, 2000
PATTERNS = ["Parameterized Testing", "Test Double", "Hyperparameter Control", "Assertion Based Testing",
            "DeepEval", "Membership Testing", "Mock Assertion", "Negative Test", "Snapshot Testing",
            "Value Range Analysis"]

OUT = {k: VAL / f"agreement_2025_{k}.csv" for k in ("summary", "confusion_tests", "confusion_bugs", "disagreements")}
RES.mkdir(parents=True, exist_ok=True)
existing = [p.name for p in OUT.values() if p.exists()]
if existing:
    sys.exit(f"Stopped: {', '.join(existing)} already exist in data/4_validate/round1/. Rename them first.")


def clean(x):
    return "" if pd.isna(x) else str(x).strip()


# load and match by item_id
h_t = pd.read_excel(VAL / "blind_2025_rater1.xlsx", sheet_name="Tests")
h_b = pd.read_excel(VAL / "blind_2025_rater1.xlsx", sheet_name="Bugs")
a_t = pd.read_excel(VAL / "ai_key_2025.xlsx", sheet_name="Tests")
a_b = pd.read_excel(VAL / "ai_key_2025.xlsx", sheet_name="Bugs")
tests = h_t.merge(a_t, on="item_id", how="inner", validate="one_to_one", suffixes=("", "_ai"))
bugs = h_b.merge(a_b, on="item_id", how="inner", validate="one_to_one", suffixes=("", "_ai"))
assert len(tests) == len(h_t) == len(a_t), "Tests item_ids do not match between the two files"
assert len(bugs) == len(h_b) == len(a_b), "Bugs item_ids do not match between the two files"

tests["H comp"] = tests["Component"].map(clean)
tests["A comp"] = tests["AI Component"].map(clean)
bugs["H real"] = bugs["Real bug fix?"].map(clean)
bugs["A real"] = bugs["AI Real bug fix?"].map(clean)
bugs["H comp"] = bugs["Component"].map(clean)
bugs["A comp"] = bugs["AI Component"].map(clean)

blank = {"Tests Component": (tests["H comp"] == "").sum(), "Bugs Real?": (bugs["H real"] == "").sum(),
         "Bugs Component (human Yes)": ((bugs["H real"] == "Yes") & (bugs["H comp"] == "")).sum()}
if any(blank.values()):
    print("WARNING, unlabeled cells in Peter's sheet:", blank, "(those rows are left out below)\n")


# statistics
def kappa(h, a):
    h, a = np.asarray(h), np.asarray(a)
    po = (h == a).mean()
    cats = np.union1d(h, a)
    pe = sum((h == c).mean() * (a == c).mean() for c in cats)
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def kappa_ci(h, a):
    rng = np.random.default_rng(SEED)
    h, a = np.asarray(h), np.asarray(a)
    ks = [kappa(h[i], a[i]) for i in (rng.integers(0, len(h), len(h)) for _ in range(N_BOOT))]
    ks = np.array([k for k in ks if not np.isnan(k)])
    return np.percentile(ks, 2.5), np.percentile(ks, 97.5)


def pats(row, prefix=""):
    return {p for p in PATTERNS if clean(row[prefix + p]).upper() == "Y"}


def jaccard(row):
    h, a = pats(row), pats(row, "AI ")
    return 1.0 if not (h | a) else len(h & a) / len(h | a)


summary = []


def agree(name, df, hcol, acol):
    df = df[(df[hcol] != "") & (df[acol] != "")]
    h, a = df[hcol].values, df[acol].values
    k = kappa(h, a)
    lo, hi = kappa_ci(h, a)
    pct = 100 * (h == a).mean()
    summary.append({"measure": name, "n": len(df), "agree_pct": round(pct, 1), "kappa": round(k, 2),
                    "kappa_ci_low": round(lo, 2), "kappa_ci_high": round(hi, 2)})
    print(f"{name:42} n={len(df):3}  agreement {pct:5.1f}%  kappa {k:5.2f}  95% CI [{lo:5.2f}, {hi:5.2f}]")


print("=== TESTS: Component ===")
agree("Tests component (all)", tests, "H comp", "A comp")
agree("Tests component (June 2025 items)", tests[tests["snapshot"] == "June 2025"], "H comp", "A comp")
agree("Tests component (Nov 2026 items)", tests[tests["snapshot"] == "Nov 2026"], "H comp", "A comp")

print("\n=== TESTS: Patterns (June 2025 items only) ===")
old = tests[tests["snapshot"] == "June 2025"].copy()
old["jaccard"] = old.apply(jaccard, axis=1)
j = old["jaccard"].mean()
summary.append({"measure": "Tests patterns mean Jaccard (June 2025 items)", "n": len(old),
                "agree_pct": round(100 * (old["jaccard"] == 1).mean(), 1), "kappa": "", "kappa_ci_low": "",
                "kappa_ci_high": "", "mean_jaccard": round(j, 2)})
print(f"Mean per-item Jaccard: {j:.2f} (n={len(old)}); items with identical pattern sets: "
      f"{(old['jaccard'] == 1).sum()} of {len(old)}")
print("Per pattern (# items marked Y): human vs AI")
for p in PATTERNS:
    print(f"   {p:26} {(old[p].map(clean).str.upper() == 'Y').sum():3}  vs "
          f"{(old['AI ' + p].map(clean).str.upper() == 'Y').sum():3}")

print("\n=== BUGS ===")
agree("Bugs real fix? (Yes/No)", bugs, "H real", "A real")
both = bugs[(bugs["H real"] == "Yes") & (bugs["A real"] == "Yes")]
agree("Bugs component (both say real)", both, "H comp", "A comp")
print("Real-fix table (rows = Peter, columns = AI):")
print(pd.crosstab(bugs["H real"], bugs["A real"]).to_string())

pd.DataFrame(summary).to_csv(OUT["summary"], index=False)

# confusion tables
ct = pd.crosstab(tests["H comp"], tests["A comp"], rownames=["Peter"], colnames=["AI"])
cb = pd.crosstab(both["H comp"], both["A comp"], rownames=["Peter"], colnames=["AI"])
ct.to_csv(OUT["confusion_tests"])
cb.to_csv(OUT["confusion_bugs"])
print("\nTests component confusion (rows = Peter, columns = AI):")
print(ct.to_string())

# disagreements
rows = []
for _, r in tests.iterrows():
    if r["H comp"] != r["A comp"]:
        rows.append([r["item_id"], r["snapshot"], "Test component", r["H comp"], r["A comp"], clean(r["notes"])])
    if r["snapshot"] == "June 2025" and pats(r) != pats(r, "AI "):
        rows.append([r["item_id"], r["snapshot"], "Test patterns", "; ".join(sorted(pats(r))),
                     "; ".join(sorted(pats(r, "AI "))), clean(r["notes"])])
for _, r in bugs.iterrows():
    if r["H real"] != r["A real"]:
        rows.append([r["item_id"], "", "Bug real fix?", r["H real"], r["A real"], clean(r["notes"])])
    elif r["H real"] == "Yes" and r["H comp"] != r["A comp"]:
        rows.append([r["item_id"], "", "Bug component", r["H comp"], r["A comp"], clean(r["notes"])])
dis = pd.DataFrame(rows, columns=["item_id", "snapshot", "what", "Peter", "AI", "Peter note"])
dis.to_csv(OUT["disagreements"], index=False)
print(f"\n{len(dis)} disagreements listed in {OUT['disagreements'].name}")
print("Saved:", ", ".join(p.name for p in OUT.values()))
