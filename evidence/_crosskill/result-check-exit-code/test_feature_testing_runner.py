import pytest

import click
from click.testing import CliRunner


def _exit_cmd(code, text=None):
    @click.command()
    @click.pass_context
    def cli(ctx):
        if text is not None:
            click.echo(text, nl=False)
        ctx.exit(code)

    return cli


def _echo_cmd(text):
    @click.command()
    def cli():
        click.echo(text, nl=False)

    return cli


def _raise_cmd():
    @click.command()
    def cli():
        click.echo("before")
        raise ValueError("boom")

    return cli


def _usage_cmd():
    @click.command()
    @click.argument("name")
    def cli(name):
        click.echo(name)

    return cli


def test_r1_success_returns_same_result():
    result = CliRunner().invoke(_echo_cmd("hello\n"))
    assert result.check_exit_code() is result
    assert result.check_exit_code(0) is result


def test_r1_default_expected_is_zero_and_raises_on_failure():
    result = CliRunner().invoke(_exit_cmd(1))
    with pytest.raises(AssertionError):
        result.check_exit_code()


def test_r1_explicit_expected_matches_non_zero_code():
    result = CliRunner().invoke(_usage_cmd(), [])
    assert result.exit_code == 2
    assert result.check_exit_code(2) is result
    with pytest.raises(AssertionError):
        result.check_exit_code(0)


def test_r2_first_line_reports_expected_and_actual():
    result = CliRunner().invoke(_exit_cmd(3))
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code()
    assert str(excinfo.value).splitlines()[0] == "Expected exit code 0, got 3."


def test_r2_first_line_when_success_was_not_expected():
    result = CliRunner().invoke(_echo_cmd("x"))
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(5)
    assert str(excinfo.value).splitlines()[0] == "Expected exit code 5, got 0."


def test_r3_none_accepts_exit_code_one():
    result = CliRunner().invoke(_exit_cmd(1))
    assert result.check_exit_code(None) is result


def test_r3_none_accepts_other_non_zero_codes():
    runner = CliRunner()
    usage = runner.invoke(_usage_cmd(), [])
    assert usage.check_exit_code(None) is usage
    other = runner.invoke(_exit_cmd(7))
    assert other.check_exit_code(None) is other


def test_r3_none_fails_on_success():
    result = CliRunner().invoke(_echo_cmd("ok\n"))
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(None)
    assert str(excinfo.value).splitlines()[0] == (
        "Expected a non-zero exit code, got 0."
    )


def test_r4_exception_line_and_full_message():
    result = CliRunner().invoke(_raise_cmd())
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code()
    assert str(excinfo.value) == (
        "Expected exit code 0, got 1.\nException: ValueError: boom\nOutput:\nbefore"
    )


def test_r4_assertion_is_chained_to_exception():
    result = CliRunner().invoke(_raise_cmd())
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(2)
    assert excinfo.value.__cause__ is result.exception
    assert isinstance(excinfo.value.__cause__, ValueError)
    assert str(excinfo.value).splitlines()[1] == "Exception: ValueError: boom"


def test_r5_system_exit_not_reported_as_exception():
    result = CliRunner().invoke(_exit_cmd(3, "hi\n"))
    assert isinstance(result.exception, SystemExit)
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code()
    assert str(excinfo.value) == "Expected exit code 0, got 3.\nOutput:\nhi"
    assert excinfo.value.__cause__ is None


def test_r5_usage_error_has_no_exception_line():
    result = CliRunner().invoke(_usage_cmd(), [])
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(0)
    lines = str(excinfo.value).splitlines()
    assert not any(line.startswith("Exception:") for line in lines)
    assert lines[1] == "Output:"
    assert excinfo.value.__cause__ is None


def test_r5_no_exception_has_no_cause():
    result = CliRunner().invoke(_echo_cmd("x\n"))
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(4)
    assert excinfo.value.__cause__ is None
    assert "Exception:" not in str(excinfo.value)


def test_r6_output_trailing_newlines_removed():
    result = CliRunner().invoke(_echo_cmd("a\nb\n\n"))
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(1)
    assert str(excinfo.value) == "Expected exit code 1, got 0.\nOutput:\na\nb"


def test_r6_leading_and_inner_newlines_kept():
    result = CliRunner().invoke(_echo_cmd("\nx\n\ny\n"))
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(1)
    assert str(excinfo.value) == "Expected exit code 1, got 0.\nOutput:\n\nx\n\ny"


def test_r6_empty_output():
    result = CliRunner().invoke(_echo_cmd(""))
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(1)
    assert str(excinfo.value) == "Expected exit code 1, got 0.\nOutput: (empty)"


def test_r6_newline_only_output_is_empty():
    result = CliRunner().invoke(_echo_cmd("\n\n"))
    with pytest.raises(AssertionError) as excinfo:
        result.check_exit_code(1)
    assert str(excinfo.value) == "Expected exit code 1, got 0.\nOutput: (empty)"


def test_r7_bool_rejected_even_if_equal():
    result = CliRunner().invoke(_exit_cmd(1))
    with pytest.raises(TypeError) as excinfo:
        result.check_exit_code(True)
    assert str(excinfo.value) == "'expected' must be an int or None, got bool."


def test_r7_false_rejected_on_success():
    result = CliRunner().invoke(_echo_cmd(""))
    with pytest.raises(TypeError) as excinfo:
        result.check_exit_code(False)
    assert str(excinfo.value) == "'expected' must be an int or None, got bool."


def test_r7_string_rejected():
    result = CliRunner().invoke(_echo_cmd(""))
    with pytest.raises(TypeError) as excinfo:
        result.check_exit_code("0")
    assert str(excinfo.value) == "'expected' must be an int or None, got str."
