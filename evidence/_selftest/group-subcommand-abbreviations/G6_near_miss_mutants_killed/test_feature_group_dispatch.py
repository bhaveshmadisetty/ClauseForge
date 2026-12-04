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


