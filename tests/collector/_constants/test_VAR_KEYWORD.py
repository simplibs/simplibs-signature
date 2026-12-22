import inspect

from simplibs.signature.collector._constants import KEYWORD_ONLY, VAR_KEYWORD


def test_is_the_inspect_kind() -> None:
    assert VAR_KEYWORD is inspect.Parameter.VAR_KEYWORD


def test_comes_last() -> None:
    assert KEYWORD_ONLY < VAR_KEYWORD
