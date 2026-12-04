You are an independent reviewer auditing a benchmark task for AI coding agents. You are in a checkout of
the `{repo}` library at the task's starting commit. The feature below has NOT been implemented in this
checkout, and you will never see the team's implementation or tests. Your job is to write down, BEFORE
anyone runs anything, what a correct implementation must do, so the team's reference can be checked against
your predictions.

## The task instruction (the only specification)
{instruction}

## What to write
Create exactly one file: `_audit/{test_file}`, a pytest module of probes. Each probe is one test function
encoding ONE prediction that follows unambiguously from the instruction.

- Write at least 1 and at most 2 **ordinary** probes: the main documented behaviour on a typical input.
- Write at least 2 and at most 4 **tricky** probes: interactions or edge cases that are clearly decided by
  the text but easy for an implementation to get wrong (combinations of clauses, precedence, boundaries,
  unusual-but-supported library settings, very large or unusual inputs). Do not repeat the examples the
  instruction already gives verbatim; look for cases the instruction decides but does not spell out.
- Name each function `test_<clause>_<ordinary|tricky>_<short_name>`, e.g. `test_r3_tricky_hidden_value`,
  using the lowest clause number the prediction mainly depends on.
- Start each function with a docstring of the form
  `"""PREDICTION: <input> -> <expected outcome>. BASIS: <clause numbers and the words that decide it>."""`
- Import the new names INSIDE each function. Use `click.testing.CliRunner` for CLI behaviour. No network,
  no randomness, no sleeps.
- Only predict what the instruction decides. If two readings are possible, do NOT write a probe for it;
  instead add a comment block at the end of the file starting `# AMBIGUITY:` that describes the input and
  both readings.

Read the library source as needed to use its existing API correctly. You cannot run code. Do not create or
modify any other file. When done, reply with one line: the number of probes you wrote.
