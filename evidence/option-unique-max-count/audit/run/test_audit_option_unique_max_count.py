import pytest


def test_r2_ordinary_dedupe_strings_preserve_order():
    """PREDICTION: unique=True, `--tag x --tag y --tag x --tag z --tag y` -> exit 0, value ("x", "y", "z"). BASIS: R2 "duplicate values are removed ... keeping the first occurrence ... preserving the order of first occurrences"."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--tag", multiple=True, unique=True)
    def cli(tag):
        click.echo(repr(tag))

    result = CliRunner().invoke(
        cli, ["--tag", "x", "--tag", "y", "--tag", "x", "--tag", "z", "--tag", "y"]
    )
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr(("x", "y", "z"))


def test_r4_ordinary_max_count_exceeded_message():
    """PREDICTION: max_count=3 on `--name`, 4 values -> exit 2 with "Invalid value for '--name': At most 3 values are allowed, but 4 were given."; exactly 3 values -> exit 0. BASIS: R4 message template and "Exactly max_count values ... are accepted"."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--name", multiple=True, max_count=3)
    def cli(name):
        click.echo(repr(name))

    runner = CliRunner()
    ok = runner.invoke(cli, ["--name", "a", "--name", "b", "--name", "c"])
    assert ok.exit_code == 0, ok.output
    assert ok.output.strip() == repr(("a", "b", "c"))

    bad = runner.invoke(
        cli, ["--name", "a", "--name", "b", "--name", "c", "--name", "d"]
    )
    assert bad.exit_code == 2
    assert (
        "Invalid value for '--name': At most 3 values are allowed, but 4 were given."
        in bad.output
    )


def test_r5_tricky_dedupe_before_limit():
    """PREDICTION: unique=True, max_count=2: `--t a --t a --t b --t a` -> exit 0 with ("a", "b"); `--t a --t b --t a --t c` -> exit 2 with "At most 2 values are allowed, but 3 were given.". BASIS: R5 "duplicates are removed first and the limit is checked against the number of remaining values (the count in the error message is also the de-duplicated count)"."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--t", multiple=True, unique=True, max_count=2)
    def cli(t):
        click.echo(repr(t))

    runner = CliRunner()
    ok = runner.invoke(cli, ["--t", "a", "--t", "a", "--t", "b", "--t", "a"])
    assert ok.exit_code == 0, ok.output
    assert ok.output.strip() == repr(("a", "b"))

    bad = runner.invoke(cli, ["--t", "a", "--t", "b", "--t", "a", "--t", "c"])
    assert bad.exit_code == 2
    assert (
        "Invalid value for '--t': At most 2 values are allowed, but 3 were given."
        in bad.output
    )


def test_r6_tricky_envvar_unique_with_int_conversion():
    """PREDICTION: unique=True, type=int, envvar NUMS="3 03 1 3" and no CLI args -> exit 0 with (3, 1). BASIS: R6 "regardless of where it comes from ... an environment variable (envvar, split on whitespace ...)" plus R2 "Values are compared after type conversion"."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--num", multiple=True, type=int, unique=True, envvar="NUMS")
    def cli(num):
        click.echo(repr(num))

    result = CliRunner().invoke(cli, [], env={"NUMS": "3 03 1 3"})
    assert result.exit_code == 0, result.output
    assert result.output.strip() == repr((3, 1))


def test_r6_tricky_default_exceeds_max_count():
    """PREDICTION: max_count=1, default=("a", "b"), invoked with no args -> exit 2 with "Invalid value for '--tag': At most 1 value is allowed, but 2 were given."; option creation itself does not raise. BASIS: R6 rules apply to "the option's default"; R4 singular message for max_count 1; R7 lists only three creation-time errors."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--tag", multiple=True, max_count=1, default=("a", "b"))
    def cli(tag):
        click.echo(repr(tag))

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 2
    assert (
        "Invalid value for '--tag': At most 1 value is allowed, but 2 were given."
        in result.output
    )


def test_r7_tricky_max_count_zero_with_multiple():
    """PREDICTION: click.Option(["--x"], multiple=True, max_count=0) -> ValueError("'max_count' must be at least 1."). BASIS: R7 "max_count less than 1 raises ValueError("'max_count' must be at least 1.")" (0 is not None, so the 'only valid with multiple' rule does not interfere)."""
    import click

    with pytest.raises(ValueError) as exc:
        click.Option(["--x"], multiple=True, max_count=0)
    assert str(exc.value) == "'max_count' must be at least 1."


# AMBIGUITY: click.Option(["--x"], max_count=0) (no multiple=True) violates two R7
# rules at once. Reading A: TypeError("'max_count' is only valid with 'multiple'.")
# is raised because the multiple check runs first. Reading B: ValueError("'max_count'
# must be at least 1.") is raised because the range check runs first. R7 gives no order.

# AMBIGUITY: unique=True with a default that contains duplicates and a value from the
# command line: the CLI value replaces the default (normal click behaviour), so this is
# decided; but whether `show_default` help text shows the de-duplicated default or the
# raw default is not specified. Reading A: help shows the raw default. Reading B: help
# shows the de-duplicated default.
