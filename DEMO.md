# Demo video script (~5 min)

Record your screen with OBS or the Xbox Game Bar (Win+Alt+R) and upload it to YouTube as *Unlisted*
(not Private: judges must be able to open the link without signing in).

**Before recording:**
* Start Docker Desktop.
* Do the live generation in a **separate clone**, so the committed `tasks/` and `evidence/` stay untouched:
  ```bash
  git clone https://github.com/bhaveshmadisetty/ClauseForge demo-run && cd demo-run
  pip install -r requirements.txt
  export PYTHONPATH=factory PYTHONIOENCODING=utf-8 MSYS_NO_PATHCONV=1
  ```
* Pre-run step 1's two `grade` commands once, so the Docker images are cached and the video doesn't stall.
* Have three things open: the terminal, the GitHub repo in a browser tab, and the deck.

1. **(40 s) Predict the result: the moment to remember.** Show R3 in
   `tasks/byte-size-param-type/instruction.md`: "the size must be exactly a whole number of bytes … however many
   digits". Ask: *"Is `1.00000000000000000000000000001B` a whole number of bytes?"* (No.)
   Then say: "Our first reference said yes, and it passed all our gates and Harbor's oracle check."
   ```bash
   python -m tf grade tasks/byte-size-param-type evidence/_cells/param-type-rules/amend1_previous_reference.patch --label previous-reference
   python -m tf grade tasks/byte-size-param-type evidence/byte-size-param-type/blind_solution.patch --label blind
   ```
   The old reference now scores 0.92 and fails the two precision tests. The blind solver's exact-integer patch
   scores 1.0. Say: "A reviewer found it. The factory fixed it, and a new gate proves the tests now catch it."
2. **(20 s) Problem.** Show the README's top diagram. Say: "AI coding benchmarks need fresh, valid feature
   tasks. ClauseForge generates them for pallets/click and proves each one valid by running code."
3. **(25 s) Inputs.** Show `factory/repos/click/adapter.yaml` (pinned commit 8.3.3, full 40-char SHA) and
   `factory/taxonomy.yaml` (8 behaviour dimensions). Say: "Only the adapter is repo-specific; the taxonomy
   drives the variation."
4. **(60 s) Run the pipeline live on one cell:**
   ```bash
   python -m tf generate --cells multi-value --jobs 1
   ```
   Explain the log lines: generate → validate (gates G0–G7) → repair if needed → Harbor nop/oracle (G8).
   Generation takes about 3–8 min, so speed up that stretch in editing. If the new task gets
   rejected on camera, keep it: rejection shows the gates working.
5. **(30 s) Inspect a package.** In `tasks/byte-size-param-type/`, show:
   - `instruction.md`: clauses R1..Rn
   - `tests/test_feature_*.py`: tests named `test_r3_…`
   - `task.toml`: `base_commit` and `post_batch_amendments = 1`
   - `tests/fail_to_pass.json`
6. **(30 s) Harbor proof**, using the organisers' exact commands:
   ```bash
   harbor run -p tasks/byte-size-param-type -a nop    -k 1 -o jobs/demo-nop    --no-delete -y
   harbor run -p tasks/byte-size-param-type -a oracle -k 1 -o jobs/demo-oracle --no-delete -y
   ```
   Show reward 0.0 for nop and 1.0 for oracle.
7. **(45 s) Evidence.** Open REPORT.md and walk through:
   - the accepted tasks table. Call the 55/55 "near-misses the generator wrote", not proof of correctness.
   - the amendment section and G9
   - the blind solve table with both solvers
   - the gate self-test, 18/18
8. **(20 s) Limitations and close.** Say: "Both blind solvers solved nearly everything, so these specs are
   complete, but this batch won't rank strong agents. Use it as a feature-development smoke test. The next step
   is a calibrated difficulty axis." End on the repo URL.
