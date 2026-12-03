import re

import pytest

import click
from click.testing import CliRunner


def _ok(**kwargs):
    click.echo(repr(sorted(kwargs.items())))


# R1 -------------------------------------------------------------------------


def test_r1_defaults_are_empty_tuples():
    opt = click.Option(["--a"])
    assert opt.conflicts_with == ()
    assert opt.requires == ()


def test_r1_single_string_becomes_one_tuple():
    opt = click.Option(["--a"], conflicts_with="table", requires="user_name")
    assert opt.conflicts_with == ("table",)
    assert opt.requires == ("user_name",)


def test_r1_sequence_becomes_tuple_in_order_via_decorator():
    @click.command()
    @click.option("--a", conflicts_with=["zeta", "alpha"], requires=["mid", "beta"])
    @click.option("--zeta")
    @click.option("--alpha")
    @click.option("--mid")
    @click.option("--beta")
    def cli(**kwargs):
        pass

    opt = cli.params[0]
    assert opt.conflicts_with == ("zeta", "alpha")
    assert opt.requires == ("mid", "beta")
    assert isinstance(opt.conflicts_with, tuple)
    assert isinstance(opt.requires, tuple)


def test_r1_single_string_is_enforced():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with="table")
    @click.option("--table", is_flag=True)
    def cli(**kwargs):
        _ok(**kwargs)

    result = CliRunner().invoke(cli, ["--json", "--table"])
    assert result.exit_code == 2
    assert "Error: '--json' cannot be used together with '--table'." in result.output


# R2 -------------------------------------------------------------------------


def _conflict_cli():
    @click.command()
    @click.option("-o", "--output", conflicts_with=["as_json", "table"])
    @click.option("--json", "as_json", is_flag=True)
    @click.option("--table", is_flag=True)
    def cli(**kwargs):
        _ok(**kwargs)

    return cli


def test_r2_conflict_message_and_exit_code():
    result = CliRunner().invoke(_conflict_cli(), ["--table", "-o", "f.txt"])
    assert result.exit_code == 2
    assert (
        "Error: '-o' / '--output' cannot be used together with '--table'."
        in result.output
    )


def test_r2_first_listed_conflict_is_reported():
    result = CliRunner().invoke(
        _conflict_cli(), ["--table", "--json", "--output", "f.txt"]
    )
    assert result.exit_code == 2
    assert (
        "Error: '-o' / '--output' cannot be used together with '--json'."
        in result.output
    )


def test_r2_no_conflict_when_only_one_given():
    cli = _conflict_cli()
    runner = CliRunner()
    result = runner.invoke(cli, ["--output", "f.txt"])
    assert result.exit_code == 0, result.output
    result = runner.invoke(cli, ["--json", "--table"])
    assert result.exit_code == 0, result.output


def test_r2_make_context_raises_usage_error():
    cli = _conflict_cli()
    with pytest.raises(click.UsageError) as exc_info:
        cli.make_context("cli", ["--json", "-o", "x"])
    assert exc_info.value.message == (
        "'-o' / '--output' cannot be used together with '--json'."
    )


# R3 -------------------------------------------------------------------------


def _requires_cli():
    @click.command()
    @click.option("--password", requires=["user", "host"])
    @click.option("--user")
    @click.option("--host")
    def cli(**kwargs):
        _ok(**kwargs)

    return cli


def test_r3_requires_message_reports_first_missing():
    result = CliRunner().invoke(_requires_cli(), ["--password", "pw"])
    assert result.exit_code == 2
    assert "Error: '--password' requires '--user'." in result.output


def test_r3_partial_requirement_reports_remaining_missing():
    result = CliRunner().invoke(_requires_cli(), ["--password", "pw", "--user", "u"])
    assert result.exit_code == 2
    assert "Error: '--password' requires '--host'." in result.output


def test_r3_all_required_present_succeeds():
    result = CliRunner().invoke(
        _requires_cli(), ["--host", "h", "--password", "pw", "--user", "u"]
    )
    assert result.exit_code == 0, result.output
    assert "('password', 'pw')" in result.output


def test_r3_not_checked_when_option_absent():
    result = CliRunner().invoke(_requires_cli(), ["--user", "u"])
    assert result.exit_code == 0, result.output


# R4 -------------------------------------------------------------------------


def test_r4_default_map_does_not_trigger_conflict():
    cli = _conflict_cli()
    result = CliRunner().invoke(
        cli, ["--output", "f.txt"], default_map={"table": True, "as_json": True}
    )
    assert result.exit_code == 0, result.output


def test_r4_defaults_do_not_satisfy_requires():
    @click.command()
    @click.option("--password", requires=["user"])
    @click.option("--user", default="admin")
    def cli(**kwargs):
        _ok(**kwargs)

    runner = CliRunner()
    result = runner.invoke(cli, ["--password", "pw"])
    assert result.exit_code == 2
    assert "Error: '--password' requires '--user'." in result.output
    result = runner.invoke(cli, ["--password", "pw"], default_map={"user": "root"})
    assert result.exit_code == 2
    assert "Error: '--password' requires '--user'." in result.output


def test_r4_environment_counts_as_provided():
    @click.command()
    @click.option("--password", requires=["user"], conflicts_with=["token"])
    @click.option("--user", envvar="APP_USER")
    @click.option("--token", envvar="APP_TOKEN")
    def cli(**kwargs):
        _ok(**kwargs)

    runner = CliRunner()
    result = runner.invoke(cli, ["--password", "pw"], env={"APP_USER": "bob"})
    assert result.exit_code == 0, result.output
    result = runner.invoke(
        cli, ["--password", "pw"], env={"APP_USER": "bob", "APP_TOKEN": "t"}
    )
    assert result.exit_code == 2
    assert "Error: '--password' cannot be used together with '--token'." in (
        result.output
    )


def test_r4_prompt_counts_as_provided():
    @click.command()
    @click.option("--name", prompt=True, conflicts_with=["quiet"])
    @click.option("--quiet", is_flag=True)
    def cli(**kwargs):
        _ok(**kwargs)

    result = CliRunner().invoke(cli, ["--quiet"], input="bob\n")
    assert result.exit_code == 2
    assert "Error: '--name' cannot be used together with '--quiet'." in result.output


def test_r4_secondary_flag_counts_as_provided():
    @click.command()
    @click.option("--color/--no-color", conflicts_with=["plain"])
    @click.option("--plain", is_flag=True)
    def cli(**kwargs):
        _ok(**kwargs)

    runner = CliRunner()
    result = runner.invoke(cli, ["--plain", "--no-color"])
    assert result.exit_code == 2
    assert "Error: '--color' cannot be used together with '--plain'." in result.output
    result = runner.invoke(cli, ["--plain"])
    assert result.exit_code == 0, result.output


# R5 -------------------------------------------------------------------------


def test_r5_other_usage_errors_take_precedence():
    @click.command()
    @click.option("--password", requires=["user"])
    @click.option("--user")
    @click.option("--retries", type=int)
    def cli(**kwargs):
        _ok(**kwargs)

    result = CliRunner().invoke(cli, ["--password", "pw", "--retries", "abc"])
    assert result.exit_code == 2
    assert "Invalid value for '--retries'" in result.output
    assert "requires" not in result.output


def test_r5_options_checked_in_declaration_order():
    @click.command()
    @click.option("--first", conflicts_with=["other"])
    @click.option("--other")
    @click.option("--second", requires=["needed"])
    @click.option("--needed")
    def cli(**kwargs):
        _ok(**kwargs)

    result = CliRunner().invoke(
        cli, ["--second", "s", "--other", "o", "--first", "f"]
    )
    assert result.exit_code == 2
    assert "Error: '--first' cannot be used together with '--other'." in (
        result.output
    )
    assert "requires" not in result.output


def test_r5_conflicts_checked_before_requires():
    @click.command()
    @click.option("--a", requires=["b"], conflicts_with=["c"])
    @click.option("--b")
    @click.option("--c")
    def cli(**kwargs):
        _ok(**kwargs)

    result = CliRunner().invoke(cli, ["--a", "1", "--c", "3"])
    assert result.exit_code == 2
    assert "Error: '--a' cannot be used together with '--c'." in result.output
    assert "requires" not in result.output


# R6 -------------------------------------------------------------------------


def test_r6_unknown_name_in_conflicts_with():
    @click.command()
    @click.option("--a", conflicts_with=["nope"])
    def cli(**kwargs):
        pass

    with pytest.raises(
        TypeError, match=re.escape("'--a' references unknown option 'nope'.")
    ):
        cli.make_context("cli", [])


def test_r6_unknown_name_in_requires_even_when_not_provided():
    @click.command()
    @click.option("-v", "--verbose", is_flag=True, requires=["log_file"])
    @click.option("--log", "log_path")
    def cli(**kwargs):
        pass

    with pytest.raises(
        TypeError,
        match=re.escape("'-v' / '--verbose' references unknown option 'log_file'."),
    ):
        cli.make_context("cli", [])


def test_r6_argument_name_is_not_an_option():
    @click.command()
    @click.option("--a", requires=["src"])
    @click.argument("src", required=False)
    def cli(**kwargs):
        pass

    result = CliRunner().invoke(cli, ["--a", "1", "file"])
    assert isinstance(result.exception, TypeError)
    assert "'--a' references unknown option 'src'." in str(result.exception)


# R7 -------------------------------------------------------------------------


def test_r7_resilient_parsing_ignores_conflicts():
    cli = _conflict_cli()
    ctx = cli.make_context("cli", ["--json", "-o", "x"], resilient_parsing=True)
    assert ctx.params["output"] == "x"
    assert ctx.params["as_json"] is True


def test_r7_resilient_parsing_ignores_requires():
    cli = _requires_cli()
    ctx = cli.make_context("cli", ["--password", "pw"], resilient_parsing=True)
    assert ctx.params["password"] == "pw"
    assert ctx.params["user"] is None
