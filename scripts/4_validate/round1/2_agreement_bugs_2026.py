# Earlier check (round 1): Rater 2 vs AI labels on 40 bug-fix commits from June 2025 to November 2026.
# Input: data/4_validate/round1/bugs2026_rater2.csv, ai_key_bugs2026.xlsx. Output: data/4_validate/round1/agreement_bugs2026_summary.csv.
# Run from the project root: python3 scripts/4_validate/round1/2_agreement_bugs_2026.py
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
RES = DATA
OUT_V = DATA / "4_validate/round1/agreement_bugs2026_summary.csv"
existing = [p.name for p in (OUT_V,) if p.exists()]
if existing:
    sys.exit(f"Stopped: {', '.join(existing)} already exist in data/4_validate/round1/. Rename them first.")

SEED, N_BOOT = 543, 2000

rater2 = pd.read_csv(DATA / "4_validate/round1/bugs2026_rater2.csv", dtype=str).fillna("")
key = pd.read_excel(DATA / "4_validate/round1/ai_key_bugs2026.xlsx", sheet_name="Bugs")

v = rater2.merge(key, on="item_id", validate="one_to_one")
assert len(v) == 40, "expected 40 items"
clean = lambda x: "" if pd.isna(x) else str(x).strip()
v["H real"] = v["Real bug fix?"].map(clean)
v["A real"] = v["AI Real bug fix?"].map(clean)
v["H comp"] = v["Component"].map(clean)
v["A comp"] = v["AI Component"].map(clean)
if not v["H real"].isin(["Yes", "No"]).all():
    sys.exit("Stopped: some 'Real bug fix?' answers are empty or not Yes/No.")
if ((v["H real"] == "Yes") & (v["H comp"] == "")).any():
    sys.exit("Stopped: some 'Yes' rows have no Component.")


# agreement (same functions as agreement_2025.py)
def kappa(h, a):
    h, a = np.asarray(h), np.asarray(a)
    po = (h == a).mean()
    pe = sum((h == c).mean() * (a == c).mean() for c in np.union1d(h, a))
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def kappa_ci(h, a):
    rng = np.random.default_rng(SEED)
    h, a = np.asarray(h), np.asarray(a)
    ks = [kappa(h[i], a[i]) for i in (rng.integers(0, len(h), len(h)) for _ in range(N_BOOT))]
    ks = np.array([k for k in ks if not np.isnan(k)])
    return np.percentile(ks, 2.5), np.percentile(ks, 97.5)


summary = []


def agree(name, d, hc, ac):
    h, a = d[hc].values, d[ac].values
    k, (lo, hi) = kappa(h, a), kappa_ci(h, a)
    pct = 100 * (h == a).mean()
    summary.append({"measure": name, "n": len(d), "agree_pct": round(pct, 1), "kappa": round(k, 2),
                    "kappa_ci_low": round(lo, 2), "kappa_ci_high": round(hi, 2)})
    print(f"{name:40} n={len(d):3}  agreement {pct:5.1f}%  kappa {k:5.2f}  95% CI [{lo:5.2f}, {hi:5.2f}]")


print("=== Agreement, Nov 2026 bug fixes (rater 2 vs AI) ===")
agree("Bugs 2026 real fix? (Yes/No)", v, "H real", "A real")
both = v[(v["H real"] == "Yes") & (v["A real"] == "Yes")]
agree("Bugs 2026 component (both say real)", both, "H comp", "A comp")
print("\n", pd.crosstab(v["H real"], v["A real"], rownames=["rater 2"], colnames=["AI"]).to_string(), sep="")
dis = both[both["H comp"] != both["A comp"]]
print("\nComponent disagreements (rater 2 <- AI):")
print(dis.groupby(["H comp", "A comp"]).size().sort_values(ascending=False).to_string())


pd.DataFrame(summary).to_csv(OUT_V, index=False)
print("\nSaved", OUT_V.name)
