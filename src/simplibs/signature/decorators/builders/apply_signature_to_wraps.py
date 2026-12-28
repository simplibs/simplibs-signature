import inspect
from typing import Any, Callable, cast
from functools import wraps
from simplibs.validate import validate_call
from ...exceptions import SimplibsSignatureError
# Inners
from ._annotations_from_signature import _annotations_from_signature


@validate_call(exception=SimplibsSignatureError)
def apply_signature_to_wraps(
    function: Callable,
    signature: inspect.Signature,
    *,
    _validate_call: bool = True
) -> Callable:
    """Wrap a function in a transparent wrapper that reports another signature.

    The wrapper is the same kind of function as the original (coroutine function,
    generator function, async generator function or plain function) and passes
    every call through unchanged. Its `__annotations__` agree with `signature`.

    Args:
        function: The function to wrap.
        signature: The signature the wrapper reports to `inspect`.
        _validate_call: Reserved switch of `@validate_call`. False skips the
            validation of the arguments; trusted internal callers pass it.

    Returns:
        A new function, with the metadata of `function` and `signature` as
        its `__signature__` and in its `__annotations__`.

    Raises:
        ValidationError: If `function` is not callable.
    """

    # 1. A coroutine function needs an async wrapper, so callers can still await it
    if inspect.iscoroutinefunction(function):
        @wraps(function)
        async def async_wrapper(*args, **kwargs):
            return await function(*args, **kwargs)
        wrapper = async_wrapper

    # 2. An async generator function needs an async generator wrapper
    elif inspect.isasyncgenfunction(function):
        @wraps(function)
        async def async_generator_wrapper(*args, **kwargs):
            async for item in function(*args, **kwargs):
                yield item
        wrapper = async_generator_wrapper

    # 3. A generator function needs a generator wrapper
    elif inspect.isgeneratorfunction(function):
        @wraps(function)
        def generator_wrapper(*args, **kwargs):
            return (yield from function(*args, **kwargs))
        wrapper = generator_wrapper

    # 4. Anything else gets a plain wrapper
    else:
        @wraps(function)
        def sync_wrapper(*args, **kwargs):
            return function(*args, **kwargs)
        wrapper = sync_wrapper

    # 5. Assign the custom signature, and annotations that agree with it
    cast(Any, wrapper).__signature__ = signature
    wrapper.__annotations__ = _annotations_from_signature(signature)

    # 6. Return the transparent wrapper
    return wrapper


_DESIGN_NOTES = """
# apply_signature_to_wraps — A Signature Without Touching the Original

## Purpose
`set_signature` changes the function it is given. A decorator should not: the
same function may be decorated twice, or used undecorated elsewhere. This
function makes a new callable that forwards to the original and carries the
signature.

## The Wrapper Is the Same Kind of Function
For `async def` the wrapper is `async def` as well and awaits the original,
so `inspect.iscoroutinefunction(wrapper)` stays true and `await wrapper()`
keeps working. A plain wrapper around a coroutine function would return a
coroutine object and silently lose that.

Generator functions get the same care. A plain wrapper would hand back the
generator object and work, but `inspect.isgeneratorfunction(wrapper)` would be
False, and frameworks that decide by it (dependency injection, fixtures) would
treat the wrapper as an ordinary function. The generator wrapper delegates with
`yield from`, which also forwards `send`, `throw`, `close` and the return value.
The async generator wrapper iterates and yields; it does not forward `asend`
and `athrow`, which a plain `async for` cannot. An object with an `async def
__call__` is not recognised as a coroutine function by `inspect` either and gets
a plain wrapper.

## `__signature__` Beats `__wrapped__`
`functools.wraps` sets `__wrapped__`, which `inspect.signature` normally
follows to the original. It stops at an object that has `__signature__`, so the
assigned signature is the one reported.

## Annotations Follow the Signature
`functools.wraps` copies the original's `__annotations__`, which would leave
`typing.get_type_hints(wrapper)` describing a function the wrapper no longer
claims to be. They are replaced by the annotations of `signature`.

## Behaviour Is Not Changed
Arguments are forwarded as they come. The signature describes the call, it does
not enforce it.
"""
