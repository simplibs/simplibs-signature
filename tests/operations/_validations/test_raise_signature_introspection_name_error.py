from typing import Any

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.operations._validations import raise_signature_introspection_name_error


def test_raise_signature_introspection_name_error_contract(subtests: Any) -> None:
    caught = NameError("name 'Later' is not defined")

    exc = assert_exception_function(
        subtests,
        raise_signature_introspection_name_error,
        invalid_params=(len, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_OPERATIONS_INTROSPECTION_ERROR",
        label="function",
        value=len,
        problem="An annotation of the callable refers to a name that is not defined (name 'Later' is not defined).",
        expected="a callable whose annotations can be evaluated",
        how_to_fix=(
            "Define or import the name the annotation uses before the signature is read.",
            "Python 3.14 evaluates annotations lazily, so a missing name shows up only when the signature is read.",
            "Put a forward reference in quotes if the name is defined later, and read the signature after that.",
        ),
        context="inspect.signature() — annotation evaluation failed",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, NameError)
    assert isinstance(exc, SimplibsSignatureError)
