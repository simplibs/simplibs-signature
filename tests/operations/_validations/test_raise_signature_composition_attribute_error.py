import inspect
from typing import Any

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.operations._validations import raise_signature_composition_attribute_error


def test_raise_signature_composition_attribute_error_contract(subtests: Any) -> None:
    parameters: list[Any] = ["not a parameter"]
    caught = AttributeError("'str' object has no attribute 'kind'")

    exc = assert_exception_function(
        subtests,
        raise_signature_composition_attribute_error,
        invalid_params=(parameters, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_OPERATIONS_COMPOSITION_ERROR",
        label="parameters",
        value=parameters,
        problem="One or more items in the parameters collection are not valid Parameter objects.",
        expected="a collection of inspect.Parameter instances",
        how_to_fix=(
            "Ensure all items are created via inspect.Parameter() or our factory functions.",
            "Verify that you are not accidentally passing strings or other objects.",
        ),
        context="inspect.Signature() — duck typing failed (missing .name)",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, AttributeError)
    assert isinstance(exc, SimplibsSignatureError)
