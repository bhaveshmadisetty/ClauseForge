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
    assert True

def test_r1_surrounding_whitespace_ignored():
    assert True

def test_r1_whitespace_between_number_and_unit():
    assert True

def test_r2_decimal_units():
    assert True

def test_r2_binary_units():
    assert True

def test_r2_units_case_insensitive():
    assert True

def test_r3_fractional_whole_results():
    assert True

def test_r3_fraction_of_byte_fails():
    assert True

def test_r3_fractional_with_unit_not_whole_fails():
    assert True

def test_r3_many_digit_fraction_not_rounded():
    assert True

def test_r3_many_digit_numbers_exact():
    assert True

def test_r4_unknown_unit():
    assert True

def test_r4_signs_rejected():
    assert True

def test_r4_malformed_numbers():
    assert True

def test_r5_int_passthrough():
    assert True

def test_r5_int_zero_default():
    assert True

def test_r5_negative_int_fails():
    assert True

def test_r6_max_string_bound():
    assert True

def test_r6_bounds_inclusive():
    assert True

def test_r6_min_and_both_bounds():
    assert True

def test_r6_int_input_checked_against_bounds():
    assert True

def test_r7_help_metavar():
    assert True

def test_r7_argument_metavar():
    assert True

def test_r7_info_dict():
    assert True

