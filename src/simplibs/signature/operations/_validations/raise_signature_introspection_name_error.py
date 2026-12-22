from typing import Callable, NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsSignatureError


def raise_signature_introspection_name_error(
    function: Callable,
    caught_exception: NameError
) -> NoReturn:
    """Raise the error for a callable whose annotations cannot be evaluated.

    Args:
        function: The object that was being introspected.
        caught_exception: The `NameError` raised by `inspect.signature`.

    Raises:
        ParamError: Always, with `caught_exception` as the intercepted exception.
    """

    raise ParamError(
        error_name="SIGNATURE_OPERATIONS_INTROSPECTION_ERROR",
        label="function",
        value=function,
        expected="a callable whose annotations can be evaluated",
        problem=f"An annotation of the callable refers to a name that is not defined ({caught_exception}).",
        how_to_fix=(
            "Define or import the name the annotation uses before the signature is read.",
            "Python 3.14 evaluates annotations lazily, so a missing name shows up only when the signature is read.",
            "Put a forward reference in quotes if the name is defined later, and read the signature after that.",
        ),
        context="inspect.signature() — annotation evaluation failed",
        exception=(SimplibsSignatureError, caught_exception),
    )


_DESIGN_NOTES = """
# raise_signature_introspection_name_error — An Annotation Cannot Be Evaluated

## Purpose
Since Python 3.14 annotations are evaluated lazily. `def f(a: Later): ...` can be
written before `Later` exists, and the missing name surfaces only when something
asks for the annotations, `inspect.signature` among them, as a bare `NameError`.
Older versions fail already where the function is defined, so there this error
cannot occur from a normal function. Raised by `get_signature`.

## Intercepting the `NameError`
`exception=(SimplibsSignatureError, caught_exception)` keeps the original error
in the MRO next to `SimplibsSignatureError`, so `except NameError` still works.

## The Name Is in the Message
`NameError` says which name is missing; that is exactly what the caller needs,
so the original text is quoted in the problem.
"""
