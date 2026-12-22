from typing import Iterable, NoReturn
import inspect
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsSignatureError


def raise_signature_composition_value_error(
    parameters: Iterable[inspect.Parameter],
    caught_exception: ValueError
) -> NoReturn:
    """Raise the error for parameters that do not form a valid signature.

    Args:
        parameters: The parameters that were being composed.
        caught_exception: The `ValueError` raised by `inspect.Signature`.

    Raises:
        ParamError: Always, with `caught_exception` as the intercepted exception.
    """

    raise ParamError(
        error_name="SIGNATURE_OPERATIONS_COMPOSITION_ERROR",
        label="parameters",
        value=parameters,
        expected="a collection of valid, uniquely named inspect.Parameter instances",
        problem="One or more parameters are structurally invalid (e.g. duplicates, wrong order or a second *args / **kwargs).",
        how_to_fix=(
            "Ensure all parameter names are unique.",
            "Check that order follows: POSITIONAL_ONLY, POSITIONAL_OR_KEYWORD, *args, KEYWORD_ONLY, **kwargs.",
            "Keep at most one *args and one **kwargs.",
            "Verify that each parameter is a valid inspect.Parameter instance.",
        ),
        context="inspect.Signature() — invalid parameter structure",
        exception=(SimplibsSignatureError, caught_exception),
    )


_DESIGN_NOTES = """
# raise_signature_composition_value_error — Not a Valid Signature

## Purpose
The answer to a `ValueError` from `inspect.Signature(...)`: a wrong order
of kinds, a duplicate name, a required parameter after an optional one. Also
used for a second `*args` or `**kwargs`, which `inspect` lets through and
`compose_signature` finds itself. Raised by `compose_signature`.

## Intercepting the `ValueError`
`exception=(SimplibsSignatureError, caught_exception)` keeps the original error in the MRO next to
`SimplibsSignatureError`, so `except ValueError` still catches it.
"""
