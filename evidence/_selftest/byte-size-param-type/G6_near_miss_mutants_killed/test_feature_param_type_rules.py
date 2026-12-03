import pytest

import click
from click.testing import CliRunner


def _run(args, **type_kwargs):
    @click.command()
    @click.option("--size", type=click.ByteSize(**type_kwargs))
    def cli(size):
        click.echo(repr(size))

    return CliRunner().invoke(cli, args)


def _convert(value, **type_kwargs):
    return click.ByteSize(**type_kwargs).convert(value, None, None)


def _error(value, **type_kwargs):
    with pytest.raises(click.BadParameter) as excinfo:
        _convert(value, **type_kwargs)
    return excinfo.value.message


def test_r1_plain_digits_are_bytes():
    from click.types import ByteSize

    result = _run(["--size", "42"])
    assert result.exit_code == 0, result.output
    assert result.output == "42\n"
    rv = ByteSize().convert("42", None, None)
    assert rv == 42 and type(rv) is int


