from typing import Any
import pytest

from simplibs.signature._commons import names_to_tuple


def test_a_string_is_one_name() -> None:
    assert names_to_tuple("self") == ("self",)


def test_an_empty_string_is_still_one_name() -> None:
    assert names_to_tuple("") == ("",)


@pytest.mark.parametrize("names", [["a", "b"], ("a", "b"), {"a": 1, "b": 2}])
def test_a_collection_keeps_its_names_in_order(names: Any) -> None:
    assert names_to_tuple(names) == ("a", "b")


def test_a_set_gives_its_names() -> None:
    assert sorted(names_to_tuple({"a", "b"})) == ["a", "b"]


def test_a_generator_is_read_once() -> None:
    assert names_to_tuple(n for n in "ab") == ("a", "b")


def test_nothing_gives_an_empty_tuple() -> None:
    assert names_to_tuple(()) == ()
