# Step 2.1: draw the random sample of 374 June 2025 framework tests.
# Input: tests.db. Output: tests.db table with the sample.
# Run from the project root: python3 scripts/2_sample/1_sample_tests_2025.py
import math
import random
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
con = sqlite3.connect(ROOT / "data/1_collect/tests.db")

by_repo = {}
for test_id, repo in con.execute("SELECT id, repo FROM tests"):
    by_repo.setdefault(repo, []).append(test_id)

N = sum(len(v) for v in by_repo.values())
n0 = 1.96**2 * 0.5 * 0.5 / 0.05**2
n = math.ceil(n0 / (1 + (n0 - 1) / N))
print(f"Population N = {N}")
print(f"n0 = 1.96^2 * 0.5 * 0.5 / 0.05^2 = {n0:.2f}")
print(f"n  = n0 / (1 + (n0-1)/N) = {n}\n")

raw = {repo: n * len(ids) / N for repo, ids in by_repo.items()}
alloc = {repo: math.floor(x) for repo, x in raw.items()}
leftover = n - sum(alloc.values())
for repo in sorted(raw, key=lambda r: raw[r] - alloc[r], reverse=True)[:leftover]:
    alloc[repo] += 1

rng = random.Random(42)
picked = []
for repo in sorted(by_repo, key=lambda r: -len(by_repo[r])):
    chosen = rng.sample(by_repo[repo], alloc[repo])
    picked += chosen
    print(f"  {repo:34} {len(by_repo[repo]):6} tests -> {alloc[repo]:3} sampled")

calibration = set(rng.sample(picked, round(0.15 * len(picked))))

con.execute("DROP TABLE IF EXISTS sample")
con.execute("CREATE TABLE sample (test_id INTEGER PRIMARY KEY, calibration INTEGER)")
con.executemany("INSERT INTO sample VALUES (?, ?)", [(t, int(t in calibration)) for t in picked])
con.commit()

print(f"\nSampled {len(picked)} tests; {len(calibration)} marked for the calibration set")