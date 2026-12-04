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
   scores 1.0. Say: "All our checks passed and a reviewer still found this. The factory fixed it, and gate G9 now
   requires the old reference to fail."
2. **(20 s) Problem.** Show the README's top diagram. Say: "AI coding benchmarks need fresh, valid feature
   tasks. ClauseForge generates them for pallets/click and ships one only after executed checks pass:
   all 9 references passed, and the tests rejected 62 near-misses the generator wrote. Those checks are strong,
   not complete, as the ByteSize case showed."
3. **(25 s) Inputs.** Show `factory/repos/click/adapter.yaml` (pinned commit 8.3.3, full 40-char SHA) and
   `factory/taxonomy.yaml` (8 behaviour dimensions). Say: "Only the adapter is repo-specific; the taxonomy
   drives the variation."
4. **(60 s) Run the pipeline live: a new sample from an existing cell** (in the `demo-run` clone):
   ```bash
   python -m tf generate --cells multi-value --variant 2 --jobs 1
   ```
   Then put its `instruction.md` beside the committed `tasks/option-unique-max-count/instruction.md` (same
   cell) and ask whether the rule is genuinely different. The committed example of this is ByteSize vs IntSet
   (`param-type-rules`).
   Explain the log lines: generate → validate (gates G0–G7) → repair if needed → Harbor nop/oracle (G8).
   Generation takes about 3–8 min, so speed up that stretch in editing. If the new task gets
   rejected on camera, keep it: rejection shows the gates working.
5. **(30 s) Inspect a package.** In `tasks/byte-size-param-type/`, show:
   - `instruction.md`: clauses R1..Rn
   - `tests/test_feature_*.py`: tests named `test_r3_…`
   - `task.toml`: `base_commit` and `post_batch_amendments = 1`
   - `tests/fail_to_pass.json`
6. **(30 s) Harbor check**, using the organisers' exact commands:
   ```bash
   harbor run -p tasks/byte-size-param-type -a nop    -k 1 -o jobs/demo-nop    --no-delete -y
   harbor run -p tasks/byte-size-param-type -a oracle -k 1 -o jobs/demo-oracle --no-delete -y
   ```
   Show reward 0.0 for nop and 1.0 for oracle.
7. **(45 s) Evidence.** Open REPORT.md and walk through:
   - the accepted tasks table. Call the 62/62 "near-misses the generator wrote", not proof of correctness.
   - the amendment section and G9
   - the blind solve table with both solvers
   - the gate self-test, 18/18
8. **(20 s) Limitations and close.** Say: "Across 18 blind attempts, every one passed all feature tests, and
   17 earned full reward. The one zero broke an existing click guarantee. So use this batch as a test of 'add a
   feature without breaking anything', not as a ranking of strong agents. A calibrated difficulty axis is next."
   End on the repo URL.
