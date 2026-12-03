# Innodata × Hack2skill AI Hackathon: Working Brief

Taken from the intro / problem-statement explainer session (`transcript.txt`). The transcript was auto-generated, so names and terms below were corrected where the meaning was clear (e.g. "Innovata" → Innodata, "Cleiver" → CLEVR, "taskml/2ML" → `task.toml`). Anything the organisers said they would confirm later is listed under **Open questions**.

---

## 1. Key facts

| Item | Detail |
|---|---|
| Event | Innodata AI Hackathon, powered by Hack2skill (nationwide AI engineering challenge) |
| Theme | Build **factories** (reusable pipelines) that generate benchmark/training tasks for AI, not one-off apps |
| Team size | **1–4** (changed from 3–4; solo entrants can submit). Cross-college/org teams allowed; members can leave and rejoin a team |
| Prize pool | ₹10 lakh: 1st ₹5L, 2nd ₹3L, 3rd ₹2L. Finalists also get AI credits and a digital certificate |
| Perks | AI model credits, expert sessions, mentorship, pitch to Innodata leadership |
| Support | support+innodata@hack2skill.com |
| Speaker | Innodata AI Architect / Senior Staff Engineer (name unclear in transcript: "Clint/Glenn") |

### Timeline: official roadmap from the dashboard (all times IST, 2026)
| Stage | Window |
|---|---|
| Registration | 10 Nov 4:06 PM → **6 Dec 4:06 PM** (user is registered ✅) |
| Team Formation | 10 Nov 4:06 PM → **6 Dec 4:06 PM** (team must be final *before* submission closes) |
| **Prototype Submissions** | 10 Nov 4:06 PM → **Sun 6 Dec 11:55 PM**. **Hard deadline** |
| Intro & PS Explainer Session | 19 Nov 4:00–5:00 PM (done; see `transcript.txt`) |
| Evaluation | 7 Dec 4:06 PM → 14 Dec 4:06 PM |
| Screening results (top 10–15) | 14 Dec 4:06 PM → 11:00 PM |
| Mentor Connect | 15 Dec 4:06 → 5:06 PM |
| Finalist live pitch / Demo Day | Sun 20 Dec (all day) |
| Finale | Wed 23 Dec 4:06 → 6:06 PM |

**Public event page timeline** (slightly different from the dashboard; trust the dashboard for exact times):
- **Wed 2 Dec: AMA session** with organisers and mentors. Bring our open questions.
- 15 Dec: Top 10 announced (the dashboard says 14 Dec).
- 16 Dec: Mentor–mentee connect (the dashboard says 15 Dec).
- 20 Dec: Grand Finale / Demo Day, **in person in New Delhi** for finalists.

Event format: free, hybrid. Build phase is virtual and the finale is in person in New Delhi. Eligibility is **18+** (students, developers, AI/ML professionals). Registered account: Bhavesh Madisetty (bhaveshmadisetty@gmail.com). Dashboard tabs: Roadmap, Team Management, Prototype Submission, Interaction (session recordings), Resources (deck template), Challenges.

### Submission (dashboard → Prototype Submission)
- [ ] Choose challenge (Track 1 or Track 2)
- [ ] Prototype brief
- [ ] Technologies used
- [ ] **Public** GitHub repository link
- [ ] Demo video link
- [ ] PPT deck, using **the official template** (Submission tab / Resources section). A random template is not allowed

Deliverables are **all of**: source code, documentation, a working prototype and a demo.

**Official "What do we need to submit?" (FAQ):**
1. **Runnable source code**: a clean repo with clear setup and execution instructions.
2. **Sample outputs**: generated artifacts and results that judges can **directly inspect**. Commit sample task packages to the repo.
3. **Validation evidence**: automated tests, benchmarks and evaluation metrics.
4. **Technical explanation & demo**: an architecture breakdown plus a walkthrough demo.

**Other FAQ rules:**
- **One track only per team.** One reusable pipeline.
- Tools and AI access: **organiser-provided model API access**, plus extra AI credits for finalists, within the event's usage limits. Any language is allowed (e.g. Python).
- FAQ topics whose answers weren't captured: "Can we include API keys in our code?" (assume **no**: use env vars and a `.env.example`); "Can we use open-source code and existing tools?"; "Does the prototype need a polished app?"; "Do we need special hardware?"
- Recommended setup: a working dev environment, plus comfort with API calls, dependency management and automated testing.
- Tagline: *"tests that AI models can't shortcut."* Build → **Test** (verifiable checks frontier models can't shortcut) → **Benchmark** (measure how frontier models really perform).

### Official deck template: `Innodata _ IDEA SUBMISSION.pptx` (11 slides, in this folder)
The deck must be filled in, not replaced. Each slide's heading is fixed. Some slides already contain filler text (shown in *italics*). It reads like sample or draft wording, and every slide needs our own content.

| # | Slide heading / prompt | Pre-filled text in the template |
|---|---|---|
| 1 | Title: Team Name · Team Leader Name · Problem Statement | n/a |
| 2 | Brief about the Idea | *"Build an automated pipeline that generates testable feature requirements, reference implementations, synthetic images, and verifiable reference answers to evaluate AI coding and multimodal capabilities."* |
| 3 | Opportunity: how is it different from existing ideas? How does it solve the problem? USP | *"Unlike manual benchmark creation… dynamically produces diverse, repeatable tasks with automated validation and regression testing… preventing test data leakage"* |
| 4 | List of features (add visuals/sketches) | *Automated task generation…; integrated test runner with regression checks and accuracy metrics* |
| 5 | Process flow or use-case diagram | *Pipeline accepts repo specs or image params → generates task packages with reference tests → runs target AI models → outputs validated results* |
| 6 | Wireframes / mock diagrams (optional) | *Lightweight CLI and web dashboard to trigger generation, inspect packages, view eval reports* |
| 7 | Architecture diagram | (empty) |
| 8 | Technologies used | *"Python, open-source automation frameworks, **Claude Code API**, multimodal LLM APIs, and **pytest or Harbor framework** for evaluation."* |
| 9 | Estimated implementation cost (optional) | *"Low execution cost utilizing **organizer-provided Claude Code subscriptions**, event model API credits…"* |
| 10 | Add as per hackathon requirements | *Runnable source, sample task packages, validation test logs, technical docs, live prototype demo* |
| 11 | Closing slide | n/a |

**Hints from the template:** it names the **Harbor framework** (a task format that uses `task.toml` + `instruction.md` + `solution/` + `tests/`, which matches what the speaker described for Track 1) and says organisers may provide **Claude Code subscriptions/credits**. Ask support to confirm the credits.

---

## 2. Judging criteria (same for both tracks)

| Weight | Criterion | What it means in practice |
|---|---|---|
| **25%** | Working & **repeatable** implementation | No hard-coding. The pipeline must re-run on new inputs. If you manually adjust outputs, disclose it and explain why, without compromising validity |
| **25%** | Validity & **validation evidence** | Proof that each generated task is correct/solvable. Shown live in the demo |
| **20%** | **Meaningful variation** | Tasks must differ in kind, not just surface (see below) |
| **15%** | Originality & engineering judgement | Novel pipeline design, guards/checkpoints, guardrails |
| **15%** | Practical impact & communication | Clearly explain the approach, how it was validated, and why it matters |

**Official jury wording for Track 1** (from the event page):
1. **Implementation (25%):** "Pipeline runs end to end on the supplied repository and **generalises beyond one hand-prepared example**."
2. **Validity (25%):** "Tasks are solvable; reference implementations pass; feature tests detect missing or wrong behaviour; regression checks protect existing functionality."
3. **Variation (20%):** "Tasks differ in **behaviour, rules or interactions**, not just wording or names."
4. **Originality (15%):** "Design choices, **sensible scope, responsible use of resources and honest statement of limitations**." Include a Limitations section and token/cost reporting.
5. **Impact (15%):** "Value for evaluating AI coding systems; clarity of the demo."

The Track 2 jury wording hasn't been captured yet. Paste it from the event page's Track 2 tab.

**Variation example (from the talk):** on a shopping site, "add a Black Friday sale marquee" and then "add a Christmas sale marquee" is *acceptable but not meaningful*. Only the text and colour change. Aim for structurally different tasks (e.g. voucher/discount logic vs. UI banner vs. bug fix vs. refactor). **Plan your variation strategy explicitly and present it.** The speaker called this the common hard problem for factories.

---

## 3. Track 1: Coding Task Factory

### Official problem statement (verbatim, from the Challenges tab)
> Using a supplied working software repository and task interface, your team will build one reusable strategy for generating realistic feature-development tasks suitable for evaluating AI coding systems.
>
> Each task package should contain clear, achievable requirements, a reference implementation, and tests that verify the new feature while protecting existing functionality. Packages must identify their starting repository version and follow the supplied task interface.
>
> Reference implementations and tests must work with the repository's language, framework, dependencies, and execution environment. Validation evidence should show that implementations satisfy the requirements, feature tests detect missing or incorrect behavior, and regression checks protect existing functionality.

**Task interface = Harbor** (https://www.harborframework.com/). See **`HARBOR_REFERENCE.md`** for the layout, `task.toml` schema, reward contract and CLI.

Key requirements pulled from the official text:
- **One reusable strategy**, not hand-made tasks.
- Tasks are **feature-development** tasks. The official text doesn't mention bug fixes, so focus on features.
- Every package must **pin its starting repo version** and **follow the Harbor interface**.
- Code and tests must use the repo's own language, framework, dependencies and environment. We can't change the stack.
- Evidence needs three parts:
  - (a) the reference solution meets the requirements;
  - (b) the feature tests catch **missing *or incorrect*** behaviour, so test against wrong implementations, not just an absent one;
  - (c) regression tests protect existing functionality.

**Core question:** How can we automatically create realistic software-development tasks (SWE tasks) that are **clear, solvable, and reliably testable**?

### Supplied repositories (pick one)
| Repo | Language / stack | What it is | Notes for a task factory |
|---|---|---|---|
| [pallets/click](https://github.com/pallets/click) | **Python** (pytest) | Library for building command-line interfaces | Fastest test suite and easiest Docker setup. Rich feature surface (options, types, parameter sources, help formatting, shell completion, prompts) gives many behaviour-level variations. Matches the Python-centric SWE-bench / Harbor tooling. **Lowest-risk choice** |
| [colinhacks/zod](https://github.com/colinhacks/zod) | **TypeScript** (vitest, pnpm monorepo) | Schema validation library | Strong for "rules" variation (new validators, refinements, coercions, error messages). Monorepo/tooling setup is heavier, and type-level tests add complexity |
| [open-source-parsers/jsoncpp](https://github.com/open-source-parsers/jsoncpp) | **C++** (CMake/meson, ctest) | JSON reader/writer | Compile step makes the validation loop slow. Smaller feature surface (reader/writer options, Value API). Fewest competitors are likely to pick it, but it carries the most engineering risk |

The judging says the pipeline must "run end to end on the supplied repository and generalise beyond one hand-prepared example". So pick **one** repo to excel on, but design the pipeline so it could be pointed at the others (e.g. a per-repo adapter for build and test commands). Showing it run on a second repo would be a strong bonus.

### Flow
```
Repository (provided by organisers) → YOUR reusable pipeline (the factory) → many task packages → validation evidence → live demo
```
- Organisers supplied **3 target repositories** (above); each team picks one (others may pick the same).
- The pipeline must be **repo-agnostic / reusable**. Switching to a different repo should still work.
- "It's not about generating the task, it's about the **factory**." Repeating SWE-bench is not enough. Judges want a novel, effective factory.
- Any language is fine. Python is the easiest (SWE-bench is mostly Python). Justify the choices you make.
- AI may generate the reference solution, but **you must prove it is correct** (e.g. an automated validator agent and tests). Manual checking is optional; evidence is required.

### Task type: feature development (the official text and jury focus on features; the session talk also mentioned bug fixes)

### Anatomy of a task package
1. **Requirement**: the task statement (e.g. "support vouchers to apply discounts to selected items"). Usually `instruction.md`.
2. **Reference code**: the implementation of the requirement, stored as a **diff/patch** against the original repo, usually in a `solution/` folder.
3. **Tests**: evidence that the requirement is implemented.
4. **Metadata**: source repo and version/commit, usually in `task.toml`.

Likely layout (official template still to be confirmed):
```
task-<id>/
├── task.toml          # repo URL, commit/version, metadata
├── instruction.md     # the requirement
├── solution/
│   └── solution.diff  # reference patch
└── tests/             # tests that verify the requirement
```
> Note: this layout (`task.toml` + `instruction.md` + `solution/` + `tests/`) closely matches the Harbor / Terminal-Bench task format as well as SWE-bench-style packaging. Use it as a starting point.

### Validation matrix (the "fail-to-pass / pass-to-pass" check)
| State of repo | Existing tests | New task tests |
|---|---|---|
| Original repo (no change) | ✅ pass | ❌ **must fail** |
| Original + reference solution | ✅ pass (no regressions) | ✅ **must pass** |
| Solution removed / reverted | ✅ pass | ❌ **must fail** |

If all three hold, the task is **clear, solvable and reliable**. The organisers said they will share this matrix and a checklist.

### Reading to do
- **SWE-bench** (Princeton, 2023): about 2,000+ real GitHub issues turned into tasks
- **SWE-bench Verified** (OpenAI + SWE-bench authors, 2024): 500 human-verified tasks, built to address contamination and benchmark quality
- **LiveCodeBench** (UC Berkeley et al.): continuously refreshed problems (600+) so models can't have seen them during training

### Why it matters (for the pitch)
Benchmarking and choosing the right model for a use case, producing training data for coding agents, avoiding contamination, and tracking AI system quality over time.

---

## 4. Track 2: Visual Task Factory

### Official problem statement (verbatim, from the Challenges tab)
> **Which visual capabilities matter most in real-world applications—and how can we reliably test whether frontier AI models possess them?**
>
> Your team will choose an image family and visual-understanding problem with meaningful practical impact. Build an automated pipeline that generates synthetic images, questions about those images, and verifiable reference answers.
>
> Explain the application your chosen problem supports, why errors matter, and how your synthetic examples represent its visual challenges. Teams choose their image family, application domain, and generation approach.
>
> Each task must require visual understanding, provide sufficient image evidence to answer the question, and include a reliable method for checking the answer. Explain how reference answers are established and validated independently of the model being evaluated. Use the generated tasks to evaluate frontier multimodal models and investigate their strengths and weaknesses.

Key requirements pulled from the official text:
- **Justify the domain:** what application it supports and **why errors matter** (the cost of a wrong answer).
- Show that the synthetic images reflect the **real visual challenges** of that domain.
- Each task must **require vision**. It shouldn't be answerable from the question text alone, so test with a text-only baseline. The image must contain **enough evidence** to answer it.
- Have a **reliable answer checker** (exact match, numeric tolerance, set match, etc.).
- Ground-truth answers must be **established independently of the model under test**. Ideally they come from the generator's own scene spec or data, not from an LLM.
- **Actually evaluate frontier multimodal models** on the generated tasks and report their **strengths and weaknesses**, broken down by capability or difficulty. This analysis is a deliverable in its own right.

**Core question:** How can we automatically generate **images** plus **question/answer** pairs grounded in them?

### Flow
```
Pick a problem / image family → YOUR pipeline → synthetic image + question + answer → validation → live demo
```
- **You choose the image family** (unlike Track 1). Examples: electronic schematics, house/car blueprints, finance charts (e.g. bar chart of tourists per country), retail/warehouse inventory shots.
- **Validity rule:** the question must be answerable from the image, and **the answer must be present/derivable in the image**. A question about something not in the image is invalid. A question whose answer isn't in the image is also invalid.

### Anatomy of a visual task package
Problem/family → generated **image** → **question** → **answer** → **validation proof** (scores etc.)

Programmatic rendering (matplotlib, SVG, CAD, etc.) gives you ground truth for free. The generator knows the exact values, so answers can be checked automatically. This is a strong validation story.

### Reading to do
- **CLEVR**: synthetic rendered 3D scenes with compositional questions
- **VQA v2**: visual question answering on real images
- **ChartQA**: questions on real charts that need visual and logical reasoning (closest to the finance example)

### Why it matters (for the pitch)
Accessibility (describing a scene for visually impaired users), inventory automation, document/chart understanding, and generating VQA training/eval data at scale.

---

## 5. Open questions (organisers said "we'll get back to you")
- [x] The 3 Track-1 repositories: **pallets/click, colinhacks/zod, open-source-parsers/jsoncpp** (on GitHub). Still to confirm: whether a specific commit or version is mandated
- [ ] How to access the organiser-provided model API (which models, what limits)
- [ ] Track 2 jury wording (event page tab not yet captured)
- [ ] Answers to the unread FAQ items (API keys in code, open-source reuse, polished app, hardware)
- [ ] Bring the remaining questions to the **AMA on 2 Dec**
- [x] Task interface: **Harbor framework** (see `HARBOR_REFERENCE.md`). Still to confirm: any extra required fields or Harbor version
- [ ] Whether security-related tasks are allowed (architecture/performance tasks are fine; add guardrails where there's risk)
- [ ] Possible tech hints (organisers deliberately mandated no tools, models or languages)
- [ ] Validation matrix + checklist document promised by the speaker

## 6. Strategy reminders
1. Pick a track as a team first, then design the concept (especially the **variation strategy**) before coding.
2. Make validation automatic and visible, because it's 25% and gets shown live.
3. Build guards/checkpoints into the pipeline (dedup, solvability checks, regression checks, LLM-judge plus deterministic checks) to cover originality.
4. Keep runs reproducible (seeds, pinned versions, one-command rerun).
5. Be transparent about any manual intervention.
6. Prototype deadline is **Sun 6 Dec 2026, 11:55 PM IST**. Team must be final by 4:06 PM that day. Leave time for the demo video and the template PPT.
