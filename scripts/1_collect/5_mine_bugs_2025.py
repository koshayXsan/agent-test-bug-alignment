# Step 1.5: mine candidate bug-fix commits up to the June 2025 snapshot (14 June 2025).
# Input: repos/. Output: tests.db table bugs.
# Run from the project root: python3 scripts/1_collect/5_mine_bugs_2025.py
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "repos"
SNAPSHOT = "2025-06-14T23:59:59Z"
con = sqlite3.connect(ROOT / "data/1_collect/tests.db")

con.execute("DROP TABLE IF EXISTS bugs")
con.execute("CREATE TABLE bugs (id INTEGER PRIMARY KEY, repo TEXT, sha TEXT, date TEXT, "
            "message TEXT, files TEXT, has_test INTEGER)")

total = 0
with_test = 0
for repo_dir in sorted(REPOS.iterdir()):
    if not repo_dir.is_dir():
        continue
    repo = repo_dir.name.replace("__", "/", 1)
    out = subprocess.run(
        ["git", "log", "HEAD", f"--before={SNAPSHOT}", "--no-merges", "-i",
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
        con.execute("INSERT INTO bugs (repo, sha, date, message, files, has_test) VALUES (?,?,?,?,?,?)",
                    (repo, sha, date, msg, "\n".join(code), has_test))
        count += 1
        with_test += has_test
    total += count
    print(f"{repo:40} {count:6} bug-fix commits")

con.commit()
print(f"\nTOTAL: {total} bug-fix commits")
print(f"Fixes that also changed a test: {with_test} ({100 * with_test / total:.1f}%)")