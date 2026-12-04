# ClauseForge — a validated feature-task factory for AI coding agents

**Team Last of Us** · Innodata × Hack2skill AI Hackathon — Track 1 (Coding Task Factory) · target repo: **pallets/click** @ `8.3.3`
(`c06d2d0a6aee6bcc50bd8257be2a4a592f4e75d0`) · task interface: **Harbor 0.25**

ClauseForge turns a repository + a *variation taxonomy* into **Harbor task packages** for feature
development. It ships a package only after executed checks pass: the reference passes every feature and
regression test, the feature tests fail without it, and they reject one deliberately wrong implementation
per clause. Those checks are strong but not complete: an external reviewer still found a precision case they
missed (see the amendment below).

```
taxonomy cell ──► generator (Claude Code, headless, edit-only sandbox at the pinned commit)
                     │  writes: reference impl · instruction.md (clauses R1..Rn) · clause-tagged tests
                     │          · one near-miss mutant per clause
                     ▼
               Docker gates (G0–G7)  ──fail──► findings + logs fed back ──► repair (≤2 rounds)
                     │ pass
                     ▼
               Harbor packager ──► `harbor run -a nop` = 0.0 and `-a oracle` = 1.0 (G8)
                     ▼
               tasks/<slug>/ + evidence/<slug>/  ──►  cross-kill matrix · gate self-test · REPORT.md
```

## Results (click 8.3.3, one batch, no manual edits, one disclosed amendment; details in [REPORT.md](REPORT.md))

| Metric | Value |
|---|---|
| Generation runs → tasks accepted | **9 → 9**: one run for each of the 8 cells, plus a second sample of `param-type-rules` (3 runs retried after incomplete generations with missing files, 4 rounds in total) |
| Harbor `nop` / `oracle` reward | **0.0 / 1.0 on all 9** |
| Requirement clauses / fail-to-pass tests | 62 clauses / 210 tests (all clauses covered) |
| Regression tests protected per task | 1,436 (full click suite) |
| Generator-written near-miss implementations caught | **62 / 62** (one per clause; *not* a completeness proof, see amendment) |
| External findings after the batch | **3** (2 wrong references, 1 ambiguous spec): all fixed by the factory; each old reference now fails the amended tests (G9; rewards 0.92 / 0.89 / 0.90) |
| Cross-kill: pairs where another task's solution passes ≥1 of a task's feature tests | 0 / 72 (shows no duplicates; see note) |
| Gate self-test: deliberate corruptions caught by the intended gate | **18 / 18** |
| Independent behaviour audit (predictions from instruction.md only, recorded before running) | 52 / 52 probes agree, 21 ambiguities noted. **Calibration: it flagged 0 of the 3 known defects**, so a clean audit is weak evidence |
| Blind solve, instruction.md only, graded by Harbor | **Opus 9 / 9**; **Haiku 7 / 9** on the current instructions. A targeted follow-up ran 3 more fresh attempts on the 2 failure tasks plus a control. Haiku's ByteSize regression recurred (2 of 4 attempts in total) but its dispatch crash did not (1 of 4); Opus failed none of its 12 attempts on those tasks |
| LLM cost (API-equivalent estimate; run on a Claude subscription, $0 out of pocket) | $8.00 generation (≈ $0.89 per accepted task) + $1.40 for the 3 amendments |

* **Sample outputs:** [`tasks/`](tasks) — every accepted package, ready for `harbor run`.
* **Validation evidence:** [`REPORT.md`](REPORT.md) (generated) and raw logs/results in [`evidence/`](evidence).

## For judges: verify the shipped tasks in ~5 minutes (no LLM, no API key)

Needs only Docker, git and Python 3.12. These are the organisers' validation commands:

```bash
pip install -r requirements.txt                 # harbor==0.25.*, pyyaml
harbor run -p tasks/byte-size-param-type -a nop    -k 1 -o jobs/nop    --no-delete -y   # expect reward 0.0
harbor run -p tasks/byte-size-param-type -a oracle -k 1 -o jobs/oracle --no-delete -y   # expect reward 1.0
```

Swap in any directory under [`tasks/`](tasks). Every package pins click `base_commit`
`c06d2d0a6aee6bcc50bd8257be2a4a592f4e75d0` in `task.toml`. We re-ran all 16 nop/oracle runs from a fresh
`git clone` of this repo before submitting. After the ByteSize amendment, we re-ran that task's runs from a fresh
clone as well.

**Manual fixes: none.** No task, test, reference patch or evidence file was edited by hand. All 4 repair rounds
were automatic (see the gate log in REPORT.md).

**Within-cell variation.** A cell can be sampled again with `tf generate --cells <cell> --variant 2`. The new
sample's prompt lists every existing task's clauses and asks for a different rule, not a renamed copy. The second
`param-type-rules` sample produced `int-set-param-type`. `click.IntSet` parses `"9,1-3,2"` into a sorted,
de-duplicated tuple, rejects descending ranges, and specifies which error wins when several apply. ByteSize, from
the same cell, is about unit scaling and exact arithmetic. The new task was accepted on the first attempt (29
feature tests, 7/7 near-misses, Harbor 0.0 / 1.0). One extra sample is evidence, not a statistic: other cells
have one sample each.

**Three post-batch amendments, disclosed.** External reviews of the accepted tasks found three problems that every
gate had missed. Each one went back into the factory with `tf amend`; the finding texts are in [`findings/`](findings).
The generator's own session fixed its task. Every gate reran, plus the new **G9**: the previously shipped reference must
now fail the amended tests. A person wrote only the finding text; no task file was edited by hand.

| Task | Finding | What changed | Old reference vs amended tests |
|---|---|---|---|
| `byte-size-param-type` | `"1.00000000000000000000000000001B"` accepted as 1 byte: `Decimal` rounds to 28 digits | exact arithmetic, R3 states it; the generator also found 33-digit integers were rounded | **0.92** (fails 2 tests) |
| `completion-unique-values` | with `expose_value=False`, already-typed values were offered again (the reference read `ctx.params`) | exclusion holds regardless of `expose_value`. The generator also made R6 explicit: values are compared after the parameter's `callback` | **0.89** (fails 3 tests) |
| `group-subcommand-abbreviations` | spec ambiguity: with `str.lower` normalisation, `START` / `start` were "ambiguous" between `Start` and `Starter` | **team decision:** a normalized exact match wins, so `START` runs `Start` and `STA` stays ambiguous; stated in R3 | **0.90** (fails 2 tests) |

Try it yourself: `python -m tf grade tasks/byte-size-param-type evidence/_cells/param-type-rules/amend1_previous_reference.patch --label previous-reference`
grades an old reference against the current task with Harbor.

## Quick start (run the factory)

Requirements: Docker (running), git, [uv](https://docs.astral.sh/uv/) (or Python 3.12), and the
[Claude Code CLI](https://docs.claude.com/en/docs/claude-code) logged in (`claude` on PATH) for generation.

```bash
uv venv .venv --python 3.12
uv pip install --python .venv -r requirements.txt        # Windows: .venv/Scripts/python.exe
export PYTHONPATH=factory PYTHONIOENCODING=utf-8

python -m tf generate --jobs 4          # every taxonomy cell -> validated Harbor task
python -m tf generate --cells multi-value,help-formatting   # selected cells
python -m tf crosskill                  # behavioural-distinctness matrix across accepted tasks
python -m tf selftest                   # corrupt good tasks on purpose; check gates catch it
python -m tf blind                      # independent agent implements each task from instruction.md only
python -m tf blind --solver haiku --model claude-haiku-5-5    # a second, smaller blind solver
python -m tf amend --cell param-type-rules --finding-file findings/byte-size-r3-precision.md   # external finding -> fix
python -m tf grade <task_dir> <patch> --label <name>          # grade any patch on a task with Harbor
python -m tf audit                     # independent predictions from instruction.md, run against each reference
python -m tf blind --solver haiku --model claude-haiku-5-5 --repeats 3 --tasks <a,b>   # repeated fresh attempts
python -m tf report                     # evidence/ -> REPORT.md
```

Verify any shipped task with Harbor directly (no LLM needed):

```bash
harbor run -p tasks/result-check-exit-code -a nop    -k 1 -o jobs/nop    -y   # reward 0.0
harbor run -p tasks/result-check-exit-code -a oracle -k 1 -o jobs/oracle -y   # reward 1.0
python -m tf harbor tasks/*                                                   # all tasks, both agents
```

`python -m tf generate --reuse` re-validates existing generations without calling the LLM.

## Task package layout (Harbor 0.25, schema 1.4)

```
tasks/<slug>/
├── task.toml              # base_commit (40-char), repository_url, license, taxonomy cell, counts, generator
├── instruction.md         # the ONLY thing the agent sees: motivation + numbered clauses R1..Rn
├── environment/Dockerfile # clones click, checks out base_commit, wipes git history, pip install -e .
├── solution/              # solution.patch (reference impl, src/ only) + solve.sh
└── tests/
    ├── test_feature_*.py  # hidden feature tests, named test_r<k>_* (clause traceability)
    ├── fail_to_pass.json  # feature tests: fail at base, pass with reference
    ├── pass_to_pass.json  # every test passing at base (full click suite, ~1436 ids)
    ├── test.sh            # verifier entry point
    ├── tf_results.py      # pytest plugin recording per-test outcomes
    └── grade.py           # reward rule (below)
```

**Reward** (as specified by the organisers): any `pass_to_pass` test failing → **0.0**; otherwise
the **fraction of `fail_to_pass` tests passing** (1.0 when all pass). The verifier runs in a *separate*
fresh container that receives only the agent's `/app/src`, so an agent cannot edit tests or the grader.
New names are imported inside each test, so a partial implementation earns partial credit.

## Validation gates

All verdicts come from executing code in Docker or Harbor. No gate uses an LLM to judge.

| Gate | Check | Why it matters |
|---|---|---|
| G0 | deliverables present; feature tests collect (≥4) | malformed generations are rejected early |
| G1 | reference patch applies at the pinned commit | package reproducible from `base_commit` |
| G2 | reference passes **every** feature test, 3 runs | correct and not flaky |
| G3 | reference passes **every** test that passed at base (full suite) | protects existing functionality |
| G4 | feature tests **fail** at base; base-passing ones are pruned from F2P | tests detect *missing* behaviour |
| G5 | every clause R*k* has ≥1 fail-to-pass `test_rk_*`; every clause appears in instruction.md | no untested requirement, no hidden requirement |
| G6 | **near-miss mutants**: one subtly wrong implementation per clause; each must fail ≥1 test | tests detect *incorrect* behaviour, not just absence |
| G7 | instruction.md quotes ≤25% of the solution's code lines | no solution leakage |
| G8 | Harbor itself: `nop` → 0.0 and `oracle` → 1.0 | conforms to the task interface end to end |
| G9 | (amendments only) each externally reported wrong implementation, e.g. the previous reference, fails ≥1 test | a reported blind spot is closed, not just patched in the reference |

Batch-level evidence:
* **Cross-kill matrix** (`tf crosskill`): task B's reference is run against task A's tests. If B's
  solution passed A's tests, the two tasks would not differ in behaviour. *Caveat:* tasks that add
  differently named APIs will almost always score 0 here, so this check rules out duplicates. It is not by
  itself proof of deep variation. The variation argument rests on the taxonomy: every task targets a different
  click subsystem *and* behaviour dimension (see the table in REPORT.md).
* **Blind solve** (`tf blind`, `--solver haiku --model claude-haiku-5-5` for a second solver): a fresh Claude
  session gets only `instruction.md` and a clean checkout, never the tests or reference, and cannot run code.
  It implements the feature, and Harbor's verifier grades the patch. This checks that the instruction alone is
  enough, and it gives a first difficulty signal. On the current instructions Opus solved 9/9 and Haiku 7/9.
  On the amended dispatch task, Haiku's patch crashes (`TypeError`) when no command matches, so 2 feature tests fail
  (reward 0.90). On ByteSize, Haiku passed all
  24 feature tests but scored 0.0, because a module-level `from fractions import Fraction` broke click's
  existing `test_light_imports`. The regression suite enforced an unwritten repo rule that the reference
  respected (it imports `Decimal` inside the function). An agent that can run the test suite would see the
  failure, so this is a weak signal.

  **Do these failures recur?** In a targeted follow-up (`tf blind --repeats 3`), each solver made 3 more fresh attempts on
  dispatch, ByteSize and one control task. The tasks were chosen *because* they had failures, so this is not a random
  sample. Opus earned full reward on all 9. Haiku hit the ByteSize import regression again once (2 of 4 attempts
  in total, both via a top-level `decimal`/`fractions` import). It did not crash on dispatch again (1 of 4 in total),
  and it solved the control task 3/3. So Haiku's misses are intermittent tendencies, not reliable separations: with
  one run per task, a single result can mislead.

  **Did the blind solvers share the generator's blind spots?** Yes, on the two tasks we checked. Before the
  completion and dispatch amendments, *both* solvers' patches, written from the original instructions, made the same
  mistake as the reference: graded against the amended tests, they score exactly what the old reference scores (0.89
  and 0.90). On the amended instructions, Opus solved both. (On ByteSize the opposite happened: Opus's original blind patch used exact integer arithmetic and passes the amended tests.) The completion and dispatch cases are direct evidence for the same-model-family
  limitation below. The old patches and their grades are kept as `blind_*_pre-amendment.*` and listed in REPORT.md.
* **Independent behaviour audit** (`tf audit`): for each task, a fresh Claude session reads only
  `instruction.md` and the repository at the base commit, never the reference, tests or mutants. It writes predictions
  as probe tests (ordinary cases and tricky interactions) and notes any input the wording leaves open. The probe file
  is hashed into the ledger before anything runs; then the probes run against the reference. Result: 52/52 agree, and
  21 ambiguous inputs are listed in REPORT.md. We then **calibrated** the audit by running its probes against the 3
  known-wrong previous references. It flagged **none** of them. An auditor from the generator's model family shares
  its blind spots, so we report the audit as a check that the reference matches a second reading of the spec, not
  as a defect detector. All three real defects were found by outside reviewers.
* **Gate self-test** (`tf selftest`): accepted tasks are deliberately corrupted (hollow tests, a weak
  suite, a wrong reference, a regression-breaking reference, a leaked solution, a deleted clause), and
  the report shows whether the intended gate rejects each one.

## Design decisions

* **Synthesis, not mining.** Features are *invented* (and grepped for absence at the base commit) instead of
  reverted from history. This avoids contamination ("the model saw the upstream PR") and the
  revert-conflict problem we measured during research (5/5 HEAD reverts conflicted).
* **Taxonomy-driven variation** ([`factory/taxonomy.yaml`](factory/taxonomy.yaml)). Each cell fixes a
  click subsystem *and* a behaviour dimension (parsing rules, cross-parameter constraints, rendering,
  command resolution, value precedence, test harness, completion, collection semantics). That forces
  tasks to differ in kind. The concrete feature is chosen by the generator, and the cross-kill matrix measures the result.
* **Clause-level traceability.** Requirements are numbered and every test is named after the clause it
  verifies, which makes "every tested behaviour is specified" and "every clause is tested" checkable by machine.
* **Near-miss mutants written with the task.** Generic mutation tools test the *code*. Clause-targeted
  mutants test whether the *tests* pin down each requirement, which is what the jury asks for
  ("feature tests detect missing **or incorrect** behaviour").
* **Generator cannot run code.** Claude Code runs headless with only Read/Edit/Write/Glob/Grep in a git
  worktree at the base commit. All execution happens in our Docker gates, and failures go back to the same
  session as structured findings plus log excerpts (repair loop, ≤2 rounds). Nothing is edited by hand.
* **Repo adapter.** Everything repo-specific lives in [`factory/repos/<repo>/`](factory/repos/click)
  (`adapter.yaml` + a Dockerfile template). Pointing the factory at zod or jsoncpp means adding an adapter
  and changing the test-runner plugin. The pipeline code itself does not change.

## Tools and models used (declared)

| Component | Tool / model |
|---|---|
| Task generation and repair | Claude Code CLI (headless `claude -p`), default model of the logged-in account; the model ids actually used are recorded per task in `task.toml` → `generator` and in `evidence/*/validation.json` |
| Blind solvers | Claude Code CLI: (1) the account default model, the same Opus 5.5 the generator sessions recorded (this first blind run predates per-result model logging); (2) `claude-haiku-5-5`, recorded in `evidence/*/blind_solve_haiku.json` |
| Sandbox / execution | Docker, `python:3.12-slim-bookworm`, pytest 8.3.3 |
| Task interface and runner | Harbor 0.25.0 (`nop`, `oracle` agents) |
| Building this pipeline | Claude Code was used as a coding assistant |

LLM cost per task is logged in `evidence/ledger.jsonl` and summarised in REPORT.md.

## Limitations (honest statement)

* The generator writes the reference, tests and mutants in one session, so it can make one consistent
  misunderstanding in all three. The blind solve (`tf blind`) partly addresses this: a fresh session saw only
  instruction.md and solved 8/8 of the first batch. We audited its transcripts (it read only files in its own worktree), and its
  patches are independent implementations (17–80% line overlap with the reference, mostly signatures and the
  error strings the spec fixes). But both blind solvers (Opus and Haiku) are the same model family as the
  generator, and on the two amended tasks they demonstrably shared its mistake (see "Did the blind solvers share
  the generator's blind spots?" above). A solver from another vendor would be a stronger check. We had no budget
  for one.
* **The tasks are not hard for a frontier agent.** On the current instructions, 16 of 18 blind attempts (Opus and
  Haiku, one run each) earned full reward, so the instructions were enough to implement from. That also means this batch is a feature-development smoke test, not a way to rank strong agents: the two
  differences (one regression, one crash) come from one run per solver per task. Difficulty needs its own taxonomy axis
  (multi-module features, larger changes, hint levels) calibrated against solve rates. That is the most important next step.
* In this batch, every repair round was triggered by G0 (a generation that stopped early without writing its
  files). No generation failed a test-level gate (G2–G6). The gates that would trigger such a repair are shown
  to fire by the gate self-test, but this batch never needed a test-level repair, so we cannot yet report how
  well the repair loop fixes one.
* **We have no automated way to find defects like the three that outside reviewers found.** Neither the gates
  nor the same-family audit caught them; the audit's calibration was 0/3. What would help: a human reviewer
  predicting outcomes before reading the code, or an auditor model from another vendor.
* **Passing every gate does not prove a task is correct.** "62/62" means the tests reject the 62 wrong
  implementations *the generator itself wrote*. External review then found problems in **3 of the 9** accepted tasks
  (two wrong references, one ambiguous spec; see the amendments above), all of which had passed every gate. For
  example, no mutant and no test tried more than 28 significant digits, or `expose_value=False`. Expect the
  unreviewed tasks to contain similar holes at a similar rate. Mutant strength is limited by the
  generator's imagination. Independent signals would help: a classical mutation tool such as mutmut on changed lines, or
  property-based tests for arithmetic clauses. Today `tf amend` closes holes once someone finds them; it does not
  find them.
* Difficulty labels come from the taxonomy and are not calibrated against agent solve rates yet.
* Only click is implemented end to end. zod and jsoncpp need their own adapter (build + test-result plugin).
* Observed incidents (both handled automatically, both logged in `evidence/ledger.jsonl`): (a) with 4 Claude
  sessions running in parallel, 3 first generation calls ended early with no files written; the repair loop
  recovered all three, and the pipeline now retries an incomplete generation explicitly. (b) One Harbor oracle
  run returned a null reward because Docker could not resolve the compose container under concurrent load (an infra error, not a
  task verdict; see `evidence/_cells/option-interaction/record_first_run.json`). The Harbor gate now
  retries null rewards up to 3 times.
* `pass_to_pass` is the whole click suite (~6 s), which is cheap for click. Larger repos would need
  test selection.
