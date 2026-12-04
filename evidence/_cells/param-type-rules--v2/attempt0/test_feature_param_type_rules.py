import pytest

from click.testing import CliRunner


def _cli(param_type, **kwargs):
    import click

    @click.command()
    @click.option("--cpus", type=param_type, help="CPU list.", **kwargs)
    def cli(cpus):
        click.echo(repr(cpus))

    return cli


def _error(param_type, value):
    import click

    with pytest.raises(click.BadParameter) as exc_info:
        param_type(value)

    return exc_info.value.message


# R1: syntax of items and ranges


def test_r1_single_numbers_and_inclusive_ranges():
    import click

    assert click.IntSet()("0-3,8") == (0, 1, 2, 3, 8)
    assert click.IntSet()("7") == (7,)


def test_r1_whitespace_around_items_and_dash():
    import click

    assert click.IntSet()("  1 - 3 , 5 ") == (1, 2, 3, 5)
    assert click.IntSet()("10 -12") == (10, 11, 12)


def test_r1_leading_zeros_on_command_line():
    import click

    result = CliRunner().invoke(_cli(click.IntSet()), ["--cpus", "007,02-03"])
    assert result.exit_code == 0, result.output
    assert result.output == "(2, 3, 7)\n"


# R2: normalisation


def test_r2_sorted_and_deduplicated():
    import click

    assert click.IntSet()("9,1-3,2,1") == (1, 2, 3, 9)


def test_r2_overlapping_ranges_merge():
    import click

    assert click.IntSet()("4-6,1-5,5") == (1, 2, 3, 4, 5, 6)


def test_r2_result_is_tuple_via_cli_default():
    import click

    result = CliRunner().invoke(_cli(click.IntSet(), default="3,1,3"), [])
    assert result.exit_code == 0, result.output
    assert result.output == "(1, 3)\n"


# R3: malformed input


@pytest.mark.parametrize("value", ["", "1,,2", ",1", "1-2-3", "-3", "1 2"])
def test_r3_malformed_values(value):
    import click

    assert _error(click.IntSet(), value) == f"{value!r} is not a valid integer set."


def test_r3_malformed_on_command_line():
    import click

    result = CliRunner().invoke(_cli(click.IntSet()), ["--cpus", "1,2,"])
    assert result.exit_code == 2
    assert (
        "Invalid value for '--cpus': '1,2,' is not a valid integer set."
        in result.output
    )


def test_r3_malformed_takes_precedence_over_descending():
    import click

    assert _error(click.IntSet(), "5-3,x") == "'5-3,x' is not a valid integer set."


# R4: descending ranges


def test_r4_descending_range_message():
    import click

    assert _error(click.IntSet(), "1,5-3") == "5-3 is a descending range."


def test_r4_message_uses_parsed_numbers():
    import click

    assert _error(click.IntSet(), "09-008") == "9-8 is a descending range."


def test_r4_equal_endpoints_allowed():
    import click

    assert click.IntSet()("3-3") == (3,)
    assert click.IntSet()("0-0,4") == (0, 4)


# R5: bounds


def test_r5_bounds_are_inclusive():
    import click

    assert click.IntSet(min=1, max=7)("1,7") == (1, 7)


def test_r5_above_max_message():
    import click

    assert _error(click.IntSet(max=7), "5-9") == "8 is not in the range x<=7."


def test_r5_below_min_message():
    import click

    assert _error(click.IntSet(min=2), "0,5") == "0 is not in the range x>=2."


def test_r5_smallest_offending_value_reported():
    import click

    message = _error(click.IntSet(min=2, max=7), "9,1")
    assert message == "1 is not in the range 2<=x<=7."


def test_r5_bounds_on_command_line():
    import click

    result = CliRunner().invoke(_cli(click.IntSet(min=1, max=4)), ["--cpus", "2-5"])
    assert result.exit_code == 2
    assert "5 is not in the range 1<=x<=4." in result.output


# R6: non-string values


def test_r6_int_value():
    import click

    assert click.IntSet()(4) == (4,)


def test_r6_iterable_of_ints_is_sorted():
    import click

    assert click.IntSet()([5, 1, 3]) == (1, 3, 5)
    assert click.IntSet()(range(2, 5)) == (2, 3, 4)


def test_r6_iterable_with_non_int_is_invalid():
    import click

    message = _error(click.IntSet(), [1, "a"])
    assert message == "[1, 'a'] is not a valid integer set."


def test_r6_iterable_is_bounds_checked():
    import click

    assert _error(click.IntSet(min=3), [6, 1]) == "1 is not in the range x>=3."


# R7: help and info dict


def test_r7_help_metavar():
    import click

    result = CliRunner().invoke(_cli(click.IntSet()), ["--help"])
    assert result.exit_code == 0
    assert "--cpus INTSET" in result.output


def test_r7_to_info_dict():
    import click

    info = click.IntSet(min=1, max=7).to_info_dict()
    assert info["param_type"] == "IntSet"
    assert info["name"] == "integer set"
    assert info["min"] == 1
    assert info["max"] == 7


def test_r7_to_info_dict_defaults():
    import click

    info = click.IntSet().to_info_dict()
    assert info["min"] is None
    assert info["max"] is None
