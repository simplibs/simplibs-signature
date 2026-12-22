from typing import Any
from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.exception import ParamError
import pytest
import inspect

from simplibs.signature import set_signature


def _target(a, b):
    return a + b


def _new_signature():
    return inspect.Signature([inspect.Parameter("only", inspect.Parameter.KEYWORD_ONLY)])


def test_changes_what_inspect_reports() -> None:
    function = _target
    signature = _new_signature()

    set_signature(function, signature)

    assert inspect.signature(function) == signature
    del function.__signature__


def test_returns_the_same_function() -> None:
    function = lambda a: a
    signature = _new_signature()

    assert set_signature(function, signature) is function


def test_does_not_change_how_the_function_runs() -> None:
    function = lambda a, b: a + b

    set_signature(function, _new_signature())

    assert function(1, 2) == 3


def test_validation_switch_is_accepted() -> None:
    function = lambda: None

    assert set_signature(function, _new_signature(), _validate_call=False) is function


class _Thing:
    def method(self, a):
        return a


@pytest.mark.parametrize("target, original", [
    (_Thing().method, AttributeError),
    (len, AttributeError),
    (int, TypeError),
])
def test_an_object_that_refuses_the_attribute_gets_a_readable_error(target: Any, original: Any) -> None:
    with pytest.raises(ParamError) as info:
        set_signature(target, _new_signature())

    exc = info.value
    assert isinstance(exc, original) and isinstance(exc, SimplibsSignatureError)
    assert "SIGNATURE_OPERATIONS_ATTACH_ERROR" in str(exc)


def test_it_returns_the_same_function() -> None:
    def function(a):
        ...

    assert set_signature(function, _new_signature()) is function
