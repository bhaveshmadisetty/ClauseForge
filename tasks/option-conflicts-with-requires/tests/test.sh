#!/bin/bash
# Harbor verifier. Runs in a FRESH copy of the task image (environment_mode = "separate");
# only the agent's /app/src is carried over as an artifact, so tests cannot be tampered with.
set -uo pipefail
mkdir -p /logs/verifier
cd /app
# Pristine repo tests; drop anything else under tests/.
git checkout -q HEAD -- tests && git clean -fdq tests
cp /tests/test_feature_option_interaction.py tests/test_feature_option_interaction.py
TF_RESULTS=/logs/verifier/results.json PYTHONPATH=/tests \
  python -m pytest -p tf_results -q -p no:cacheprovider tests > /logs/verifier/pytest.log 2>&1
tail -5 /logs/verifier/pytest.log
python /tests/grade.py /logs/verifier/results.json /tests/fail_to_pass.json /tests/pass_to_pass.json /logs/verifier
exit 0
