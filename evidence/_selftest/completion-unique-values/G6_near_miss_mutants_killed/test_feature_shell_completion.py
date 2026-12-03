import re

import pytest

import click
from click.shell_completion import CompletionItem
from click.shell_completion import ShellComplete

MESSAGE = "'complete_unique' requires 'multiple=True' or 'nargs=-1'."


def _completions(cli, args, incomplete):
    comp = ShellComplete(cli, {}, cli.name, "_CLICK_COMPLETE")
    return comp.get_completions(args, incomplete)


def _words(cli, args, incomplete):
    return [c.value for c in _completions(cli, args, incomplete)]


def _tag_cli(**kwargs):
    return click.Command(
        "cli",
        params=[
            click.Option(
                ["--tag"],
                multiple=True,
                type=click.Choice(["a", "ab", "b"]),
                **kwargs,
            )
        ],
    )


def _files_cli(**kwargs):
    return click.Command(
        "cli",
        params=[
            click.Argument(
                ["files"], nargs=-1, type=click.Choice(["x", "y", "z"]), **kwargs
            )
        ],
    )


# R1


def test_r1_default_is_false():
    opt = click.Option(["--tag"], multiple=True)
    arg = click.Argument(["files"], nargs=-1)
    assert opt.complete_unique is False
    assert arg.complete_unique is False


