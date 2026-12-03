import click
from click.testing import CliRunner


def _report(*names):
    def callback(**kwargs):
        ctx = click.get_current_context()
        click.echo(
            ";".join(
                f"{kwargs[n]!r}|{ctx.get_parameter_source(n).name}" for n in names
            )
        )

    return callback


def _two_level(child_params, parent_params=None):
    if parent_params is None:
        parent_params = [click.Option(["--level"], default="info")]

    sub = click.Command(
        "sub",
        params=child_params,
        callback=_report(*[p.name for p in child_params]),
    )
    return click.Group("cli", params=parent_params, commands=[sub])


def _three_level(leaf_params, mid_params, root_params=None):
    if root_params is None:
        root_params = [click.Option(["--level"], default="info")]

    leaf = click.Command(
        "leaf",
        params=leaf_params,
        callback=_report(*[p.name for p in leaf_params]),
    )
    mid = click.Group("mid", params=mid_params, commands=[leaf])
    return click.Group("cli", params=root_params, commands=[mid])


def _run(cli, args, **kwargs):
    return CliRunner().invoke(cli, args, catch_exceptions=False, **kwargs)


# R1


def test_r1_inherited_member_ordering():
    S = click.ParameterSource
    assert S.ENVIRONMENT < S.INHERITED < S.DEFAULT_MAP
    assert S.COMMANDLINE < S.INHERITED
    assert S.INHERITED < S.DEFAULT


def test_r1_full_member_order():
    names = [m.name for m in click.ParameterSource]
    assert names == [
        "PROMPT",
        "COMMANDLINE",
        "ENVIRONMENT",
        "INHERITED",
        "DEFAULT_MAP",
        "DEFAULT",
    ]


# R2


def test_r2_inherit_attribute_defaults_and_values():
    assert click.Option(["--x"]).inherit is False
    assert click.Argument(["x"]).inherit is False
    assert click.Option(["--x"], inherit=True).inherit is True
    assert click.Option(["--x"], inherit="other").inherit == "other"


def test_r2_option_inherits_parent_commandline_value():
    cli = _two_level([click.Option(["--level"], default="warn", inherit=True)])
    result = _run(cli, ["--level", "debug", "sub"])
    assert result.exit_code == 0
    assert result.output == "'debug'|INHERITED\n"


def test_r2_argument_can_inherit():
    cli = _two_level(
        [click.Argument(["level"], required=False, inherit=True)],
    )
    result = _run(cli, ["--level", "debug", "sub"])
    assert result.exit_code == 0
    assert result.output == "'debug'|INHERITED\n"


def test_r2_inherited_value_uses_child_type_and_callback():
    cli = _two_level(
        [
            click.Option(
                ["--count"],
                type=int,
                default=1,
                inherit=True,
                callback=lambda ctx, param, value: value * 2,
            )
        ],
        parent_params=[click.Option(["--count"], type=str)],
    )
    result = _run(cli, ["--count", "5", "sub"])
    assert result.exit_code == 0
    assert result.output == "10|INHERITED\n"


def test_r2_inherited_value_satisfies_required():
    cli = _two_level(
        [click.Option(["--token"], required=True, inherit=True)],
        parent_params=[click.Option(["--token"])],
    )
    result = _run(cli, ["--token", "abc", "sub"])
    assert result.exit_code == 0
    assert result.output == "'abc'|INHERITED\n"


# R3


def test_r3_child_commandline_beats_inherited():
    cli = _two_level([click.Option(["--level"], default="warn", inherit=True)])
    result = _run(cli, ["--level", "debug", "sub", "--level", "error"])
    assert result.exit_code == 0
    assert result.output == "'error'|COMMANDLINE\n"


def test_r3_child_envvar_beats_inherited():
    cli = _two_level(
        [click.Option(["--level"], default="warn", envvar="SUB_LEVEL", inherit=True)]
    )
    result = _run(cli, ["--level", "debug", "sub"], env={"SUB_LEVEL": "fromenv"})
    assert result.exit_code == 0
    assert result.output == "'fromenv'|ENVIRONMENT\n"


def test_r3_child_auto_envvar_beats_inherited():
    cli = _two_level([click.Option(["--level"], default="warn", inherit=True)])
    result = _run(
        cli,
        ["--level", "debug", "sub"],
        auto_envvar_prefix="APP",
        env={"APP_SUB_LEVEL": "auto"},
    )
    assert result.exit_code == 0
    assert result.output == "'auto'|ENVIRONMENT\n"


def test_r3_inherited_beats_default_map():
    cli = _two_level([click.Option(["--level"], default="warn", inherit=True)])
    result = _run(
        cli, ["--level", "debug", "sub"], default_map={"sub": {"level": "dm"}}
    )
    assert result.exit_code == 0
    assert result.output == "'debug'|INHERITED\n"


# R4


def test_r4_parent_default_is_not_inherited():
    cli = _two_level([click.Option(["--level"], default="warn", inherit=True)])
    result = _run(cli, ["sub"])
    assert result.exit_code == 0
    assert result.output == "'warn'|DEFAULT\n"


def test_r4_parent_default_map_is_not_inherited():
    cli = _two_level([click.Option(["--level"], default="warn", inherit=True)])
    result = _run(cli, ["sub"], default_map={"level": "dmparent"})
    assert result.exit_code == 0
    assert result.output == "'warn'|DEFAULT\n"


def test_r4_child_default_map_used_when_parent_not_explicit():
    cli = _two_level([click.Option(["--level"], default="warn", inherit=True)])
    result = _run(cli, ["sub"], default_map={"sub": {"level": "dm"}})
    assert result.exit_code == 0
    assert result.output == "'dm'|DEFAULT_MAP\n"


def test_r4_parent_envvar_value_is_inherited():
    cli = _two_level(
        [click.Option(["--level"], default="warn", inherit=True)],
        parent_params=[click.Option(["--level"], default="info", envvar="APP_LVL")],
    )
    result = _run(cli, ["sub"], env={"APP_LVL": "trace"})
    assert result.exit_code == 0
    assert result.output == "'trace'|INHERITED\n"


# R5


def test_r5_grandparent_value_reached_through_parent_without_param():
    cli = _three_level(
        [click.Option(["--level"], default="warn", inherit=True)], mid_params=[]
    )
    result = _run(cli, ["--level", "debug", "mid", "leaf"])
    assert result.exit_code == 0
    assert result.output == "'debug'|INHERITED\n"


def test_r5_grandparent_value_reached_through_parent_with_default():
    cli = _three_level(
        [click.Option(["--level"], default="warn", inherit=True)],
        mid_params=[click.Option(["--level"], default="mid-default")],
    )
    result = _run(cli, ["--level", "debug", "mid", "leaf"])
    assert result.exit_code == 0
    assert result.output == "'debug'|INHERITED\n"


def test_r5_nearest_ancestor_wins():
    cli = _three_level(
        [click.Option(["--level"], default="warn", inherit=True)],
        mid_params=[click.Option(["--level"])],
    )
    result = _run(cli, ["--level", "root", "mid", "--level", "middle", "leaf"])
    assert result.exit_code == 0
    assert result.output == "'middle'|INHERITED\n"


# R6


def test_r6_string_inherits_differently_named_parameter():
    cli = _two_level(
        [click.Option(["--env-name"], default="dev", inherit="profile")],
        parent_params=[click.Option(["--profile"])],
    )
    result = _run(cli, ["--profile", "prod", "sub"])
    assert result.exit_code == 0
    assert result.output == "'prod'|INHERITED\n"


def test_r6_string_ignores_parent_param_with_own_name():
    cli = _two_level(
        [click.Option(["--env-name"], default="dev", inherit="profile")],
        parent_params=[click.Option(["--profile"]), click.Option(["--env-name"])],
    )
    result = _run(cli, ["--env-name", "other", "sub"])
    assert result.exit_code == 0
    assert result.output == "'dev'|DEFAULT\n"

    result = _run(cli, ["--env-name", "other", "--profile", "prod", "sub"])
    assert result.exit_code == 0
    assert result.output == "'prod'|INHERITED\n"


# R7


def test_r7_inherited_value_suppresses_prompt():
    cli = _two_level(
        [click.Option(["--level"], default="warn", prompt=True, inherit=True)]
    )
    result = _run(cli, ["--level", "debug", "sub"], input="typed\n")
    assert result.exit_code == 0
    assert "Level" not in result.output
    assert result.output == "'debug'|INHERITED\n"


def test_r7_prompts_when_nothing_to_inherit():
    cli = _two_level(
        [click.Option(["--level"], default="warn", prompt=True, inherit=True)]
    )
    result = _run(cli, ["sub"], input="typed\n")
    assert result.exit_code == 0
    assert "Level" in result.output
    assert result.output.endswith("'typed'|PROMPT\n")
