from typing import NoReturn
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsSignatureError


def raise_signature_parameter_name_error(
    name: str,
    caught_exception: ValueError
) -> NoReturn:
    """Raise the error for a name that no parameter can have.

    Args:
        name: The refused parameter name.
        caught_exception: The `ValueError` raised by `inspect.Parameter`.

    Raises:
        ParamError: Always, with `caught_exception` as the intercepted exception.
    """

    raise ParamError(
        error_name="SIGNATURE_PARAMETERS_INVALID_NAME_ERROR",
        label="name",
        value=name,
        expected="a valid Python identifier that is not a keyword",
        problem="This text cannot be used as a parameter name.",
        how_to_fix="Use letters, digits and underscores, do not start with a digit and avoid keywords such as 'class'.",
        context="inspect.Parameter() — invalid parameter name",
        exception=(SimplibsSignatureError, caught_exception),
    )


_DESIGN_NOTES = """
# raise_signature_parameter_name_error — Not a Parameter Name

## Purpose
The answer to the `ValueError` of `inspect.Parameter(...)` for a name such as
`"1x"` or `"class"`. Without it a bare `ValueError` would leave the library, and
`except SimplibsSignatureError` would miss it. Raised by
`create_positional_parameter` and `create_keyword_parameter`.

## Only the Name Can Be Wrong
Both creators build positional or keyword kinds, where a default is always
allowed, so `inspect` has nothing else to refuse with a `ValueError`.

## Not a Validation
It translates an error that happens anyway, so `_validate_call=False` does not
turn it off.
"""
