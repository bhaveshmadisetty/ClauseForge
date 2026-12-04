You are a task author for a benchmark that evaluates AI coding agents on FEATURE DEVELOPMENT.
You are in a checkout of the `{repo}` repository at commit {base_commit} (release {base_ref}).

{repo_context}

## Your assignment (taxonomy cell `{cell_id}`)
- Area: {area}
- Behaviour dimension: {dimension}
- Direction: {direction}
- Target difficulty: {difficulty}

{avoid}Invent ONE realistic, useful feature in this area that does NOT already exist in this checkout
(grep the source to make sure) and is not a bug fix. A maintainer should find it plausible.
It must be implementable in roughly 40-200 changed lines of library code.

## Deliverables (create/modify exactly these)
1. **Reference implementation**: edit files under {source_dirs} only. Match the surrounding
   code style, typing and docstrings. Do not change any existing behaviour; existing tests must
   keep passing. Do not touch anything under `tests/`.
2. **`_task/instruction.md`**: the requirement document an AI agent will receive (it sees ONLY
   this file plus the repo). Structure:
   - one short paragraph of motivation;
   - `## Requirements` with numbered clauses `R1.` .. `Rn.` (4 to 8 clauses). Each clause states
     one observable behaviour precisely: public names, signatures, defaults, exact error message
     text where tests check it, precedence/ordering rules, edge cases;
   - a closing line: "Existing behaviour of the library must not change."
   Do NOT include implementation code or describe internal code structure beyond the public API.
   Every behaviour that a test checks MUST be stated in a clause (no hidden requirements).
3. **`_task/{test_file}`**: pytest tests for the feature.
   - Test function names start with the clause they verify: `test_r1_...`, `test_r2_...`.
     At least 2 tests per clause; 10 to 30 tests total.
   - Use only the public API described in instruction.md. Import new names INSIDE each test
     function (so a partial implementation earns partial credit), e.g. `import click` then
     `click.NewThing`, or `from click.x import Y` inside the test.
   - Use `click.testing.CliRunner` for CLI behaviour. Deterministic: no network, no sleeps,
     no randomness, no reliance on terminal width unless you set it.
   - Every test must FAIL on the unmodified repository and PASS with your implementation.
   - Assert on behaviour, not on implementation details, and do not over-specify things the
     instruction leaves open.
4. **`_task/mutants.json`**: near-miss implementations used to prove the tests are strong.
   A JSON list with ONE entry per clause:
   `{{"clause": "R1", "description": "...", "file": "src/click/....py", "find": "<exact text>", "replace": "<text>"}}`
   Applying the find->replace to YOUR modified file must produce a plausible but subtly wrong
   implementation that violates ONLY that clause (an off-by-one, wrong precedence, missing edge
   case, wrong message...). `find` must occur exactly once in that file. The result must still
   import cleanly. Your tests must detect every mutant.
5. **`_task/meta.json`**:
   `{{"slug": "<kebab-case, <=40 chars>", "title": "...", "summary": "<one sentence>",
     "clauses": [{{"id": "R1", "text": "<short paraphrase>"}}, ...]}}`

You cannot execute code in this environment, so reason carefully about the exact behaviour
(read the relevant source and existing tests first). When done, reply with just the slug.
