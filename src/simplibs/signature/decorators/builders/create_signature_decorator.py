import inspect
from typing import Callable
from simplibs.validate import validate_call
from ...exceptions import SimplibsSignatureError
# Inners
from .apply_signature_to_wraps import apply_signature_to_wraps


@validate_call(exception=SimplibsSignatureError)
def create_signature_decorator(
    signature: inspect.Signature,
    *,
    _validate_call: bool = True
) -> Callable:
    """Create a decorator that gives a function a fixed signature.

    Args:
        signature: The signature every decorated function will report.
        _validate_call: Reserved switch of `@validate_call`. False skips the
            validation of the arguments; trusted internal callers pass it.

    Returns:
        A decorator. Applied to a function, it returns a wrapper made by
        `apply_signature_to_wraps`; the function is always validated.
    """

    # 1. Define the decorator factory
    def decorator(function: Callable) -> Callable:
        return apply_signature_to_wraps(
            function=function,
            signature=signature,
        )

    # 2. Return the decorator
    return decorator


_DESIGN_NOTES = """
# create_signature_decorator — From a Signature to a Decorator

## Purpose
Both `signature_copy` and `signature_set` have a finished `inspect.Signature`
and need a decorator that applies it. This function is that last step, so the
two share it.

## The Decorated Function Is Always Checked
`_validate_call` governs the arguments of this factory. The function that a
decorator is applied to later is another input, given by someone else at another
time, and nothing has checked it. `apply_signature_to_wraps` therefore always
validates it, so decorating something that is not callable fails at once with a
clear error and not when the result is first called.
"""
