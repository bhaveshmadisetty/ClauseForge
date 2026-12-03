Tests written with `click.testing.CliRunner` very often start with `assert result.exit_code == 0`. When that assertion fails, pytest only reports `assert 1 == 0`, hiding the traceback of the exception that was caught and the output the command printed, so the developer has to re-run the test with extra prints to find out what went wrong. Add a `Result.check_exit_code()` helper that asserts the exit code and, on failure, produces a self-explanatory assertion message.

## Requirements

R1. `click.testing.Result` gains a method `check_exit_code(expected=0)`. When the result's `exit_code` equals `expected`, the method returns the same `Result` object (so calls can be chained, e.g. `runner.invoke(cli).check_exit_code().output`). The default value of `expected` is `0`. When the exit code does not match, an `AssertionError` is raised.

R2. When `expected` is an integer and does not equal `exit_code`, the first line of the `AssertionError` message is exactly `Expected exit code {expected}, got {exit_code}.` (for example `Expected exit code 0, got 3.`).

R3. When `expected` is `None`, any non-zero exit code is accepted (including exit codes other than 1, e.g. `2` for usage errors) and the result is returned. If the exit code is `0`, an `AssertionError` is raised whose first line is exactly `Expected a non-zero exit code, got 0.`

R4. If the check fails and the result's `exception` is not `None` and is not a `SystemExit`, the message's second line is exactly `Exception: {type name}: {str(exception)}` (for example `Exception: ValueError: boom`), and the raised `AssertionError` is chained to that exception, i.e. its `__cause__` is the very object stored in `result.exception`.

R5. A `SystemExit` stored in `result.exception` (this is how `ctx.exit(n)`, `sys.exit(n)` and usage errors are reported) is not treated as an error: when the check fails in that case, the message has no `Exception:` line and the raised `AssertionError` has `__cause__` equal to `None`. The same holds when `result.exception` is `None`.

R6. The last part of a failure message describes the captured output (`result.output`) with all trailing newline characters removed. If that text is non-empty, the message ends with a line `Output:` followed on the next lines by that text. If it is empty (no output, or only newlines), the message ends with the single line `Output: (empty)`. Lines are joined with `\n`, so a complete message looks like `Expected exit code 0, got 1.\nException: ValueError: boom\nOutput:\nbefore`.

R7. `expected` must be an `int` or `None`. Any other value, including `bool` values (`True`/`False`), raises `TypeError` with the message `'expected' must be an int or None, got {type name}.` (for example `'expected' must be an int or None, got bool.`). This validation happens before the exit code is compared, so it is raised even if the value would otherwise compare equal to the exit code.

Existing behaviour of the library must not change.
