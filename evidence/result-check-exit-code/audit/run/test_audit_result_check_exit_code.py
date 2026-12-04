import pytest

import click


def test_r1_ordinary_success_returns_same_result():
    """PREDICTION: command echoing "hi" and exiting 0; result.check_exit_code() -> returns the very same Result object, so .output is "hi\\n". BASIS: R1 "returns the same Result object", "default value of expected is 0"."""
    from click.testing import CliRunner

    @click.command()
    def cli():
        click.echo("hi")

    result = CliRunner().invoke(cli)
    returned = result.check_exit_code()
    assert returned is result
    assert result.check_exit_code(0) is result
    assert returned.output == "hi\n"


def test_r2_ordinary_uncaught_exception_full_message():
    """PREDICTION: command echoes "working" then raises RuntimeError("kaput"); check_exit_code() -> AssertionError with message "Expected exit code 0, got 1.\\nException: RuntimeError: kaput\\nOutput:\\nworking" and __cause__ is result.exception. BASIS: R2 first line, R4 "Exception: {type name}: {str(exception)}" and "__cause__ is the very object", R6 "Output:" followed by text, joined with \\n."""
    from click.testing import CliRunner

    @click.command()
    def cli():
        click.echo("working")
        raise RuntimeError("kaput")

    result = CliRunner().invoke(cli)
    assert result.exit_code == 1
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code()
    assert str(excinfo.value) == (
        "Expected exit code 0, got 1.\nException: RuntimeError: kaput\nOutput:\nworking"
    )
    assert excinfo.value.__cause__ is result.exception


def test_r1_tricky_exception_with_matching_expected_returns():
    """PREDICTION: command raises ValueError (exit_code 1); check_exit_code(1) -> no error, returns the same Result. BASIS: R1 "When the result's exit_code equals expected, the method returns the same Result object"; R4 only applies "If the check fails"."""
    from click.testing import CliRunner

    @click.command()
    def cli():
        raise ValueError("boom")

    result = CliRunner().invoke(cli)
    assert isinstance(result.exception, ValueError)
    assert result.check_exit_code(1) is result


def test_r5_tricky_ctx_exit_multiline_output_trailing_newlines():
    """PREDICTION: command echoes "a\\nb\\n\\n" then ctx.exit(3); check_exit_code() -> AssertionError with message exactly "Expected exit code 0, got 3.\\nOutput:\\na\\nb" (no Exception line, inner newline kept, trailing newlines stripped) and __cause__ None. BASIS: R5 "SystemExit ... the message has no Exception: line and ... __cause__ equal to None"; R6 "all trailing newline characters removed", "Output: followed on the next lines by that text"."""
    from click.testing import CliRunner

    @click.command()
    @click.pass_context
    def cli(ctx):
        click.echo("a\nb\n")
        ctx.exit(3)

    result = CliRunner().invoke(cli)
    assert result.exit_code == 3
    assert isinstance(result.exception, SystemExit)
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code()
    assert str(excinfo.value) == "Expected exit code 0, got 3.\nOutput:\na\nb"
    assert excinfo.value.__cause__ is None


def test_r3_tricky_none_accepts_usage_error_rejects_zero_newline_only_output():
    """PREDICTION: usage error (exit 2) with check_exit_code(None) -> returns result; command printing only newlines and exiting 0 with check_exit_code(None) -> AssertionError "Expected a non-zero exit code, got 0.\\nOutput: (empty)" with __cause__ None. BASIS: R3 "any non-zero exit code is accepted (including ... 2 for usage errors)" and "Expected a non-zero exit code, got 0."; R5 exception None -> no Exception line; R6 "only newlines" -> "Output: (empty)"."""
    from click.testing import CliRunner

    @click.command()
    @click.argument("name")
    def needs_arg(name):
        click.echo(name)

    runner = CliRunner()
    usage = runner.invoke(needs_arg, [])
    assert usage.exit_code == 2
    assert usage.check_exit_code(None) is usage

    @click.command()
    def blank():
        click.echo("\n")

    result = runner.invoke(blank)
    assert result.exit_code == 0
    assert result.exception is None
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(None)
    assert str(excinfo.value) == (
        "Expected a non-zero exit code, got 0.\nOutput: (empty)"
    )
    assert excinfo.value.__cause__ is None


def test_r7_tricky_bool_and_str_rejected_even_when_equal():
    """PREDICTION: successful run (exit_code 0); check_exit_code(False) -> TypeError "'expected' must be an int or None, got bool." despite False == 0; check_exit_code("0") -> TypeError "... got str."; failing run (exit 1) with check_exit_code(True) -> TypeError, not AssertionError. BASIS: R7 "including bool values", "validation happens before the exit code is compared"."""
    from click.testing import CliRunner

    @click.command()
    def ok():
        pass

    @click.command()
    def bad():
        raise ValueError("x")

    runner = CliRunner()
    result = runner.invoke(ok)
    assert result.exit_code == 0
    with pytest.raises(TypeError) as excinfo:
        result.check_exit_code(False)
    assert str(excinfo.value) == "'expected' must be an int or None, got bool."
    with pytest.raises(TypeError) as excinfo:
        result.check_exit_code("0")
    assert str(excinfo.value) == "'expected' must be an int or None, got str."

    failed = runner.invoke(bad)
    assert failed.exit_code == 1
    with pytest.raises(TypeError) as excinfo:
        failed.check_exit_code(True)
    assert str(excinfo.value) == "'expected' must be an int or None, got bool."


# AMBIGUITY: an exception whose str() is empty, e.g. ValueError(). Reading A: the
# second line is "Exception: ValueError: " (literal template, trailing space kept).
# Reading B: the line is "Exception: ValueError" (separator dropped / line stripped).
#
# AMBIGUITY: output ending in "\r\n" (e.g. text written with Windows line endings).
# Reading A: "\r" counts as a newline character and is stripped along with "\n".
# Reading B: only "\n" is stripped, leaving a trailing "\r" in the Output section.
#
# AMBIGUITY: output consisting only of whitespace other than newlines (e.g. "  \n").
# Reading A: only newlines are removed, so the text "  " is non-empty and printed
# after "Output:". Reading B: the text is considered blank -> "Output: (empty)".
