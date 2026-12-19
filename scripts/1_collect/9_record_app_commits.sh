#!/bin/bash
# Step 1.9: record the June 2025 commit of every application (the commit step 1.4 used: last commit on the
# default branch before 14 June 2025). Needs only commit history, so it uses small tree-less clones.
# Input: data/1_collect/app_counts.csv. Output: data/1_collect/app_commits.csv (step 1.4 uses it when it exists).
# Run from the project root: bash scripts/1_collect/9_record_app_commits.sh
set -u
OUT=data/1_collect/app_commits.csv
[ -e "$OUT" ] && { echo "Stopped: $OUT already exists. Nothing written."; exit 1; }
TMP=$(mktemp -d)
lookup() {
  r=$1; d=$TMP/$(echo "$r" | tr / _)
  if ! GIT_TERMINAL_PROMPT=0 timeout 600 git clone -q --bare --filter=tree:0 "https://github.com/$r.git" "$d" 2>/dev/null; then
    echo "$r,,,not available"; return; fi
  c=$(git -C "$d" rev-list -1 --before=2025-06-14T23:59:59Z HEAD 2>/dev/null)
  if [ -z "$c" ]; then echo "$r,,,no commit before snapshot"; else echo "$r,$c,$(git -C "$d" log -1 --format=%cs "$c"),ok"; fi
  rm -rf "$d"
}
export -f lookup; export TMP
tail -n +2 data/1_collect/app_counts.csv | cut -d, -f1 | xargs -P 8 -I{} bash -c 'lookup {}' > "$TMP/results.csv"
python3 - "$TMP/results.csv" "$OUT" <<'PY'
import csv, sys
st = {r["repo"]: r["status"] for r in csv.DictReader(open("data/1_collect/app_counts.csv"))}
res = {l.split(",")[0]: l.strip().split(",") for l in open(sys.argv[1])}
with open(sys.argv[2], "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["repo", "commit_jun2025", "date_jun2025", "status_when_mined", "status_now"])
    for r in st:
        _, sha, d, s = res[r]
        w.writerow([r, sha, d, st[r], s])
print("Wrote", sys.argv[2])
PY
rm -rf "$TMP"
