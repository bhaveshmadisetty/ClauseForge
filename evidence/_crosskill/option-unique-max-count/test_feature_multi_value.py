import pytest

import click
from click.testing import CliRunner


def _tag_cli(**attrs):
    @click.command()
    @click.option("--tag", multiple=True, **attrs)
    def cli(tag):
        click.echo(repr(tag))

    return cli


def test_r1_defaults_are_stored_on_option():
    opt = click.Option(["--tag"], multiple=True)
    assert opt.unique is False
    assert opt.max_count is None


def test_r1_decorator_stores_values():
    cli = _tag_cli(unique=True, max_count=3)
    opt = next(p for p in cli.params if p.name == "tag")
    assert opt.unique is True
    assert opt.max_count == 3


def test_r1_explicit_defaults_keep_duplicates():
    cli = _tag_cli(unique=False, max_count=None)
    result = CliRunner().invoke(cli, ["--tag", "a", "--tag", "a", "--tag", "b"])
    assert result.exit_code == 0, result.output
    assert result.output == "('a', 'a', 'b')\n"


def test_r2_duplicates_removed_first_occurrence_kept():
    cli = _tag_cli(unique=True)
    result = CliRunner().invoke(cli, ["--tag", "a", "--tag", "b", "--tag", "a"])
    assert result.exit_code == 0, result.output
    assert result.output == "('a', 'b')\n"


def test_r2_order_of_first_occurrences_preserved():
    cli = _tag_cli(unique=True)
    args = ["--tag", "c", "--tag", "a", "--tag", "c", "--tag", "b", "--tag", "a"]
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 0, result.output
    assert result.output == "('c', 'a', 'b')\n"


def test_r2_compared_after_type_conversion():
    @click.command()
    @click.option("--n", type=int, multiple=True, unique=True)
    def cli(n):
        click.echo(repr(n))

    result = CliRunner().invoke(cli, ["--n", "1", "--n", "01", "--n", "2"])
    assert result.exit_code == 0, result.output
    assert result.output == "(1, 2)\n"


def _pt_cli(**attrs):
    @click.command()
    @click.option("--pt", nargs=2, type=int, multiple=True, **attrs)
    def cli(pt):
        click.echo(repr(pt))

    return cli


def test_r3_whole_tuple_compared():
    result = CliRunner().invoke(
        _pt_cli(unique=True), ["--pt", "1", "2", "--pt", "1", "3", "--pt", "1", "2"]
    )
    assert result.exit_code == 0, result.output
    assert result.output == "((1, 2), (1, 3))\n"


def test_r3_reordered_tuple_is_not_duplicate():
    result = CliRunner().invoke(
        _pt_cli(unique=True), ["--pt", "1", "2", "--pt", "2", "1", "--pt", "2", "1"]
    )
    assert result.exit_code == 0, result.output
    assert result.output == "((1, 2), (2, 1))\n"


def test_r4_too_many_values_error():
    cli = _tag_cli(max_count=2)
    result = CliRunner().invoke(cli, ["--tag", "a", "--tag", "b", "--tag", "c"])
    assert result.exit_code == 2
    assert (
        "Invalid value for '--tag': At most 2 values are allowed, but 3 were given."
        in result.output
    )


def test_r4_singular_message():
    cli = _tag_cli(max_count=1)
    result = CliRunner().invoke(cli, ["--tag", "a", "--tag", "b"])
    assert result.exit_code == 2
    assert (
        "Invalid value for '--tag': At most 1 value is allowed, but 2 were given."
        in result.output
    )


def test_r4_exactly_max_count_accepted():
    cli = _tag_cli(max_count=2)
    result = CliRunner().invoke(cli, ["--tag", "a", "--tag", "b"])
    assert result.exit_code == 0, result.output
    assert result.output == "('a', 'b')\n"


def test_r4_no_values_accepted():
    cli = _tag_cli(max_count=1)
    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "()\n"


def test_r5_limit_checked_after_dedup():
    cli = _tag_cli(unique=True, max_count=2)
    result = CliRunner().invoke(cli, ["--tag", "a", "--tag", "a", "--tag", "b"])
    assert result.exit_code == 0, result.output
    assert result.output == "('a', 'b')\n"


def test_r5_error_reports_deduplicated_count():
    cli = _tag_cli(unique=True, max_count=2)
    args = ["--tag", "a", "--tag", "b", "--tag", "a", "--tag", "c"]
    result = CliRunner().invoke(cli, args)
    assert result.exit_code == 2
    assert (
        "Invalid value for '--tag': At most 2 values are allowed, but 3 were given."
        in result.output
    )


def test_r6_default_is_deduplicated():
    cli = _tag_cli(unique=True, default=("a", "a", "b"))
    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 0, result.output
    assert result.output == "('a', 'b')\n"


def test_r6_default_exceeding_max_count_errors():
    cli = _tag_cli(max_count=2, default=("a", "b", "c"))
    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 2
    assert "At most 2 values are allowed, but 3 were given." in result.output


def test_r6_envvar_is_deduplicated():
    cli = _tag_cli(unique=True, envvar="TAGS")
    result = CliRunner().invoke(cli, [], env={"TAGS": "a b a"})
    assert result.exit_code == 0, result.output
    assert result.output == "('a', 'b')\n"


def test_r6_envvar_exceeding_max_count_errors():
    cli = _tag_cli(max_count=1, envvar="TAGS")
    result = CliRunner().invoke(cli, [], env={"TAGS": "a b"})
    assert result.exit_code == 2
    assert "At most 1 value is allowed, but 2 were given." in result.output


def test_r7_unique_requires_multiple():
    with pytest.raises(TypeError, match=r"'unique' is only valid with 'multiple'\."):
        click.Option(["--tag"], unique=True)


def test_r7_max_count_requires_multiple():
    with pytest.raises(
        TypeError, match=r"'max_count' is only valid with 'multiple'\."
    ):
        click.Option(["--tag"], max_count=2)


def test_r7_max_count_zero_rejected():
    with pytest.raises(ValueError, match=r"'max_count' must be at least 1\."):
        click.Option(["--tag"], multiple=True, max_count=0)


def test_r7_max_count_one_allowed():
    opt = click.Option(["--tag"], multiple=True, max_count=1)
    assert opt.max_count == 1
