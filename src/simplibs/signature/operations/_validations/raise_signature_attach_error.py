from typing import Callable, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsSignatureError


def raise_signature_attach_error(
    function: Callable,
    caught_exception: AttributeError | TypeError
) -> NoReturn:
    """Raise the error for an object that does not accept `__signature__`.

    Args:
        function: The object the signature was being attached to.
        caught_exception: The `AttributeError` or `TypeError` raised by the
            assignment.

    Raises:
        ParamError: Always, with `caught_exception` as the intercepted exception.
    """

    raise ParamError(
        error_name="SIGNATURE_OPERATIONS_ATTACH_ERROR",
        label="function",
        value=function,
        expected="a function or another object that accepts new attributes",
        problem="The object does not allow `__signature__` to be set (a bound method or a built-in function, for example).",
        how_to_fix=(
            "Use apply_signature_to_wraps() or the signature_set decorator: they attach the signature to a wrapper.",
            "For a bound method, attach the signature to the underlying function, or wrap the method.",
        ),
        context="setting __signature__ on the object",
        exception=(SimplibsSignatureError, caught_exception),
    )


_DESIGN_NOTES = """
# raise_signature_attach_error — The Object Refuses `__signature__`

## Purpose
`set_signature` writes `function.__signature__`. Bound methods, built-in
functions and instances with `__slots__` do not accept it, and Python answers
with a bare `AttributeError` (or a `TypeError` for an immutable type). Raised by
`set_signature`.

## Intercepting the Error
`exception=(SimplibsSignatureError, caught_exception)` keeps the original error
in the MRO next to `SimplibsSignatureError`.

## The Way Out
The message points to the two tools that never modify the object: they put the
signature on a wrapper.
"""
