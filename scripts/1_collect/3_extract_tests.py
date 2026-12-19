# Step 1.3: extract every test function (June 2025 snapshot) into the SQLite database.
# Input: repos/. Output: data/1_collect/tests.db (table tests), data/1_collect/test_counts.csv.
# Warning: rebuilds the tests table; repos/ must be at the June 2025 commits.
# Run from the project root: python3 scripts/1_collect/3_extract_tests.py
import ast
import csv
import hashlib
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "repos"
DB = ROOT / "data/1_collect/tests.db"

con = sqlite3.connect(DB)
con.execute("DROP TABLE IF EXISTS tests")
con.execute("CREATE TABLE tests (id INTEGER PRIMARY KEY, repo TEXT, file TEXT, name TEXT, source TEXT, sha256 TEXT)")

summary = []
for repo_dir in sorted(REPOS.iterdir()):
    if not repo_dir.is_dir():
        continue
    repo = repo_dir.name.replace("__", "/", 1)
    files = [f for f in repo_dir.rglob("test_*.py") if ".git" not in f.parts and f.is_file()]
    count = 0
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(text)
        except SyntaxError:
            continue
        lines = text.splitlines()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                start = min([d.lineno for d in node.decorator_list] + [node.lineno])
                source = "\n".join(lines[start - 1:node.end_lineno])
                sha = hashlib.sha256(source.encode()).hexdigest()
                con.execute("INSERT INTO tests (repo, file, name, source, sha256) VALUES (?,?,?,?,?)",
                            (repo, str(f.relative_to(repo_dir)), node.name, source, sha))
                count += 1
    summary.append((repo, len(files), count))
    print(f"  {repo:34} {len(files):5} test files  {count:6} test functions")

con.commit()
total_files = sum(s[1] for s in summary)
total_funcs = sum(s[2] for s in summary)
print(f"\nTOTAL: {total_files} test files, {total_funcs} test functions")

with open(ROOT / "data/1_collect/test_counts.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["repo", "test_files", "test_functions"])
    w.writerows(summary)