# Track 2 "Visual Task Factory": Prior Art, Model Weaknesses, and Design Recommendation

Prepared 2026-11-23 for the Innodata AI Hackathon (Track 2). Solo, ~13 days, Windows + Python.

Source note: entries marked [web] were checked by web search in this session (numbers as reported in abstracts or project pages, and paper versions differ, so re-check before quoting on a slide). Entries marked [mem] are well-known classics described from background knowledge. Check the link before you cite them.

---

## 0. TL;DR

- **Recommended family:** **P&ID-lite process diagrams for isolation / lockout-tagout (LOTO) questions** ("Which valves must be closed to isolate pump P-104?", "Is tank T-2 connected to the flare header through open valves?", "What does gauge PI-201 read?"). Ground truth comes from a graph (networkx). Rendering is plain 2D vector drawing (matplotlib or svgwrite+cairosvg). The weaknesses it targets are well documented: line tracing, connectivity, small tags, symbol-state discrimination, and dial reading. No public synthetic benchmark for it exists, and a wrong answer can kill a maintenance worker, which is a strong impact story.
- **Fallback family (lower risk, less original):** electrical schematics / wiring-connectivity diagrams (schemdraw + networkx).
- **Core validity trick:** every answer is computed twice, independently. (1) A graph solver works on the scene graph. (2) A pixel-level solver works on the *rendered image itself* (color-keyed raster connected components and OCR of tags). A task ships only if both agree, plus text-only, blank-image and counterfactual-twin checks.
- **Evaluate** 5–7 models via OpenRouter (one API key, one client) on about 600–900 tasks. Budget is about $30–80.

---

## 1. Prior art: synthetic / procedural VQA with verifiable answers

| Benchmark | What it is | How answers are verified | What to borrow | Link |
|---|---|---|---|---|
| **CLEVR** (2017) [mem] | 3D-rendered primitive scenes (Blender), compositional questions from templates | Functional programs executed on the scene graph | Scene graph to question template to program to answer; balancing answer distributions to kill priors | https://cs.stanford.edu/people/jcjohns/clevr/ |
| **CLEVRER** (2020) [mem] | Video of colliding objects; descriptive, explanatory, predictive, counterfactual Qs | Physics simulator state plus programs | Counterfactual questions; simulator as oracle | http://clevrer.csail.mit.edu/ |
| **Super-CLEVR** (2023) [mem] | CLEVR with vehicles and parts; controls for occlusion, attribute redundancy, concept distribution | Programs on the scene graph | **Controlled factor knobs** to diagnose *which* domain shift hurts | https://github.com/Lizw14/Super-CLEVR |
| **FigureQA** (2017) [mem] | Synthetic bar, line, pie and dot plots; yes/no Qs (max, min, intersect, smoother) | Plot source data | Question templates over plotted data; bounding boxes for evidence | https://www.microsoft.com/en-us/research/project/figureqa-dataset/ |
| **DVQA** (2018) [mem] | Synthetic bar charts with random labels (OOV) | Chart data | **Random label vocab** so models cannot use language priors | https://github.com/kushalkafle/DVQA_dataset |
| **PlotQA** (2020) [mem] | Plots from real data, open-vocab, numeric answers | Underlying table | Numeric answers with tolerance | https://github.com/NiteshMethani/PlotQA |
| **ChartQA** (2022) [mem] | Real charts; human plus generated Qs | Data tables with relaxed 5% accuracy | **Relaxed numeric accuracy** metric | https://github.com/vis-nlp/ChartQA |
| **CharXiv** (2024) [web] | arXiv charts, expert-written descriptive and reasoning Qs. GPT-4o got 47.1% on reasoning vs humans at 80.5%. Recent frontier models self-report >90%, so it is **saturating** | Human-written answers, GPT grader | Evidence that real-chart benchmarks saturate, so procedural difficulty knobs are needed | https://arxiv.org/abs/2406.18521 |
| **ChartMuseum** (NeurIPS 2025) [web] | 1,162 expert Qs. Humans 93%, best model (Gemini-2.5-Pro) 63%. **Visual-reasoning Qs drop 35–55% vs text-reasoning Qs**, and a synthetic case study shows accuracy falls with visual complexity | Expert answers | Split "visual-heavy" vs "text-heavy" questions; complexity curves | https://arxiv.org/abs/2505.13444 |
| **ChartQAPro** (2025) [web] | Harder, diverse charts and dashboards. Claude 3.5 Sonnet 90.5% on ChartQA drops to 55.8% here | Human answers | Shows old benchmarks overstate ability | https://arxiv.org/abs/2504.05506 |
| **ChartBench / ChartMimic** (2024) [mem] | Unannotated charts (no data labels) / chart-to-code | Data, or code-execution similarity | **Remove printed values** so the model must read geometry, not OCR | https://arxiv.org/abs/2312.15915 , https://arxiv.org/abs/2406.09961 |
| **MathVista / MathVerse** (2023–24) [mem] | Math-in-visual-context; MathVerse varies how much info sits in the text vs the diagram (text-dominant to vision-only) | Answer extraction plus match | **Vision-only variants**: move all needed info into the image | https://mathvista.github.io/ , https://mathverse-cuhk.github.io/ |
| **Geometry3K / GeoQA** [mem] | Geometry problems with formal annotations | Symbolic solver | Formal-language ground truth | https://lupantech.github.io/inter-gps/ |
| **VisOnlyQA** (COLM 2025) [web] | 12 tasks of pure geometric perception (angles, lengths, chart geometry, chemistry, 3D). GPT-4o 51.4% / Gemini 1.5 Pro 54.2% vs humans 93.5%. Gemini 2.5 Pro is still weak in the later version | Synthetic generators plus annotations | Questions that need **perception only, no reasoning or knowledge**; 70k synthetic training set | https://arxiv.org/abs/2412.00947 |
| **BLINK** (ECCV 2024) [web] | 14 classic CV tasks as MCQ. Humans 95.7%, GPT-4V 51.3% (~13 pts over random) | MCQ keys from CV datasets | Show the chance baseline next to every score | https://zeyofu.github.io/blink |
| **VLMs are Blind / BlindTest** (ACCV 2024) [web] | 7 trivial tasks: line intersections (41–76%), touching circles, overlapping-circle counting, **subway-map path tracing (~23–50%)** | Programmatic | Ultra-simple primitives that still fail; path-following on colored lines | https://vlmsareblind.github.io , https://arxiv.org/abs/2407.06581 |
| **VLMs are Biased** (ICLR 2026) [web] | Counterfactual images (5-legged dog, altered logos and flags). Avg counting accuracy **17%**; prompting to "look carefully" adds ≤2 pts | Counterfactual edits with known answers | **Counterfactual edits against priors** = anti-shortcut design | https://vlmsarebiased.github.io , https://arxiv.org/abs/2505.23941 |
| **VLMs have Tunnel Vision** (NeurIPS 2025) [web] | Nonlocal reasoning: object re-ID, visual scavenger hunt, **circuit connections**. Flagships (Gemini 2.5 Pro, o4-mini, Claude 3.7; v2 adds GPT-5) barely above random on some variants; "cannot trace lines without color cues" | Programmatic | **Remove color cues** from lines to force genuine tracing | https://arxiv.org/abs/2507.13361 , https://vlmtunnel.github.io |
| **VLMs Trace Without Tracking** (2026) [web] | Path following. All models <80% even on simplified circuit-connection tasks with no crossings; errors jump to locally similar neighboring paths; tracing prompts don't fix it; same on cables and metro maps | Programmatic | **Locally similar distractor paths** as a difficulty knob | https://arxiv.org/abs/2605.15672 |
| **CountBench / PixMo-Count / VLMCountBench / HoloCount** [web] | Counting. Compositional counting with mixed shape types drops Gemini 2.5 Flash 0.58 to 0.30; HoloCount high-density: Gemini-2.5-Pro 0% exact | Synthetic counts or annotations | Count with mixed distractor types; density knob | https://arxiv.org/abs/2510.04401 , https://arxiv.org/abs/2607.06420 |
| **MeasureBench** (CVPR 2026) [web] | 26 instrument types, 2,442 Qs, real plus **procedural 2D/3D gauge synthesis (39 instruments)**. Best model 30.3% real / 26.1% synthetic; Gemini-3.1-Pro ~36%. Typical error: reads the digits fine but **mislocates the pointer** | Generator labels | Gauge generator design; numeric tolerance scoring. **Also a competitor to differentiate from** | https://arxiv.org/abs/2510.26865 , https://flageval-baai.github.io/MeasureBenchPage/ |
| **State Beyond Appearance** (2026) [web] | Controlled clock and gauge synthesis with Clean / View / Illum / Combined splits. On Combined: Gemini-3.1-Pro **3.1% clock, 8.7% gauge**; Qwen3-VL-235B 2.7% / 2.1% | Generator state | **Factorized state vs appearance**; same-state and neighbor-state pairs | https://arxiv.org/html/2604.26614v1 |
| **Lost in Time / TickTockVQA** (2025–26) [web] | Clock reading; hour/minute hand swaps, 10:10 bias, rotation and occlusion drops | Labels | Hand-swap error category; canonical-value bias | https://arxiv.org/abs/2502.05092 , https://arxiv.org/abs/2603.08011 |
| **AMSbench / OmniSch / CircuitPerception-Bench / DiagramNet** (2025–26) [web] | Circuit-schematic perception: component counting and classification fine, **interconnect / netlist recovery weak** | Netlists (mostly human-annotated real schematics) | Netlist as ground truth; connectivity Qs | https://arxiv.org/abs/2505.24138 , https://arxiv.org/html/2604.00270 |
| **P&ID digitization work** (PIDQA, P&ID-to-Graph, 2025–26) [web] | Mostly digitization pipelines. Direct MLLM tag reading on P&IDs makes text-recombination errors and misses tags; crops help | Manually built graphs | **Gap: no synthetic, verifiable P&ID VQA benchmark**, which is our originality opening | https://arxiv.org/pdf/2607.19568 , https://research.chalmers.se/en/publication/549644 |
| **MapBench / ReasonMap** (2025, CVPR 2026) [web] | Map route planning; transit maps from 30 cities. o3 63% short / 59% long; Gemini-2.5-Flash 46% / 30% | Map scene graphs | Two-level scoring: correctness plus route quality | https://arxiv.org/abs/2503.14607 , https://github.com/fscdc/ReasonMap |
| **FloorplanQA** (2025) [web] | Floor-plan spatial reasoning but **text/JSON input, not images** | Algorithmic | Gap: rendered floor-plan egress VQA is open | https://arxiv.org/abs/2507.07644 |
| **EasyARC / TACIT / Trace env** (2025–26) [web] | Procedural, verifiable visual puzzles. TACIT: deterministic from one seed, **CV-based verification, near-miss distractors that violate exactly one constraint** | Exact grid / CV verifier | Seeded determinism; near-miss distractors; generator-renderer-verifier from shared state | https://arxiv.org/abs/2506.11595 |
| **PROVE / "Trust but Verify"** (2024) [web] | QA verified by executing programs on scene graphs; discards unverifiable pairs | Program execution | "Filter what cannot be verified" principle | https://arxiv.org/abs/2410.13121 |
| **MMStar** (NeurIPS 2024) [web] | Removes items answerable without the image; defines **multimodal gain** and **multimodal leakage** | Text-only LLM baselines | **Text-only and blind baselines as validity metrics** | https://arxiv.org/abs/2403.20330 |
| **DocVQA / InfographicVQA / TableVQA / ScienceQA** [mem] | Real documents, infographics, tables, science diagrams | Human answers, ANLS | ANLS metric for string answers; but language priors are high (ScienceQA is largely answerable from text) | https://www.docvqa.org/ |
| **ECG / medical images** [web] | GPT-4o: 100% "is it an ECG", 83% normal/abnormal, **41% specific diagnosis**; ECGBench includes synthesized ECG images | Clinical labels | Medical is high-impact, but synthetic realism and clinical validation are hard for a solo 13-day build | https://ai.jmir.org/2025/1/e74426 , https://arxiv.org/abs/2410.19008 |
| **Syringe / infusion pump reading** [web] | No published MLLM benchmark found; ERVQA has a pump-display sample | n/a | Open gap, but narrow | https://arxiv.org/pdf/2410.06420 |

**What everyone does that we should do:** generator-owned scene graph → templated questions → programmatic answers → filter unverifiable items → report chance and blind baselines.
**What almost nobody does (our differentiation):** (a) **independent re-derivation of the answer from the rendered pixels**, (b) **counterfactual twin pairs scored jointly**, (c) **cost-weighted (safety-asymmetric) scoring tied to a real operational decision**.

---

## 2. Documented weaknesses of current frontier MLLMs

| Weakness | Evidence | Relevance to a diagram benchmark |
|---|---|---|
| **Line tracing / connectivity** | BlindTest subway paths 23–50%; Tunnel Vision: flagships near random, "cannot trace lines without color cues"; Trace Without Tracking: <80% even with no crossings, jumps to similar neighboring paths; AMSbench / OmniSch: interconnect recognition weak | **Core** for P&ID / schematic isolation |
| **Precise value reading (dials, gauges, clocks)** | MeasureBench best ~30–36%; State Beyond Appearance: Gemini-3.1-Pro 3–9% under view and light shift; TickTockVQA hand-swap and rotation failures | Gauge tags in P&ID panels |
| **Counting (mixed types, dense, counterfactual)** | VLMs are Biased avg 17%; VLMCountBench drop from 0.58 to 0.30 when shape types mix; HoloCount dense subset 0% | "How many closed valves on line 3?" |
| **Prior / bias override of pixels** | VLMs are Biased (memorized facts beat the image; "look carefully" gives ≤2 pts); TickTock 10:10 bias | Use non-canonical, randomized layouts and values |
| **Geometric perception (angles, lengths, intersections)** | VisOnlyQA ~51–54% vs 93.5% human; BlindTest intersections 41–76% | Pipe crossings vs junctions (hop vs dot) |
| **Visual vs textual reasoning gap** | ChartMuseum: 35–55% drop on visual-reasoning Qs | Make all info visual, none in the prompt |
| **Small text / dense layouts** | P&ID tag extraction: recombination errors and missed tags; crops help (TU Delft, SIBGRAPI) | Tag font size and density knobs |
| **Fine perception in general** | BLINK GPT-4V 51% vs human 96% | Background framing |
| **Benchmarks saturate fast** | CharXiv-R: 47% (2024) to self-reported >90% (2026) | Argue for *procedural, knob-driven* tests that can be made harder forever |

---

## 3. Candidate image families (scored 1–5; higher is better)

| # | Family | Real-world application / cost of error | Impact | Render feasibility (13 d solo) | Difficulty headroom | Variation potential | Validation rigor | Originality | Total |
|---|---|---|---|---|---|---|---|---|---|
| **A** | **P&ID-lite isolation diagrams** (pipes, valves open/closed, pumps, tanks, tags, gauges, flow arrows) | LOTO / permit-to-work: wrongly "isolated" equipment leads to release, burns, death. OSHA 1910.147; digitization of legacy P&IDs | 5 | 4 (custom drawer; orthogonal routing on grid) | 5 (tracing plus state plus OCR plus gauges) | 5 | 5 (graph plus pixel re-derivation) | 5 (no synthetic VQA benchmark found) | **34** |
| B | Electrical schematics / wiring connectivity (schemdraw) | Wiring errors, LOTO on electrical panels, PCB review | 4 | 5 (schemdraw handles symbols) | 4 | 4 | 5 (netlist) | 3 (AMSbench, OmniSch, Tunnel Vision circuits exist) | 29 |
| C | Industrial gauge / instrument panels | Plant rounds, meter reading | 4 | 4 | 5 | 4 | 5 | 2 (MeasureBench, State Beyond Appearance already do procedural gauges) | 28 |
| D | Floor plans / evacuation maps | Fire egress, wayfinding, accessibility | 5 | 3 (walls, doors, rooms layout gen is fiddly) | 4 | 4 | 4 (grid BFS) | 4 (FloorplanQA is text-only) | 28 |
| E | Transit / route maps | Travel guidance | 3 | 3 | 4 | 4 | 4 | 2 (ReasonMap, MapBench) | 24 |
| F | Medical readouts (ECG strip, syringe scale) | Dosing errors, missed arrhythmia | 5 | 2–3 (realism and clinical validity hard) | 4 | 3 | 3 (needs clinician sanity) | 4 | 24 |
| G | Financial charts (candlesticks, multi-axis) | Trading or reporting errors | 3 | 5 | 3 (charts saturating) | 4 | 5 | 1 | 21 |

**Pick A.** It *subsumes* the best parts of B and C: you can put dial gauges (PI-xxx) on the diagram as a secondary capability, so one family covers tracing + state + OCR + dials. Keep B as the fallback if custom rendering slips by day 4 (schemdraw gives symbols for free and the same graph and validation stack applies).

---

## 4. Recommended design: "LOTO-Bench" (working name)

### 4.1 Scene generator (ground truth = graph)
- Place N equipment nodes (tanks, pumps, heat exchangers, vessel, flare/drain) on a coarse grid. Edges are pipe segments routed orthogonally (Manhattan routing; A* on grid with crossing penalty). Valves sit on edges: gate or globe symbol (bowtie); **open = hollow, closed = filled black** (ISA 5.1 style convention). Check valves get directional arrows. Line crossings drawn as **hops (no connection)** vs **dot junctions (connection)**.
- Tags: random ISA-like tags (`V-1%03d`, `P-2%02d`, `PI-3%02d`), drawn from a large randomized vocabulary so there is no memorized prior. A legend box is optional (legend-matching variant).
- Gauges: small circular dial symbols attached to lines with a needle at a random value; the scale is printed (0–10 bar, 0–16 bar, etc.).
- Store a `scene.json`: nodes, edges, polylines (pixel coords), valve states, tag bboxes, font sizes, gauge values, needle angles, seed, knob settings.

### 4.2 Question families (templated; answers computed from the graph)
| ID | Capability | Example | Answer type / checker |
|---|---|---|---|
| Q1 | Connectivity under state | "With valves as shown, can fluid flow from T-101 to P-204?" | yes/no; exact |
| Q2 | **Isolation set (LOTO)** | "List the valves that must be closed (that are currently open) to isolate P-204 from all sources" | set of tags; exact set match plus partial (Jaccard); min-cut on graph |
| Q3 | Path tracing | "Which equipment does the line leaving V-117 reach first?" | tag; exact |
| Q4 | Valve state reading | "Is V-133 open or closed?" | binary; exact |
| Q5 | Counting | "How many closed valves lie between T-101 and E-301?" | int; exact |
| Q6 | Gauge reading | "What pressure does PI-305 indicate?" | float; tolerance = ½ minor division |
| Q7 | Crossing vs junction | "Are line A and line B connected at the marked crossing?" | yes/no |
| Q8 | Small-text / tag localization | "What is the tag of the valve immediately downstream of P-204?" | string; exact (normalized) |

### 4.3 Difficulty knobs (meaningful variation, jury 20%)
Number of nodes and edges; number of crossings; **local similarity of neighboring lines** (parallel runs at k px spacing; Trace Without Tracking shows this is the killer); color cues on or off (all-black lines = hard); tag font px (6–14); image resolution and downscale; valve symbol size; rotation of the whole sheet (0/90/small skew); scan noise / JPEG / blur ("photocopied drawing" style); legend present vs absent; distractor equipment count; gauge needle angle off-tick vs on-tick. Each task records its knob vector, so you can plot accuracy as a function of each knob ("breaking point" curves).

### 4.4 Validation stack (validity evidence, jury 25%)
1. **Generator truth:** the answer is computed from the graph (networkx BFS / min-cut). Unit tests on solvers with hand-built tiny graphs.
2. **Independent pixel re-derivation (key originality):** render a second, *hidden* "semantic raster" in which each pipe segment is drawn with a unique RGB ID and valves are masks. Separately, re-derive connectivity from the **delivered image** by thresholding line pixels and running connected components (skimage), cutting at closed-valve masks and at hop crossings. Require the graph answer to equal the pixel answer. This shows that the *image actually contains* the evidence (it catches renderer bugs: overlapping lines that accidentally touch, labels occluding pipes).
3. **Evidence sufficiency checks:** every referenced tag has bbox ≥ min px height, has no overlap with other glyphs or lines (bbox IoU = 0), and is **OCR-readable** by Tesseract/EasyOCR on a crop (if OCR can't read it at that size, drop it or flag it "hard-legible"). Valve symbols ≥ min px; minimum line spacing ≥ 2 px stroke + gap; gauge needle not occluding numerals.
4. **Requires-vision proof (MMStar-style):** run each model with (a) question only, (b) blank or noise image, (c) **shuffled image** (another task's image). Report *multimodal gain* = acc(real) − max(acc(text-only), acc(blank)). Target: blind accuracy ≈ chance / majority baseline. Balance answer distributions (yes/no 50/50; uniform over counts) so priors can't win.
5. **Counterfactual twins:** for each task, generate a twin where one visual fact flips the answer (toggle one valve, move one gauge needle, change a hop into a junction). Score **pair accuracy** (both correct). This defeats guessing, priors and text shortcuts.
6. **Determinism:** seed → identical PNG hash; `make dataset SEED=…` regenerates byte-identical images (pin matplotlib or Pillow versions and fonts; ship a DejaVu font file).
7. **Human spot-check protocol:** stratified sample of 50–100 tasks (by family × difficulty). You plus 1–2 friends answer them in a tiny Gradio/HTML form with no answer shown; measure human accuracy and time and log disagreements. Target ≥95% human accuracy on "medium" difficulty, and report it honestly. Cohen's κ between two humans if possible.
8. **Inter-model agreement as a *flag*, not truth:** items where *all* models agree on an answer that differs from GT get manual review (it could be a generator bug). Report how many were found and how many turned out to be real bugs (honesty points).

### 4.5 Evaluation harness (jury: impact & demo, repeatable pipeline)
- **Access:** OpenRouter (one OpenAI-compatible client, many vendors). Fall back to direct APIs where OpenRouter lacks a model. Check `https://openrouter.ai/api/v1/models` for current IDs and prices on the day you run.
- **Model set (5–7):** one top model each from OpenAI (GPT-5.x), Google (Gemini 3.x Pro + a Flash), Anthropic (Claude Opus/Sonnet 4.x), Qwen3-VL-235B (open-weights), plus optionally one small open model (Qwen3-VL-8B) as a lower bound. Reasoning on vs off for one vendor gives a free "does thinking help perception?" analysis (VLMs-are-Biased found thinking helps up to a point, then overthinking hurts).
- **Protocol:** fixed system prompt; image at a fixed resolution (e.g. 1600 px long side; also a downscaled 800 px variant as a knob); require a final line `ANSWER: …` in a strict format; temperature 0 where allowed; 1 sample (3 samples on a 100-item subset to estimate run-to-run variance). Cache all raw responses as JSONL keyed by (model, task_id, prompt_hash) so reruns cost $0.
- **Metrics:** accuracy per question family with Wilson 95% CI; pair accuracy (twins); multimodal gain; numeric MAE plus within-tolerance rate (gauges); Jaccard plus exact-set for LOTO sets; **safety-weighted score**: for isolation questions, a false "isolated / safe" (a missed valve) costs 10× more than an over-conservative answer. Report a "dangerous error rate" headline. Accuracy-vs-knob curves (logistic fit for the 50% breaking point).
- **Error taxonomy (auto-tagged where possible):** path jump to adjacent line; crossing misread as junction; valve-state flip; tag misread (edit distance 1 = OCR confusion, e.g. 8/B, 0/O); hallucinated tag (not in scene); count off-by-one; gauge hand or scale error (±1 major tick, wrong scale); format failure; refusal. Most can be auto-classified by comparing the answer to the scene graph (e.g. a wrong tag that is a *graph neighbor* of the true one = "jump to adjacent path").
- **Cost estimate:** ~800 tasks (400 + 400 twins) × 6 models ≈ 4,800 calls, plus blind baselines (text-only is cheap) ≈ 7,000 calls. At ~1.5–2.5k input tokens per image call and 300–2,000 output tokens (reasoning models more), roughly **$30–80 total** at 2026 frontier prices (GPT-5-class ~$1.25/M in, $10/M out; Qwen3-VL-235B ~$0.26/$1.04 per M). Run a 50-item pilot first to measure real cost per call.

---

## 5. Originality ideas (pick 3–5 for the pitch)
1. **Dual-solver ground truth:** the answer is derived from the scene graph *and* independently re-derived from the rendered pixels; tasks ship only if both agree ("the image provably contains the answer").
2. **Counterfactual twin pairs** with joint scoring, which kills priors and guessing (inspired by VLMs-are-Biased and CLEVRER counterfactuals, applied to engineering drawings).
3. **Safety-asymmetric scoring for LOTO:** report the *dangerous error rate* (model says "isolated" when it isn't). This ties the metric directly to the cost of being wrong.
4. **Breaking-point curves:** sweep one knob at a time (line spacing, tag px, crossing count, color cues off) and report the knob value where each model drops to 50%. This gives a "spec sheet" for each model's vision, not just one number.
5. **Shortcut audit panel:** text-only, blank-image and shuffled-image baselines plus answer-distribution balance, reported as *multimodal gain* per family (MMStar metrics).
6. (Bonus) **Crop-assist ablation:** re-ask failed items with an auto-crop around the relevant region (from scene bboxes) to separate "can't find it" from "can't read it". This splits the errors into localization vs perception.
7. (Bonus) **Drawing-degradation realism:** a "legacy scanned P&ID" mode (skew, noise, JPEG, faded lines) to mirror real digitization work.

---

## 6. Risks and mitigations
| Risk | Mitigation |
|---|---|
| Custom P&ID renderer eats time | Timebox to day 4; fallback to schemdraw schematics with the same graph and validation stack |
| Routing produces ugly or overlapping pipes that create accidental connections | Pixel re-derivation check catches it; reject and regenerate (log the rejection rate as a quality stat) |
| Models do *too* well (no headroom) | Knobs: no color cues, tight parallel runs, small tags, more crossings; questions that need multi-hop tracing |
| Models do *too* badly (floor effect; uninformative) | Include an easy tier; report curves across tiers |
| Answer-format parsing failures confound accuracy | Strict `ANSWER:` line; lenient normalizer; report format-failure rate separately |
| Synthetic ≠ real P&IDs (validity critique) | State it as a limitation; follow ISA-5.1 conventions; optional small real-P&ID sanity set (few public sheets) qualitatively; argue that failure on *clean* synthetic diagrams is a lower bound on real-world failure |
| API cost or rate limits | Caching, pilot run, cheap models first, concurrency limits |
| Model IDs or prices change | Pull `/api/v1/models` at run time and store the snapshot with the results |
| Overclaiming | Wilson CIs, human baseline, list of known generator bugs found by the disagreement flag |

---

## 7. 13-day solo plan (Nov 23 → Dec 5/6)
| Day | Work |
|---|---|
| 1 | Repo skeleton (`generator/`, `render/`, `questions/`, `validate/`, `eval/`, `report/`), scene schema, seed/determinism, pinned fonts. Graph generator plus networkx solvers with unit tests |
| 2–3 | Renderer v1: grid layout, Manhattan routing, valve, pump and tank symbols, tags, hops vs junctions. Semantic ID raster output |
| 4 | Gauges plus degradation modes. **Go/no-go: if the renderer isn't solid, switch to schemdraw** |
| 5 | Question templates Q1–Q8, answer balancing, counterfactual twin generator |
| 6 | Validation: pixel re-derivation solver, OCR legibility check, bbox and occlusion checks, rejection logging |
| 7 | Eval harness: OpenRouter client, caching, prompt, parser, blind baselines. 50-item pilot on 2 cheap models; fix prompt and format |
| 8 | Generate the full set (~400 + 400 twins across knob tiers). Human spot-check (you plus friends, 60–100 items) |
| 9 | Full runs on 5–7 models plus baselines (run in the background overnight) |
| 10 | Analysis: per-family accuracy, CIs, twin accuracy, multimodal gain, breaking-point curves, auto error taxonomy, dangerous error rate |
| 11 | Disagreement review (fix generator bugs, rerun affected items), crop-assist ablation if time allows |
| 12 | Demo: a small Gradio/Streamlit app (pick seed and knobs, image plus question appear, run a live model, show checker verdict and pixel-proof overlay). README with a one-command repro |
| 13 | Write-up / slides: application and cost of error, validity evidence, results, limitations. Record the demo video. Buffer |

---

## 8. Key links
- VLMs are Blind: https://arxiv.org/abs/2407.06581
- VLMs are Biased: https://arxiv.org/abs/2505.23941
- VLMs have Tunnel Vision: https://arxiv.org/abs/2507.13361
- VLMs Trace Without Tracking: https://arxiv.org/abs/2605.15672
- VisOnlyQA: https://arxiv.org/abs/2412.00947
- BLINK: https://arxiv.org/abs/2404.12390
- MMStar: https://arxiv.org/abs/2403.20330
- MeasureBench: https://arxiv.org/abs/2510.26865
- State Beyond Appearance (dials): https://arxiv.org/html/2604.26614v1
- TickTockVQA: https://arxiv.org/abs/2603.08011 ; Lost in Time: https://arxiv.org/abs/2502.05092
- ChartMuseum: https://arxiv.org/abs/2505.13444 ; ChartQAPro: https://arxiv.org/abs/2504.05506 ; CharXiv: https://arxiv.org/abs/2406.18521
- AMSbench: https://arxiv.org/abs/2505.24138 ; OmniSch: https://arxiv.org/html/2604.00270
- P&ID to graph with MLLMs: https://arxiv.org/pdf/2607.19568
- ReasonMap: https://arxiv.org/abs/2505.18675 ; MapBench: https://arxiv.org/abs/2503.14607
- FloorplanQA: https://arxiv.org/abs/2507.07644
- VLMCountBench: https://arxiv.org/abs/2510.04401 ; HoloCount: https://arxiv.org/abs/2607.06420
- EasyARC: https://arxiv.org/abs/2506.11595 ; PROVE: https://arxiv.org/abs/2410.13121
- GPT-4o ECG study: https://ai.jmir.org/2025/1/e74426
- OpenRouter models API: https://openrouter.ai/api/v1/models
