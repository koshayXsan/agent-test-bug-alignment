# Step 1.7: update repos/ to their latest commits (November 2026) and extract every test function again.
# Input: repos/. Output: tests.db table tests_now.
# Warning: moves repos/ to the latest commits. Run it after steps 1.3-1.6.
# Run from the project root: python3 scripts/1_collect/7_extract_tests_2026.py
import ast
import csv
import hashlib
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "repos"
con = sqlite3.connect(ROOT / "data/1_collect/tests.db")
PINNED = ROOT / "data/1_collect/framework_commits.csv"   # exact commits we used (step 1.8)
pinned = {r["repo"]: r["commit_nov2026"] for r in csv.DictReader(open(PINNED))} if PINNED.exists() else {}

def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)

con.execute("DROP TABLE IF EXISTS tests_now")
con.execute("CREATE TABLE tests_now (id INTEGER PRIMARY KEY, repo TEXT, file TEXT, name TEXT, source TEXT, sha256 TEXT)")

for repo_dir in sorted(REPOS.iterdir()):
    if not repo_dir.is_dir():
        continue
    repo = repo_dir.name.replace("__", "/", 1)
    git("fetch", "-q", "origin", cwd=repo_dir)
    r = git("checkout", "-q", "--detach", pinned.get(repo, "origin/HEAD"), cwd=repo_dir)
    if r.returncode != 0:
        print(f"{repo:40} could not update: {r.stderr.strip()[:60]}")
        continue
    date = git("log", "-1", "--format=%cs", cwd=repo_dir).stdout.strip()

    files = [f for f in repo_dir.rglob("test_*.py") if ".git" not in f.parts and f.is_file()]
    count = 0
    for f in files:
        text = f.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(text)
        except (SyntaxError, ValueError):
            continue
        lines = text.splitlines()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
                start = min([d.lineno for d in node.decorator_list] + [node.lineno])
                source = "\n".join(lines[start - 1:node.end_lineno])
                con.execute("INSERT INTO tests_now (repo, file, name, source, sha256) VALUES (?,?,?,?,?)",
                            (repo, str(f.relative_to(repo_dir)), node.name, source,
                             hashlib.sha256(source.encode()).hexdigest()))
                count += 1
    con.commit()
    old = con.execute("SELECT COUNT(*) FROM tests WHERE repo = ?", (repo,)).fetchone()[0]
    print(f"{repo:40} {date}  June 2025: {old:6}  now: {count:6}")

total_old = con.execute("SELECT COUNT(*) FROM tests").fetchone()[0]
total_now = con.execute("SELECT COUNT(*) FROM tests_now").fetchone()[0]
print(f"\nTOTAL  June 2025: {total_old}  now: {total_now}  ({100 * (total_now - total_old) / total_old:+.1f}%)")