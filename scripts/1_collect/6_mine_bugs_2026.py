# Step 1.6: mine candidate bug-fix commits from 15 June 2025 to the November 2026 snapshot.
# Input: repos/. Output: tests.db table bugs_now.
# Run from the project root: python3 scripts/1_collect/6_mine_bugs_2026.py
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "repos"
START = "2025-06-14T23:59:59Z"   # first snapshot (same date as mine_bugs_2025.py)
END = "2026-11-26T23:59:59Z"     # second snapshot (paper: 26 November 2026)
con = sqlite3.connect(ROOT / "data/1_collect/tests.db")

# Safety: never redo this table by accident (its ids would change and break the sample)
if con.execute("SELECT name FROM sqlite_master WHERE name='bugs_now'").fetchone():
    sys.exit("Stopped: table bugs_now already exists. Nothing was changed.")

con.execute("CREATE TABLE bugs_now (id INTEGER PRIMARY KEY, repo TEXT, sha TEXT, date TEXT, "
            "message TEXT, files TEXT, has_test INTEGER)")

total = 0
with_test = 0
for repo_dir in sorted(REPOS.iterdir()):
    if not repo_dir.is_dir():
        continue
    repo = repo_dir.name.replace("__", "/", 1)
    head = subprocess.run(["git", "log", "-1", "--format=%cs", "HEAD"], cwd=repo_dir,
                          capture_output=True, text=True).stdout.strip()
    out = subprocess.run(
        ["git", "log", "HEAD", f"--after={START}", f"--before={END}", "--no-merges", "-i",
         "--grep=fix", "--grep=bug", "--name-only", "--format=@@%H|%as|%s"],
        cwd=repo_dir, capture_output=True, text=True).stdout

    count = 0
    for block in out.split("@@")[1:]:
        lines = block.strip().splitlines()
        sha, date, msg = lines[0].split("|", 2)
        py = [f for f in lines[1:] if f.endswith(".py")]
        code = [f for f in py if "test" not in f.lower()]
        tests = [f for f in py if "test" in f.lower()]
        if not code:
            continue
        has_test = int(bool(tests))
        con.execute("INSERT INTO bugs_now (repo, sha, date, message, files, has_test) VALUES (?,?,?,?,?,?)",
                    (repo, sha, date, msg, "\n".join(code), has_test))
        count += 1
        with_test += has_test
    total += count
    print(f"{repo:40} HEAD {head}  {count:6} bug-fix commits")

con.commit()
print(f"\nTOTAL (after {START[:10]} up to {END[:10]}): {total} bug-fix commits")
if total:
    print(f"Fixes that also changed a test: {with_test} ({100 * with_test / total:.1f}%)")
