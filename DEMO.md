# Demo video script (about 5 minutes)

Record the screen with OBS or the Xbox Game Bar (Win+Alt+R). Upload to YouTube as **Unlisted** (not Private: judges
must be able to open the link without signing in). Speak slowly; it is fine to cut and join takes.

## Before you press record (about 20 minutes)

1. Start Docker Desktop and wait until it says "running".
2. Make a separate clone for the live part, so the submitted `tasks/` and `evidence/` stay untouched:
   ```bash
   git clone https://github.com/bhaveshmadisetty/ClauseForge demo-run && cd demo-run
   pip install -r requirements.txt
   export PYTHONPATH=factory PYTHONIOENCODING=utf-8 MSYS_NO_PATHCONV=1
   ```
3. Warm the Docker cache by running these once (they are used on camera):
   ```bash
   python -m tf grade tasks/completion-unique-values evidence/_cells/shell-completion/amend1_previous_reference.patch --label previous-reference
   python -m tf grade tasks/byte-size-param-type evidence/byte-size-param-type/blind_solution_haiku.patch --label haiku
   ```
4. Start the live generation now, because it takes 3–8 minutes. You will show its log later:
   ```bash
   python -m tf generate --cells multi-value --variant 2 --jobs 1 2>&1 | tee live_generation.log
   ```
5. Have three things open: this terminal, the GitHub repo in a browser (README and REPORT.md), and the deck.

## Recording

### 1. Ask for a prediction (0:00–0:40)
**Screen:** `tasks/completion-unique-values/instruction.md`, scrolled to R2.

**Say:** "This is one of the tasks our factory generated for pallets/click. A user typed `--tag red` and is now
completing the next `--tag`. The option is declared with `expose_value=False`, which only hides the value from the
command's callback. Should completion offer `red` again? The rule says no."

### 2. Show the shared miss (0:40–1:30)
**Screen:** run
```bash
python -m tf grade tasks/completion-unique-values evidence/_cells/shell-completion/amend1_previous_reference.patch --label previous-reference
```
Then open REPORT.md at "Blind patches written before an amendment".

**Say:** "Our first reference offered `red` again. It passed every one of our gates and earned 1.0 from Harbor. An
outside reviewer found the case. Graded against the amended tests, the old reference passes 24 of 27. So did both
independent blind solvers, Opus and Haiku, which had never seen the reference: three authors made the same mistake.
We fed the finding back into the factory with `tf amend`. The generator fixed its own task, every gate re-ran, and a
new gate, G9, now requires the old reference to fail. On the clarified instruction, both solvers pass 27 of 27."

### 3. Follow one generated requirement through the factory (1:30–3:00)
**Screen:** `factory/taxonomy.yaml` (the `multi-value` cell), then `live_generation.log`, then the new task folder
under `tasks/`.

**Say:** "The input is a taxonomy cell, here 'multi-value'. Because this is a second sample, the prompt lists every
existing task and asks for a different rule, not a renamed copy." Show the log lines: generate, validate with gates
G0–G7, Harbor nop and oracle. Then open the new task:
- `instruction.md`: point at one clause, say R2.
- the test file: show a `test_r2_...` test for that clause.
- `solution/solution.patch`: show the code that implements it.
- `task.toml`: point at `base_commit`.

Then run the organisers' commands:
```bash
harbor run -p tasks/<new-slug> -a nop    -k 1 -o jobs/demo-nop    --no-delete -y
harbor run -p tasks/<new-slug> -a oracle -k 1 -o jobs/demo-oracle --no-delete -y
```
**Say:** "No change scores 0, the reference scores 1." If the generation was rejected, show the gate finding instead
and say: "The factory refused to ship it; here is why."

### 4. What an evaluator learns (3:00–4:00)
**Screen:** slide 6 of the deck ("What the benchmark found"), then run
```bash
python -m tf grade tasks/byte-size-param-type evidence/byte-size-param-type/blind_solution_haiku.patch --label haiku
```
**Say:** "The smaller solver lost credit in two different ways. On subcommand dispatch, it crashes when no command
matches: 19 of 21 feature tests, so investigate the feature code. On ByteSize, it passed all 24 feature tests and
still scored zero, because a top-level import broke one of click's existing tests, so investigate backward
compatibility. Each result points an engineer to a different place." Then show the "Targeted follow-up" table in
REPORT.md and say: "We re-ran both solvers three more times on those tasks. The import regression came back once
more, two in four attempts, but the crash didn't, one in four. Opus got all twelve. So a single run can mislead:
these are tendencies, and you need repeats before ranking agents."

### 5. How we look for defects, and its limit (4:00–4:40)
**Screen:** REPORT.md, "Independent behaviour audit".

**Say:** "We also had a fresh session predict 52 outcomes from the instructions alone, recorded before anything ran.
All 52 agree with our references. But when we ran those predictions against the three old, known-wrong references,
they flagged none of them. So we report the audit honestly: an auditor from the same model family shares the
generator's blind spots. All three real defects were found by outside reviewers."

### 6. Close (4:40–5:00)
**Screen:** README results table, then the repo URL.

**Say:** "ClauseForge generated 9 Harbor tasks for click, each pinned to a commit and checked by execution, with
every finding and fix on the record. Use it to test whether an agent can add a feature without breaking anything.
To rank strong agents, it needs a harder difficulty tier, which is our next step. The code and all the evidence are at
github.com/bhaveshmadisetty/ClauseForge."
