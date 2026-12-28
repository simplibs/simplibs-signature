from typing import Any

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.parameters._validations import raise_signature_parameter_name_error


def test_raise_signature_parameter_name_error_contract(subtests: Any) -> None:
    caught = ValueError("'1x' is not a valid parameter name")

    exc = assert_exception_function(
        subtests,
        raise_signature_parameter_name_error,
        invalid_params=("1x", caught),
        exception_type=ParamError,
        error_name="SIGNATURE_PARAMETERS_INVALID_NAME_ERROR",
        label="name",
        value="1x",
    )

    assert isinstance(exc, SimplibsSignatureError)
    assert isinstance(exc, ValueError)
