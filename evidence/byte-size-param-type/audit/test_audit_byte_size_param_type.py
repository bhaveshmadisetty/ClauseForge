import pytest

import click
from click.testing import CliRunner


def test_r2_ordinary_cli_lowercase_binary_unit():
    """PREDICTION: `--size "5 mib"` on an option of type click.ByteSize() -> callback receives int 5242880. BASIS: R1 "optional whitespace is allowed between the number and the unit", "returns an int"; R2 "matched case-insensitively", MiB = 1024**2."""
    from click import ByteSize

    seen = {}

    @click.command()
    @click.option("--size", type=ByteSize())
    def cli(size):
        seen["size"] = size

    result = CliRunner().invoke(cli, ["--size", "5 mib"])
    assert result.exit_code == 0, result.output
    assert seen["size"] == 5242880
    assert type(seen["size"]) is int


def test_r7_ordinary_help_metavar_and_int_default():
    """PREDICTION: an option `--limit` with type ByteSize(max="1KiB") and default=0 -> help shows `--limit SIZE`, and invoking with no args yields 0. BASIS: R7 "the type's metavar is SIZE"; R5 "returned unchanged when it is 0 or greater, so integer defaults such as default=0 work"."""
    from click import ByteSize

    seen = {}

    @click.command()
    @click.option("--limit", type=ByteSize(max="1KiB"), default=0)
    def cli(limit):
        seen["limit"] = limit

    runner = CliRunner()
    help_result = runner.invoke(cli, ["--help"])
    assert help_result.exit_code == 0
    assert "--limit SIZE" in help_result.output

    result = runner.invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert seen["limit"] == 0


def test_r3_tricky_float_trap_and_huge_fraction():
    """PREDICTION: "1.1KB" -> 1100 (float math would give 1100.0000000000002), and "12345678901234567.5KiB" -> 12345678901234567*1024 + 512 exactly. BASIS: R3 "computed exactly, with no floating point or limited-precision rounding, however many digits the number has"; R2 KB = 1000, KiB = 1024."""
    from click import ByteSize

    t = ByteSize()
    assert t.convert("1.1KB", None, None) == 1100
    assert t.convert("12345678901234567.5KiB", None, None) == (
        12345678901234567 * 1024 + 512
    )


def test_r3_tricky_not_whole_reports_original_value_with_whitespace():
    """PREDICTION: "  2.5 b " -> BadParameter with message "'  2.5 b ' is not a whole number of bytes." BASIS: R1 whitespace ignored and optional space before unit; R2 case-insensitive "B" = 1; R3 message uses "value as originally given" (repr of the untrimmed string)."""
    from click import ByteSize

    with pytest.raises(click.BadParameter) as exc_info:
        ByteSize().convert("  2.5 b ", None, None)
    assert exc_info.value.message == "'  2.5 b ' is not a whole number of bytes."


def test_r6_tricky_string_bounds_with_int_and_string_inputs():
    """PREDICTION: ByteSize(min="1KB", max="1KiB"): int 999 -> "999 is not in the range 1000<=x<=1024."; "1.025 kb" -> "1025 is not in the range 1000<=x<=1024."; "1 KiB" -> 1024 and int 1000 -> 1000 accepted; to_info_dict bounds are 1000 and 1024. BASIS: R6 bounds "given ... as a size string parsed with the rules above", "Every converted value, including int inputs", range format "{min}<=x<={max}" with "integer byte counts", "Values equal to a bound are accepted"; R7 to_info_dict "resolved integer byte counts"."""
    from click import ByteSize

    t = ByteSize(min="1KB", max="1KiB")

    with pytest.raises(click.BadParameter) as exc_info:
        t.convert(999, None, None)
    assert exc_info.value.message == "999 is not in the range 1000<=x<=1024."

    with pytest.raises(click.BadParameter) as exc_info:
        t.convert("1.025 kb", None, None)
    assert exc_info.value.message == "1025 is not in the range 1000<=x<=1024."

    assert t.convert("1 KiB", None, None) == 1024
    assert t.convert(1000, None, None) == 1000

    assert t.to_info_dict() == {
        "param_type": "ByteSize",
        "name": "byte size",
        "min": 1000,
        "max": 1024,
    }


# AMBIGUITY: bool input such as True / False. R5 says a Python `int` "(not
# `bool`)" is accepted, but does not say what happens to a bool: one reading is
# that it fails with "True is not a valid byte size."; another is that it falls
# through to some other handling (e.g. str(True) -> "True" -> invalid, with a
# different repr in the message: "'True' is not a valid byte size.").
#
# AMBIGUITY: non-ASCII digits or whitespace, e.g. "４２" (fullwidth 42)
# or "10\tKB". "decimal digits" / "whitespace" could mean ASCII only (reject /
# accept only spaces) or Unicode categories as Python's str.isdigit / \d / \s
# would match (accept).
#
# AMBIGUITY: a value that is both not whole and out of range, e.g.
# ByteSize(max=10) with "100.5B": the instruction does not state whether the
# "not a whole number" or the range error takes precedence (most likely the
# whole-number error since the range message needs a converted integer, but
# not stated).
