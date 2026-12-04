#!/bin/bash
# Fast pre-Harbor gates, run inside the task's base image. /w is mounted read-write:
#   /w/solution.patch  /w/<TEST_FILE>  /w/mutants/*.patch  /w/tf_results.py   -> results in /w/out/
# Usage: validate_in_container.sh <TEST_FILE> <REPEATS> [EXTRA_PATCHES_DIR]
set -uo pipefail
TF=$1; REPEATS=${2:-3}; XDIR=${3:-}
cd /app
mkdir -p /w/out
export PYTHONPATH=/w
run() { # $1 = out name, rest = pytest targets
  local name=$1; shift
  TF_RESULTS=/w/out/$name.json python -m pytest -p tf_results -q -p no:cacheprovider "$@" > /w/out/$name.log 2>&1
  echo "$name exit=$?"
}
reset() { git checkout -q HEAD -- . && git clean -fdq; }

# 1. Unmodified repo: feature tests must fail; record full suite outcome.
reset; cp /w/$TF tests/$TF
run base_feature tests/$TF
rm tests/$TF; run base_full tests

# 2. Reference: patch must apply; full suite + feature tests, feature tests repeated for flakiness.
reset
if git apply --whitespace=nowarn /w/solution.patch 2>/w/out/apply.err; then
  echo "apply ok"; cp /w/$TF tests/$TF
  run ref_full tests
  for i in $(seq 2 "$REPEATS"); do run ref_feature_$i tests/$TF; done
else
  echo "apply FAILED"; cat /w/out/apply.err
fi

# 3. Near-miss mutants (each is a complete patch vs base): feature tests must catch each one.
for m in /w/mutants/*.patch; do
  [ -e "$m" ] || continue
  id=$(basename "$m" .patch); reset
  if git apply --whitespace=nowarn "$m" 2>/w/out/mut_$id.err; then
    cp /w/$TF tests/$TF; run mut_$id tests/$TF
  else echo "mut_$id apply FAILED"; fi
done

# 4. Optional: other tasks' reference patches vs THIS task's tests (cross-kill matrix).
if [ -n "$XDIR" ] && [ -d "$XDIR" ]; then
  for x in "$XDIR"/*.patch; do
    id=$(basename "$x" .patch); reset
    if git apply --whitespace=nowarn "$x" 2>/dev/null; then
      cp /w/$TF tests/$TF; run x_$id tests/$TF
    fi
  done
fi
reset
