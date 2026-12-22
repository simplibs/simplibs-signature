import inspect
from typing import Any

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.modifiers._validations import raise_signature_structure_value_error


def test_raise_signature_structure_value_error_contract(subtests: Any) -> None:
    params = [inspect.Parameter("a", inspect.Parameter.POSITIONAL_OR_KEYWORD)]
    caught = ValueError("wrong parameter order")

    exc = assert_exception_function(
        subtests,
        raise_signature_structure_value_error,
        invalid_params=(params, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_MODIFIERS_STRUCTURE_ERROR",
        label="params_to_add",
        value=params,
        problem="The resulting signature structure is invalid (e.g. invalid order or duplicate names).",
        expected="parameters that form a valid Python signature",
        how_to_fix=(
            "Check if the combination of existing and new parameters violates Python rules.",
            "Verify parameter order follows: POSITIONAL_ONLY, POSITIONAL_OR_KEYWORD, *args, KEYWORD_ONLY, **kwargs.",
            "Verify that no parameter name occurs twice.",
        ),
        context="inspect.Signature.replace() — structural validation",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, ValueError)
    assert isinstance(exc, SimplibsSignatureError)
