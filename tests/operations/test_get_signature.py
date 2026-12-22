from typing import Any
import inspect
import sys

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.exception.testing.tools import Kwargs

from simplibs.signature import get_signature
from simplibs.signature.exceptions import SimplibsSignatureError


def _function(a, b=1, *args, c, **kwargs) -> int:
    ...


class _Thing:
    def __init__(self, x, y=2): ...

    def method(self, z): ...


def _looped():
    ...


_looped.__wrapped__ = _looped  # inspect.signature cannot unwrap this: ValueError


@pytest.mark.parametrize("function", [_function, _Thing, _Thing.method, _Thing(1).method, lambda q, r=3: None])
def test_gives_what_inspect_gives(function: Any) -> None:
    assert get_signature(function) == inspect.signature(function)


def test_validation_switch_is_accepted() -> None:
    assert get_signature(_function, _validate_call=False) == inspect.signature(_function)


def test_a_signature_that_cannot_be_read_is_refused(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        get_signature,
        exception_type=ParamError,
        invalid_params=(_looped,),
        valid_params=(_function,),
        error_name="SIGNATURE_OPERATIONS_INTROSPECTION_ERROR",
        label="function",
        value=_looped,
        expected="a function with an introspectable signature",
        verbose=False,
    )

    assert isinstance(exc, ValueError)


def test_something_that_is_not_a_callable_is_refused(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        get_signature,
        exception_type=ParamError,
        invalid_params=Kwargs(function=5, _validate_call=False),
        error_name="SIGNATURE_OPERATIONS_INTROSPECTION_ERROR",
        label="function",
        value=5,
        expected="a callable supported by inspect.signature()",
        verbose=False,
    )

    assert isinstance(exc, TypeError)


class _LazyAnnotation:
    """A callable whose signature needs a name that does not exist (what 3.14 does lazily)."""

    @property
    def __signature__(self):
        raise NameError("name 'Later' is not defined")

    def __call__(self):
        ...


def test_an_annotation_that_cannot_be_evaluated_is_refused() -> None:
    with pytest.raises(ParamError) as info:
        get_signature(_LazyAnnotation())

    exc = info.value
    assert isinstance(exc, NameError) and isinstance(exc, SimplibsSignatureError)
    assert "Later" in str(exc)


@pytest.mark.skipif(sys.version_info < (3, 14), reason="annotations are evaluated lazily from Python 3.14")
def test_a_missing_name_in_a_real_annotation_is_refused() -> None:
    namespace = {}
    exec("def function(a: Missing): ...", namespace)

    with pytest.raises(ParamError) as info:
        get_signature(namespace["function"])

    assert isinstance(info.value, NameError)
