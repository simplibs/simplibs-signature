import pytest

from simplibs.signature import SimplibsSignatureError as FromRoot
from simplibs.signature.exceptions import SimplibsSignatureError


def test_it_is_an_exception_and_nothing_more_specific() -> None:
    assert SimplibsSignatureError.__bases__ == (Exception,)


def test_the_root_exports_the_same_class() -> None:
    assert FromRoot is SimplibsSignatureError


def test_it_can_be_caught_like_any_exception() -> None:
    with pytest.raises(SimplibsSignatureError):
        raise SimplibsSignatureError("boom")
