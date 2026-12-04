import click
from click.testing import CliRunner


def test_r2_ordinary_basic_inherit_from_root():
    """PREDICTION: root group `--profile dev`, subcommand `--profile` with inherit=True
    and default "base", invoked as `--profile dev sub` -> subcommand sees "dev" and
    source is ParameterSource.INHERITED. BASIS: R2 "its value is taken from a parent
    context's parameter of the same name ... returns ParameterSource.INHERITED"."""
    from click.core import ParameterSource

    seen = {}

    @click.group()
    @click.option("--profile")
    def cli(profile):
        pass

    @cli.command()
    @click.option("--profile", default="base", inherit=True)
    @click.pass_context
    def sub(ctx, profile):
        seen["value"] = profile
        seen["source"] = ctx.get_parameter_source("profile")

    result = CliRunner().invoke(cli, ["--profile", "dev", "sub"])
    assert result.exit_code == 0, result.output
    assert seen["value"] == "dev"
    assert seen["source"] is ParameterSource.INHERITED


def test_r2_ordinary_inherited_value_converted_by_own_type():
    """PREDICTION: root `--level` (string type) given "7"; subcommand `--level`
    type=int, inherit=True -> subcommand receives int 7. BASIS: R2 "processed by
    the inheriting parameter like any other value (converted with its own type ...)"."""
    from click.core import ParameterSource

    seen = {}

    @click.group()
    @click.option("--level", type=str)
    def cli(level):
        pass

    @cli.command()
    @click.option("--level", type=int, inherit=True)
    @click.pass_context
    def sub(ctx, level):
        seen["value"] = level
        seen["source"] = ctx.get_parameter_source("level")

    result = CliRunner().invoke(cli, ["--level", "7", "sub"])
    assert result.exit_code == 0, result.output
    assert seen["value"] == 7
    assert isinstance(seen["value"], int)
    assert seen["source"] is ParameterSource.INHERITED


def test_r3_tricky_inherited_beats_subcommand_default_map():
    """PREDICTION: parent given `--profile dev` on command line; subcommand has a
    default_map entry {"sub": {"profile": "dm"}} and inherit=True -> subcommand sees
    "dev" with source INHERITED. BASIS: R3 "An inherited value wins over the
    subcommand's default_map entry"."""
    from click.core import ParameterSource

    seen = {}

    @click.group()
    @click.option("--profile")
    def cli(profile):
        pass

    @cli.command()
    @click.option("--profile", default="base", inherit=True)
    @click.pass_context
    def sub(ctx, profile):
        seen["value"] = profile
        seen["source"] = ctx.get_parameter_source("profile")

    result = CliRunner().invoke(
        cli, ["--profile", "dev", "sub"], default_map={"sub": {"profile": "dm"}}
    )
    assert result.exit_code == 0, result.output
    assert seen["value"] == "dev"
    assert seen["source"] is ParameterSource.INHERITED


def test_r4_tricky_middle_default_skipped_root_explicit_inherited():
    """PREDICTION: root `--level` given "a" on command line; middle group has
    `--level` with default "mid" not given; leaf `--level` inherit=True -> leaf
    sees "a" (middle's DEFAULT-sourced value is skipped). BASIS: R4 "A parent value
    whose source is DEFAULT ... is not inherited"; R5 "is skipped and the search
    continues with its parent"."""
    from click.core import ParameterSource

    seen = {}

    @click.group()
    @click.option("--level")
    def cli(level):
        pass

    @cli.group()
    @click.option("--level", default="mid")
    def middle(level):
        pass

    @middle.command()
    @click.option("--level", default="leaf", inherit=True)
    @click.pass_context
    def leaf(ctx, level):
        seen["value"] = level
        seen["source"] = ctx.get_parameter_source("level")

    result = CliRunner().invoke(cli, ["--level", "a", "middle", "leaf"])
    assert result.exit_code == 0, result.output
    assert seen["value"] == "a"
    assert seen["source"] is ParameterSource.INHERITED


def test_r6_tricky_string_inherit_uses_named_parent_param():
    """PREDICTION: parent has `--cfg X` and `--name Y` both given on command line;
    subcommand `--name` with inherit="cfg" -> subcommand's name is "X", not "Y".
    BASIS: R6 "it names the parent parameter to inherit from ... A parent parameter
    that has the inheriting parameter's own name is then not considered"."""
    from click.core import ParameterSource

    seen = {}

    @click.group()
    @click.option("--cfg")
    @click.option("--name")
    def cli(cfg, name):
        pass

    @cli.command()
    @click.option("--name", inherit="cfg")
    @click.pass_context
    def sub(ctx, name):
        seen["value"] = name
        seen["source"] = ctx.get_parameter_source("name")

    result = CliRunner().invoke(cli, ["--cfg", "X", "--name", "Y", "sub"])
    assert result.exit_code == 0, result.output
    assert seen["value"] == "X"
    assert seen["source"] is ParameterSource.INHERITED


def test_r7_tricky_prompt_suppressed_when_inherited_from_envvar_parent():
    """PREDICTION: parent `--token` filled from envvar TOKEN=secret (source
    ENVIRONMENT); subcommand `--token` with prompt=True and inherit=True, no stdin
    input -> no prompt shown, exit 0, value "secret". BASIS: R4 source "ENVIRONMENT"
    is inheritable; R7 "an inherited value counts as provided: no prompt is shown"."""
    from click.core import ParameterSource

    seen = {}

    @click.group()
    @click.option("--token", envvar="TOKEN")
    def cli(token):
        pass

    @cli.command()
    @click.option("--token", prompt="Enter token", inherit=True)
    @click.pass_context
    def sub(ctx, token):
        seen["value"] = token
        seen["source"] = ctx.get_parameter_source("token")

    result = CliRunner().invoke(cli, ["sub"], env={"TOKEN": "secret"}, input="")
    assert result.exit_code == 0, result.output
    assert "Enter token" not in result.output
    assert seen["value"] == "secret"
    assert seen["source"] is ParameterSource.INHERITED


# AMBIGUITY: Parent option is a flag/`multiple=True`/`nargs` option whose final value
# in ctx.params is a bool or tuple, and the inheriting parameter has a different
# shape (e.g. a non-multiple string option). One reading: the raw parent value is
# passed through the child's type conversion and may error or be stringified;
# another reading: the implementation adapts the value. The text says it is
# "processed ... like any other value" but does not decide how mismatched shapes behave.
#
# AMBIGUITY: Parent's parameter source is COMMANDLINE but its final value is None
# (e.g. a callback returning None). One reading: it is still inherited (source
# rules only), giving the child None with source INHERITED; another: None is treated
# as "no value" and the search continues / falls back to the child's default.
