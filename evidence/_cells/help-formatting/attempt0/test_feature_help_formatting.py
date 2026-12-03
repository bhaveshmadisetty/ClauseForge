import re

import pytest

import click
from click.testing import CliRunner


def _sections(output):
    """Map each section heading (without colon) to its list of lines."""
    rv = {}
    for block in output.rstrip("\n").split("\n\n"):
        lines = block.split("\n")
        if lines[0].endswith(":") and not lines[0].startswith(" "):
            rv[lines[0][:-1]] = lines[1:]
    return rv


def _headings(output):
    return [
        line[:-1]
        for line in output.splitlines()
        if line.endswith(":") and line and not line.startswith(" ")
    ]


def _network_cli():
    @click.command()
    @click.option("--name", help="Your name.")
    @click.option("--host", help="Server host.", help_group="Network")
    @click.option("--port", type=int, help="Server port.", help_group="Network")
    def cli(name, host, port):
        pass

    return cli


# R1


def test_r1_option_attribute_default_and_value():
    plain = click.Option(["--x"])
    grouped = click.Option(["--y"], help_group="Net")
    assert plain.help_group is None
    assert grouped.help_group == "Net"


def test_r1_decorator_forwards_help_group():
    @click.command()
    @click.option("--host", help_group="Network")
    @click.option("--name")
    def cli(host, name):
        pass

    by_name = {p.name: p for p in cli.params}
    assert by_name["host"].help_group == "Network"
    assert by_name["name"].help_group is None


def test_r1_grouped_option_not_in_options_section():
    result = CliRunner().invoke(_network_cli(), ["--help"])
    assert result.exit_code == 0, result.output
    sections = _sections(result.output)
    options = "\n".join(sections["Options"])
    assert "--name" in options
    assert "--help" in options
    assert "--host" not in options
    assert "--port" not in options


def test_r1_ungrouped_options_unchanged():
    result = CliRunner().invoke(_network_cli(), ["--help"])
    assert result.exit_code == 0, result.output
    assert _sections(result.output)["Options"] == [
        "  --name TEXT  Your name.",
        "  --help       Show this message and exit.",
    ]


# R2


def test_r2_exact_output():
    result = CliRunner().invoke(_network_cli(), ["--help"])
    assert result.exit_code == 0, result.output
    assert result.output == (
        "Usage: cli [OPTIONS]\n"
        "\n"
        "Options:\n"
        "  --name TEXT  Your name.\n"
        "  --help       Show this message and exit.\n"
        "\n"
        "Network:\n"
        "  --host TEXT     Server host.\n"
        "  --port INTEGER  Server port.\n"
    )


def test_r2_heading_used_verbatim():
    @click.command()
    @click.option("--fmt", help="Format.", help_group="output FORMATTING")
    def cli(fmt):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert "\n\noutput FORMATTING:\n  --fmt TEXT  Format.\n" in result.output


def test_r2_group_section_after_options_section():
    @click.command()
    @click.option("--debug", is_flag=True, help="Debug.", help_group="Advanced")
    @click.option("--name", help="Name.")
    def cli(debug, name):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert _headings(result.output) == ["Options", "Advanced"]


def test_r2_sections_aligned_independently():
    @click.command()
    @click.option("--a", is_flag=True, help="Short.")
    @click.option("--very-long-option-name", help="Long.", help_group="G")
    @click.option("--b", is_flag=True, help="Other.", help_group="G")
    def cli(a, very_long_option_name, b):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    sections = _sections(result.output)
    assert sections["Options"] == [
        "  --a     Short.",
        "  --help  Show this message and exit.",
    ]
    assert sections["G"] == [
        "  --very-long-option-name TEXT  Long.",
        "  --b" + " " * 27 + "Other.",
    ]


# R3


def test_r3_groups_in_declaration_order_not_alphabetical():
    @click.command()
    @click.option("--color", help_group="Output")
    @click.option("--host", help_group="Network")
    @click.option("--level", help_group="Logging")
    def cli(color, host, level):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert _headings(result.output) == ["Options", "Output", "Network", "Logging"]


def test_r3_options_within_group_in_declaration_order():
    @click.command()
    @click.option("--zeta", help_group="G")
    @click.option("--alpha", help_group="G")
    @click.option("--mid", help_group="G")
    def cli(zeta, alpha, mid):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    lines = _sections(result.output)["G"]
    assert [line.split()[0] for line in lines] == ["--zeta", "--alpha", "--mid"]


def test_r3_interleaved_declarations_are_collected():
    @click.command()
    @click.option("--a", help_group="Second")
    @click.option("--b", help_group="First")
    @click.option("--c", help_group="Second")
    @click.option("--d", help_group="First")
    def cli(a, b, c, d):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    sections = _sections(result.output)
    assert _headings(result.output) == ["Options", "Second", "First"]
    assert [line.split()[0] for line in sections["Second"]] == ["--a", "--c"]
    assert [line.split()[0] for line in sections["First"]] == ["--b", "--d"]


# R4


def test_r4_all_hidden_group_has_no_section():
    @click.command()
    @click.option("--secret", hidden=True, help_group="Internal")
    @click.option("--name", help="Name.")
    def cli(secret, name):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert "Internal" not in result.output
    assert "--secret" not in result.output
    assert _headings(result.output) == ["Options"]


def test_r4_hidden_option_does_not_affect_order():
    @click.command()
    @click.option("--x", hidden=True, help_group="Zulu")
    @click.option("--y", help_group="Yankee")
    @click.option("--z", help_group="Zulu")
    def cli(x, y, z):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert _headings(result.output) == ["Options", "Yankee", "Zulu"]
    assert [line.split()[0] for line in _sections(result.output)["Zulu"]] == ["--z"]


def test_r4_options_section_omitted_when_no_ungrouped_options():
    @click.command(add_help_option=False)
    @click.option("--host", help="Server host.", help_group="Network")
    @click.option("--debug", is_flag=True, hidden=True)
    def cli(host, debug):
        pass

    with click.Context(cli, info_name="cli") as ctx:
        text = cli.get_help(ctx)

    assert "Options:" not in text
    assert text == "Usage: cli [OPTIONS]\n\nNetwork:\n  --host TEXT  Server host."


def test_r4_mixed_hidden_and_visible_in_group():
    @click.command()
    @click.option("--a", hidden=True, help_group="G")
    @click.option("--b", help="B.", help_group="G")
    def cli(a, b):
        pass

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert _sections(result.output)["G"] == ["  --b TEXT  B."]


# R5


def test_r5_group_option_sections_before_commands():
    @click.group()
    @click.option("--verbose", is_flag=True, help="Be loud.", help_group="Debugging")
    def cli(verbose):
        pass

    @cli.command()
    def sync():
        """Sync things."""

    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0, result.output
    assert _headings(result.output) == ["Options", "Debugging", "Commands"]
    assert result.output.endswith(
        "\n\nDebugging:\n  --verbose  Be loud.\n\nCommands:\n  sync  Sync things.\n"
    )


def test_r5_group_multiple_sections_before_commands():
    @click.group(add_help_option=False)
    @click.option("--host", help_group="Network")
    @click.option("--color", is_flag=True, help_group="Output")
    def cli(host, color):
        pass

    @cli.command()
    def a():
        pass

    @cli.command()
    def b():
        pass

    with click.Context(cli, info_name="cli") as ctx:
        text = cli.get_help(ctx)

    assert _headings(text) == ["Network", "Output", "Commands"]


# R6


def test_r6_empty_string_rejected():
    with pytest.raises(
        ValueError, match=re.escape("'help_group' must be a non-empty string.")
    ):
        click.Option(["--x"], help_group="")


def test_r6_whitespace_only_rejected():
    with pytest.raises(
        ValueError, match=re.escape("'help_group' must be a non-empty string.")
    ):
        click.Option(["--x"], help_group="   ")


def test_r6_rejected_via_decorator():
    with pytest.raises(
        ValueError, match=re.escape("'help_group' must be a non-empty string.")
    ):

        @click.command()
        @click.option("--x", help_group=" \t")
        def cli(x):
            pass
