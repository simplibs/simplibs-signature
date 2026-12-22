from typing import NoReturn
import inspect
from simplibs.exception import ParamError
# Outers
from ....exceptions import SimplibsSignatureError


def raise_invalid_parameter_order_error(
    param: inspect.Parameter,
    required_after: inspect.Parameter | None = None
) -> NoReturn:
    """Raise the error for a required positional parameter after an optional one.

    Args:
        param: The parameter that was being added.
        required_after: Only for an optional positional-only `param`: the stored
            required parameter that would end up behind it. `None` means `param`
            itself is the required parameter that follows an optional one.

    Raises:
        ParamError: Always (also catchable as `SimplibsSignatureError` and
            `SyntaxError`).
    """

    # 1. Which side of the rule was broken
    if required_after is None:
        problem = (
            f"Parameter '{param.name}' (no default value) cannot follow "
            "parameters that already have default values."
        )
        how_to_fix = (
            "Ensure all mandatory parameters (without defaults) are added "
            "before optional parameters (with defaults).",
            "Check the order of your sources or extra_params.",
        )
    else:
        problem = (
            f"Positional-only parameter '{param.name}' has a default value, so "
            f"the required parameter '{required_after.name}' would follow it."
        )
        how_to_fix = (
            f"Give '{param.name}' no default value, or give "
            f"'{required_after.name}' one (or make it keyword-only).",
            "Check the order of your sources or extra_params.",
        )

    # 2. Raise
    raise ParamError(
        error_name="SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR",
        label="param.name",
        value=param.name,
        expected="non-default parameters before default parameters",
        problem=problem,
        how_to_fix=how_to_fix,
        exception=(SimplibsSignatureError, SyntaxError),
    )


_DESIGN_NOTES = """
# raise_invalid_parameter_order_error — Required After Optional

## Purpose
Raised by `_positional_empty_order_check`: Python does not allow
`def f(a=1, b)`.

## Two Sides of One Rule
Usually the offender is the required parameter being added after an optional
one. The collector sorts by kind, though, so an optional positional-only
parameter added *after* a required ordinary one ends up in front of it, and
there the new parameter is the one named, with the stored required parameter
passed as `required_after` so the message can say who would follow it.

## Also a `SyntaxError`
`exception=(SimplibsSignatureError, SyntaxError)` puts both into the MRO.
`SyntaxError` is the error Python itself raises for this shape, so callers who
already catch it keep working.

## Label
`param.name`, the same label as the duplicate error, so the two read alike.
"""
