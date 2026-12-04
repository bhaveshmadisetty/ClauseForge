import pytest

import click
from click.testing import CliRunner


def _make_cli(names, hidden=(), context_settings=None, chain=False):
    @click.group(
        allow_abbreviations=True, context_settings=context_settings, chain=chain
    )
    @click.pass_context
    def cli(ctx):
        click.echo(f"group:{ctx.invoked_subcommand}")

    for name in names:

        def callback(name=name):
            click.echo(f"ran:{name}")

        cli.add_command(click.Command(name, callback=callback, hidden=name in hidden))

    return cli


# R1


def test_r1_default_is_disabled():
    cli = click.Group("cli")
    assert cli.allow_abbreviations is False

    @cli.command()
    def status():
        click.echo("ran:status")

    result = CliRunner().invoke(cli, ["sta"])
    assert result.exit_code == 2
    assert "No such command 'sta'." in result.output


def test_r1_enabled_via_decorator_and_constructor():
    @click.group(allow_abbreviations=True)
    def cli():
        pass

    assert cli.allow_abbreviations is True
    assert click.Group("g", allow_abbreviations=True).allow_abbreviations is True


# R2


def test_r2_unique_prefix_invokes_command_with_full_name():
    cli = _make_cli(["status", "build"])
    result = CliRunner().invoke(cli, ["sta"])
    assert result.exit_code == 0, result.output
    assert result.output == "group:status\nran:status\n"


def test_r2_subcommand_context_uses_full_name():
    cli = _make_cli(["status", "build"])
    result = CliRunner().invoke(cli, ["b", "--help"])
    assert result.exit_code == 0, result.output
    assert "Usage: cli build [OPTIONS]" in result.output


def test_r2_chain_mode_resolves_each_command():
    cli = _make_cli(["status", "stop", "build"], chain=True)
    result = CliRunner().invoke(cli, ["sto", "sta", "bu"])
    assert result.exit_code == 0, result.output
    assert result.output == "group:*\nran:stop\nran:status\nran:build\n"


def test_r2_command_collection_sources_are_candidates():
    @click.group()
    def source():
        pass

    @source.command()
    def deploy():
        click.echo("ran:deploy")

    cli = click.CommandCollection("cli", sources=[source], allow_abbreviations=True)
    result = CliRunner().invoke(cli, ["dep"])
    assert result.exit_code == 0, result.output
    assert result.output == "ran:deploy\n"


def test_r2_non_prefix_still_no_such_command():
    cli = _make_cli(["status", "build"])
    result = CliRunner().invoke(cli, ["xyz"])
    assert result.exit_code == 2
    assert "No such command 'xyz'." in result.output


# R3


def test_r3_exact_match_beats_longer_prefix_match():
    cli = _make_cli(["log", "login"])
    result = CliRunner().invoke(cli, ["log"])
    assert result.exit_code == 0, result.output
    assert result.output == "group:log\nran:log\n"


def test_r3_hidden_command_reachable_by_exact_name():
    cli = _make_cli(["debug", "deploy"], hidden=("debug",))
    result = CliRunner().invoke(cli, ["debug"])
    assert result.exit_code == 0, result.output
    assert result.output == "group:debug\nran:debug\n"


def test_r3_normalized_exact_match_beats_prefix_match():
    cli = _make_cli(["log", "login"], context_settings={"token_normalize_func": str.lower})
    result = CliRunner().invoke(cli, ["LOG"])
    assert result.exit_code == 0, result.output
    assert result.output == "group:log\nran:log\n"


@pytest.mark.parametrize("typed", ["START", "start"])
def test_r3_normalized_registered_name_is_exact_match(typed):
    cli = _make_cli(
        ["Start", "Starter", "build"],
        context_settings={"token_normalize_func": str.lower},
    )
    result = CliRunner().invoke(cli, [typed])
    assert result.exit_code == 0, result.output
    assert result.output == "group:Start\nran:Start\n"


def test_r3_normalized_exact_match_does_not_hide_ambiguous_prefix():
    cli = _make_cli(
        ["Start", "Starter", "build"],
        context_settings={"token_normalize_func": str.lower},
    )
    result = CliRunner().invoke(cli, ["STA"])
    assert result.exit_code == 2
    assert "Ambiguous command 'STA'. Possible matches: Start, Starter." in (
        result.output
    )


# R4


def test_r4_two_candidates_is_ambiguous():
    cli = _make_cli(["status", "start", "build"])
    result = CliRunner().invoke(cli, ["st"])
    assert result.exit_code == 2
    assert "Error: Ambiguous command 'st'. Possible matches: start, status." in (
        result.output
    )
    assert "ran:" not in result.output


def test_r4_candidates_listed_alphabetically():
    cli = _make_cli(["pull", "push", "publish", "build"])
    result = CliRunner().invoke(cli, ["pu"])
    assert result.exit_code == 2
    assert "Ambiguous command 'pu'. Possible matches: publish, pull, push." in (
        result.output
    )
    assert "ran:" not in result.output


# R5


def test_r5_hidden_command_not_a_prefix_candidate():
    cli = _make_cli(["debug", "deploy"], hidden=("debug",))
    result = CliRunner().invoke(cli, ["de"])
    assert result.exit_code == 0, result.output
    assert result.output == "group:deploy\nran:deploy\n"


def test_r5_only_hidden_match_is_no_such_command():
    cli = _make_cli(["secret", "build"], hidden=("secret",))
    result = CliRunner().invoke(cli, ["sec"])
    assert result.exit_code == 2
    assert "No such command 'sec'." in result.output
    assert "ran:" not in result.output


# R6


def test_r6_prefix_compared_against_normalized_names():
    cli = _make_cli(["Status", "build"], context_settings={"token_normalize_func": str.lower})
    result = CliRunner().invoke(cli, ["STA"])
    assert result.exit_code == 0, result.output
    assert result.output == "group:Status\nran:Status\n"


def test_r6_ambiguity_with_normalization_reports_typed_name():
    cli = _make_cli(
        ["Start", "Status", "build"],
        context_settings={"token_normalize_func": str.lower},
    )
    result = CliRunner().invoke(cli, ["ST"])
    assert result.exit_code == 2
    assert "Ambiguous command 'ST'. Possible matches: Start, Status." in result.output


# R7


def test_r7_empty_name_with_single_command():
    cli = _make_cli(["run"])
    result = CliRunner().invoke(cli, [""])
    assert result.exit_code == 2
    assert "No such command ''." in result.output
    assert "ran:" not in result.output


def test_r7_empty_name_with_several_commands_is_not_ambiguous():
    cli = _make_cli(["run", "build"])
    result = CliRunner().invoke(cli, [""])
    assert result.exit_code == 2
    assert "No such command ''." in result.output
    assert "Ambiguous" not in result.output
