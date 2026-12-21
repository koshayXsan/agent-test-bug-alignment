# Step 4.4: independent check of the agreement numbers in agreement_summary.csv (and so in the paper).
# Recomputes every kappa, its 95% bootstrap interval and the Wilson interval with separately written code
# (kappa from a confusion matrix, vectorized bootstrap, Wilson by solving the score test numerically),
# adds an analytic (large-sample) kappa interval and the bootstrap interval under 5 other seeds,
# and flags any value that differs from agreement_summary.csv.
# Input: data/4_validate/rater2_*.csv, ai_key.xlsx, agreement_summary.csv.
# Output: data/4_validate/agreement_check.csv. Needs only numpy, pandas, openpyxl.
# Run from the project root: python3 scripts/4_validate/4_check_agreement.py
import sys
from io import StringIO
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
V = ROOT / "data" / "4_validate"
OUT = V / "agreement_check.csv"
if OUT.exists():
    sys.exit(f"Stopped: {OUT.name} already exists in data/4_validate/. Nothing written.")

SEED, N_BOOT, Z = 543, 2000, 1.959964
OTHER_SEEDS = [1, 2, 3, 4, 5]


def txt(x):
    return "" if pd.isna(x) else str(x).strip()


# ---- read and join (rater answers + AI key) ----
tests = pd.read_csv(V / "rater2_tests.csv", dtype=str).merge(
    pd.read_excel(V / "ai_key.xlsx", sheet_name="Tests"), on="item_id", how="inner")
bugs = pd.read_csv(V / "rater2_bugs.csv", dtype=str).merge(
    pd.read_excel(V / "ai_key.xlsx", sheet_name="Bugs"), on="item_id", how="inner")
assert len(tests) == 60 and len(bugs) == 80, "unexpected number of items"
for c in ["Component", "AI Component"]:
    tests[c] = tests[c].map(txt)
for c in ["Real bug fix?", "AI Real bug fix?", "Component", "AI Component"]:
    bugs[c] = bugs[c].map(txt)


# ---- kappa from a confusion matrix ----
def kappa_cm(x, y):
    x, y = np.asarray(list(x)), np.asarray(list(y))
    cats = sorted(set(x) | set(y))
    code = {c: i for i, c in enumerate(cats)}
    xi, yi = np.array([code[v] for v in x]), np.array([code[v] for v in y])
    k = len(cats)
    cm = np.bincount(xi * k + yi, minlength=k * k).reshape(k, k).astype(float)  # rows human, cols AI
    n = cm.sum()
    po = np.trace(cm) / n
    pe = (cm.sum(1) @ cm.sum(0)) / n ** 2
    return po, pe, (np.nan if pe == 1 else (po - pe) / (1 - pe))


def boot(x, y, seed):
    # all 2,000 resamples of item indices drawn at once
    x, y = np.asarray(list(x)), np.asarray(list(y))
    idx = np.random.default_rng(seed).integers(0, len(x), size=(N_BOOT, len(x)))
    ks = np.array([kappa_cm(x[i], y[i])[2] for i in idx])
    ks = ks[~np.isnan(ks)]
    return np.percentile(ks, 2.5), np.percentile(ks, 97.5)


def wilson_numeric(k, n):
    # Wilson interval = all p where the score test |phat - p| / sqrt(p(1-p)/n) <= z; solved by bisection
    ph = k / n
    f = lambda p: abs(ph - p) - Z * np.sqrt(p * (1 - p) / n)
    def root(a, b):
        for _ in range(200):
            m = (a + b) / 2
            if (f(a) > 0) == (f(m) > 0):
                a = m
            else:
                b = m
        return (a + b) / 2
    lo = 0.0 if k == 0 else root(0.0, ph)
    hi = 1.0 if k == n else root(ph, 1.0)
    return lo, hi


rows = []


def add(measure, period, x, y):
    po, pe, k = kappa_cm(x, y)
    n = len(list(x))
    lo, hi = boot(x, y, SEED)
    se = np.sqrt(po * (1 - po) / (n * (1 - pe) ** 2))  # Cohen (1960) large-sample standard error
    other = [boot(x, y, s) for s in OTHER_SEEDS]
    rows.append({"measure": measure, "period": period, "n": n, "agree_pct": round(100 * po, 1),
                 "kappa": round(k, 2), "ci_low": round(lo, 2), "ci_high": round(hi, 2),
                 "analytic_low": round(k - Z * se, 2), "analytic_high": round(min(1.0, k + Z * se), 2),
                 "other_seeds_low_range": f"{min(o[0] for o in other):.2f}-{max(o[0] for o in other):.2f}",
                 "other_seeds_high_range": f"{min(o[1] for o in other):.2f}-{max(o[1] for o in other):.2f}"})


for per, d in [("all", tests)] + list(tests.groupby("period")):
    add("test component", per, d["Component"], d["AI Component"])
for per, d in [("all", bugs)] + list(bugs.groupby("period")):
    add("bug real/not", per, d["Real bug fix?"], d["AI Real bug fix?"])
    both = d[(d["Real bug fix?"] == "Yes") & (d["AI Real bug fix?"] == "Yes")]
    add("bug component (both Yes)", per, both["Component"], both["AI Component"])
check = pd.DataFrame(rows)

wil = []
for per, d in [("all", bugs)] + list(bugs.groupby("period")):
    ar = d[d["AI Real bug fix?"] == "Yes"]
    k, n = int((ar["Real bug fix?"] == "No").sum()), len(ar)
    lo, hi = wilson_numeric(k, n)
    wil.append({"period": per, "ai_real": n, "human_rejected": k, "rejected_pct": round(100 * k / n, 1),
                "wilson_low": round(100 * lo, 1), "wilson_high": round(100 * hi, 1)})
wil = pd.DataFrame(wil)

# ---- compare with the published summary (two tables in one CSV, separated by a blank line) ----
parts = (V / "agreement_summary.csv").read_text().strip().split("\n\n")
pub_k, pub_w = pd.read_csv(StringIO(parts[0])), pd.read_csv(StringIO(parts[1]))
m = check.merge(pub_k, on=["measure", "period"], suffixes=("", "_published"))
assert len(m) == len(check) == len(pub_k)
cols = ["n", "agree_pct", "kappa", "ci_low", "ci_high"]
m["matches_published"] = np.all([np.isclose(m[c], m[c + "_published"]) for c in cols], axis=0)
w = wil.merge(pub_w, on="period", suffixes=("", "_published"))
wcols = ["ai_real", "human_rejected", "rejected_pct", "wilson_low", "wilson_high"]
w["matches_published"] = np.all([np.isclose(w[c], w[c + "_published"]) for c in wcols], axis=0)

with open(OUT, "w") as f:
    m[["measure", "period"] + cols + ["matches_published", "analytic_low", "analytic_high",
                                      "other_seeds_low_range", "other_seeds_high_range"]].to_csv(f, index=False)
    f.write("\n")
    w[["period"] + wcols + ["matches_published"]].to_csv(f, index=False)

pd.set_option("display.width", 250)
print(m[["measure", "period"] + cols + ["matches_published", "analytic_low", "analytic_high",
                                        "other_seeds_low_range", "other_seeds_high_range"]].to_string(index=False))
print()
print(w[["period"] + wcols + ["matches_published"]].to_string(index=False))
ok = m["matches_published"].all() and w["matches_published"].all()
print("\nALL VALUES MATCH agreement_summary.csv" if ok else "\nMISMATCH: see rows with matches_published = False")
print(f"Wrote {OUT.relative_to(ROOT)}")
