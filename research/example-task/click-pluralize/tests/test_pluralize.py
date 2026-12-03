# FAIL_TO_PASS: hidden tests for the new feature.
import pytest

from click.utils import pluralize


def test_singular():
    assert pluralize(1, "file") == "1 file"
    assert pluralize(-1, "file") == "-1 file"


def test_default_plural():
    assert pluralize(0, "file") == "0 files"
    assert pluralize(3, "file") == "3 files"


def test_explicit_plural():
    assert pluralize(2, "child", "children") == "2 children"
    assert pluralize(1, "child", "children") == "1 child"


@pytest.mark.parametrize("bad", [1.0, "2", None])
def test_type_error(bad):
    with pytest.raises(TypeError):
        pluralize(bad, "file")
