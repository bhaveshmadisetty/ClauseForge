import re

import pytest


def test_r1_ordinary_attribute_and_sections():
    """PREDICTION: @click.option('--verbose') plus '--color'/'--width' with help_group='Output formatting' -> attribute values None / 'Output formatting'; help shows --verbose and --help under 'Options:', --color and --width under 'Output formatting:' after Options. BASIS: R1 'stored on the instance as the help_group attribute (None when not given)', 'not listed in the default Options: section'; R2 'heading is the group name used verbatim ... followed by a colon', 'rendered after the Options: section'."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--verbose", is_flag=True, help="Be loud.")
    @click.option("--color", is_flag=True, help="Use color.", help_group="Output formatting")
    @click.option("--width", type=int, help="Width.", help_group="Output formatting")
    def cli(verbose, color, width):
        pass

    by_name = {p.name: p for p in cli.params}
    assert by_name["verbose"].help_group is None
    assert by_name["color"].help_group == "Output formatting"
    assert by_name["width"].help_group == "Output formatting"
    assert click.Option(["--x"]).help_group is None

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    out = result.output
    options_part, _, group_part = out.partition("\nOutput formatting:\n")
    assert "\nOptions:\n" in options_part
    assert "--verbose" in options_part
    assert "--help" in options_part
    assert "--color" not in options_part
    assert "--width" not in options_part
    assert "--color" in group_part
    assert "--width INTEGER" in group_part
    assert "--verbose" not in group_part
    assert out.count("Output formatting:") == 1


def test_r3_tricky_interleaved_and_hidden_ordering():
    """PREDICTION: params declared as --h1 (Beta, hidden), --a1 (Alpha), --b1 (Beta), --a2 (Alpha), --b2 (Beta), --g1 (Gamma, hidden) -> 'Alpha:' section precedes 'Beta:', Alpha lists --a1 then --a2, Beta lists --b1 then --b2 only, no 'Gamma:' heading and no --h1/--g1. BASIS: R3 'order in which each group's first visible option appears', 'options are listed in declaration order, even when ... interleaved'; R4 'a hidden option does not influence the order', 'a group whose options are all hidden produces no section (and no heading)'."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--h1", hidden=True, help="Hidden beta.", help_group="Beta")
    @click.option("--a1", help="A one.", help_group="Alpha")
    @click.option("--b1", help="B one.", help_group="Beta")
    @click.option("--a2", help="A two.", help_group="Alpha")
    @click.option("--b2", help="B two.", help_group="Beta")
    @click.option("--g1", hidden=True, help="Hidden gamma.", help_group="Gamma")
    def cli(**kwargs):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    out = result.output
    assert "Gamma" not in out
    assert "--h1" not in out
    assert "--g1" not in out
    i_opts = out.index("\nOptions:\n")
    i_alpha = out.index("\nAlpha:\n")
    i_beta = out.index("\nBeta:\n")
    assert i_opts < i_alpha < i_beta
    alpha = out[i_alpha:i_beta]
    beta = out[i_beta:]
    assert alpha.index("--a1") < alpha.index("--a2")
    assert "--b1" not in alpha and "--b2" not in alpha
    assert beta.index("--b1") < beta.index("--b2")
    assert "--a1" not in beta and "--a2" not in beta


def test_r4_tricky_no_ungrouped_options_omits_options_section():
    """PREDICTION: add_help_option=False with --host TEXT / --port INTEGER both in group 'Network' -> help is exactly 'Usage: cli [OPTIONS]\\n\\nNetwork:\\n  --host TEXT     Server host.\\n  --port INTEGER  Server port.\\n' (no 'Options:' heading). BASIS: R4 'If a command has no visible ungrouped option ... the Options: section is omitted entirely while the group sections are still rendered'; R2 formatting 'a blank line before the heading, entries indented by two spaces'."""
    import click

    @click.command(add_help_option=False)
    @click.option("--host", help="Server host.", help_group="Network")
    @click.option("--port", type=int, help="Server port.", help_group="Network")
    def cli(host, port):
        pass

    ctx = click.Context(cli, info_name="cli")
    help_text = cli.get_help(ctx)
    assert "Options:" not in help_text
    assert help_text == (
        "Usage: cli [OPTIONS]\n"
        "\n"
        "Network:\n"
        "  --host TEXT     Server host.\n"
        "  --port INTEGER  Server port."
    )


def test_r5_tricky_group_sections_before_commands():
    """PREDICTION: click.Group with ungrouped --debug, '--retries' in group 'Network', and subcommand 'sync' -> 'Options:' then 'Network:' then 'Commands:' in that order, 'sync' listed under Commands. BASIS: R5 'all option sections (Options: and every group section) are rendered before the Commands: section'; R2 'rendered after the Options: section'."""
    import click
    from click.testing import CliRunner

    @click.group()
    @click.option("--debug", is_flag=True, help="Debug mode.")
    @click.option("--retries", type=int, help="Retry count.", help_group="Network")
    def cli(debug, retries):
        pass

    @cli.command()
    def sync():
        """Sync things."""

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    out = result.output
    i_opts = out.index("\nOptions:\n")
    i_net = out.index("\nNetwork:\n")
    i_cmds = out.index("\nCommands:\n")
    assert i_opts < i_net < i_cmds
    assert "--retries" in out[i_net:i_cmds]
    assert "--retries" not in out[i_opts:i_net]
    assert "sync" in out[i_cmds:]


def test_r6_tricky_whitespace_group_rejected_via_decorator():
    """PREDICTION: @click.option('--x', help_group=' \\t ') and click.Option(['--y'], help_group='') -> ValueError "'help_group' must be a non-empty string." raised at option creation. BASIS: R6 'empty or whitespace-only string ... raises ValueError with the message ... when the option is created (this also applies when using @click.option)'."""
    import click

    msg = re.escape("'help_group' must be a non-empty string.")

    with pytest.raises(ValueError, match=msg):
        click.Option(["--y"], help_group="")

    with pytest.raises(ValueError, match=msg):

        @click.command()
        @click.option("--x", help_group=" \t ")
        def cli(x):
            pass


# AMBIGUITY: help_group=" Net " (non-empty with surrounding spaces). R2 says the
# heading is used verbatim with no trimming, so one reading renders " Net :"
# (write_heading adds the current indent in front). Another reading is that the
# section heading line could still be normalised by the formatter's indentation.
# Not probed beyond the R2 example.
#
# AMBIGUITY: a non-str help_group (e.g. 123) — R1 annotates `str | None` but R6 only
# specifies empty/whitespace strings; an implementation may raise (TypeError or
# ValueError) or accept and str() it.
