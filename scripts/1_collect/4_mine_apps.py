# Step 1.4: clone each application of the original study at its June 2025 commit, extract its test functions, delete the clone.
# Commits come from data/1_collect/app_commits.csv when it exists.
# Input: original_study/final_application_repo_list.csv. Output: tests.db (app tests), data/1_collect/app_counts.csv.
# Run from the project root: python3 scripts/1_collect/4_mine_apps.py
import ast
import csv
import hashlib
import shutil
import sqlite3
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TMP = ROOT / "repos_apps_tmp"
PINNED = ROOT / "data/1_collect/app_commits.csv"   # exact commits we used (step 1.9)
pinned = {r["repo"]: r["commit_jun2025"] for r in csv.DictReader(open(PINNED)) if r["commit_jun2025"]} if PINNED.exists() else {}
SNAPSHOT = "2025-06-14T23:59:59Z"
TMP.mkdir(exist_ok=True)

def git(*args, cwd=None):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True).stdout.strip()

def extract(repo_dir):
    found = []
    files = [f for f in repo_dir.rglob("test_*.py")
             if ".git" not in f.parts and "site-packages" not in f.parts and f.is_file()]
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
                sha = hashlib.sha256(source.encode()).hexdigest()
                found.append((str(f.relative_to(repo_dir)), node.name, source, sha))
    return len(files), found

def process(repo):
    folder = TMP / repo.replace("/", "__")
    try:
        r = subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout",
                            f"https://github.com/{repo}.git", str(folder)],
                           capture_output=True, text=True, timeout=600,
                           env={"GIT_TERMINAL_PROMPT": "0", "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin"})
        if r.returncode != 0:
            return repo, "unavailable", 0, []
        commit = pinned.get(repo) or git("rev-list", "-1", f"--before={SNAPSHOT}", "HEAD", cwd=folder)
        if not commit:
            return repo, "no commit before snapshot", 0, []
        git("checkout", "-q", "--detach", commit, cwd=folder)
        n_files, tests = extract(folder)
        return repo, "ok", n_files, tests
    except Exception as e:
        return repo, f"error: {type(e).__name__}", 0, []
    finally:
        shutil.rmtree(folder, ignore_errors=True)

apps = [r["user_repo_name"] for r in csv.DictReader(open(ROOT / "original_study/final_application_repo_list.csv"))]
mapping = {}
for r in csv.DictReader(open(ROOT / "original_study/all_mined_framework_application_mapping.csv")):
    mapping.setdefault(r["user_repo_name"], set()).add(r["framework_name"])

con = sqlite3.connect(ROOT / "data/1_collect/tests.db")
fw_hashes = {}
for repo, sha in con.execute("SELECT repo, sha256 FROM tests"):
    fw_hashes.setdefault(repo, set()).add(sha)

con.execute("DROP TABLE IF EXISTS app_tests")
con.execute("CREATE TABLE app_tests (id INTEGER PRIMARY KEY, repo TEXT, file TEXT, name TEXT, "
            "source TEXT, sha256 TEXT, duplicate INTEGER)")

print(f"Mining {len(apps)} agentic applications at snapshot {SNAPSHOT[:10]}\n")
summary = []
done = 0
with ThreadPoolExecutor(6) as ex:
    for repo, status, n_files, tests in ex.map(process, apps):
        done += 1
        dup = 0
        for file, name, source, sha in tests:
            is_dup = any(sha in fw_hashes.get(fw, ()) for fw in mapping.get(repo, ()))
            dup += is_dup
            con.execute("INSERT INTO app_tests (repo, file, name, source, sha256, duplicate) VALUES (?,?,?,?,?,?)",
                        (repo, file, name, source, sha, int(is_dup)))
        con.commit()
        summary.append((repo, status, n_files, len(tests), dup))
        print(f"[{done:3}/{len(apps)}] {repo:50} {status:12} {len(tests):6} tests  {dup:4} dup")

with open(ROOT / "data/1_collect/app_counts.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["repo", "status", "test_files", "test_functions", "duplicates"])
    w.writerows(summary)

ok = sum(1 for s in summary if s[1] == "ok")
total = sum(s[3] for s in summary)
dups = sum(s[4] for s in summary)
print(f"\nRepos mined: {ok}/{len(apps)}")
print(f"Test functions: {total}, duplicates removed: {dups}, unique: {total - dups}")
print("Paper: 439 apps, 110,891 unique test functions")
shutil.rmtree(TMP, ignore_errors=True)