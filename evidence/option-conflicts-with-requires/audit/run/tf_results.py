"""pytest plugin: records the outcome of every test node id to $TF_RESULTS (JSON).

Loaded with `python -m pytest -p tf_results` and PYTHONPATH pointing at this file's dir.
A test counts as passed only if setup, call and teardown all passed.
"""
import json
import os

_outcomes = {}


def pytest_runtest_logreport(report):
    prev = _outcomes.get(report.nodeid, "passed")
    if report.outcome == "failed":
        _outcomes[report.nodeid] = "failed" if report.when == "call" else "error"
    elif report.outcome == "skipped" and prev == "passed":
        _outcomes[report.nodeid] = "skipped"
    else:
        _outcomes.setdefault(report.nodeid, prev)


def pytest_collectreport(report):
    # A module that fails to import (e.g. a missing new symbol) is a collection error.
    if report.failed:
        _outcomes[report.nodeid] = "error"


def pytest_sessionfinish(session, exitstatus):
    path = os.environ.get("TF_RESULTS")
    if path:
        with open(path, "w") as f:
            json.dump(_outcomes, f, indent=0, sort_keys=True)
