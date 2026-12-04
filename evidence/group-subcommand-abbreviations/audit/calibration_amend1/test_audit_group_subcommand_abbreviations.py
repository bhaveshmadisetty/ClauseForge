def test_r2_ordinary_unique_prefix_resolves_full_name():
    """PREDICTION: group(allow_abbreviations=True) with `status` and `commit`; `cli stat` -> status
    runs, ctx.invoked_subcommand == "status", exit 0; `cli stat --help` shows
    `Usage: cli status [OPTIONS]`. BASIS: R2 "If exactly one candidate name starts with the typed
    name, that command is invoked as if its full name had been typed: ctx.invoked_subcommand is the
    full name and the subcommand's context info_name is the full name"."""
    import click
    from click.testing import CliRunner

    @click.group(allow_abbreviations=True)
    @click.pass_context
    def cli(ctx):
        click.echo(f"invoked={ctx.invoked_subcommand}")

    @cli.command()
    def status():
        click.echo("status-ran")

    @cli.command()
    def commit():
        click.echo("commit-ran")

    assert cli.allow_abbreviations is True

    runner = CliRunner()
    result = runner.invoke(cli, ["stat"])
    assert result.exit_code == 0, result.output
    assert "invoked=status" in result.output
    assert "status-ran" in result.output
    assert "commit-ran" not in result.output

    result = runner.invoke(cli, ["stat", "--help"])
    assert result.exit_code == 0, result.output
    assert "Usage: cli status [OPTIONS]" in result.output


def test_r4_ordinary_ambiguous_prefix_lists_sorted_matches():
    """PREDICTION: commands `push`, `pull`, `pop` with abbreviations; `cli pu` -> exit 2,
    `Error: Ambiguous command 'pu'. Possible matches: pull, push.` (pop excluded), nothing invoked.
    BASIS: R4 "more than one candidate name starts with the typed name ... usage error (exit code 2)
    ... matching command names sorted alphabetically and joined with ', '. No subcommand is
    invoked"."""
    import click
    from click.testing import CliRunner

    @click.group(allow_abbreviations=True)
    def cli():
        pass

    @cli.command()
    def push():
        click.echo("push-ran")

    @cli.command()
    def pull():
        click.echo("pull-ran")

    @cli.command()
    def pop():
        click.echo("pop-ran")

    result = CliRunner().invoke(cli, ["pu"])
    assert result.exit_code == 2
    assert "Error: Ambiguous command 'pu'. Possible matches: pull, push." in result.output
    assert "push-ran" not in result.output
    assert "pull-ran" not in result.output
    assert "pop-ran" not in result.output


def test_r5_tricky_hidden_sibling_does_not_cause_ambiguity():
    """PREDICTION: visible `status` and hidden `stash`; `cli st` -> status runs (no ambiguity),
    invoked_subcommand == "status". BASIS: R5 "Hidden commands are never prefix-match candidates:
    they neither cause ambiguity nor are reached by a prefix" combined with R2 "exactly one
    candidate"."""
    import click
    from click.testing import CliRunner

    @click.group(allow_abbreviations=True)
    @click.pass_context
    def cli(ctx):
        click.echo(f"invoked={ctx.invoked_subcommand}")

    @cli.command()
    def status():
        click.echo("status-ran")

    @cli.command(hidden=True)
    def stash():
        click.echo("stash-ran")

    result = CliRunner().invoke(cli, ["st"])
    assert result.exit_code == 0, result.output
    assert "invoked=status" in result.output
    assert "status-ran" in result.output
    assert "stash-ran" not in result.output
    assert "Ambiguous" not in result.output


def test_r3_tricky_hidden_exact_name_beats_visible_prefix_match():
    """PREDICTION: hidden `log` and visible `login`; `cli log` -> hidden `log` runs, exit 0,
    invoked_subcommand == "log" (login not run). BASIS: R3 "An exact match always takes precedence
    over prefix matching ... Hidden commands remain reachable by their exact name"."""
    import click
    from click.testing import CliRunner

    @click.group(allow_abbreviations=True)
    @click.pass_context
    def cli(ctx):
        click.echo(f"invoked={ctx.invoked_subcommand}")

    @cli.command(hidden=True)
    def log():
        click.echo("log-ran")

    @cli.command()
    def login():
        click.echo("login-ran")

    result = CliRunner().invoke(cli, ["log"])
    assert result.exit_code == 0, result.output
    assert "invoked=log" in result.output
    assert "log-ran" in result.output
    assert "login-ran" not in result.output


def test_r2_tricky_chain_abbreviates_every_subcommand():
    """PREDICTION: chain=True group with `build`, `test`, `deploy`; `cli bu te de` -> all three run
    in order build, test, deploy, exit 0. BASIS: R2 "This applies to every subcommand in chain=True
    groups"."""
    import click
    from click.testing import CliRunner

    @click.group(chain=True, allow_abbreviations=True)
    def cli():
        pass

    @cli.command()
    def build():
        click.echo("build-ran")

    @cli.command()
    def test():
        click.echo("test-ran")

    @cli.command()
    def deploy():
        click.echo("deploy-ran")

    result = CliRunner().invoke(cli, ["bu", "te", "de"])
    assert result.exit_code == 0, result.output
    lines = [line for line in result.output.splitlines() if line.endswith("-ran")]
    assert lines == ["build-ran", "test-ran", "deploy-ran"]


def test_r4_tricky_command_collection_ambiguity_across_sources():
    """PREDICTION: CommandCollection(allow_abbreviations=True) over source A (`status`) and source B
    (`start`); `cli star` -> start runs; `cli st` -> exit 2 with
    `Ambiguous command 'st'. Possible matches: start, status.` BASIS: R1 "can be passed through ...
    click.CommandCollection(...)", R2 "commands provided by CommandCollection sources", R4."""
    import click
    from click.testing import CliRunner

    @click.group()
    def a():
        pass

    @a.command()
    def status():
        click.echo("status-ran")

    @click.group()
    def b():
        pass

    @b.command()
    def start():
        click.echo("start-ran")

    cli = click.CommandCollection(name="cli", sources=[a, b], allow_abbreviations=True)
    assert cli.allow_abbreviations is True

    runner = CliRunner()
    result = runner.invoke(cli, ["star"])
    assert result.exit_code == 0, result.output
    assert "start-ran" in result.output
    assert "status-ran" not in result.output

    result = runner.invoke(cli, ["st"])
    assert result.exit_code == 2
    assert "Ambiguous command 'st'. Possible matches: start, status." in result.output
    assert "start-ran" not in result.output
    assert "status-ran" not in result.output


# AMBIGUITY: "sorted alphabetically" with mixed-case registered names, e.g. commands `beta` and
# `Alpha` (no normalize func) is not exercised since neither shares a prefix; but with
# token_normalize_func=str.lower and commands `apple`, `Apricot`, typing `ap` -> the list could be
# sorted case-sensitively ("Apricot, apple") or case-insensitively/by normalized form
# ("apple, Apricot"). Both readings of "alphabetically" are plausible.
#
# AMBIGUITY: with token_normalize_func=str.lower and two registered commands `Start` and `START`,
# typing `start` (no direct match for the lowercase name) -> both have a normalized registered
# name equal to the normalized typed name. R3 says such a command "counts as an exact match" but
# does not say which one wins or whether this is an ambiguity error.
