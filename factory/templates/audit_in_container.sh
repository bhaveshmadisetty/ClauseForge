#!/bin/bash
# Run audit probes inside the task's base image. /w holds solution.patch, the probe file and tf_results.py.
# Results: /w/out/base.json (unmodified repo) and /w/out/ref.json (with the reference patch).
# Usage: audit_in_container.sh <PROBE_FILE>
set -uo pipefail
PF=$1
cd /app
mkdir -p /w/out
export PYTHONPATH=/w
run() {
  local name=$1
  cp /w/$PF tests/$PF
  TF_RESULTS=/w/out/$name.json python -m pytest -p tf_results -q -p no:cacheprovider tests/$PF > /w/out/$name.log 2>&1
  echo "$name exit=$?"
}
reset() { git checkout -q HEAD -- . && git clean -fdq; }

reset; run base
reset
if git apply --whitespace=nowarn /w/solution.patch 2>/w/out/apply.err; then run ref; else echo "apply FAILED"; fi
reset
