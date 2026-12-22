from typing import Any

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.operations._validations import raise_signature_composition_type_error


def test_raise_signature_composition_type_error_contract(subtests: Any) -> None:
    parameters = 42
    caught = TypeError("'int' object is not iterable")

    exc = assert_exception_function(
        subtests,
        raise_signature_composition_type_error,
        invalid_params=(parameters, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_OPERATIONS_COMPOSITION_ERROR",
        label="parameters",
        value=parameters,
        problem="The parameters collection or return_annotation is of an unsupported type.",
        expected="an iterable of inspect.Parameter instances",
        how_to_fix=(
            "Ensure all items in the parameters collection are inspect.Parameter instances.",
            "Use create_keyword_parameter() and create_positional_parameter() to construct parameters.",
        ),
        context="inspect.Signature() — type mismatch during construction",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, TypeError)
    assert isinstance(exc, SimplibsSignatureError)
