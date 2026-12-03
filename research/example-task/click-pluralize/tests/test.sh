#!/bin/bash
# Verifier: runs in a fresh copy of the agent image; agent's /app/src arrives as an artifact.
set -uo pipefail
mkdir -p /logs/verifier
cd /app

# 1. Restore pristine repo tests (agent cannot tamper with them; artifacts only cover /app/src).
git checkout -q HEAD -- tests

# 2. FAIL_TO_PASS: hidden feature tests.
cp /tests/test_pluralize.py tests/test_pluralize.py
python -m pytest -q -rA -p no:cacheprovider tests/test_pluralize.py 2>&1 | tee /logs/verifier/f2p.log
F2P=${PIPESTATUS[0]}

# 3. PASS_TO_PASS: existing regression suite for touched module(s).
python -m pytest -q -rA -p no:cacheprovider tests/test_utils.py tests/test_basic.py 2>&1 | tee /logs/verifier/p2p.log
P2P=${PIPESTATUS[0]}

# 4. Binary reward + per-component detail.
if [ "$F2P" -eq 0 ] && [ "$P2P" -eq 0 ]; then R=1; else R=0; fi
echo "$R" > /logs/verifier/reward.txt
printf '{"f2p_exit": %d, "p2p_exit": %d, "reward": %d}\n' "$F2P" "$P2P" "$R" > /logs/verifier/details.json
exit 0
