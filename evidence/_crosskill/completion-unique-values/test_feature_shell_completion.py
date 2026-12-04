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


def test_r1_attribute_set_via_decorators():
    @click.command()
    @click.option("--tag", multiple=True, complete_unique=True)
    @click.argument("files", nargs=-1, complete_unique=True)
    def cli(tag, files):
        pass

    by_name = {p.name: p for p in cli.params}
    assert by_name["tag"].complete_unique is True
    assert by_name["files"].complete_unique is True


def test_r1_false_keeps_repeated_values():
    cli = _tag_cli(complete_unique=False)
    assert _words(cli, ["--tag", "a", "--tag"], "") == ["a", "ab", "b"]


def test_r1_false_keeps_repeated_argument_values():
    cli = _files_cli(complete_unique=False)
    assert _words(cli, ["x"], "") == ["x", "y", "z"]


# R2


def test_r2_option_excludes_given_value():
    cli = _tag_cli(complete_unique=True)
    assert _words(cli, ["--tag", "a", "--tag"], "") == ["ab", "b"]


def test_r2_option_excludes_with_prefix():
    cli = _tag_cli(complete_unique=True)
    assert _words(cli, ["--tag", "a", "--tag"], "a") == ["ab"]


def test_r2_option_excludes_several_values():
    cli = _tag_cli(complete_unique=True)
    assert _words(cli, ["--tag", "b", "--tag", "a", "--tag"], "") == ["ab"]


def test_r2_option_expose_value_false_excludes_given_value():
    cli = _tag_cli(complete_unique=True, expose_value=False)
    assert _words(cli, ["--tag", "a", "--tag"], "") == ["ab", "b"]


def test_r2_decorated_option_expose_value_false():
    @click.command()
    @click.option(
        "--tag",
        type=click.Choice(["red", "green"]),
        multiple=True,
        complete_unique=True,
        expose_value=False,
    )
    def cli():
        pass

    assert _words(cli, ["--tag", "red", "--tag"], "") == ["green"]


def test_r2_option_nothing_given_offers_all():
    cli = _tag_cli(complete_unique=True)
    assert _words(cli, ["--tag"], "") == ["a", "ab", "b"]


# R3


def test_r3_argument_excludes_given_value():
    cli = _files_cli(complete_unique=True)
    assert _words(cli, ["x"], "") == ["y", "z"]


def test_r3_argument_excludes_several_values():
    cli = _files_cli(complete_unique=True)
    assert _words(cli, ["z", "x"], "") == ["y"]


def test_r3_argument_expose_value_false_excludes_given_value():
    cli = _files_cli(complete_unique=True, expose_value=False)
    assert _words(cli, ["z", "x"], "") == ["y"]


def test_r3_argument_with_prefix():
    cli = _files_cli(complete_unique=True)
    assert _words(cli, ["y"], "y") == []


# R4


def test_r4_custom_string_completions():
    def complete(ctx, param, incomplete):
        return ["one", "two", "three"]

    cli = click.Command(
        "cli",
        params=[
            click.Option(
                ["--name"],
                multiple=True,
                shell_complete=complete,
                complete_unique=True,
            )
        ],
    )
    assert _words(cli, ["--name", "two", "--name"], "") == ["one", "three"]


def test_r4_custom_items_keep_help_and_order():
    def complete(ctx, param, incomplete):
        return [
            CompletionItem("zeta", help="last letter"),
            CompletionItem("alpha", help="first letter"),
            CompletionItem("mu", help="middle letter"),
        ]

    cli = click.Command(
        "cli",
        params=[
            click.Argument(
                ["names"], nargs=-1, shell_complete=complete, complete_unique=True
            )
        ],
    )
    out = _completions(cli, ["alpha"], "")
    assert [c.value for c in out] == ["zeta", "mu"]
    assert [c.help for c in out] == ["last letter", "middle letter"]


# R5


def test_r5_default_values_not_excluded():
    cli = _tag_cli(complete_unique=True, default=("a",))
    assert _words(cli, ["--tag"], "") == ["a", "ab", "b"]


def test_r5_default_not_excluded_when_other_value_given():
    cli = _tag_cli(complete_unique=True, default=("a",))
    assert _words(cli, ["--tag", "b", "--tag"], "") == ["a", "ab"]


def test_r5_envvar_values_not_excluded(monkeypatch):
    monkeypatch.setenv("CU_TEST_TAGS", "a b")
    cli = _tag_cli(complete_unique=True, envvar="CU_TEST_TAGS")
    assert _words(cli, ["--tag"], "") == ["a", "ab", "b"]


# R6


def _int_cli(candidates):
    def complete(ctx, param, incomplete):
        return list(candidates)

    return click.Command(
        "cli",
        params=[
            click.Option(
                ["--n"],
                type=int,
                multiple=True,
                shell_complete=complete,
                complete_unique=True,
            )
        ],
    )


def test_r6_int_values_compared_as_strings():
    cli = _int_cli(["1", "2", "3"])
    assert _words(cli, ["--n", "1", "--n", "3", "--n"], "") == ["2"]


def test_r6_converted_value_used_not_raw_text():
    cli = _int_cli(["1", "01", "2"])
    assert _words(cli, ["--n", "01", "--n"], "") == ["01", "2"]


def test_r6_case_insensitive_choice():
    cli = click.Command(
        "cli",
        params=[
            click.Option(
                ["--color"],
                multiple=True,
                type=click.Choice(["red", "green", "blue"], case_sensitive=False),
                complete_unique=True,
            )
        ],
    )
    assert _words(cli, ["--color", "RED", "--color"], "") == ["green", "blue"]


# R7


def test_r7_option_without_multiple_raises():
    with pytest.raises(TypeError, match=re.escape(MESSAGE)):
        click.Option(["--x"], complete_unique=True)


def test_r7_option_with_nargs_two_raises():
    with pytest.raises(TypeError, match=re.escape(MESSAGE)):
        click.Option(["--x"], nargs=2, complete_unique=True)


def test_r7_argument_nargs_one_raises():
    with pytest.raises(TypeError, match=re.escape(MESSAGE)):
        click.Argument(["x"], complete_unique=True)


def test_r7_argument_nargs_two_raises():
    with pytest.raises(TypeError, match=re.escape(MESSAGE)):
        click.Argument(["x"], nargs=2, complete_unique=True)


def test_r7_decorator_raises():
    with pytest.raises(TypeError, match=re.escape(MESSAGE)):

        @click.command()
        @click.option("--x", complete_unique=True)
        def cli(x):
            pass
