import pytest


def test_r1_ordinary_cli_parses_and_normalises():
    """PREDICTION: --cpus " 8 , 0-3,2" -> value (0, 1, 2, 3, 8) as a tuple. BASIS: R1 "comma-separated list", "inclusive range", "Whitespace is allowed before and after each item"; R2 "tuple of int, sorted ... duplicates removed"."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--cpus", type=click.IntSet())
    def cli(cpus):
        click.echo(repr(cpus))

    result = CliRunner().invoke(cli, ["--cpus", " 8 , 0-3,2"])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "(0, 1, 2, 3, 8)"


def test_r7_ordinary_help_metavar():
    """PREDICTION: --help for an option of type IntSet() shows "--cpus INTSET". BASIS: R7 "the default metavar for an option of this type is INTSET"."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--cpus", type=click.IntSet())
    def cli(cpus):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert "--cpus INTSET" in result.output


def test_r3_tricky_malformed_after_descending_wins():
    """PREDICTION: IntSet(max=2).convert("5-1,3 4") -> BadParameter "'5-1,3 4' is not a valid integer set." (not the descending-range or bounds message). BASIS: R3 "an item containing two numbers separated by whitespace" is malformed; "The whole string is checked for malformed items before any of the checks in R4 and R5, so this error takes precedence"."""
    import click

    t = click.IntSet(max=2)
    with pytest.raises(click.BadParameter) as exc:
        t.convert("5-1,3 4", None, None)
    assert exc.value.message == "'5-1,3 4' is not a valid integer set."


def test_r1_tricky_non_ascii_digits_rejected():
    """PREDICTION: IntSet().convert("1,\\u0663") (Arabic-Indic digit three) -> BadParameter "'1,\\u0663' is not a valid integer set.". BASIS: R1 "non-negative integer N written with ASCII digits only", "any other characters are not allowed"; R3 message uses {value!r}."""
    import click

    value = "1,٣"
    t = click.IntSet()
    with pytest.raises(click.BadParameter) as exc:
        t.convert(value, None, None)
    assert exc.value.message == f"{value!r} is not a valid integer set."


def test_r4_tricky_first_descending_with_spaces_and_zeros():
    """PREDICTION: IntSet().convert("1, 010 - 02 ,7-3") -> BadParameter "10-2 is a descending range.". BASIS: R1 whitespace "on either side of the -" and leading zeros allowed; R4 "using the parsed integer values", "the first one from the left is reported"."""
    import click

    t = click.IntSet()
    with pytest.raises(click.BadParameter) as exc:
        t.convert("1, 010 - 02 ,7-3", None, None)
    assert exc.value.message == "10-2 is a descending range."


def test_r5_tricky_int_input_bounds_checked():
    """PREDICTION: IntSet(max=3).convert(7) -> BadParameter "7 is not in the range x<=3."; IntSet(min=2, max=5).convert([9, 1, 3]) -> "1 is not in the range 2<=x<=5.". BASIS: R6 "An int converts to a one-element tuple", iterable "bounds-checked as in R5"; R5 "n is the smallest resulting number that is out of range", "x<={max} when only max is set", "{min}<=x<={max} when both are set"."""
    import click

    with pytest.raises(click.BadParameter) as exc:
        click.IntSet(max=3).convert(7, None, None)
    assert exc.value.message == "7 is not in the range x<=3."

    with pytest.raises(click.BadParameter) as exc:
        click.IntSet(min=2, max=5).convert([9, 1, 3], None, None)
    assert exc.value.message == "1 is not in the range 2<=x<=5."


# AMBIGUITY: IntSet(max=5).convert("9-7,1") contains both a descending range
# (R4) and, depending on interpretation, out-of-range numbers (R5). R3 only
# fixes that malformed-input errors precede R4 and R5; the relative order of R4
# and R5 is not stated. Reading A: "9-7 is a descending range." Reading B: the
# bounds check runs first on the endpoints and reports "7 is not in the range
# x<=5." (or similar).
#
# AMBIGUITY: IntSet().convert([True, 2]) — bool is a subclass of int in Python.
# Reading A: True counts as an int value and the result is (1, 2). Reading B:
# only exact int is accepted and the R3 message "[True, 2] is not a valid
# integer set." is raised.
