#!/bin/bash
# Step 6.4: run a framework's test suite with pytest-cov in chunks and save one JSON coverage report.
# Used for 5 frameworks; how each was set up is in data/6_robustness/coverage/README.md (reports are saved there).
# Usage: bash scripts/6_robustness/4_run_coverage_chunks.sh NAME REPO_DIR TESTS_DIR COV_TARGET  (REPO_DIR must have a .venv)
NAME=$1; REPO=$2; TESTS=$3; TARGET=$4
OUT=/tmp/cov/chunks_$NAME; mkdir -p $OUT
cd $REPO || exit 1
for p in $(ls -d $TESTS/*/ $TESTS/test_*.py 2>/dev/null | sed 's#/$##' | sort); do
  b=$(basename $p)
  case $b in __pycache__|assets|cassettes|json_schema_test_suite|benchmarks) continue;; esac
  [ -f $OUT/$b.done ] && continue
  COVERAGE_FILE=$OUT/.coverage.$b timeout 3600 .venv/bin/python -m pytest $p -q -p no:cacheprovider -p no:randomly \
    --continue-on-collection-errors -n 3 --timeout 300 --cov=$TARGET --cov-report= > $OUT/$b.log 2>&1
  echo "exit=$?" >> $OUT/$b.log
  touch $OUT/$b.done
done
cd $OUT && $REPO/.venv/bin/python -m coverage combine --keep $OUT/.coverage.* > combine.log 2>&1
$REPO/.venv/bin/python -m coverage json -o /tmp/cov/${NAME}_cov.json --data-file=$OUT/.coverage >> combine.log 2>&1
echo ALLDONE >> combine.log
