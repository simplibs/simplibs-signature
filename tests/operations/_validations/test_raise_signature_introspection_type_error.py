from typing import Any

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.operations._validations import raise_signature_introspection_type_error


def test_raise_signature_introspection_type_error_contract(subtests: Any) -> None:
    caught = TypeError("not a callable")

    exc = assert_exception_function(
        subtests,
        raise_signature_introspection_type_error,
        invalid_params=(len, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_OPERATIONS_INTROSPECTION_ERROR",
        label="function",
        value=len,
        problem="The object type is not supported by inspect.signature().",
        expected="a callable supported by inspect.signature()",
        how_to_fix=(
            "Pass a regular function, method, lambda, or class with __call__.",
            "Ensure the object is not a raw C extension or unsupported callable type.",
        ),
        context="inspect.signature() — unsupported callable type",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, TypeError)
    assert isinstance(exc, SimplibsSignatureError)
