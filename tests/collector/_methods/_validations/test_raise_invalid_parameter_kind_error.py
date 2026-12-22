import inspect
from typing import Any, Callable

from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.collector._methods._validations import raise_invalid_parameter_kind_error
from simplibs.signature.exceptions import SimplibsSignatureError


def test_raise_invalid_parameter_kind_error_contract(
    subtests: Any,
    make_param: Callable[..., inspect.Parameter],
) -> None:
    param = make_param("x")
    caught = KeyError("kind")

    exc = assert_exception_function(
        subtests,
        raise_invalid_parameter_kind_error,
        invalid_params=(param, caught),
        exception_type=ParamError,
        error_name="SIGNATURE_COLLECTOR_INVALID_PARAMETER_KIND_ERROR",
        label="param.kind",
        value=param.kind,
        problem="Parameter 'x' has an unsupported kind: <_ParameterKind.POSITIONAL_OR_KEYWORD: 1>.",
        expected="a valid inspect._ParameterKind enum value",
        how_to_fix="Ensure you are using standard Python parameter kinds.",
        exception=(SimplibsSignatureError, caught),
        verbose=False,
    )

    # Catchable as the intercepted standard type and as the error of the library
    assert isinstance(exc, KeyError)
    assert isinstance(exc, SimplibsSignatureError)
