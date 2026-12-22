from typing import Any

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.operations._validations import raise_signature_attach_error


@pytest.mark.parametrize(
    "caught",
    [AttributeError("no attribute"), TypeError("immutable type")],
    ids=["attribute-error", "type-error"],
)
def test_raise_signature_attach_error_contract(subtests: Any, caught: Exception) -> None:
    exc = assert_exception_function(
        subtests,
        raise_signature_attach_error,
        invalid_params=(len, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_OPERATIONS_ATTACH_ERROR",
        label="function",
        value=len,
        problem="The object does not allow `__signature__` to be set (a bound method or a built-in function, for example).",
        expected="a function or another object that accepts new attributes",
        how_to_fix=(
            "Use apply_signature_to_wraps() or the signature_set decorator: they attach the signature to a wrapper.",
            "For a bound method, attach the signature to the underlying function, or wrap the method.",
        ),
        context="setting __signature__ on the object",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, type(caught))
    assert isinstance(exc, SimplibsSignatureError)
