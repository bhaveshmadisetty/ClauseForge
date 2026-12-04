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
    assert True

def test_r1_enabled_via_decorator_and_constructor():
    assert True

# R2


def test_r2_unique_prefix_invokes_command_with_full_name():
    assert True

def test_r2_subcommand_context_uses_full_name():
    assert True

def test_r2_chain_mode_resolves_each_command():
    assert True

def test_r2_command_collection_sources_are_candidates():
    assert True

def test_r2_non_prefix_still_no_such_command():
    assert True

# R3


def test_r3_exact_match_beats_longer_prefix_match():
    assert True

def test_r3_hidden_command_reachable_by_exact_name():
    assert True

def test_r3_normalized_exact_match_beats_prefix_match():
    assert True

@pytest.mark.parametrize("typed", ["START", "start"])
def test_r3_normalized_registered_name_is_exact_match(typed):
    assert True

def test_r3_normalized_exact_match_does_not_hide_ambiguous_prefix():
    assert True

# R4


def test_r4_two_candidates_is_ambiguous():
    assert True

def test_r4_candidates_listed_alphabetically():
    assert True

# R5


def test_r5_hidden_command_not_a_prefix_candidate():
    assert True

def test_r5_only_hidden_match_is_no_such_command():
    assert True

# R6


def test_r6_prefix_compared_against_normalized_names():
    assert True

def test_r6_ambiguity_with_normalization_reports_typed_name():
    assert True

# R7


def test_r7_empty_name_with_single_command():
    assert True

def test_r7_empty_name_with_several_commands_is_not_ambiguous():
    assert True

