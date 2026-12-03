# Repo Due Diligence: Innodata Track 1 "Coding Task Factory"

Date: 2026-11-23. Clones (`--depth 200 --no-single-branch`) are in this directory. Docker 29.8.1, 16 CPUs, about 12 GB RAM.

**Windows gotcha:** the global `core.autocrlf=true` checked files out with CRLF line endings. Each clone was re-checked-out with `core.autocrlf=false` and `core.eol=lf`. The pipeline must do the same, or clone inside the container. Without it, the shebang scripts and jsoncpp's golden `.expected` files break.

## 1. Snapshot

| | click | zod | jsoncpp |
|---|---|---|---|
| Default branch | `main` | `main` | `master` |
| HEAD | `08b803cf32ce` (2026-11-16) | `d40c32991043` (2026-11-22) | `93acc7b15504` (2026-10-26) |
| Latest tag | 8.5.1 (unreleased 8.6.0 in CHANGES.md) | v4.6.7 | 1.9.8 (1.9.9 bump on master) |
| Clone size (depth 200) | 8.2 MB | 45 MB | 4.8 MB |
| History span of 200 commits | about 6 months (2026-05 to 11) | about 3 months (2026-08 to 11) | about 7 years (2019-12 to 2026-10) |
| Src LOC | 12.8k Python (`core.py` 4k, `types.py` 1.4k, `termui.py` 1k) | v4 about 31.9k TS (plus v3 at 15.2k) | 7.8k C++ (`reader` 2.1k, `value` 1.8k, `writer` 1.2k, headers) |
| Test LOC | 16.5k | v4 tests 43.3k (138 files) | 5.3k unit-test `main.cpp` plus 128 data files and 37 jsonchecker files |
| Tests | 2,628 passed, 24 skipped, 1 xfail (plus 31k opt-in `stress`) | 8,486 tests in 599 files (5,589 in the zod project alone) | 133 unit fixtures plus 3 ctest suites |
| Test framework | pytest (`CliRunner`) | vitest plus `expectTypeOf` type tests (tsc typecheck) | custom JSONTEST macros plus Python golden-file runner |
| AI-agent docs in repo | no | yes (`AGENTS.md`, `CLAUDE.md`) | no |

## 2. Toolchain and Docker runs

### click: works, about 40 s cold

```bash
docker run --rm -v "$R/click:/src:ro" python:3.12-slim bash -c '
  apt-get update -qq && apt-get install -y -qq less;
  cp -r /src /work && cd /work && pip install -q -e . pytest && python -m pytest -q -p no:cacheprovider'
# -> 2628 passed, 24 skipped, 31000 deselected, 1 xfailed in 6.14s
```

- The image needs `less`. Without it, 24 `test_echo_via_pager[...less...]` cases fail. This is an environment dependency, not flakiness.
- The pinned route also works: `pip install uv && uv sync --locked --only-group tests && uv run --locked pytest` gives the same result in 5.7 s.
- `requires-python >=3.11`. The official runner is tox (`tox-uv`) and the config is in `pyproject.toml`.
- The 31k `stress` tests are deselected by default through `addopts`. They take more than 15 min, so I abandoned that run. Exclude them.
- 49 `skipif` / platform markers exist. These are Windows/TTY specific and do not matter on Linux.

### zod: works, but needs the `nub` package manager and a build step

```bash
docker run --rm -v "$R/zod:/src:ro" node:24 bash -c '
  cp -r /src /work && cd /work &&
  curl -fsSL https://raw.githubusercontent.com/nubjs/nub/0ae8783f1f93763c56dfc827892cfb679e8a0a77/install.sh | bash -s -- 0.8.3;
  export PATH=$HOME/.nub/bin:$PATH;
  nub install --frozen-lockfile &&   # 36 s
  nub run build &&                   # 17 s (needed by treeshake/compile test projects)
  nub run test'                      # 48 s, 4.5 CPU-min
# -> Test Files 599 passed; Tests 8486 passed; Type Errors: no errors
# Fast subset: nub exec --node vitest run --project zod --typecheck.enabled=false  -> 5589 passed in 14.8 s
```

- `package.json` has `"packageManager": "nub@0.8.3"`. `npx pnpm@10 install` refuses: there is no `pnpm-workspace.yaml`, and it warns that the project uses nub.
- Running without `nub run build` gives 3 failed files (treeshake/compile need `packages/zod/mini/index.js`).
- Downloading nub from GitHub at image build time is a supply-chain and availability dependency. Bake it into the image.
- `scripts/fail-on-console.ts` fails any test that writes to the console, which matters for reference solutions. Typecheck (`tsc`) is part of the test run, so type-level breakage fails the suite.
- Total cold run is about 2 min 15 s including the image pull. Warm, with deps baked into the image: install 0 s, build 17 s, test 15–48 s.

### jsoncpp: works, fastest build

```bash
docker run --rm -v "$R/jsoncpp:/src:ro" ubuntu:24.04 bash -c '
  apt-get update -qq && apt-get install -y -qq g++ cmake make python3;
  cp -r /src /work && mkdir /work/build && cd /work/build &&
  cmake .. -DCMAKE_BUILD_TYPE=Release -DJSONCPP_WITH_POST_BUILD_UNITTEST=OFF &&
  make -j8 && ctest --output-on-failure'
# make: 13 s wall (36 s CPU). ctest: 3/3 passed in 2.1 s. ./bin/jsoncpp_test: "All 133 tests passed"
```

- Meson and Bazel builds also exist.
- An incremental rebuild after a one-file change takes a few seconds. The `apt` install dominates cold time (about 1.5 min), so bake it into the image.

## 3. Feature surface and task ideas

Size key: S = 1 src file plus tests; M = cross-module.

### click

- **Subsystems:**
  - `core` (Context, Command, Group, Parameter/Option/Argument, chaining, defaults, envvar, deprecation)
  - `parser`
  - `types` (Choice, IntRange/FloatRange, Path, File, DateTime, Tuple, UUID)
  - `decorators`
  - `formatting` / help rendering
  - `termui` (prompt, confirm, progressbar, pager, style, edit)
  - `shell_completion` (bash/zsh/fish/pwsh)
  - `testing.CliRunner`
  - `exceptions` / `utils`
- **Task ideas:**
  1. `ByteSize` param type ("10MB", "1.5GiB", SI vs IEC, bounds) [S, types.py]
  2. `Duration` param type ("1h30m", "90s", returns timedelta, rejects garbage) [S]
  3. `Choice(aliases={...})`: alias resolution plus help listing canonical names [S/M: types and help]
  4. `IntRange(step=)` or `multiple_of`: validation plus error message plus `to_info_dict` [S]
  5. Mutually exclusive options: `Option(mutually_exclusive_with=[...])`, with an error naming both specs; interacts with defaults and envvar sources [M: core and exceptions]
  6. Conditional requirement: `Option(required_if={"mode": "remote"})` [M]
  7. Command aliases: `Group.command(aliases=[...])`, so resolution, help listing and shell completion all honour them [M: core, formatting, completion]
  8. Response files: `@args.txt` expansion with `Context.allow_response_files`; recursion and quoting rules [M: core and parser]
  9. `Option(multiple=True, min_items=, max_items=)` with a count error message [S/M]
  10. `count=True` with `max_count=` clamp versus error policy [S]
  11. Per-alias deprecation: `--old-name` warns, `--new-name` does not [M: core and parser]
  12. Envvar list splitting with a custom separator, `envvar_separator=","`, for `multiple`/`nargs` options [M]
  13. "Did you mean" suggestions for invalid `Choice` values, with a cutoff [S]
  14. `CliRunner.invoke(timeout=...)` or `input` as a generator [S, testing.py]
- **Test style:** `CliRunner().invoke(cli, args)`, then assert on `result.output` and `exit_code`. This is very easy to template, and a test can detect both missing and wrong behaviour (exact error strings, exit code 2).

### zod (v4)

- **Subsystems:**
  - `core` (schemas, checks, parse engine, errors, registries, JSON-schema generator, compile/JIT, memoizer)
  - `classic` (fluent API)
  - `mini` (functional API)
  - `locales` (about 60 languages)
  - `iso` formats
  - codecs
  - `from-json-schema`
  - v3 legacy
- **Task ideas:**
  1. `z.array().unique({ by })` check with a duplicate-index issue [M: core checks, classic, mini]
  2. `z.number().decimals(n)` / precision check [M]
  3. `z.object().exclusive(["a","b"])`: an exactly-one-of key rule with a custom issue [M]
  4. `z.record(...).minKeys()/maxKeys()` [M]
  5. `z.prettifyError(err, { maxIssues, pathStyle: "dot"|"bracket" })` [S, errors.ts]
  6. `toJSONSchema` option for `deprecated`/`readOnly` metadata emission [S/M]
  7. `z.discriminatedUnion(..., { fallback })` default branch [M]
  8. `z.string().semver()`: a string format. Heavy, because every locale needs the format name; the iban feature touched 74 files.
  9. `z.date().between(a, b)` [S/M]
  10. `.describe()`-like `.example()` metadata surfaced in JSON Schema `examples` [M]
  11. `z.enum().ordinal()` / `.compare()` helpers [S]
  12. `z.flattenError` grouping by a custom key function [S]
- **Test style:** vitest `expect(schema.safeParse(x))` plus `toMatchInlineSnapshot` plus `expectTypeOf`.
  - Type-level assertions are a feature (tests can check inferred types) but also a risk: a reference must satisfy both classic and mini typings.

### jsoncpp

- **Subsystems:**
  - Reader: `CharReaderBuilder`, with settings `allowComments`, `strictRoot`, `allowDroppedNullPlaceholders`, `allowNumericKeys`, `allowSingleQuotes`, `stackLimit`, `failIfExtra`, `rejectDupKeys`, `allowSpecialFloats`, `skipBom`, `allowTrailingCommas`
  - Writer: `StreamWriterBuilder`, with settings `indentation`, `commentStyle`, `enableYAMLCompatibility`, `dropNullPlaceholders`, `useSpecialFloats`, `emitUTF8`, `precision`, `precisionType`
  - `Value` (types, conversion, object/array ops, comments, iterators, `.members()`)
  - `Path`
- **Task ideas:**
  1. Reader `allowHexNumbers` (0x1F) [S]
  2. Reader `allowUnquotedKeys` (JSON5 identifiers) [S]
  3. Reader `duplicateKeyPolicy: first|last|error` [S]
  4. Reader `maxStringLength` / `maxDocumentBytes` limits with error offsets [S]
  5. Writer `inlineShortArrays: N` width threshold [S]
  6. Writer `escapeForwardSlash` / `asciiOnly` (`\uXXXX` surrogate pairs) [S]
  7. Writer `trailingNewline` / `sortKeys:false`. jsoncpp stores objects in a `std::map`, so true insertion order is L.
  8. RFC 6901 JSON Pointer: `Value::resolve("/a/0/b")` with `~0`/`~1` escaping [M: value.h/.cpp]
  9. RFC 7386 Merge Patch: `Json::mergePatch(target, patch)` [M]
  10. `Value::removeIf(pred)` / `Value::find(path, default)` [S]
  11. Numeric-tolerant equality `Value::approxEqual` [S]
  12. Reader error report with line:column JSON pointer to the failing node [M]
- **Test style:**
  - `JSONTEST_FIXTURE_LOCAL` macros in a single 5.3k-line `main.cpp`. Injecting new hidden test files means editing `CMakeLists` or appending to `main.cpp`.
  - Golden files: `.json` plus `.expected` flattened form, run by `test/runjsontests.py`.

## 4. History mining: reverse-engineer versus synthesize

### click

- About 20 genuine feature commits in the last 200 commits (6 months).
- Typical feature diff is 3–6 files and 40–270 lines, always with tests plus a CHANGES entry. Examples:
  - `9f9b149` `@custom_version_option`: decorators.py +52, test_basic.py +23
  - `684b3f5` Argument `help`: core.py +44, two test files +128
  - `27b3ee2` PowerShell completion: +95 src, +31 tests
  - `93ba007` ANSI-strip prompt: termui +14, tests +50
- **Revert at HEAD:** all 5 tried had conflicts (CHANGES.md always; src in 3 of 5). Not clean.
- **Pin parent commit (SWE-style), measured in Docker:**

| Commit | Feature tests on parent | With reference src applied |
|---|---|---|
| 9f9b149 | 3 failed | full suite passes (1685) |
| 90a2973 | 24 failed | full suite passes (2288) |
| 665736b, 93ba007 | fail as expected | collection error from newest pytest (`PytestRemovedIn10Warning`) |

- **Lesson:** install from that commit's `uv.lock` (`uv sync --locked`), never from the latest deps.
- **Verdict:** both strategies are feasible. Parent-pinning works and is cheap. Synthesis is easy because the API is small and extensible.

### zod

- Very high feature velocity: about 15 `feat:` commits in 3 months.
- Diffs range from 3–17 files and 50–560 lines. String formats fan out to about 74 files (locales).
- Reverts at HEAD conflicted in 4 of 6. `21a6f0cb` (nanoid length) and `56222cd1` reverted cleanly.
- Parent-pinning should work, but needs a per-commit `nub install`. I did not measure it inside the time-box.
- **Verdict:** rich and modern, but each task costs more (build, typecheck, classic/mini/locales parity). Some features span 70 files, which is hard to keep as a "medium" task.

### jsoncpp

- Only about 3 real features in 7 years of shallow history:
  - `.members()` adapter (+194)
  - `Json::version()` (+8)
  - assertion messages
- The rest are bug fixes, CI and ABI work.
- **Verdict:** a reverse-engineering corpus barely exists, so you would be mostly synthesizing. That is still very doable via reader/writer settings, which are a natural, well-isolated feature axis.

## 5. Risks

| Risk | click | zod | jsoncpp |
|---|---|---|---|
| Flaky / env-specific | `less` needed; TTY/Windows skips; `tests-random` env exists (pollution was a concern upstream) | `fail-on-console`; build-dependent projects; network fetch of nub | none observed; golden files are CRLF-sensitive |
| Build/test time (warm) | about 6 s | 15 s (subset) to 65 s (build plus full) | about 13 s build plus 2 s test |
| Toolchain complexity | low (pip/uv) | high (nub, monorepo with 8 packages, tsc typecheck, build step) | low/medium (cmake; hidden tests need CMake or `main.cpp` edits) |
| Type-level tests | mypy/pyright separate (optional) | yes, mandatory in the suite; a wrong type equals a failure | compile errors equal failure |
| Contamination | very high (Pallets, 10+ years) | very high (most-used TS validation library; PR text widely mirrored) | high but older and less discussed |
| Solver difficulty signal | medium: rich interactions (envvar × default × prompt × multiple × deprecation) | high: generic typing makes "wrong behaviour" subtle | medium: C++ memory/ABI; small API |

Contamination mitigation applies to every repo: synthesize novel features, such as specific rule combinations, that are absent upstream. Use historical features only as calibration examples.

## 6. Recommendation: **click**

1. **Pipeline repeatability (25%).** It has the simplest, fastest, most deterministic loop: about 40 s cold, 6 s warm, one `pip install`/`uv sync`, a single test runner, and no build step. A Harbor `tests/test.sh` with pytest plus a reward file is trivial. Iterating on dozens of generated tasks is cheap.
2. **Validation evidence (25%).**
   - `CliRunner` gives exact stdout/exit-code assertions, so "missing" behaviour (exit 2 / unknown option) and "wrong" behaviour (wrong message, wrong precedence) are both easy to detect.
   - Regression coverage is 2,628 fast tests.
   - Fail-to-pass was already proven on real commits.
3. **Variation (20%).** The parameter-source interaction matrix supplies many behaviourally distinct rules: CLI vs envvar vs default vs prompt, `multiple`/`nargs`, deprecation, groups/chaining, help rendering, completion. Small param-type tasks mix with medium cross-module tasks (aliases × help × completion).
4. **Real-history fallback.** About 20 recent features with tests are available for a reverse-engineer mode. Pin the parent commit and use `uv.lock` to show "realistic".
5. A solo developer can finish in 13 days.

Zod is the runner-up: it has the most "impressive" surface, but nub, the build step, typecheck and 70-file fan-outs raise per-task cost and fragility. jsoncpp is the fastest C++ option but has a thin feature history and an awkward hidden-test injection path (a single `main.cpp`).

**Must-do regardless of choice:**
- Normalize line endings to LF.
- Bake deps into the Dockerfile.
- Pin by SHA.
- Exclude the `stress` marker (click).
- Install `less` (click).
