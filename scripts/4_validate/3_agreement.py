# Step 4.3: agreement (Cohen's kappa, bootstrap 95% CI) between Rater 2 and the AI labels on the blind sheet.
# Input: data/4_validate/rater2_*.csv, ai_key.xlsx. Output: data/4_validate/agreement_summary.csv, agreement_disagreements.csv.
# Run from the project root: python3 scripts/4_validate/3_agreement.py
import sys
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V = ROOT / "data" / "4_validate"
OUT_S = V / "agreement_summary.csv"
OUT_D = V / "agreement_disagreements.csv"
existing = [p.name for p in (OUT_S, OUT_D) if p.exists()]
if existing:
    sys.exit(f"Stopped: {', '.join(existing)} already exist in data/4_validate/. Nothing written.")

SEED, N_BOOT = 543, 2000
clean = lambda x: "" if pd.isna(x) else str(x).strip()

ht = pd.read_csv(V / "rater2_tests.csv", dtype=str)
hb = pd.read_csv(V / "rater2_bugs.csv", dtype=str).fillna("")
kt = pd.read_excel(V / "ai_key.xlsx", sheet_name="Tests")
kb = pd.read_excel(V / "ai_key.xlsx", sheet_name="Bugs")
t = ht.merge(kt, on="item_id", validate="one_to_one")
b = hb.merge(kb, on="item_id", validate="one_to_one")
assert len(t) == 60 and len(b) == 80
t["H"], t["A"] = t["Component"].map(clean), t["AI Component"].map(clean)
b["H real"], b["A real"] = b["Real bug fix?"].map(clean), b["AI Real bug fix?"].map(clean)
b["H comp"], b["A comp"] = b["Component"].map(clean), b["AI Component"].map(clean)
assert b["H real"].isin(["Yes", "No"]).all() and not ((b["H real"] == "Yes") & (b["H comp"] == "")).any()


# same kappa / bootstrap / Wilson as agreement_2025.py and agreement_bugs2026.py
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


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


rows = []


def add(what, period, h, a):
    lo, hi = kappa_ci(h, a)
    rows.append({"measure": what, "period": period, "n": len(h), "agree_pct": round(100 * (np.asarray(h) == np.asarray(a)).mean(), 1),
                 "kappa": round(kappa(h, a), 2), "ci_low": round(lo, 2), "ci_high": round(hi, 2)})


for per, d in [("all", t)] + list(t.groupby("period")):
    add("test component", per, d["H"], d["A"])
for per, d in [("all", b)] + list(b.groupby("period")):
    add("bug real/not", per, d["H real"], d["A real"])
    both = d[(d["H real"] == "Yes") & (d["A real"] == "Yes")]
    add("bug component (both Yes)", per, both["H comp"], both["A comp"])
summary = pd.DataFrame(rows)

# share of AI-real fixes the human rejected, and AI-rejected the human accepted
extra = []
for per, d in [("all", b)] + list(b.groupby("period")):
    ar = d[d["A real"] == "Yes"]
    k, n = int((ar["H real"] == "No").sum()), len(ar)
    lo, hi = wilson(k, n)
    an = d[d["A real"] == "No"]
    extra.append({"period": per, "ai_real": n, "human_rejected": k, "rejected_pct": round(100 * k / n, 1),
                  "wilson_low": round(100 * lo, 1), "wilson_high": round(100 * hi, 1),
                  "ai_not": len(an), "human_accepted": int((an["H real"] == "Yes").sum())})
extra = pd.DataFrame(extra)

with open(OUT_S, "w") as f:
    summary.to_csv(f, index=False)
    f.write("\n")
    extra.to_csv(f, index=False)

dis_t = t[t["H"] != t["A"]][["item_id", "period", "test_id", "repo", "H", "A"]].assign(kind="test component")
dis_r = b[b["H real"] != b["A real"]][["item_id", "period", "bug_id", "repo", "H real", "A real"]].rename(
    columns={"H real": "H", "A real": "A"}).assign(kind="bug real/not")
bb = b[(b["H real"] == "Yes") & (b["A real"] == "Yes") & (b["H comp"] != b["A comp"])]
dis_c = bb[["item_id", "period", "bug_id", "repo", "H comp", "A comp"]].rename(
    columns={"H comp": "H", "A comp": "A"}).assign(kind="bug component")
pd.concat([dis_t, dis_r, dis_c]).rename(columns={"H": "human", "A": "AI"}).to_csv(OUT_D, index=False)

pd.set_option("display.width", 200)
print(summary.to_string(index=False))
print()
print(extra.to_string(index=False))
print(f"\nWrote {OUT_S.name} and {OUT_D.name}")
