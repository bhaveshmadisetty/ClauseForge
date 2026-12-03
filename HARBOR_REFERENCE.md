# Harbor Task Interface: Reference

Harbor (https://www.harborframework.com/, docs: https://docs.harborframework.com/, full index: https://docs.harborframework.com/llms.txt) is the **task interface** the organisers named for Track 1. The deck template also mentions "pytest or Harbor framework". This reference was compiled from the docs on 2026-11-23. Every docs page also has a `.md` URL.

## 1. Task layout
```
my-task/
├── instruction.md        # REQUIRED: the requirement given to the agent (as a string, not a file in the container)
├── task.toml             # REQUIRED: config + metadata
├── environment/          # Dockerfile (or docker-compose.yaml). Can be omitted if [environment].docker_image is set
│   └── Dockerfile
├── solution/
│   └── solve.sh          # reference solution, run by the "oracle" agent (copied to /solution)
└── tests/
    ├── test.sh           # REQUIRED verifier entrypoint. MUST write /logs/verifier/reward.txt (or reward.json)
    └── test_*.py         # e.g. pytest files
```
- `instruction.md`: use absolute paths. Leading HTML comments are stripped, so canary strings can go there. An empty file fails lint.
- `.harborignore` (gitignore syntax) is allowed only inside `tests/` or `solution/`.
- Container paths: `/logs/verifier/` (reward), `/logs/agent/`, `/solution/`, `/tests/`. `/logs/` is synced back to the host.
- Multi-step tasks are possible (`steps/step-N/...`), but we probably won't need them.

## 2. `task.toml` (schema_version 1.4)
```toml
schema_version = "1.4"
source = "https://github.com/<org>/<repo>@<commit-sha>"   # provenance string
artifacts = ["/app"]            # top-level, before any [section]; snapshotted after agent, before verify

[task]
name = "team/repo-feature-001"
authors = [{ name = "...", email = "..." }]
description = "..."
keywords = ["feature", "python"]

[metadata]                      # free-form; put our own fields here
category = "feature"
difficulty_explanation = "..."
base_commit = "<sha>"           # our convention for pinning the starting repo version

[verifier]
timeout_sec = 600.0
environment_mode = "shared"     # verifier runs in the agent's container (simplest for SWE-style tasks)

[agent]
timeout_sec = 1800.0

[solution]
env = {}

[environment]
build_timeout_sec = 600.0
cpus = 1
memory_mb = 2048
network_mode = "public"         # or "no-network" / "allowlist" + allowed_hosts
```
Other fields:
- `[environment]`: `docker_image`, `os`, `gpus`, `storage_mb`, `workdir`, `env` (`${VAR:-default}`), `[environment.healthcheck]`, `[[environment.mcp_servers]]`.
- `[verifier.environment]`: has the same schema and implies a separate verifier.

**Separate verifier is the new default for scaffolded tasks.** It doesn't see the agent's file changes unless they are listed in `artifacts`. For SWE-style tasks, set `environment_mode = "shared"` or list the repo directory in `artifacts`.

## 3. Verification / reward
- `tests/test.sh` runs after the agent and **must** write `/logs/verifier/reward.txt`, normally holding `1` or `0`.
- Alternatively it can write `reward.json`, an object of labelled numeric metrics. `reward.json` wins if both exist.
- Reward files are deleted before verification starts, so the agent can't fake them.

```bash
#!/bin/bash
cd /app
if pytest /tests/test_feature.py /tests/test_regression.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
```
- Pin dependencies and install them in the Dockerfile, not at test time. Lint flags `verifier-runtime-install`, `verifier-network-download` and `unpinned-python-dependency`.
- `harbor-rewardkit` supports multi-criteria and LLM-judge verifiers.

## 4. Running
| Purpose | Command |
|---|---|
| Install | `uv tool install harbor` or `pip install harbor` (needs Docker) |
| Scaffold a task | `harbor task init <org>/<name>` (pre-fill with `--metadata-template tpl.toml`) |
| **Oracle run** (reference solution must score 1) | `harbor run -p <task-or-dir> -a oracle` (`chmod +x solution/solve.sh` first) |
| Run a real agent | `harbor run -p <dir> -a claude-code -m anthropic/<model>` |
| Static checks | `harbor lint <task> [--json] [--extend-select ALL]` |
| Rubric-based quality check by an agent | `harbor check <task> --rubric <rubric>` (default rubric: 11 points, Terminal-Bench style) |
| View results | `harbor view ./jobs` |
| Debug env | `harbor task start-env -p <task> -e docker -a -i` |

Useful `harbor run` flags:
- `-n` sets concurrency, `-k` attempts and `-r` retries.
- `-l` limits how many tasks run. `-i`/`-x` include or exclude tasks by glob.
- `-o` sets the jobs output dir.
- `--ae KEY=VAL` passes agent env vars (e.g. selecting among multiple solutions).
- `--diff <old-job>` compares against an earlier job.

A plain directory of task folders already counts as a dataset.

## 5. Lint rules (on by default)
`invalid-task-config`, `unknown-config-field`, `invalid-task-files`, `unused-harborignore`, `shared-verifier`, `overlapping-artifacts`, `artifact-log-overlap`, `unpinned-python-dependency`, `verifier-runtime-install`, `verifier-network-download`, `agent-image-test-leak` (no copying of tests/solution into the agent image).

`shared-verifier` is on by default, so if we use `environment_mode = "shared"` we either accept the warning or configure it under `[metadata.harbor.lint]`. Opt-in rules: `root-agent`, `unpinned-image`.

## 6. Mapping our validation matrix onto Harbor
| Check | How to do it in Harbor |
|---|---|
| Original repo passes existing tests (pass→pass baseline) | Build the env at `base_commit` and run the regression tests. Must be green |
| Feature tests **fail** without the solution | `harbor run -a nop` (or an empty-agent run): reward must be **0** |
| Reference solution passes feature + regression tests | `harbor run -a oracle`: reward must be **1** |
| Broken/partial solutions are caught | Mutate or revert parts of `solve.sh` and run again: reward must be 0 |
| Static quality | `harbor lint` clean + `harbor check` rubric |

## 7. Gaps (not in the docs; decide ourselves)
- **Pinning the repo version:** no built-in field exists. Use `git checkout <sha>` in `environment/Dockerfile`, plus `source` and `[metadata].base_commit`.
- **SWE-bench adapters:** not documented. Check the `adapters/` directory in the GitHub repo.
- Example tasks: https://github.com/harbor-framework/harbor/tree/main/examples/tasks
- Not yet read: separate-verifier, artifacts, network-policies and rewardkit pages.
