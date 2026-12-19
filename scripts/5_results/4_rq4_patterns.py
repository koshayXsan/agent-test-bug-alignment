# Step 5.4 (RQ4): share of ALL framework tests matching each pattern keyword, June 2025 vs November 2026,
# for all frameworks and without the three largest (pydantic-ai, agno, PraisonAI).
# Input: data/1_collect/tests.db (tables tests, tests_now). Output: data/5_results/patterns_over_time.csv, patterns_over_time_no_top3.csv.
# Run from the project root: python3 scripts/5_results/4_rq4_patterns.py
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/5_results"
NAMES = ["patterns_over_time.csv", "patterns_over_time_no_top3.csv"]
if any((OUT / n).exists() for n in NAMES):
    sys.exit("Stopped: outputs already exist in data/5_results/. Nothing written.")
TOP3 = ["pydantic/pydantic-ai", "agno-agi/agno", "MervinPraison/PraisonAI"]
con = sqlite3.connect(f"file:{ROOT / 'data/1_collect/tests.db'}?mode=ro", uri=True)

SIGNALS = {
    "Parameterized Testing": r"pytest\.mark\.parametrize|@parameterized",
    "Test Double (mock)": r"\bMock\(|MagicMock|AsyncMock|mock\.patch|@patch\(|\bpatch\(|mocker\.",
    "Negative Test": r"pytest\.raises|assertRaises",
    "Snapshot Testing": r"snapshot",
    "Property-based (hypothesis)": r"@given\(|from hypothesis",
    "Hyperparameter Control": r"temperature\s*=\s*0(\.0)?\b|\bseed\s*=",
    "DeepEval / LLM eval tools": r"deepeval|ragas|promptfoo|langsmith\.evaluation|openevals",
    "Fake LLM (TestModel/FakeLLM)": r"TestModel\(|FunctionModel\(|FakeListLLM|FakeLLM|MockLLM|FakeModel|FakeChatModel|ReplayChatCompletionClient",
    "Async test": r"pytest\.mark\.asyncio|async def test_",
}


def measure(table, exclude):
    q = f"SELECT source FROM {table}"
    if exclude:
        q += f" WHERE repo NOT IN ({','.join('?' * len(TOP3))})"
    rows = [r[0] for r in con.execute(q, TOP3 if exclude else [])]
    n = len(rows)
    return n, {k: round(100 * sum(1 for s in rows if re.search(p, s)) / n, 1) for k, p in SIGNALS.items()}


for name, exclude in zip(NAMES, (False, True)):
    n_old, old = measure("tests", exclude)
    n_new, new = measure("tests_now", exclude)
    t = pd.DataFrame({"June 2025 %": old, "Nov 2026 %": new})
    t["Change"] = (t["Nov 2026 %"] - t["June 2025 %"]).round(1)
    print(f"\n{'Without top 3' if exclude else 'All frameworks'}: June 2025 = {n_old} tests, Nov 2026 = {n_new} tests")
    print(t.to_string())
    t.to_csv(OUT / name)
print("\nSaved", ", ".join(NAMES), "in data/5_results/")
