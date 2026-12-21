# Step 6.8: 95% bootstrap confidence intervals for every component gap (share of verified bug fixes minus
# share of tests, in percentage points), for both periods, for all frameworks and without the three largest.
# Main interval: real fixes and tests are resampled independently, item by item (5,000 resamples, seed 543),
# percentile interval. Extra check: a repository-level (cluster) bootstrap that resamples whole frameworks,
# because fixes and tests from the same framework are not independent.
# Input: data/3_label/{bugs,tests}_{2025,2026}_labeled.xlsx (same inputs as scripts/5_results/3_rq3_rq4_labels.py),
#        data/5_results/bugs_vs_tests_*.csv (published gaps, for the check column).
# Output: data/6_robustness/gap_ci.csv. Needs only numpy, pandas, openpyxl.
# Run from the project root: python3 scripts/6_robustness/8_gap_ci.py
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
L = ROOT / "data" / "3_label"
R = ROOT / "data" / "5_results"
OUT = ROOT / "data" / "6_robustness" / "gap_ci.csv"
if OUT.exists():
    sys.exit(f"Stopped: {OUT.name} already exists in data/6_robustness/. Nothing written.")

SEED, N_BOOT = 543, 5000
TOP3 = ["MervinPraison/PraisonAI", "agno-agi/agno", "pydantic/pydantic-ai"]

read = lambda n: pd.read_excel(L / f"{n}_labeled.xlsx", sheet_name="Labels")
b25, b26, t25, t26 = read("bugs_2025"), read("bugs_2026"), read("tests_2025"), read("tests_2026")


def shares(codes, k):
    # codes: (reps, n) array of component indices -> (reps, k) percentages
    reps, n = codes.shape
    flat = codes + k * np.arange(reps)[:, None]
    return 100 * np.bincount(flat.ravel(), minlength=reps * k).reshape(reps, k) / n


def gap_ci(bugs, tests, period, subset, tag):
    real = bugs[bugs["notes"].isna()]  # same rule as 3_rq3_rq4_labels.py: no note = verified real fix
    comps = sorted(set(real["Component"]) | set(tests["Component"]))
    k = len(comps)
    code = {c: i for i, c in enumerate(comps)}
    bc = real["Component"].map(code).to_numpy()
    tc = tests["Component"].map(code).to_numpy()
    point = shares(bc[None, :], k)[0] - shares(tc[None, :], k)[0]

    # (1) item bootstrap: fixes and tests resampled independently
    rng = np.random.default_rng(SEED)
    gb = shares(bc[rng.integers(0, len(bc), (N_BOOT, len(bc)))], k)
    gt = shares(tc[rng.integers(0, len(tc), (N_BOOT, len(tc)))], k)
    g = gb - gt
    lo, hi = np.percentile(g, [2.5, 97.5], axis=0)

    # (2) cluster bootstrap: resample frameworks (repos) with replacement; a drawn repo brings all its fixes and tests
    repos = sorted(set(real["repo"]) | set(tests["repo"]))
    rb = {r: np.bincount(bc[(real["repo"] == r).to_numpy()], minlength=k) for r in repos}
    rt = {r: np.bincount(tc[(tests["repo"] == r).to_numpy()], minlength=k) for r in repos}
    RB, RT = np.array([rb[r] for r in repos]), np.array([rt[r] for r in repos])
    rng = np.random.default_rng(SEED)
    pick = rng.integers(0, len(repos), (N_BOOT, len(repos)))
    cb, ct = RB[pick].sum(1), RT[pick].sum(1)
    ok = (cb.sum(1) > 0) & (ct.sum(1) > 0)
    cg = 100 * cb[ok] / cb[ok].sum(1, keepdims=True) - 100 * ct[ok] / ct[ok].sum(1, keepdims=True)
    clo, chi = np.percentile(cg, [2.5, 97.5], axis=0)

    pub = pd.read_csv(R / f"bugs_vs_tests_{tag}.csv", index_col=0)["Bugs - Tests"]
    out = pd.DataFrame({
        "period": period, "subset": subset, "component": comps,
        "fixes_n": np.bincount(bc, minlength=k), "tests_n": np.bincount(tc, minlength=k),
        "gap": point.round(1), "gap_published": [pub.get(c, np.nan) for c in comps],
        "ci_low": lo.round(1), "ci_high": hi.round(1),
        "ci_excludes_0": (lo > 0) | (hi < 0),
        "repo_ci_low": clo.round(1), "repo_ci_high": chi.round(1),
        "repo_ci_excludes_0": (clo > 0) | (chi < 0),
    })
    return out.sort_values("gap", ascending=False)


parts = []
for period, bugs, tests, y in [("up to June 2025", b25, t25, "2025"), ("June 2025 to Nov 2026", b26, t26, "2026")]:
    for subset, f in [("all", ""), ("no top3", "_no_top3")]:
        bb, tt = (bugs, tests) if subset == "all" else (bugs[~bugs.repo.isin(TOP3)], tests[~tests.repo.isin(TOP3)])
        parts.append(gap_ci(bb, tt, period, subset, y + f))
res = pd.concat(parts, ignore_index=True)
# published gaps are differences of rounded shares, so they may differ from 'gap' by 0.1
res["gap_matches_published"] = (res["gap"] - res["gap_published"]).abs() <= 0.1 + 1e-9
OUT.parent.mkdir(parents=True, exist_ok=True)
res.to_csv(OUT, index=False)

pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 200)
print(res.to_string(index=False))
print(f"\n{N_BOOT} resamples, seed {SEED}. All gaps match published (within 0.1): {res['gap_matches_published'].all()}")
print(f"Wrote {OUT.relative_to(ROOT)}")
