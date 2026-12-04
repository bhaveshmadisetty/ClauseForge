import pytest

import click
from click.testing import CliRunner


def _run(args, **type_kwargs):
    @click.command()
    @click.option("--size", type=click.ByteSize(**type_kwargs))
    def cli(size):
        click.echo(repr(size))

    return CliRunner().invoke(cli, args)


def _convert(value, **type_kwargs):
    return click.ByteSize(**type_kwargs).convert(value, None, None)


def _error(value, **type_kwargs):
    with pytest.raises(click.BadParameter) as excinfo:
        _convert(value, **type_kwargs)
    return excinfo.value.message


def test_r1_plain_digits_are_bytes():
    from click.types import ByteSize

    result = _run(["--size", "42"])
    assert result.exit_code == 0, result.output
    assert result.output == "42\n"
    rv = ByteSize().convert("42", None, None)
    assert rv == 42 and type(rv) is int


def test_r1_surrounding_whitespace_ignored():
    result = _run(["--size", "  42  "])
    assert result.exit_code == 0, result.output
    assert result.output == "42\n"
    assert _convert("\t7\n") == 7


def test_r1_whitespace_between_number_and_unit():
    result = _run(["--size", "10 KB"])
    assert result.exit_code == 0, result.output
    assert result.output == "10000\n"
    assert _convert(" 3 MiB ") == 3 * 1024**2


def test_r2_decimal_units():
    assert _convert("5B") == 5
    assert _convert("2K") == 2000
    assert _convert("2KB") == 2000
    assert _convert("4M") == 4_000_000
    assert _convert("3GB") == 3_000_000_000
    assert _convert("1TB") == 1000**4


def test_r2_binary_units():
    assert _convert("1KiB") == 1024
    assert _convert("2MiB") == 2097152
    assert _convert("1GiB") == 1024**3
    assert _convert("2TiB") == 2 * 1024**4


def test_r2_units_case_insensitive():
    assert _convert("3gb") == 3_000_000_000
    assert _convert("1kib") == 1024
    assert _convert("1KIB") == 1024
    assert _convert("7b") == 7
    result = _run(["--size", "2mib"])
    assert result.exit_code == 0, result.output
    assert result.output == "2097152\n"


def test_r3_fractional_whole_results():
    assert _convert("1.5KB") == 1500
    assert _convert("0.5KiB") == 512
    assert _convert("3.0B") == 3
    assert _convert("0.001KB") == 1


def test_r3_fraction_of_byte_fails():
    result = _run(["--size", "1.5B"])
    assert result.exit_code == 2
    assert "'1.5B' is not a whole number of bytes." in result.output


def test_r3_fractional_with_unit_not_whole_fails():
    assert _error("1.0001KB") == "'1.0001KB' is not a whole number of bytes."
    assert _error("0.3KiB") == "'0.3KiB' is not a whole number of bytes."


def test_r3_many_digit_fraction_not_rounded():
    value = "1.00000000000000000000000000001B"
    assert _error(value) == f"{value!r} is not a whole number of bytes."
    value = "0.0000000000000000000000000000001KiB"
    assert _error(value) == f"{value!r} is not a whole number of bytes."
    result = _run(["--size", "1.00000000000000000000000000001B"])
    assert result.exit_code == 2
    assert "is not a whole number of bytes." in result.output


def test_r3_many_digit_numbers_exact():
    digits = "123456789012345678901234567890123"
    assert _convert(digits) == int(digits)
    assert _convert(digits + "KiB") == int(digits) * 1024
    assert _convert("1." + "0" * 40 + "TB") == 1000**4


def test_r4_unknown_unit():
    result = _run(["--size", "10XB"])
    assert result.exit_code == 2
    assert "'10XB' is not a valid byte size." in result.output
    assert _error("10 bytes") == "'10 bytes' is not a valid byte size."


def test_r4_signs_rejected():
    assert _error("-5") == "'-5' is not a valid byte size."
    assert _error("+5") == "'+5' is not a valid byte size."


def test_r4_malformed_numbers():
    for value in ["", "1e3", ".5KB", "5.KB", "KB", "abc", "1.2.3"]:
        assert _error(value) == f"{value!r} is not a valid byte size."


def test_r5_int_passthrough():
    rv = _convert(2048)
    assert rv == 2048 and type(rv) is int
    assert _convert(0) == 0


def test_r5_int_zero_default():
    @click.command()
    @click.option("--size", type=click.ByteSize(), default=0)
    def cli(size):
        click.echo(repr(size))

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "0\n"


def test_r5_negative_int_fails():
    assert _error(-1) == "-1 is not a valid byte size."
    assert _error(-4096) == "-4096 is not a valid byte size."


def test_r6_max_string_bound():
    result = _run(["--size", "2KB"], max="1KiB")
    assert result.exit_code == 2
    assert "2000 is not in the range x<=1024." in result.output


def test_r6_bounds_inclusive():
    assert _convert("1KiB", max="1KiB") == 1024
    assert _convert(1024, max="1KiB") == 1024
    assert _convert("1KB", min="1KB", max="1MB") == 1000
    assert _convert("1MB", min="1KB", max="1MB") == 1_000_000


def test_r6_min_and_both_bounds():
    assert _error("500", min=1000) == "500 is not in the range x>=1000."
    assert (
        _error("500", min="1KB", max="1MB")
        == "500 is not in the range 1000<=x<=1000000."
    )
    assert (
        _error("2MB", min="1KB", max="1MB")
        == "2000000 is not in the range 1000<=x<=1000000."
    )


def test_r6_int_input_checked_against_bounds():
    assert _error(5000, max=4096) == "5000 is not in the range x<=4096."


def test_r7_help_metavar():
    result = _run(["--help"])
    assert result.exit_code == 0, result.output
    assert "--size SIZE" in result.output


def test_r7_argument_metavar():
    @click.command()
    @click.argument("limit", type=click.ByteSize())
    def cli(limit):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert "Usage: cli [OPTIONS] SIZE" in result.output


def test_r7_info_dict():
    assert click.ByteSize(min="1KiB").to_info_dict() == {
        "param_type": "ByteSize",
        "name": "byte size",
        "min": 1024,
        "max": None,
    }
    assert click.ByteSize(max=10).to_info_dict() == {
        "param_type": "ByteSize",
        "name": "byte size",
        "min": None,
        "max": 10,
    }
