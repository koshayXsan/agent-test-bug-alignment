# Step 6.2: size (SLOC) and cyclomatic complexity of the code files changed by each verified fix.
# Input: data/3_label/severity_*.csv (list of verified fixes), repos/ (git show).
# Output: data/6_robustness/size_complexity_by_file.csv.
# Run from the project root: python3 scripts/6_robustness/2_size_complexity.py
import ast, io, subprocess, sys, tokenize
from pathlib import Path
import pandas as pd

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
OUT = ROOT / "data/6_robustness/size_complexity_by_file.csv"
if OUT.exists():
    sys.exit(f"Refusing to overwrite {OUT}")

def cc(tree):
    n = 1
    for node in ast.walk(tree):
        if isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.IfExp, ast.ExceptHandler)):
            n += 1
        elif isinstance(node, ast.BoolOp):
            n += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            n += 1 + len(node.ifs)
        elif hasattr(ast, "match_case") and isinstance(node, ast.match_case):
            n += 1
    return n

def cc_tokens(text):
    """Fallback when the file does not parse under this Python (newer syntax or a code
    template): 1 + count of the same decision keywords, read from the token stream."""
    kw = {"if", "elif", "for", "while", "except", "and", "or", "case"}
    n = 1
    try:
        for t in tokenize.generate_tokens(io.StringIO(text).readline):
            if t.type == tokenize.NAME and t.string in kw:
                n += 1
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return None
    return n

def sloc(text):
    return sum(1 for l in text.splitlines() if l.strip() and not l.strip().startswith("#"))

rows = []
for period, f in [("baseline", "severity_2025.csv"), ("second", "severity_2026.csv")]:
    sev = pd.read_csv(ROOT / "data/3_label" / f)
    for _, b in sev.iterrows():
        repo_dir = ROOT / "repos" / b.repo.replace("/", "__", 1)
        names = subprocess.run(["git", "show", "--name-only", "--format=", b.sha], cwd=repo_dir,
                               capture_output=True, text=True).stdout.split()
        code = [p for p in names if p.endswith(".py") and "test" not in p.lower()]
        for p in code:
            r = subprocess.run(["git", "show", f"{b.sha}:{p}"], cwd=repo_dir, capture_output=True)
            if r.returncode != 0:       # file deleted by the fix
                rows.append(dict(period=period, bug_id=b.bug_id, repo=b.repo, sha=b.sha, component=b.component,
                                 severity=b.severity, path=p, status="deleted", sloc=0, cc=None))
                continue
            text = r.stdout.decode("utf-8", "replace")
            try:
                c, status = cc(ast.parse(text)), "ok"
            except SyntaxError:
                c, status = cc_tokens(text), "token_fallback"
            rows.append(dict(period=period, bug_id=b.bug_id, repo=b.repo, sha=b.sha, component=b.component,
                             severity=b.severity, path=p, status=status, sloc=sloc(text), cc=c))
df = pd.DataFrame(rows)
df.to_csv(OUT, index=False)
print(f"wrote {OUT}: {len(df)} file rows, {df.bug_id.nunique()} fixes")
print(df.groupby(["period", "status"]).size())
print("fixes covered per period:", df.groupby("period").bug_id.nunique().to_dict())
