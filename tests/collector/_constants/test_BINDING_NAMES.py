import pytest

from simplibs.signature.collector._constants import BINDING_NAMES


def test_names() -> None:
    assert BINDING_NAMES == {"self", "cls"}


def test_is_a_frozenset() -> None:
    assert isinstance(BINDING_NAMES, frozenset)


def test_is_read_only() -> None:
    with pytest.raises(AttributeError):
        BINDING_NAMES.add("other")
