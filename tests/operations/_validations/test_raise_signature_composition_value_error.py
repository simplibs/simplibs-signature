import inspect
from typing import Any

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.operations._validations import raise_signature_composition_value_error


def test_raise_signature_composition_value_error_contract(subtests: Any) -> None:
    parameters = [inspect.Parameter("a", inspect.Parameter.POSITIONAL_OR_KEYWORD)]
    caught = ValueError("duplicate parameter name: 'a'")

    exc = assert_exception_function(
        subtests,
        raise_signature_composition_value_error,
        invalid_params=(parameters, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_OPERATIONS_COMPOSITION_ERROR",
        label="parameters",
        value=parameters,
        problem="One or more parameters are structurally invalid (e.g. duplicates, wrong order or a second *args / **kwargs).",
        expected="a collection of valid, uniquely named inspect.Parameter instances",
        how_to_fix=(
            "Ensure all parameter names are unique.",
            "Check that order follows: POSITIONAL_ONLY, POSITIONAL_OR_KEYWORD, *args, KEYWORD_ONLY, **kwargs.",
            "Keep at most one *args and one **kwargs.",
            "Verify that each parameter is a valid inspect.Parameter instance.",
        ),
        context="inspect.Signature() — invalid parameter structure",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, ValueError)
    assert isinstance(exc, SimplibsSignatureError)
