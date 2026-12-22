from typing import Any, Callable
import asyncio
import inspect

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.exception.testing.tools import Kwargs
from simplibs.sentinels import UNSET

from simplibs.signature import create_positional_parameter, signature_copy

P = inspect.Parameter


def _base(a: int, b=1, *args, k, **kwargs) -> str:
    ...


def test_gives_the_wrapper_the_signature_of_the_base() -> None:
    @signature_copy(_base)
    def wrapper(*args, **kwargs):
        ...

    assert inspect.signature(wrapper) == inspect.signature(_base)


def test_returns() -> None:
    @signature_copy(_base, returns=int)
    def wrapper(*args, **kwargs):
        ...

    assert inspect.signature(wrapper).return_annotation is int


def test_unset_returns_keeps_the_original_annotation() -> None:
    @signature_copy(_base, returns=UNSET)
    def wrapper(*args, **kwargs):
        ...

    assert inspect.signature(wrapper).return_annotation is str


def test_extras_and_excepts(names_of: Callable[[Any], list[str]]) -> None:
    @signature_copy(_base, extras=[P("extra", P.KEYWORD_ONLY)], excepts=["a"])
    def wrapper(*args, **kwargs):
        ...

    assert names_of(inspect.signature(wrapper)) == ["b", "args", "k", "extra", "kwargs"]


def test_extras_accept_a_generator(names_of: Callable[[Any], list[str]]) -> None:
    @signature_copy(_base, extras=(P(n, P.KEYWORD_ONLY) for n in ("x", "y")))
    def wrapper(*args, **kwargs):
        ...

    assert names_of(inspect.signature(wrapper))[-3:] == ["x", "y", "kwargs"]


def test_include_variadic_false(names_of: Callable[[Any], list[str]]) -> None:
    @signature_copy(_base, include_variadic=False)
    def wrapper(*args, **kwargs):
        ...

    assert names_of(inspect.signature(wrapper)) == ["a", "b", "k"]


def test_include_binding_false(names_of: Callable[[Any], list[str]]) -> None:
    class Thing:
        def method(self, x): ...

    @signature_copy(Thing.method, include_binding=False)
    def wrapper(*args, **kwargs):
        ...

    assert names_of(inspect.signature(wrapper)) == ["x"]


def test_flat_mode() -> None:
    @signature_copy(_base, flat_to_kwargs=True)
    def wrapper(*args, **kwargs):
        ...

    assert str(inspect.signature(wrapper)) == "(*, a: int, b=1, k, **kwargs) -> str"


def test_one_decorator_serves_many_functions() -> None:
    decorator = signature_copy(_base)

    first = decorator(lambda *a, **k: 1)
    second = decorator(lambda *a, **k: 2)

    assert inspect.signature(first) == inspect.signature(second)
    assert (first(), second()) == (1, 2)


def test_the_wrapper_still_works() -> None:
    @signature_copy(_base)
    def wrapper(*args, **kwargs):
        return (args, kwargs)

    assert wrapper(1, k=2) == ((1,), {"k": 2})


def test_a_coroutine_function_stays_awaitable() -> None:
    @signature_copy(_base)
    async def wrapper(*args, **kwargs):
        return "done"

    assert inspect.iscoroutinefunction(wrapper)
    assert asyncio.run(wrapper(1, k=2)) == "done"


def test_a_collision_is_refused_when_the_decorator_is_made(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        signature_copy,
        exception_type=ParamError,
        invalid_params=Kwargs(function=_base, extras=[P("a", P.KEYWORD_ONLY)], accept_double=False),
        valid_params=Kwargs(function=_base, extras=[P("fresh", P.KEYWORD_ONLY)], accept_double=False),
        error_name="SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR",
        value="a",
        verbose=False,
    )

    assert isinstance(exc, ValueError)


def test_a_signature_that_cannot_be_read_is_refused(subtests: Any) -> None:
    looped = lambda: None
    looped.__wrapped__ = looped

    assert_exception_function(
        subtests,
        signature_copy,
        exception_type=ParamError,
        invalid_params=(looped,),
        error_name="SIGNATURE_OPERATIONS_INTROSPECTION_ERROR",
        verbose=False,
    )


def test_the_source_is_called_function() -> None:
    @signature_copy(function=_base)
    def wrapper(*args, **kwargs):
        ...

    assert inspect.signature(wrapper) == inspect.signature(_base)


def test_returns_may_be_a_function_to_take_the_annotation_from() -> None:
    def donor() -> bytes:
        ...

    @signature_copy(_base, returns=donor)
    def wrapper(*args, **kwargs):
        ...

    assert inspect.signature(wrapper).return_annotation is bytes


def test_returns_still_accepts_an_annotation_and_none() -> None:
    @signature_copy(_base, returns=None)
    def wrapper(*args, **kwargs):
        ...

    assert inspect.signature(wrapper).return_annotation is None


def test_a_single_string_in_excepts_is_one_name() -> None:
    @signature_copy(_base, excepts="b")
    def wrapper(*args, **kwargs):
        ...

    assert str(inspect.signature(wrapper)) == "(a: int, *args, k, **kwargs) -> str"


def test_a_single_name_of_several_letters_is_not_split_into_letters() -> None:
    def source(a, b, ab):
        ...

    @signature_copy(source, excepts="ab")
    def wrapper(*args, **kwargs):
        ...

    assert str(inspect.signature(wrapper)) == "(a, b)"


def test_an_annotation_can_be_changed_in_front_of_an_optional_parameter() -> None:
    @signature_copy(_base, extras=[create_positional_parameter("a", annotation=bytes)])
    def wrapper(*args, **kwargs):
        ...

    assert str(inspect.signature(wrapper)) == "(a: bytes, b=1, *args, k, **kwargs) -> str"


def test_the_annotations_of_the_wrapper_follow_the_copied_signature() -> None:
    @signature_copy(_base)
    def wrapper(*args, **kwargs):
        ...

    assert wrapper.__annotations__ == {"a": int, "return": str}
