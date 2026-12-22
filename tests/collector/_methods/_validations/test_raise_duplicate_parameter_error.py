import inspect
from typing import Any, Callable

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.collector._methods._validations import raise_duplicate_parameter_error
from simplibs.signature.exceptions import SimplibsSignatureError

P = inspect.Parameter


@pytest.mark.parametrize(
    ("kind", "name", "existing_name", "problem"),
    [
        (P.POSITIONAL_OR_KEYWORD, "x", None, "Parameter 'x' is already defined in this signature."),
        (P.POSITIONAL_OR_KEYWORD, "x", "x", "Parameter 'x' is already defined in this signature."),
        (
            P.VAR_POSITIONAL, "b", "a",
            "Parameter 'b' collides with the already defined variadic positional parameter 'a'; "
            "a signature can have only one of each.",
        ),
        (
            P.VAR_KEYWORD, "options", "kwargs",
            "Parameter 'options' collides with the already defined variadic keyword parameter 'kwargs'; "
            "a signature can have only one of each.",
        ),
    ],
    ids=["no-existing-name", "same-name", "second-args", "second-kwargs"],
)
def test_raise_duplicate_parameter_error_contract(
    subtests: Any,
    make_param: Callable[..., inspect.Parameter],
    kind: Any,
    name: str,
    existing_name: str | None,
    problem: str,
) -> None:
    exc = assert_exception_function(
        subtests,
        raise_duplicate_parameter_error,
        invalid_params=(make_param(name, kind), existing_name),
        exception_type=ParamError,
        error_name="SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR",
        label="param.name",
        value=name,
        problem=problem,
        expected="a unique parameter name",
        how_to_fix=(
            f"Ensure that the parameter name '{name}' is unique within the signature.",
            "If you intend to overwrite existing parameters, set 'accept_double=True' in the collector.",
            "Check if you are accidentally adding the same source or function multiple times.",
        ),
        exception=(SimplibsSignatureError, ValueError),
        verbose=False,
    )

    # Catchable as the wrapped standard type and as the error of the library
    assert isinstance(exc, ValueError)
    assert isinstance(exc, SimplibsSignatureError)
