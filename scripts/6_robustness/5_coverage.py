# Step 6.5: line coverage of the code files changed by verified fixes, per component (5 frameworks).
# Input: data/6_robustness/size_complexity_by_file.csv, coverage/*_coverage.json.
# Output: data/6_robustness/coverage_by_file.csv, coverage_by_component.csv.
# Run from the project root: python3 scripts/6_robustness/5_coverage.py
import json, sys
from pathlib import Path
import pandas as pd

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
OUT = ROOT / "data/6_robustness/coverage_by_component.csv"
FILE_OUT = ROOT / "data/6_robustness/coverage_by_file.csv"
for o in (OUT, FILE_OUT):
    if o.exists():
        sys.exit(f"Refusing to overwrite {o}")
REPOS = ["openai/openai-agents-python", "langchain-ai/langgraph", "huggingface/smolagents",
         "pydantic/pydantic-ai", "agno-agi/agno"]

files = pd.read_csv(ROOT / "data/6_robustness/size_complexity_by_file.csv")
files = files[(files.status != "deleted") & files.repo.isin(REPOS)]
rows = []
for repo in REPOS:
    p = ROOT / "data/6_robustness/coverage" / f"{repo.replace('/', '__')}_coverage.json"
    if not p.exists():
        print("no coverage report for", repo); continue
    cov = json.load(open(p))["files"]
    def find(path):
        for k, v in cov.items():
            if path.endswith(k) or k.endswith(path):
                return v["summary"]
        return None
    # coverage exists only at the Nov 2026 snapshot, so fix-touched files from both periods are pooled
    for (comp, path), _ in files[files.repo == repo].groupby(["component", "path"]):
        s = find(path)
        rows.append(dict(repo=repo, component=comp, path=path, at_snapshot=s is not None,
                         statements=s["num_statements"] if s else None, covered=s["covered_lines"] if s else None))
d = pd.DataFrame(rows)
d.to_csv(FILE_OUT, index=False)
live = d[d.at_snapshot]
g = live.groupby("component").agg(files=("path", "nunique"), statements=("statements", "sum"), covered=("covered", "sum"))
g["Line coverage %"] = (100 * g.covered / g.statements).round(1)
g = g.reset_index().sort_values("Line coverage %")
g.to_csv(OUT, index=False)
print(g.to_string(index=False))
print("files matched:", int(d.at_snapshot.sum()), "of", len(d), "| per repo:", d[d.at_snapshot].groupby("repo").size().to_dict())
tot = 100 * live.covered.sum() / live.statements.sum()
print(f"overall line coverage of fix-touched files: {tot:.1f}%")
