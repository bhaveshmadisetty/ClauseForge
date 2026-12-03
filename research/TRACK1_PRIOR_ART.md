# Track 1 "Coding Task Factory" — Prior Art & Design Recommendation

Prepared 2026-11-23. Scope: automated generation + validation of feature-development tasks for evaluating AI coding systems, packaged in the Harbor task format, over pallets/click (Python), colinhacks/zod (TS), open-source-parsers/jsoncpp (C++).

Confidence note: links were checked via web search on 2026-11-23. Items marked **[verify]** come from search snippets or memory only, so read the primary source before citing exact numbers.

---

## 0. The supplied interface: Harbor

- **Task layout** ([docs](https://docs.harborframework.com/tasks/overview), [task-difference vs Terminal-Bench](https://harborframework.com/docs/task-difference)):
  `instruction.md`, `task.toml` (metadata, per-phase timeouts, resources), `environment/Dockerfile`, `solution/solve.sh` (reference), `tests/test.sh` (verifier). The verifier must write `/logs/verifier/reward.txt` (a scalar) or `reward.json` (multi-dimensional or labelled). Tests are copied into `/tests` only at verification time, so the agent never sees them. That gives us leakage protection for free.
- **Validation bookends:** `harbor run -p <task> --agent oracle` runs solve.sh and should give reward 1.0. The `nop` agent does nothing and should give reward 0. `harbor tasks check <task>` is an LLM-rubric quality check of the task definition. The `nop` and `tasks check` details come from third-party mirrors ([mintlify CLI mirror](https://www.mintlify.com/harbor-framework/harbor/cli/tasks), [NeMo Gym harbor tasks](https://docs.nvidia.com/nemo/gym/data/harbor-tasks)). **[verify flags with `harbor --help`]**
- **Borrow:** treat oracle=1 / nop=0 as hard gates. Use `reward.json` to report a breakdown (`f2p_pass`, `p2p_pass`, `n_tests`). Put the starting version (`base_commit` SHA plus a repo URL) in `task.toml` metadata and pin it in the Dockerfile with `git checkout <sha>`.

---

## 1. Prior art, item by item (what it does → what we borrow)

### 1.1 Benchmarks built from real history

| Work | What it does | What we borrow |
|---|---|---|
| **SWE-bench** ([site](https://www.swebench.com/SWE-bench/), [repo](https://github.com/SWE-bench/SWE-bench)) | Real GitHub issue→PR pairs. The PR's tests define FAIL_TO_PASS (F2P: must flip from fail to pass) and PASS_TO_PASS (P2P: must stay green). | The F2P/P2P contract is the lingua franca, so report exactly these two sets per task. |
| **SWE-bench Verified** ([OpenAI post](https://openai.com/index/introducing-swe-bench-verified/)) | 93 developers screened 1,699 samples. Each sample got a 0–3 severity label on (a) issue underspecified and (b) tests reject valid solutions, plus difficulty and an "other issues" field. The highest label among 3 annotators wins, and anything ≥2 is dropped. | Reuse the two rubric axes verbatim as LLM-judge criteria: **underspecification** and **over-strict tests**. Add difficulty buckets (<15 min, 15 min–1 h, 1–4 h, >4 h). |
| **"Why we no longer evaluate SWE-bench Verified"** (Feb 2026, [OpenAI](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/)) and **"Separating signal from noise"** ([OpenAI](https://openai.com/index/separating-signal-from-noise-coding-evaluations/)) | Retired Verified over contamination and residual test flaws (tests too narrow or too wide). Audited SWE-Bench Pro with a 3-stage pipeline: automated filter → Codex investigator agents with repeats → 5 human engineers. Estimated ~30% broken. Failure taxonomy: **overly strict tests, underspecified prompts, low-coverage tests, misleading prompts**. Agent and human category agreement was 74%. | Adopt these 4 failure categories as our gate names. Present our pipeline as automating the "investigator agent" stage, and say honestly that a human pass is still the gold standard. |
| **SWE-bench Multimodal** ([site](https://swebench.com/multimodal), [arXiv 2410.03859](https://arxiv.org/abs/2410.03859)) | 517 JS issues with screenshots or mockups. It shows Python-tuned pipelines generalise poorly. | Evidence for a language-adapter layer rather than a Python-only pipeline. |
| **SWE-bench Multilingual** ([site](https://swebench.com/multilingual)) | 300 tasks from 42 repos in 9 languages, harness-compatible with SWE-bench. | Same data schema across languages, which is the model for our click/zod/jsoncpp adapters. |
| **Multi-SWE-bench** ([arXiv 2504.02605](https://arxiv.org/abs/2504.02605), [HF](https://huggingface.co/datasets/ByteDance-Seed/Multi-SWE-bench)) | 1,632–2,132 instances across Java, TS, JS, Go, Rust, C and C++, curated by 68 annotators. Non-Python solve rates are much lower. | Per-language build/test recipes for C++ and TS, and the expectation that difficulty varies by language. |
| **SWE-bench-Live** ([arXiv 2505.23419](https://arxiv.org/abs/2505.23419)) | Monthly fresh issues. **RepoLaunch** is an agent that automates environment setup and test validation. | Use an agentic environment bootstrapper only if a repo build fails. Our 3 repos are simple enough to hand-write Dockerfiles. |
| **SWE-rebench** ([arXiv 2505.20411](https://arxiv.org/abs/2505.20411), [blog](https://nebius.com/blog/posts/introducing-swe-rebench)) | 4-stage automated pipeline: collect → LLM-generated install instructions → execution-verified install → LLM quality filter (clarity, complexity, test validity). Decontaminates by tagging tasks with dates and comparing against model release dates. V2 adds an ensemble of LLM judges. | (1) An LLM quality filter with a **judge ensemble**. (2) Date and provenance tagging per task. (3) Execution-verified environment as stage 1. |
| **SWE-Bench Pro** ([arXiv 2509.16941](https://arxiv.org/abs/2509.16941)) | 1,865 long-horizon tasks. Public split from GPL repos, held-out split from private repos. Humans augment requirements so tasks are resolvable. | Its "requirements + interface" augmentation: the instruction states public API signatures and behaviour but not the implementation. Also a held-out split as a contamination control. |
| **SWE-Factory** ([arXiv 2506.10954](https://arxiv.org/abs/2506.10954), [repo](https://github.com/deepsoftwareanalytics/swe-factory)) | Multi-agent environment builder. **Grades by exit code** rather than per-repo log parsers. About $0.045 per valid instance. | Exit-code grading suits us, but we still want per-test results (JUnit XML) for F2P/P2P accounting. Use its cost-per-instance figure as a benchmark for our own cost reporting. |

### 1.2 Feature-level benchmarks (closest to our track)

| Work | What it does | What we borrow |
|---|---|---|
| **FEA-Bench** ([arXiv 2503.06680](https://arxiv.org/abs/2503.06680), [repo](https://github.com/microsoft/FEA-Bench)) | 1,401 feature PRs from 83 Python repos. Selects PRs where new components are about 68% of edited lines. **Gives signatures of the new components** to the model. | Classify tasks by "new-component ratio". Decide explicitly whether to give signatures; we recommend yes, because it reduces underspecification. |
| **NoCode-bench → Doc2Feat-Bench** ([arXiv 2507.18130](https://arxiv.org/abs/2507.18130)) | **Documentation diff is the task statement.** 634 tasks in 10 projects, 114 human-verified. The best model reached about 16%. | Generate `instruction.md` as a **user-facing docs/changelog entry** (the most realistic phrasing for click/zod), not "implement function X". |
| **FeatBench** ([arXiv 2509.22237](https://arxiv.org/abs/2509.22237), [repo](https://github.com/TsinghuaISE/FeatBench)) | No code hints: pure natural-language intent. 157 tasks. Refreshed every 6 months against contamination. Checks P2P regressions explicitly and finds agents often break existing features. | A **hint-level knob** (L0 = NL only, L1 = + API signature, L2 = + file hints) as a variation axis, plus emphasis on regression (P2P) results. |
| **SWE-Dev** ([arXiv 2505.16975](https://arxiv.org/abs/2505.16975)) | Feature-driven development: 14k train and 500 test tasks. Creates tasks by **removing implemented functions** that tests depend on and writing a PRD-style description. Claude 3.7 reached 22% Pass@3 on the hard split. | The **"feature excision"** recipe: tests already exist, delete the code, generate the PRD. This gives a human-written reference implementation for free. |
| **SWE-Flow** ([arXiv 2506.09003](https://arxiv.org/abs/2506.09003)) | TDD-based synthesis. Builds a **Runtime Dependency Graph** from unit-test execution, then derives an incremental development schedule. Each step = partial codebase + tests + diff. 16k train, 2k eval. | Use runtime call-graph tracing (`coverage --contexts` / `sys.settrace`) to find which source functions a group of tests exercises. That defines a clean excision unit. |
| **FeatureBench** (ICLR 2026, [arXiv 2602.10975](https://arxiv.org/abs/2602.10975), [site](https://libercoders.github.io/FeatureBench)) | Traces from unit tests along the dependency graph to find feature-level tasks spanning multiple commits, while making sure other features still work. 200 tasks across 24 repos. Claude 4.5 Opus solves only 11%. | The most direct template for an automated feature-task pipeline. Its "other features still work" check is our P2P gate. Cite it as the SOTA baseline we extend with adequacy evidence. |
| **SWE-EVO** ([arXiv 2512.18470](https://arxiv.org/abs/2512.18470)) | Release-to-release evolution tasks, averaging 21 files and 874 tests. Agents score about 21%. | Out of scope for size, but a good "L"-size reference point. |
| **FeatureArc / CodeSpec** ([2610.37434](https://arxiv.org/abs/2610.37434), [2607.26777](https://arxiv.org/abs/2607.26777)) **[verify]** | 2026 successors: evolving features and agents extending their own code; dual executable specifications. | Idea for a stretch goal: **multi-step Harbor tasks** (`steps/step-N/`) where feature v2 extends feature v1. |

### 1.3 Synthetic task factories (training-oriented, but the generation tricks transfer)

| Work | What it does | What we borrow |
|---|---|---|
| **SWE-smith** ([arXiv 2504.21798](https://arxiv.org/abs/2504.21798), [JS port](https://www.swebench.com/post-260113-swesmith-javascript.html)) | Environment first, then synthesise many tasks inside it. Strategies: **LM Modify** (inject a bug), **LM Rewrite** (re-implement from signature + docstring only), **Procedural** (AST transforms: drop a conditional, flip an operator), **Combine** (merge validated bugs), and **PR Mirroring** (revert a historical PR on current HEAD). Yields range from 34% (PR mirror) to 97% (combine). 50k tasks. | (1) Build **one environment per repo, many tasks per environment**, which is the key to responsible resource use. (2) "LM Rewrite from signature + docstring" doubles as our **blind re-implementation check**. (3) Procedural AST mutations double as **wrong-implementation generators**. (4) **PR Mirroring = feature inversion** for historical feature PRs. |
| **SWE-Gym** ([arXiv 2412.21139](https://arxiv.org/abs/2412.21139)) | 2,438 real Python tasks with executable environments. Trains agents and **verifiers** (outcome reward models). | A trained or prompted verifier as an extra signal is not needed for us. Mainly cite it to show that executable environment plus tests is the standard unit. |
| **R2E / R2E-Gym** ([arXiv 2504.07164](https://arxiv.org/abs/2504.07164)) | SWEGEN: from commits, **generate tests and back-translate the diff into an NL issue**. 8.1k tasks. Hybrid verifiers combine execution and LLM judgement. | **Back-translation**: write the reference diff first, then have a separate LLM call (which does not see the tests) describe the behaviour change as an issue. Also hybrid execution + judge validation. |
| **SWE-Playground** ([arXiv 2512.12216](https://arxiv.org/abs/2512.12216)) | Generates projects and tasks beyond SWE-bench format and notes that SWE-bench-format training generalises poorly. | Argument that **diverse task types** (not just bug fixes) are needed, which supports our feature taxonomy. |

### 1.4 Test-adequacy and outcome-validity work

| Work / tool | What it does | What we borrow |
|---|---|---|
| **F2P / P2P** (SWE-bench) | Hard contract: F2P fail→pass, P2P pass→pass. | Gate G3. Run the **full** existing suite for P2P, not a sample. |
| **SWE-bench+** ([arXiv 2410.06992](https://arxiv.org/abs/2410.06992)) | Found about 33% of "solved" patches had **solution leakage** (the fix was in the issue text) and 25–31% passed only because of **weak tests**. Filtering cut SWE-Agent+GPT-4 from 12.5% to 4.0%. | Leakage gate (instruction must not contain reference code) and the motivation for mutation/wrong-impl gates. |
| **UTBoost** ([arXiv 2506.09289](https://arxiv.org/abs/2506.09289)) | LLM test augmentation. Flags instances where the gold patch and an agent patch **differ in behaviour** on new tests. Found 5–8% of Lite/Verified had insufficient tests, which changed 40.9% of Lite leaderboard entries. | **Differential testing**: generate extra tests, run them on reference vs. candidate implementations, and treat any divergence as a test gap to fix. |
| **PatchDiff** ([arXiv 2503.15223](https://arxiv.org/abs/2503.15223)) | Behavioural diff between gold and generated patches. 7.8% of "passing" patches fail the full developer suite. | Always run the full suite (P2P) in the verifier, not just the PR-touched tests. |
| **ABC: Agentic Benchmark Checklist** ([arXiv 2507.02825](https://arxiv.org/abs/2507.02825), NeurIPS 2025 D&B) | Separates **task validity** (success means the capability) from **outcome validity** (a positive grade means success). Flaws can over- or under-estimate performance by up to 100%. | Structure the evidence report around these two validity notions. Judges will recognise the vocabulary. |
| **SWE-Mutation** ([ACL Findings 2026](https://aclanthology.org/2026.findings-acl.1976.pdf)) **[verify title/ID]** | Agent-generated realistic mutants of SWE-bench Verified gold patches (2,636 mutants) used to assess test suites. | The exact precedent for "**plausible wrong implementations** must be killed by the tests". |
| **Meta ACH** ([arXiv 2501.12862](https://arxiv.org/abs/2501.12862)) | Mutation-guided LLM test generation, with an **LLM equivalent-mutant detector** (precision 0.95 / recall 0.96 after preprocessing). | Use an LLM equivalence check to discard surviving mutants that are semantically equivalent before computing the score. |
| **LLMs for mutation testing study** ([arXiv 2406.09843](https://arxiv.org/abs/2406.09843)) | LLM mutants are more realistic and diverse than rule-based ones, but have more non-compiling, duplicate and equivalent mutants. | Use **both**: rule-based mutants (cheap, valid) plus LLM "semantic" mutants (realistic). |
| **mutmut 3** ([docs](https://mutmut.readthedocs.io)) | Python mutation tester driven by pytest and configured in `[tool.mutmut]`. It forks one child process per mutant. | click: mutate **only the files and lines the reference diff touched** (filter mutants by diff hunks) to keep runtime to minutes. |
| **StrykerJS + vitest-runner** ([docs](https://stryker-mutator.io/docs/stryker-js/vitest-runner/)) | TS mutation testing with per-test coverage analysis; the `mutate` globs can target line ranges. | zod (uses vitest): `mutate: ["src/…/file.ts:L10-40"]` restricted to the diff. |
| **Mull** ([repo](https://github.com/mull-project/mull), [paper](https://arxiv.org/abs/1908.01540)) | LLVM-IR mutation for C/C++ via `-fpass-plugin` plus `mull-runner`. The Mull version must match the Clang/LLVM version. | jsoncpp: feasible but fiddly. Fall back to **source-level mutation** (our own regex/tree-sitter operators) if the Mull setup costs more than half a day. |
| **Diff coverage** (`coverage.py` + [diff-cover](https://github.com/Bachmann1234/diff_cover); `c8`/`vitest --coverage` for TS; `gcov`/`gcovr` for C++) | Line and branch coverage of changed lines only. | Gate G5: F2P tests must execute ≥90% of the reference's added lines. |
| **Flakiness** (repeat runs; [pytest-rerunfailures](https://github.com/pytest-dev/pytest-rerunfailures) to *detect*, not mask) | Re-running reveals non-determinism. | Run oracle ×5 and nop ×3. Any nonzero variance rejects the task. Report the number of stable runs. |

### 1.5 Requirement quality, solvability, leakage

- **LLM-as-judge rubric:** combine the SWE-bench Verified axes (underspecification 0–3, test validity 0–3) with the OpenAI failure taxonomy (strict, underspecified, low-coverage, misleading) and SWE-rebench's clarity/complexity filter. Use a **2–3 model ensemble and take the max severity**, the conservative rule Verified used. Harbor's `harbor tasks check` is a built-in baseline judge.
- **Solvability and difficulty calibration:** run k agent/model configurations (for example a cheap model ×3 seeds and a strong model ×2) and record pass@k. Tasks solved by 0/N are flagged "possibly broken" and routed to the investigator stage, the way OpenAI audited o3's 0/64 failures. Tasks solved by every configuration are flagged "too easy". Difficulty = 1 − mean pass rate, optionally fitted with a 1-parameter IRT (Rasch) model across tasks × agents.
- **Spec sufficiency, the blind-implementer test:** a **different model** that sees only `instruction.md` and the repo, never the tests, writes an implementation. If it fails tests while a judge says it satisfies the spec, the tests are over-strict or the spec is underspecified. This is the SWE-smith "LM Rewrite" idea turned into a validity check.
- **Leakage checks:** (a) the instruction contains no code lines from the reference diff (token-ngram overlap with the diff's added lines, e.g. 8-gram Jaccard close to 0, and no added identifiers beyond the declared public API); (b) tests are not visible to the agent (Harbor copies them post-hoc, and we also assert that `tests/` is not in the Docker build context); (c) the instruction does not paste test assertions verbatim, though examples are allowed if a judge marks them illustrative; (d) for excision tasks, no residual traces of the removed feature remain in docs, CHANGELOG, type stubs, `__all__`, or `.d.ts` (grep for removed identifiers).

### 1.6 Variation and diversity

- **Taxonomy-driven generation** (SWE-smith strategy mix, FEA-Bench component ratio, FeatBench hint levels): sample from explicit axes instead of free-form "give me a feature".
- **Embedding dedup:** embed instructions (any sentence-embedding model) and reject pairs with cosine >0.85 (tune by inspection). It catches wording near-duplicates but **not** behavioural ones.
- **Diff-footprint diversity:** for each reference diff, record files touched, functions touched, AST node-type histogram (tree-sitter works for all 3 languages), and added LOC. Report pairwise Jaccard on touched symbols and the entropy over taxonomy cells.
- **Behavioural diversity (our strongest evidence for "differs in behaviour, not wording"):** a **cross-kill matrix**. Apply task i's reference to task j's tests. Distinct tasks should fail each other's F2P tests.

### 1.7 Contamination mitigations

- Fresh data (SWE-bench-Live, SWE-rebench date tagging), licence fences and private repos (SWE-Bench Pro), periodic refresh (FeatBench, FeatureBench).
- Evidence that contamination is real: [OpenAI Feb 2026](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/), and "The SWE-Bench Illusion" (verbatim gold-patch reproduction, arXiv 2506.12286 **[verify]**).
- **Our situation:** click, zod and jsoncpp are heavily memorised. Excision tasks that remove a real upstream feature are **contamination-prone**, because the model may recall the real code. Synthesised novel features (not in upstream history) largely avoid this. Measure it: for each excision task, compare the agent's diff with the upstream code (edit similarity) and report it. Add a canary GUID to every task (as BIG-bench did) and tag `created_at` and `base_commit`.

---

## 2. Recommended end-to-end pipeline (a)

Principle: **"LLM proposes, execution disposes."** LLMs write proposals, specs, code and tests. Every claim is checked deterministically by running code. Judges are used only where execution cannot decide (spec clarity, equivalence).

```
            ┌────────────── per repo, once ──────────────┐
 S0 Repo    │ pin base SHA → Docker image → run full suite│  deterministic
 bootstrap  │ ×3 → baseline JUnit XML, flaky-test denylist│
            │ → coverage map + runtime call graph (S0b)   │
            └─────────────────────────────────────────────┘
                              │
 S1 Seed      Mode A "Excision": pick a cluster of tests + the source functions they
 selection    exercise (call graph, SWE-Flow/FeatureBench-style); remove code
              deterministically.                                       (deterministic)
              Mode B "Synthesis": sample a taxonomy cell (repo × feature-kind ×
              behaviour-dimension × size × hint-level) → LLM proposes a NEW feature
              grounded in repo API inventory; novelty check vs repo + upstream history.
                                                                         (LLM + det. check)
                              │
 S2 Spec      LLM writes a structured spec: user-facing doc entry + numbered requirement
              clauses R1..Rn (each testable) + public API signatures + 1–2 examples +
              explicit non-goals. Spec JSON → instruction.md renderer (hint level L0/L1/L2).
                                                                         (LLM)
                              │
 S3 Reference Mode A: the original code (human-written). Mode B: an agent writes it inside
              the container (SWE-agent-like loop, max N steps).          (LLM agent)
                              │
 S4 Tests     An LLM writes F2P tests, each tagged with clause IDs (@covers R3). Tests go
              in a NEW test file, plus optionally edits to existing tests (tracked).
              Mode A: original tests reused + augmented.                 (LLM)
                              │
 ═════════════ VALIDATION GATES (all logged to evidence.json) ═════════════
 G1 Build      image builds; reference applies cleanly on base SHA          det.
 G2 Oracle     oracle reward = 1 on ×5 runs (all F2P + all P2P pass)       det.
 G3 Nop        nop reward = 0 on ×3 runs; every F2P test fails on base, and
               fails for a *semantic* reason (AssertionError / missing attr),
               not a collection/syntax crash of the whole file             det.
 G4 Flaky      zero variance across the repeated runs                      det.
 G5 DiffCov    F2P tests execute ≥90% of reference added lines/branches    det.
 G6 Mutation   rule-based mutants on diff lines; score ≥ τ (e.g. 80%) after
               LLM-filtering equivalent survivors                          det. + LLM filter
 G7 Wrong-impl per-clause "near-miss" implementations (violate exactly Rk);
               each must be killed by ≥1 test tagged Rk → clause-sensitivity  LLM gen + det.
 G8 Blind impl a different model implements from instruction only; must pass.
               On failure → judge decides: over-strict test vs. weak model   LLM + det.
 G9 Leakage    n-gram/identifier overlap instruction↔reference; tests absent
               from image; excision residue grep                           det.
 G10 Judge     ensemble rubric: underspecified / over-strict / misleading /
               scope realism (0–3, max-of-judges, reject ≥2)              LLM
 G11 Calibrate k agent configs → pass-rate; reject 0/N unless G8 passed
               (proves solvable); tag difficulty band                     LLM agents + det.
 G12 Diversity embedding dedup + cross-kill vs sibling tasks + footprint   det.
 ═══════════════════════════════════════════════════════════════════════════
                              │
 S5 Package   emit Harbor dir: instruction.md, task.toml (base_commit, repo, taxonomy
              cell, difficulty, canary, gate results), environment/Dockerfile (FROM
              per-repo base image), solution/solve.sh (git apply ref.patch),
              tests/test.sh (apply test files → run F2P + full P2P → reward.json)
 S6 Report    per-task evidence card + aggregate dashboard
```

**Repair loop:** a gate failure routes back to the generating stage with the failure log (up to 2 retries, as SWE-smith did with yields), then the task is discarded. **Log yield per gate**, since a funnel chart is strong evidence for judges.

**Language adapters** (the generalisation story): one interface per repo:
`build()`, `run_tests(ids) → junit`, `list_tests()`, `coverage(diff) → %`, `mutate(diff) → mutants`, `apply(patch)`.
- click: pytest + junitxml, coverage.py + diff-cover, mutmut 3 (or a custom AST mutator restricted to hunks).
- zod: vitest `--reporter=junit`, `vitest --coverage` (v8), Stryker vitest-runner with line-range `mutate`.
- jsoncpp: CMake + its own test runner (`jsoncpp_test`, which has its own framework; wrap it to emit per-test pass/fail), gcovr, a custom source-level mutator (fall back from Mull).

**What is LLM vs deterministic:** LLM handles S1B proposal, S2 spec, S3B reference, S4 tests, G6 equivalence filter, G7 wrong-impl generation, G8 blind implementation, G10 judging and G11 agents. Everything that produces a **pass/fail verdict** is execution-based except G10.

**Resource use:** one base image per repo, with tasks `FROM` it. Mutation is limited to diff lines. Use a cheap model for proposal, judging and wrong-impls, and a strong model only for reference and blind implementation. Log tokens and $ per task and per accepted task.

---

## 3. Validation-evidence matrix (b)

### Per task (`evidence.json` → rendered card)

| Claim (from problem statement) | Metric | Pass criterion |
|---|---|---|
| Starting version identified | `base_commit` SHA, image digest, base suite result | baseline green (minus denylisted flaky tests) |
| Implementation satisfies requirements | oracle reward ×5; F2P n/n; **clause coverage** (every Rk has ≥1 test) | 5/5 = 1.0; 100% of clauses traced |
| Feature tests detect **missing** behaviour | nop reward ×3; per-F2P-test fail reason on base | 0.0; every F2P fails with a semantic reason |
| Feature tests detect **incorrect** behaviour | mutation score on diff (killed / non-equivalent); **near-miss kill rate per clause** | ≥ τ_mut; 100% of clause mutants killed |
| Regression protection | P2P count (full suite); **regression mutants**: deliberately break one existing behaviour adjacent to the diff and check P2P catches it | all P2P pass with ref; ≥1 adjacent regression caught |
| Tests are not over-strict | blind implementation passes (or judge-adjudicated) | pass |
| Requirements clear and achievable | judge scores (underspec / misleading / over-strict, max of ensemble); solve rate ≥1/N or blind-impl pass | all ≤1; solvable |
| No leakage | instruction↔ref n-gram overlap, identifier leak count, tests-in-image check | ≈0; 0; absent |
| Stability | variance across oracle and nop repeats | 0 |
| Difficulty | pass rate per agent config, LOC/files of reference | reported (band S/M/L) |
| Cost | tokens, $, wall-clock per stage | reported |

### Aggregate (dashboard)

- **Funnel:** candidates → each gate → accepted (yield %, top rejection reasons), split by repo and mode.
- Distributions: mutation score, diff coverage, clause-kill rate, number of F2P/P2P tests.
- **Difficulty heat-map:** tasks × agent configs, with solve-rate histograms per repo.
- **Variation:** taxonomy coverage grid (cells filled), embedding-similarity histogram, **cross-kill matrix** (a block-diagonal shape is good), footprint Jaccard.
- **Meta-validation:** seed known-bad tasks (weakened tests, a removed clause from the spec, a flaky test, leaked solution) and show that **the gates catch them**. Report a confusion matrix of the gates against injected defects. This is the strongest single piece of validity evidence.
- **Human spot-check:** manually review ~10–15 tasks, note agreement with the judges (as OpenAI did, 74%), and state it honestly.
- Contamination: for excision tasks, similarity of agent diffs to upstream code vs. synthesis tasks.

---

## 4. Variation strategy (c)

**Generation is driven by an explicit taxonomy** (cells are sampled, quotas balance them, and the cell is stored in `task.toml`):

1. **Feature kind:** new option/parameter · new validator/rule · new output/serialisation format · new error/exception behaviour · new composition/interaction between existing components · configuration/environment behaviour · new query/accessor API.
2. **Behaviour dimension:** validation rules (boundaries, ordering) · state and interaction (callbacks, chaining, precedence) · parsing/formatting · error semantics (types, messages, exit codes) · backward-compatibility constraints.
3. **Size:** S (1 file, <40 LOC) · M (2–3 files) · L (cross-module).
4. **Hint level:** L0 NL-only (FeatBench) · L1 + signatures (FEA-Bench) · L2 + file pointers.
5. **Origin:** excision (real upstream code) vs. synthesis (novel).

**Per-repo seed menus** (used as grounding examples, not fixed tasks):
- **click:** custom `ParamType` behaviours, option precedence (envvar vs. default vs. prompt), help-text formatting rules, mutually exclusive or dependent options, shell-completion behaviour, new exit-code semantics.
- **zod:** new string/number refinements with rule sets, schema combinators, error-map/message customisation, coercion rules, object key policies, discriminated-union behaviours.
- **jsoncpp:** Reader/Writer settings (comments, trailing commas, precision, key ordering), new `Value` accessors/path queries, strict-mode rules, error-reporting offsets.

**Rule-variant siblings:** for one feature family, generate 2–4 siblings that differ in **rules** (e.g. "slug: lowercase-only, max 64" vs. "slug: allow underscores, reject leading digits") or **interaction** (precedence of envvar over default vs. the reverse). The **cross-kill matrix proves they differ behaviourally**: sibling A's reference must fail sibling B's tests. That answers "behaviour, not wording" directly.

**Dedup gates:** reject when embedding cosine >0.85 **and** cross-kill shows mutual passes (i.e. behaviourally the same task), or when touched-symbol Jaccard >0.8 within the same taxonomy cell.

---

## 5. Five originality ideas (d)

1. **Requirement-clause traceability with clause mutants.** Every requirement bullet has an ID. Tests declare `@covers R3`. For each clause, an LLM writes a near-miss implementation that violates only that clause, and the evidence card shows a clause × test kill table. This turns "tests verify the requirements" into a measured fact.
2. **Cross-kill matrix as the variation metric.** Variation is proven behaviourally by running references against sibling tasks' tests, rather than asserted through embeddings. It is cheap, visual (a heat-map) and directly answers the 20% "meaningful variation" criterion.
3. **Gate meta-validation with injected defects.** Deliberately corrupt good tasks (drop a test, blur a spec clause, leak code, add a sleep-based flaky test, make a test over-strict) and report the detection rate of each gate. This validates the validator and is rare in prior work; ABC-style rigour.
4. **Blind second implementer for spec sufficiency.** An automated version of SWE-bench Verified's "tests reject valid solutions" annotation: a different model implements from the instruction alone, and any disagreement is adjudicated. It catches over-strict tests and underspecification together.
5. **Contamination-aware dual mode with a measured memorisation signal.** Ship both excision (human reference, high realism) and synthesis (novel, low contamination) tasks. Measure memorisation directly (agent diff similarity to upstream code, plus solve-rate gap between modes), so contamination is reported as a number. Tag every task with a canary GUID and its creation date.

Optional extras: multi-step Harbor tasks (feature v1 → v2 extension, following FeatureArc); a "task passport" HTML card per task; a cost-per-accepted-task leaderboard to show responsible resource use.

---

## 6. Top risks and honest limitations (e)

| Risk | Why it matters | Mitigation and honest statement |
|---|---|---|
| **Co-generated reference and tests share the same misconception** | Same-model blind spots: tests and reference agree but both are wrong relative to the spec. | Blind implementer from a different model family, judge checks of tests against the spec, human spot-check. Admit the residual risk. |
| Equivalent mutants inflate or deflate scores | Equivalence is undecidable. | LLM equivalence filter plus manual review of a sample. Report the raw and filtered scores. |
| Over-strict tests (exact error-message strings, help-text whitespace) | OpenAI's #1 broken-task class. | The spec must state exact strings when tests check them; the judge checks for this; G8 catches it. |
| Excision tasks are memorised | Upstream click/zod code is in training data. | Report the memorisation signal and favour synthesis for evaluation splits. |
| LLM-proposed features are unrealistic or out of character for the repo | Lowers "realistic" credibility. | Ground proposals in the repo's issue tracker and roadmap themes, and add a judge "maintainer plausibility" score. Acknowledge the result is plausible rather than upstream-accepted. |
| Difficulty estimates are noisy | Small N of agents and seeds. | Report confidence intervals and call them bands, not precise values. |
| C++ tooling (Mull/LLVM version match, CMake build times) | Can eat days. | Time-box it. A custom source mutator is the fallback, and jsoncpp is the stretch repo. |
| Docker on Windows / WSL2 performance; Harbor version churn | Infra risk for a solo builder. | Run on a Linux VM or cloud box early (day 1). Pin the Harbor version. |
| API cost of k-agent calibration | Budget. | Calibrate on a subset, use cheap models, and cap steps. |
| Judges ≠ humans | 74% agreement even for OpenAI. | Report agreement on our human sample. |

Limitations to state plainly: tasks are small to medium (S/M), not multi-day; the number of agents used for calibration is small; human review is a sample, not exhaustive; "realistic" is judged rather than proven by upstream acceptance.

---

## 7. Realistic 13-day solo plan (f) (Nov 23 → Dec 5/6)

| Day | Deliverable |
|---|---|
| 1 | Linux environment (VM or cloud) with Docker and Harbor installed. Run one Terminal-Bench / example task with oracle and nop. Pin base SHAs for click, zod and jsoncpp. |
| 2 | Per-repo base images, baseline suite ×3, flaky denylist. Adapter interface plus the **click adapter** (pytest junit, coverage, diff-cover). |
| 3 | Packager: spec JSON → Harbor dir (instruction, task.toml, Dockerfile, solve.sh, test.sh writing reward.json). Hand-craft **one** gold task end-to-end and run G1–G4. |
| 4 | Mode B generator for click: taxonomy sampler → proposal → spec → reference (agent loop) → clause-tagged tests. Repair loop. |
| 5 | Gates G5 (diff coverage), G9 (leakage), G10 (judge ensemble). Evidence JSON schema. |
| 6 | G6 mutation (mutmut on diff hunks + equivalence filter), G7 clause near-miss implementations. |
| 7 | **zod adapter** (vitest, c8, Stryker). Generate the first zod batch. Mode A excision for click (call-graph test clusters). |
| 8 | G8 blind implementer and G11 calibration (2–3 agent configs). Sibling generation plus the cross-kill matrix (G12). |
| 9 | jsoncpp adapter (CMake, gcovr, custom mutator), **time-boxed**; drop it if blocked. Meanwhile run a batch of ~40–60 candidates per available repo. |
| 10 | Meta-validation: inject defects into ~10 good tasks and measure gate detection. Human spot-check of 10–15 tasks. |
| 11 | Aggregate dashboard: funnel, cross-kill heat-map, taxonomy grid, difficulty, cost. Per-task evidence cards. |
| 12 | README, architecture diagram, limitations section, a one-command demo `factory run --repo click --n 5`, and the demo video. |
| 13 | Buffer: re-run everything from clean, freeze dataset, submit. |

Target: **≥20–30 accepted tasks** across ≥2 repos (3 if jsoncpp works), with a full evidence card each. Quality and evidence matter more than count.

---

## Key links

Harbor: https://docs.harborframework.com/tasks/overview · SWE-bench Verified: https://openai.com/index/introducing-swe-bench-verified/ · OpenAI Feb 2026: https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/ · Signal vs noise: https://openai.com/index/separating-signal-from-noise-coding-evaluations/ · SWE-smith: https://arxiv.org/abs/2504.21798 · R2E-Gym: https://arxiv.org/abs/2504.07164 · SWE-Gym: https://arxiv.org/abs/2412.21139 · SWE-rebench: https://arxiv.org/abs/2505.20411 · SWE-bench-Live: https://arxiv.org/abs/2505.23419 · SWE-Factory: https://arxiv.org/abs/2506.10954 · SWE-Bench Pro: https://arxiv.org/abs/2509.16941 · SWE-Dev: https://arxiv.org/abs/2505.16975 · SWE-Flow: https://arxiv.org/abs/2506.09003 · FEA-Bench: https://arxiv.org/abs/2503.06680 · NoCode/Doc2Feat: https://arxiv.org/abs/2507.18130 · FeatBench: https://arxiv.org/abs/2509.22237 · FeatureBench: https://arxiv.org/abs/2602.10975 · SWE-EVO: https://arxiv.org/abs/2512.18470 · Multi-SWE-bench: https://arxiv.org/abs/2504.02605 · SWE-bench Multimodal: https://arxiv.org/abs/2410.03859 · Multilingual: https://swebench.com/multilingual · SWE-bench+: https://arxiv.org/abs/2410.06992 · UTBoost: https://arxiv.org/abs/2506.09289 · PatchDiff: https://arxiv.org/abs/2503.15223 · ABC checklist: https://arxiv.org/abs/2507.02825 · Meta ACH: https://arxiv.org/abs/2501.12862 · LLM mutation study: https://arxiv.org/abs/2406.09843 · mutmut: https://mutmut.readthedocs.io · Stryker vitest: https://stryker-mutator.io/docs/stryker-js/vitest-runner/ · Mull: https://github.com/mull-project/mull
