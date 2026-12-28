import inspect
from typing import Any, Callable, cast
from simplibs.validate import validate_call
from ..exceptions import SimplibsSignatureError
# Inners
from ._validations import raise_signature_attach_error


@validate_call(exception=SimplibsSignatureError)
def set_signature(
    function: Callable,
    signature: inspect.Signature,
    *,
    _validate_call: bool = True
) -> Callable:
    """Attach a signature to a function through `__signature__`.

    The function itself is changed and returned; no wrapper is made.

    Args:
        function: The function to change.
        signature: The signature to attach.
        _validate_call: Reserved switch of `@validate_call`. False skips the
            validation of the arguments; trusted internal callers pass it.

    Returns:
        The same `function`, now reporting `signature` to `inspect`.

    Raises:
        ParamError: If the object does not accept a new attribute, as a bound
            method or a built-in function does not (also catchable as
            `SimplibsSignatureError` and `AttributeError` or `TypeError`).
    """

    # 1. Assign signature to function (`Callable` has no `__signature__` for a type checker)
    try:
        cast(Any, function).__signature__ = signature

    # 2. An object that refuses the attribute
    except (AttributeError, TypeError) as e:
        raise_signature_attach_error(function, e)

    # 3. Return the modified function
    return function


_DESIGN_NOTES = """
# set_signature — Changing What `inspect` Reports

## Purpose
`inspect.signature` looks at `__signature__` first, so assigning it changes what
tools, IDEs and documentation generators see, while the code and the real
call behaviour stay as they are.

## No Wrapper
The function is modified in place. Where a separate callable is wanted (for
example one that survives `functools.wraps` of the original), use
`apply_signature_to_wraps`.

## Objects That Refuse
Bound methods, built-in functions and instances with `__slots__` do not accept a
new attribute. The `AttributeError` (or `TypeError`) becomes a `ParamError` that
names the object and points to `apply_signature_to_wraps` and `signature_set`,
which attach the signature to a wrapper instead.

## Not Checked Further
The signature is not compared with what the function really accepts. That is the
caller's responsibility; this function only attaches.
"""
