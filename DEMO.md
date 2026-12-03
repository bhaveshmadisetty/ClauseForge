# Demo video script (~4–5 min)

Record your screen with OBS or the Xbox Game Bar (Win+Alt+R) and upload it to YouTube as *Unlisted*
(not Private: judges must be able to open the link without signing in).

**Before recording:**
* Start Docker Desktop.
* Do the live generation in a **separate clone**, so the committed `tasks/` and `evidence/` stay untouched:
  ```bash
  git clone https://github.com/bhaveshmadisetty/ClauseForge demo-run && cd demo-run
  ```
  Use the existing `.venv` from the main folder, or `pip install -r requirements.txt`.
* Have three things open: the terminal, the GitHub repo in a browser tab, and the deck.

1. **(20 s) Problem.** Show the README's top diagram. Say: "AI coding benchmarks need fresh, valid
   feature tasks. ClauseForge generates them for pallets/click and proves each one valid by running code."
2. **(30 s) Inputs.** Show `factory/repos/click/adapter.yaml` (pinned commit 8.3.3, full 40-char SHA) and
   `factory/taxonomy.yaml` (8 behaviour dimensions). Say: "Only the adapter is repo-specific; the taxonomy
   drives the variation."
3. **(60 s) Run the pipeline live on one cell** (inside `demo-run`):
   ```bash
   export PYTHONPATH=factory PYTHONIOENCODING=utf-8 MSYS_NO_PATHCONV=1
   python -m tf generate --cells multi-value --jobs 1
   ```
   Explain the log lines: generate → validate (gates G0–G7) → repair if needed → Harbor nop/oracle (G8).
   Generation takes about 3–8 min, so speed up that stretch in editing. If the new task gets
   rejected on camera, keep it: rejection shows the gates working.
4. **(45 s) Inspect a package.** Open `tasks/byte-size-param-type/`:
   - `instruction.md`: clauses R1..Rn
   - `tests/test_feature_*.py`: tests named `test_r1_…`, one group per clause
   - `task.toml`: `base_commit`
   - `tests/fail_to_pass.json` and `tests/pass_to_pass.json`
5. **(30 s) Harbor proof**, using the organisers' exact commands:
   ```bash
   harbor run -p tasks/byte-size-param-type -a nop    -k 1 -o jobs/demo-nop    --no-delete -y
   harbor run -p tasks/byte-size-param-type -a oracle -k 1 -o jobs/demo-oracle --no-delete -y
   ```
   Show reward 0.0 for nop and 1.0 for oracle.
6. **(45 s) Evidence.** Open REPORT.md and walk through:
   - accepted tasks table and 55/55 mutants killed
   - the gate log, including repaired attempts
   - blind solve 8/8
   - gate self-test 18/18
   - cross-kill matrix, with its caveat
7. **(20 s) Limitations and close.** Show the README Limitations section and say:
   "The specs are complete enough for an independent agent to solve all 8. That also means this batch is
   easy, so a calibrated difficulty axis is our next step." End on the repo URL.
