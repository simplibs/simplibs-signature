from typing import Any

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.operations._validations import raise_signature_introspection_value_error


def test_raise_signature_introspection_value_error_contract(subtests: Any) -> None:
    caught = ValueError("no signature found for builtin")

    exc = assert_exception_function(
        subtests,
        raise_signature_introspection_value_error,
        invalid_params=(len, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_OPERATIONS_INTROSPECTION_ERROR",
        label="function",
        value=len,
        problem="The function's signature cannot be introspected (e.g. built-in without signature metadata).",
        expected="a function with an introspectable signature",
        how_to_fix=(
            "Use a pure Python function or a callable with a defined signature.",
            "Built-in functions like len() or print() may not expose their signature.",
            "If wrapping a built-in, define a wrapper function with an explicit signature.",
        ),
        context="inspect.signature() — signature introspection failed",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, ValueError)
    assert isinstance(exc, SimplibsSignatureError)
