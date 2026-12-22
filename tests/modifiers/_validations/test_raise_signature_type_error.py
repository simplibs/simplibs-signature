from typing import Any

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.modifiers._validations import raise_signature_type_error


def test_raise_signature_type_error_contract(subtests: Any) -> None:
    ordered = ["not a parameter"]
    caught = TypeError("bad kind")

    exc = assert_exception_function(
        subtests,
        raise_signature_type_error,
        invalid_params=(ordered, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_MODIFIERS_TYPE_ERROR",
        label="parameters",
        value=ordered,
        problem="An unexpected type error occurred during signature reconstruction.",
        expected="valid inspect.Parameter objects",
        how_to_fix="Verify that all objects in params_to_add are proper inspect.Parameter instances.",
        context="inspect.Signature.replace() — type validation",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, TypeError)
    assert isinstance(exc, SimplibsSignatureError)
