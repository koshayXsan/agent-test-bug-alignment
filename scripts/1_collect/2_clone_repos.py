# Step 1.2: clone the 38 frameworks listed in data/1_collect/frameworks.txt into repos/ at their June 2025 commit.
# Commits come from data/1_collect/framework_commits.csv when it exists.
# Input: data/1_collect/frameworks.txt. Output: repos/<owner>__<name>/.
# Run from the project root: python3 scripts/1_collect/2_clone_repos.py
import csv
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOS = ROOT / "repos"
SNAPSHOT = "2025-06-14T23:59:59Z"

def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True).stdout.strip()

names = open(ROOT / "data/1_collect/frameworks.txt").read().split()
PINNED = ROOT / "data/1_collect/framework_commits.csv"   # exact commits we used (step 1.8)
pinned = {r["repo"]: r["commit_jun2025"] for r in csv.DictReader(open(PINNED))} if PINNED.exists() else {}
print(f"Cloning {len(names)} frameworks at snapshot {SNAPSHOT[:10]}\n")

for name in names:
    folder = REPOS / name.replace("/", "__")
    if not folder.exists():
        git("clone", "-q", "--filter=blob:none", "--no-checkout",
            f"https://github.com/{name}.git", str(folder))

    commit = pinned.get(name) or git("rev-list", "-1", f"--before={SNAPSHOT}", "HEAD", cwd=folder)
    if not commit:
        commit = git("rev-list", "-1", f"--before={SNAPSHOT}", "--all", cwd=folder)

    git("checkout", "-q", "--detach", commit, cwd=folder)
    date = git("log", "-1", "--format=%cs", cwd=folder)
    print(f"  {name:34} {commit[:10]}  {date}")

print("\nDone.")