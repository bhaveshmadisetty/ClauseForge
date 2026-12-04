import pytest


def test_r2_ordinary_conflict_reported_from_declaring_side():
    """PREDICTION: --json conflicts_with "table"; invoking with `--table --json` -> exit code 2 and output
    contains "'--json' cannot be used together with '--table'.". BASIS: R2 "parsing fails with a
    click.UsageError (exit code 2 ...) whose message is {A} cannot be used together with {B}." and
    "enforced whatever order the options appear ... always reported from A's side"."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with="table")
    @click.option("--table", is_flag=True)
    def cli(as_json, table):
        click.echo("ran")

    result = CliRunner().invoke(cli, ["--table", "--json"])
    assert result.exit_code == 2
    assert "'--json' cannot be used together with '--table'." in result.output
    assert "ran" not in result.output


def test_r3_ordinary_requires_missing_and_satisfied():
    """PREDICTION: -p/--password requires "user"; `-p secret` -> exit 2 with
    "'-p' / '--password' requires '--user'."; `-p secret --user bob` -> exit 0. BASIS: R3 "{A} requires {B}"
    and "When all required options are provided, no error occurs"; R2 rendering "option strings, each in
    single quotes, joined by ` / `"."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--user")
    @click.option("-p", "--password", requires="user")
    def cli(user, password):
        click.echo(f"ok {user} {password}")

    runner = CliRunner()
    result = runner.invoke(cli, ["-p", "secret"])
    assert result.exit_code == 2
    assert "'-p' / '--password' requires '--user'." in result.output

    result = runner.invoke(cli, ["-p", "secret", "--user", "bob"])
    assert result.exit_code == 0
    assert "ok bob secret" in result.output


def test_r4_tricky_default_map_does_not_satisfy_but_envvar_does():
    """PREDICTION: --password requires "user"; with default_map={"user": "bob"} and `--password x` -> exit 2
    "'--password' requires '--user'."; with --user set only through its envvar -> exit 0. BASIS: R4 "Values
    coming from ... Context.default_map do not count ... neither ... satisfy a requirement" and "came from ...
    an environment variable" counts as provided."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--user", envvar="AUDIT_USER_NAME")
    @click.option("--password", requires="user")
    def cli(user, password):
        click.echo(f"ok {user}")

    runner = CliRunner()
    result = runner.invoke(cli, ["--password", "x"], default_map={"user": "bob"})
    assert result.exit_code == 2
    assert "'--password' requires '--user'." in result.output

    result = runner.invoke(cli, ["--password", "x"], env={"AUDIT_USER_NAME": "alice"})
    assert result.exit_code == 0
    assert "ok alice" in result.output


def test_r5_tricky_first_violation_order():
    """PREDICTION: --a (first decorator) conflicts_with ("x", "y") and requires "z"; --b (second decorator)
    requires "z"; invoking `--b --y --x --a` -> exit 2 and the only error is
    "'--a' cannot be used together with '--x'.". BASIS: R5 "options are checked in the order they appear in
    the command's params list" and "conflicts_with check is performed before its requires check"; R2 "{B} is
    the first name in A's conflicts_with (in the order given) that is provided"."""
    import click
    from click.testing import CliRunner

    @click.command()
    @click.option("--a", is_flag=True, conflicts_with=("x", "y"), requires="z")
    @click.option("--b", is_flag=True, requires="z")
    @click.option("--x", is_flag=True)
    @click.option("--y", is_flag=True)
    @click.option("--z", is_flag=True)
    def cli(a, b, x, y, z):
        click.echo("ran")

    result = CliRunner().invoke(cli, ["--b", "--y", "--x", "--a"])
    assert result.exit_code == 2
    assert "'--a' cannot be used together with '--x'." in result.output
    assert "requires" not in result.output
    assert "'--y'." not in result.output


def test_r6_tricky_reference_to_argument_is_unknown():
    """PREDICTION: option --a with requires="src" where "src" is a click.argument, making a context with
    args ["value"] (no option given) -> TypeError "'--a' references unknown option 'src'.". BASIS: R6 "does
    not match the name of any Option ... (including names of arguments, which are not options), parsing the
    command raises TypeError ... whether or not any option was provided"."""
    import click

    @click.command()
    @click.option("--a", is_flag=True, requires="src")
    @click.argument("src")
    def cli(a, src):
        pass

    with pytest.raises(TypeError) as excinfo:
        cli.make_context("cli", ["value"])
    assert str(excinfo.value) == "'--a' references unknown option 'src'."


def test_r7_tricky_resilient_parsing_keeps_values():
    """PREDICTION: --json conflicts_with "table" and --user-pw requires "user"; make_context with
    ["--json", "--table", "--user-pw", "s"] and resilient_parsing=True -> no exception and ctx.params
    has as_json=True, table=True, user_pw="s", user=None. BASIS: R7 "violations are not reported and the
    context is created normally with all parsed values"."""
    import click

    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with="table")
    @click.option("--table", is_flag=True)
    @click.option("--user")
    @click.option("--user-pw", requires="user")
    def cli(as_json, table, user, user_pw):
        pass

    ctx = cli.make_context(
        "cli", ["--json", "--table", "--user-pw", "s"], resilient_parsing=True
    )
    assert ctx.params["as_json"] is True
    assert ctx.params["table"] is True
    assert ctx.params["user_pw"] == "s"
    assert ctx.params["user"] is None


# AMBIGUITY: Option with show_envvar=True and envvar set (e.g. --user with envvar="U", show_envvar=True).
# Option.get_error_hint appends " (env var: 'U')" in Click's other usage errors. Reading 1: "rendered as in
# Click's other usage errors" means the env var suffix is included in {A}/{B}. Reading 2: R2's explicit
# description ("its option strings, each in single quotes, joined by ` / `") excludes the suffix.
#
# AMBIGUITY: R6 under resilient_parsing=True (unknown referenced name). Reading 1: TypeError is still raised
# ("whether or not any option was provided" makes it a configuration error). Reading 2: R7 says the context
# "is created normally", so nothing is raised. R7 only mentions violations, but it is not explicit.
#
# AMBIGUITY: An option whose value comes from an environment variable that is set to the empty string.
# Click treats an empty envvar as unset in some paths; whether the source is ENVIRONMENT (provided) or
# DEFAULT (not provided) depends on existing Click behaviour, not decided by the instruction.
