import click
from click.shell_completion import CompletionItem
from click.shell_completion import ShellComplete


def _complete(cli, args, incomplete):
    comp = ShellComplete(cli, {}, cli.name, "_CLICK_COMPLETE")
    return comp.get_completions(args, incomplete)


def _values(cli, args, incomplete):
    return [c.value for c in _complete(cli, args, incomplete)]


def test_r2_ordinary_multiple_option_skips_given():
    """PREDICTION: option --tag multiple Choice(red, green, blue, yellow), complete_unique=True,
    args ["--tag", "green", "--tag", "yellow", "--tag"], incomplete "" -> ["red", "blue"].
    BASIS: R2 "every candidate whose value equals a value already given ... is omitted. The
    remaining candidates keep their original order"."""

    @click.command()
    @click.option(
        "--tag",
        multiple=True,
        type=click.Choice(["red", "green", "blue", "yellow"]),
        complete_unique=True,
    )
    def cli(tag):
        pass

    args = ["--tag", "green", "--tag", "yellow", "--tag"]
    assert _values(cli, args, "") == ["red", "blue"]


def test_r1_ordinary_default_off_still_offers():
    """PREDICTION: same option without complete_unique, args ["--tag", "red", "--tag"],
    incomplete "" -> ["red", "green", "blue"], and param.complete_unique is False.
    BASIS: R1 "When it is False (the default), completion behaves exactly as before: values
    already given are still offered"."""

    @click.command()
    @click.option("--tag", multiple=True, type=click.Choice(["red", "green", "blue"]))
    def cli(tag):
        pass

    assert cli.params[0].complete_unique is False
    assert _values(cli, ["--tag", "red", "--tag"], "") == ["red", "green", "blue"]


def test_r5_tricky_default_and_envvar_not_excluded(monkeypatch):
    """PREDICTION: option --tag multiple Choice(red, green, blue), default=("red",),
    envvar TAG="blue", complete_unique=True; args ["--tag", "green", "--tag"], incomplete ""
    -> ["red", "blue"]; args ["--tag"] -> ["red", "green", "blue"].
    BASIS: R5 "Values coming from the parameter's default or from its environment variable
    (envvar) are never excluded ... only the command-line values are excluded"."""
    monkeypatch.setenv("TAG", "blue")

    @click.command()
    @click.option(
        "--tag",
        multiple=True,
        type=click.Choice(["red", "green", "blue"]),
        default=("red",),
        envvar="TAG",
        complete_unique=True,
    )
    def cli(tag):
        pass

    assert _values(cli, ["--tag", "green", "--tag"], "") == ["red", "blue"]
    assert _values(cli, ["--tag"], "") == ["red", "green", "blue"]


def test_r6_tricky_callback_transformed_value():
    """PREDICTION: option --tag multiple str with callback upper-casing values,
    complete_unique=True, shell_complete returning ["red", "RED", "blue"];
    args ["--tag", "red", "--tag"], incomplete "" -> ["red", "blue"] ("RED" excluded,
    the literally typed "red" kept).
    BASIS: R6 "equal to str(v) for some value v of the parameter's processed value (after
    type conversion and the parameter's callback ...)"."""

    def upper(ctx, param, value):
        return tuple(v.upper() for v in value)

    def complete(ctx, param, incomplete):
        return [v for v in ["red", "RED", "blue"] if v.startswith(incomplete)]

    @click.command()
    @click.option(
        "--tag",
        multiple=True,
        callback=upper,
        shell_complete=complete,
        complete_unique=True,
    )
    def cli(tag):
        pass

    assert _values(cli, ["--tag", "red", "--tag"], "") == ["red", "blue"]


def test_r4_tricky_argument_completion_items_unchanged():
    """PREDICTION: argument nargs=-1, complete_unique=True, shell_complete returning
    CompletionItems c(help "C"), a(help "A"), b(help "B"); args ["c"], incomplete "" ->
    items [a, b] in that order with help "A", "B" and type "plain" preserved.
    BASIS: R3 (nargs=-1 argument) + R4 "Items that are kept are returned unchanged (same
    value, help and other attributes) and in the order the function returned them"."""

    def complete(ctx, param, incomplete):
        return [
            CompletionItem("c", help="C"),
            CompletionItem("a", help="A"),
            CompletionItem("b", help="B"),
        ]

    @click.command()
    @click.argument("names", nargs=-1, shell_complete=complete, complete_unique=True)
    def cli(names):
        pass

    out = _complete(cli, ["c"], "")
    assert [c.value for c in out] == ["a", "b"]
    assert [c.help for c in out] == ["A", "B"]
    assert [c.type for c in out] == ["plain", "plain"]


def test_r7_tricky_option_nargs2_without_multiple_raises():
    """PREDICTION: click.Option(["--p"], nargs=2, complete_unique=True) -> TypeError with
    message "'complete_unique' requires 'multiple=True' or 'nargs=-1'."; with multiple=True
    added it is accepted and complete_unique is True.
    BASIS: R7 "a parameter that is neither multiple=True nor nargs=-1 raises TypeError with
    exactly the message ..."; R1 attribute."""
    import pytest

    with pytest.raises(TypeError) as exc:
        click.Option(["--p"], nargs=2, complete_unique=True)
    assert str(exc.value) == "'complete_unique' requires 'multiple=True' or 'nargs=-1'."

    opt = click.Option(["--p"], nargs=2, multiple=True, complete_unique=True)
    assert opt.complete_unique is True


# AMBIGUITY: option with multiple=True and nargs=2 (complete_unique=True), args
# ["--p", "a", "b", "--p"]. The processed value is (("a", "b"),), so under R6 a literal
# reading compares candidates to str(("a", "b")) and excludes nothing; a "per-token"
# reading would exclude "a" and "b". Both are defensible, so no probe is written.
#
# AMBIGUITY: an option name given on the command line but whose value fails type
# conversion in resilient parsing (e.g. int option given "--n x --n"). Click resets the
# value to UNSET, so one reading excludes nothing; another excludes the raw "x". Not probed.
