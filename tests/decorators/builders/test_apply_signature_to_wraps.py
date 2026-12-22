import asyncio
import inspect
import typing

import pytest
from simplibs.exception import ValidationError

from simplibs.signature import apply_signature_to_wraps

P = inspect.Parameter


def _signature():
    return inspect.Signature([P("only", P.KEYWORD_ONLY)], return_annotation=int)


def test_the_wrapper_reports_the_given_signature() -> None:
    def function(a, b):
        return a + b

    wrapper = apply_signature_to_wraps(function, _signature())

    assert inspect.signature(wrapper) == _signature()


def test_calls_are_forwarded_unchanged() -> None:
    def function(a, b=2, *, c=3):
        return (a, b, c)

    wrapper = apply_signature_to_wraps(function, _signature())

    assert wrapper(1, c=9) == (1, 2, 9)


def test_returns_a_new_function_and_leaves_the_original_alone() -> None:
    def function(a):
        return a

    wrapper = apply_signature_to_wraps(function, _signature())

    assert wrapper is not function
    assert not hasattr(function, "__signature__")
    assert str(inspect.signature(function)) == "(a)"


def test_keeps_the_metadata() -> None:
    def function(a):
        """The docstring."""

    wrapper = apply_signature_to_wraps(function, _signature())

    assert wrapper.__name__ == "function"
    assert wrapper.__doc__ == "The docstring."
    assert wrapper.__wrapped__ is function


def test_exceptions_pass_through() -> None:
    def function():
        raise KeyError("boom")

    with pytest.raises(KeyError):
        apply_signature_to_wraps(function, _signature())()


def test_a_plain_function_gets_a_plain_wrapper() -> None:
    wrapper = apply_signature_to_wraps(lambda: 1, _signature())

    assert not inspect.iscoroutinefunction(wrapper)


def test_a_coroutine_function_gets_an_async_wrapper() -> None:
    async def function(a):
        return a * 2

    wrapper = apply_signature_to_wraps(function, _signature())

    assert inspect.iscoroutinefunction(wrapper)
    assert asyncio.run(wrapper(21)) == 42


def test_an_async_wrapper_passes_exceptions_through() -> None:
    async def function():
        raise KeyError("boom")

    wrapper = apply_signature_to_wraps(function, _signature())

    with pytest.raises(KeyError):
        asyncio.run(wrapper())


def test_validation_switch_is_accepted() -> None:
    wrapper = apply_signature_to_wraps(lambda: 1, _signature(), _validate_call=False)

    assert wrapper() == 1


def test_a_generator_function_gets_a_generator_wrapper() -> None:
    def function(n):
        yield from range(n)

    wrapper = apply_signature_to_wraps(function, _signature())

    assert inspect.isgeneratorfunction(wrapper)
    assert list(wrapper(3)) == [0, 1, 2]


def test_a_generator_wrapper_forwards_send_and_the_return_value() -> None:
    def function():
        received = yield 1
        return received * 2

    generator = apply_signature_to_wraps(function, _signature())()

    assert next(generator) == 1
    with pytest.raises(StopIteration) as info:
        generator.send(21)
    assert info.value.value == 42


def test_a_generator_wrapper_forwards_throw() -> None:
    def function():
        try:
            yield 1
        except KeyError:
            yield "caught"

    generator = apply_signature_to_wraps(function, _signature())()

    next(generator)
    assert generator.throw(KeyError()) == "caught"


def test_an_async_generator_function_gets_an_async_generator_wrapper() -> None:
    async def function(n):
        for i in range(n):
            yield i

    wrapper = apply_signature_to_wraps(function, _signature())

    async def collect():
        return [item async for item in wrapper(3)]

    assert inspect.isasyncgenfunction(wrapper)
    assert asyncio.run(collect()) == [0, 1, 2]


def test_an_async_generator_wrapper_passes_exceptions_through() -> None:
    async def function():
        yield 1
        raise KeyError("boom")

    wrapper = apply_signature_to_wraps(function, _signature())

    async def collect():
        return [item async for item in wrapper()]

    with pytest.raises(KeyError):
        asyncio.run(collect())


def test_a_coroutine_wrapper_is_still_not_a_generator_wrapper() -> None:
    async def function():
        return 1

    wrapper = apply_signature_to_wraps(function, _signature())

    assert inspect.iscoroutinefunction(wrapper)
    assert not inspect.isasyncgenfunction(wrapper) and not inspect.isgeneratorfunction(wrapper)


def test_the_annotations_agree_with_the_signature() -> None:
    def function(a: int, b: str = "x") -> int:
        ...

    signature = inspect.Signature(
        [inspect.Parameter("only", inspect.Parameter.KEYWORD_ONLY, annotation=bytes)],
        return_annotation=str,
    )
    wrapper = apply_signature_to_wraps(function, signature)

    assert wrapper.__annotations__ == {"only": bytes, "return": str}
    assert typing.get_type_hints(wrapper) == {"only": bytes, "return": str}


def test_an_unannotated_signature_clears_the_copied_annotations() -> None:
    def function(a: int) -> int:
        ...

    wrapper = apply_signature_to_wraps(function, inspect.Signature())

    assert wrapper.__annotations__ == {}


def test_the_original_annotations_are_not_changed() -> None:
    def function(a: int) -> int:
        ...

    apply_signature_to_wraps(function, _signature())

    assert function.__annotations__ == {"a": int, "return": int}


def test_something_that_is_not_callable_is_refused() -> None:
    with pytest.raises(ValidationError):
        apply_signature_to_wraps(42, _signature())
