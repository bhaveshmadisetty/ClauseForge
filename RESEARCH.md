# Research Summary and Recommendation (2026-11-23)

Detailed reports are in `research/`:
| File | Contents |
|---|---|
| `research/REPO_ANALYSIS.md` | Hands-on due diligence of click / zod / jsoncpp. Every suite was run in Docker on this machine |
| `research/TRACK1_PRIOR_ART.md` | SWE task-generation literature (SWE-smith, FeatureBench, SWE-Dev, R2E-Gym, SWE-rebench, …), test-adequacy methods, pipeline design, links |
| `research/TRACK2_PRIOR_ART.md` | 30+ synthetic VQA benchmarks, documented frontier-VLM weaknesses, 7 scored image families, pipeline design, links |
| `research/HARBOR_DEEP_DIVE.md` | Harbor 0.27.0 internals: adapters, agents, separate verifier, `harbor check` rubric, Windows gotchas, results format |
| `research/example-task/click-pluralize/` | **A working Harbor task on click**: oracle = 1.0, nop = 0.0, `harbor lint` clean, on this machine |

Items marked *[verify]* in the reports came from search snippets. Check them before citing in the deck.

---

## 1. Environment status (verified)
- Harbor **0.27.0** runs on this Windows machine. It's in a venv at `scratchpad/harbor/venv`, installed with `pip install harbor`. Docker Desktop must be running.
- The full test suites pass in Docker:
  - **click**: 2,628 tests in **~6 s** (warm)
  - **zod**: 8,486 tests in ~65 s, using the `nub` package manager and a build step
  - **jsoncpp**: 136 tests in ~15 s, with a compile step
- **Windows gotchas:**
  - `core.autocrlf=true` turns `.sh`/`.patch` files into CRLF and breaks them. Add `.gitattributes` (`* text=auto eol=lf`, `*.patch -text`) or clone inside containers.
  - Set `MSYS_NO_PATHCONV=1` for docker in Git Bash.
  - Set `PYTHONIOENCODING=utf-8` for Harbor output.
- click's image needs `less`, or 24 pager tests fail. Exclude the `stress` tests.

## 2. Track comparison

| Criterion (weight) | Track 1: Coding factory on **click** | Track 2: Visual factory ("LOTO-Bench" P&IDs) |
|---|---|---|
| Implementation (25%) | Harbor gives us the runner and the format. Already proven working on click | Everything is custom: renderer, question generator, eval harness. Renderer is the main risk (go/no-go on day 4) |
| Validity (25%) | Fully deterministic, from Harbor runs: oracle = 1, nop = 0, mutation testing, near-miss implementations | Very strong. Answers come from a graph solver and are re-derived from pixels, plus text-only/blank-image baselines |
| Variation (20%) | Click's rule surface (value sources, multi-value, groups, completion…) and a **cross-kill matrix** that proves behavioural difference | Question types × difficulty knobs × counterfactual twins |
| Originality (15%) | Clause-to-test traceability, near-miss implementations, gate self-tests. Strong, but the field is crowded (SWE-smith, FeatureBench) | **No existing synthetic P&ID VQA benchmark.** Safety-weighted error metric. Very novel |
| Impact (15%) | Directly what Innodata does (coding-agent eval data) | Clear safety story (lockout/tagout isolation errors injure people) |
| Extra requirement | n/a | Must **evaluate frontier models** and analyse strengths/weaknesses (~$30–80 in API calls) |
| Biggest risk | Tasks and references written by the same LLM can share mistakes; contamination (click is famous) | Renderer complexity; models may score near ceiling or floor; synthetic ≠ real drawings |
| Dependency on organisers | Low | Needs model API access for the evaluation |

## 3. Recommendation: **Track 1 on pallets/click**, with zod as the "generalises" demo

Reasons:
1. **De-risked.** The hardest infrastructure (task format, sandbox, oracle/nop gates) already works on click on this machine.
2. **Half the score is about running the pipeline and proving tasks valid**, and in Track 1 that proof is deterministic and quick: click's ~6 s suite allows many validation runs per task.
3. The jury wording ("feature tests detect missing **or wrong** behaviour", "differ in behaviour, rules or interactions") maps directly onto techniques we can automate: near-miss implementations, mutation testing and the cross-kill matrix.
4. Track 2 is the more novel idea but carries more custom-build risk. It's a good choice if you'd prefer visual/ML work. Its plan is in `research/TRACK2_PRIOR_ART.md`.

*This is a judgement call between a safer Track 1 and a more novel Track 2. One track only per FAQ.*

## 4. Track 1 design (condensed from the research)

**Two task sources, one factory:**
- **Mode B, synthesis (main):** pick a cell from a taxonomy (feature kind × behaviour dimension × size × hint level). An LLM proposes a feature *not in upstream click* and writes:
  - a structured spec with numbered clauses R1..Rn,
  - a reference patch,
  - tests tagged with the clauses they cover.

  Inventing new features is what defends against contamination.
- **Mode A, history (calibration):** about 20 real click features in the last 200 commits. Pin the commit **before** the feature (reverting at HEAD conflicted 5 of 5 times). Use the real tests and real code. This lets us compare synthetic and real task difficulty, and acts as a memorisation probe.

**Validation gates.** All verdicts come from running code except the judge panel. Pass/fail counts for each gate are logged.

| # | Gate | Tool |
|---|---|---|
| 1 | Image builds at pinned `base_commit`; patch applies | Docker |
| 2 | Reference passes feature + full regression suite, ×3 runs | `harbor run -a oracle` → 1 |
| 3 | No-op fails, for an assertion reason (not a crash) | `harbor run -a nop` → 0 |
| 4 | Feature tests cover ≥90% of added lines | coverage.py on the diff |
| 5 | **Near-miss implementations**: one per clause, each breaking only that clause; each must be caught | LLM-generated mutants + Harbor runs |
| 6 | Mutation score on changed lines ≥ threshold | mutmut 3 |
| 7 | **Blind second implementation** by a different model from the instruction alone passes (tests aren't over-strict) | `harbor run -a claude-code`/`codex` |
| 8 | Leakage: instruction ⊄ solution, tests not in agent image | `harbor lint`, string/AST overlap |
| 9 | Spec quality | `harbor check` 11-point rubric + LLM judge (SWE-bench Verified axes) |
| 10 | Diversity: cross-kill matrix + embedding dedup | sibling reference vs sibling tests |
| 11 | Difficulty calibration | 2–3 agent/model combinations × `-k 3` |

**Headline evidence:** deliberately corrupt good tasks (weak tests, leaked solution, ambiguous spec) and report the share each gate catches. This tests the gates themselves.

**Task template:** copy `research/example-task/click-pluralize/`. Key points:
- Separate verifier with `artifacts = ["/app/src"]`. **Never `/app`**, because directory artifacts are emptied before they're restored.
- Repo history is wiped in the image.
- `test.sh` runs the feature tests (F2P) and the regression tests (P2P) and writes `reward.txt` plus a details JSON.

**Scope target:** 20–30 accepted click tasks, plus a few zod tasks to show the pipeline generalises. jsoncpp is a stretch goal only.

## 5. Suggested 13-day plan (Track 1)
| Days | Work |
|---|---|
| 1–2 (24–25 Nov) | Repo skeleton, `.gitattributes`, click base image (uv.lock pinned), packager from the click-pluralize template, gates 1–3 automated |
| 3–5 (26–28 Nov) | Mode B generator (taxonomy → spec → reference → tests), repair loop, gates 4, 8, 9 |
| 6–7 (29–30 Nov) | Near-miss + mutation gates (5, 6), blind implementer (7) |
| 8 (1 Dec) | Mode A history miner, cross-kill matrix, batch generation |
| 9 (2 Dec) | **AMA**: ask the open questions. zod adapter (generalisation) |
| 10 (3 Dec) | Corrupted-task gate tests, difficulty calibration runs, human spot-check |
| 11 (4 Dec) | Report/dashboard (aggregate `jobs/*/result.json`), README, Limitations |
| 12 (5 Dec) | Demo video + fill in the official PPT template |
| 13 (6 Dec) | Buffer. **Submit before 11:55 PM IST** (team final by 4:06 PM) |

## 6. Decisions needed from you
1. **Track:** 1 (recommended) or 2?
2. **Model access:** which API keys do you have now (Anthropic / OpenAI / OpenRouter)? `harbor check` needs `ANTHROPIC_API_KEY`. Calibration and blind implementation need at least one agent model.
3. **Solo or team?** If team, split by gates.
4. **GitHub:** public repo name for the submission.
