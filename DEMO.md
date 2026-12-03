# Demo video script (~4 min)

Record your screen with OBS or the Xbox Game Bar (Win+Alt+R) and upload it to YouTube as *unlisted*.
Use one PowerShell or Git Bash window and a browser tab open to the GitHub repo.

1. **(20 s) Problem.** Show README.md top diagram. "AI coding benchmarks need fresh, valid feature tasks.
   We built a factory that generates them for pallets/click and proves each one valid by running code."
2. **(30 s) Inputs.** Show `factory/repos/click/adapter.yaml` (pinned commit 8.3.3) and
   `factory/taxonomy.yaml` (8 behaviour dimensions). "Only these two files are repo-specific."
3. **(60 s) Run the pipeline live on one cell:**
   ```bash
   export PYTHONPATH=factory PYTHONIOENCODING=utf-8
   .venv/Scripts/python -m tf generate --cells multi-value --jobs 1
   ```
   Explain the log lines: generate → validate (gates) → repair if needed → Harbor nop/oracle.
   (Generation takes about 2–5 min. Speed up that stretch of the video in editing.)
4. **(45 s) Inspect a package.** Open `tasks/<slug>/instruction.md` (clauses R1..Rn), then the
   `tests/test_feature_*.py` names `test_r1_…`, then `task.toml` (`base_commit`), `fail_to_pass.json`.
5. **(30 s) Harbor proof.**
   ```bash
   .venv/Scripts/harbor run -p tasks/<slug> -a oracle -k 1 -o jobs/demo -y
   ```
   Show reward 1.0, then nop → 0.0.
6. **(45 s) Evidence.** Open REPORT.md: accepted tasks table, mutants killed, gate log including
   rejected/repaired attempts, cross-kill matrix, gate self-test table.
7. **(15 s) Limitations and close.** Point at the README Limitations section.
