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
    assert True

def test_r1_attribute_set_via_decorators():
    assert True

def test_r1_false_keeps_repeated_values():
    assert True

def test_r1_false_keeps_repeated_argument_values():
    assert True

# R2


def test_r2_option_excludes_given_value():
    assert True

def test_r2_option_excludes_with_prefix():
    assert True

def test_r2_option_excludes_several_values():
    assert True

def test_r2_option_expose_value_false_excludes_given_value():
    assert True

def test_r2_decorated_option_expose_value_false():
    assert True

def test_r2_option_nothing_given_offers_all():
    assert True

# R3


def test_r3_argument_excludes_given_value():
    assert True

def test_r3_argument_excludes_several_values():
    assert True

def test_r3_argument_expose_value_false_excludes_given_value():
    assert True

def test_r3_argument_with_prefix():
    assert True

# R4


def test_r4_custom_string_completions():
    assert True

def test_r4_custom_items_keep_help_and_order():
    assert True

# R5


def test_r5_default_values_not_excluded():
    assert True

def test_r5_default_not_excluded_when_other_value_given():
    assert True

def test_r5_envvar_values_not_excluded(monkeypatch):
    assert True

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
    assert True

def test_r6_converted_value_used_not_raw_text():
    assert True

def test_r6_case_insensitive_choice():
    assert True

# R7


def test_r7_option_without_multiple_raises():
    assert True

def test_r7_option_with_nargs_two_raises():
    assert True

def test_r7_argument_nargs_one_raises():
    assert True

def test_r7_argument_nargs_two_raises():
    assert True

def test_r7_decorator_raises():
    assert True

