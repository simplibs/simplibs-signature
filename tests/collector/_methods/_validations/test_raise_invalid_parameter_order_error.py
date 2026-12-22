import inspect
from typing import Any, Callable

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.collector._methods._validations import raise_invalid_parameter_order_error
from simplibs.signature.exceptions import SimplibsSignatureError

P = inspect.Parameter


@pytest.mark.parametrize(
    ("name", "kind", "default", "required_after", "problem", "how_to_fix"),
    [
        (
            "x", P.POSITIONAL_OR_KEYWORD, P.empty, None,
            "Parameter 'x' (no default value) cannot follow parameters that already have default values.",
            (
                "Ensure all mandatory parameters (without defaults) are added before optional parameters (with defaults).",
                "Check the order of your sources or extra_params.",
            ),
        ),
        (
            "a", P.POSITIONAL_ONLY, 1, "b",
            "Positional-only parameter 'a' has a default value, so the required parameter 'b' would follow it.",
            (
                "Give 'a' no default value, or give 'b' one (or make it keyword-only).",
                "Check the order of your sources or extra_params.",
            ),
        ),
    ],
    ids=["required-after-optional", "optional-positional-only-before-required"],
)
def test_raise_invalid_parameter_order_error_contract(
    subtests: Any,
    make_param: Callable[..., inspect.Parameter],
    name: str,
    kind: Any,
    default: Any,
    required_after: str | None,
    problem: str,
    how_to_fix: tuple[str, ...],
) -> None:
    other = make_param(required_after) if required_after else None

    exc = assert_exception_function(
        subtests,
        raise_invalid_parameter_order_error,
        invalid_params=(make_param(name, kind, default), other),
        exception_type=ParamError,
        error_name="SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR",
        label="param.name",
        value=name,
        problem=problem,
        expected="non-default parameters before default parameters",
        how_to_fix=how_to_fix,
        exception=(SimplibsSignatureError, SyntaxError),
        verbose=False,
    )

    # Catchable as the wrapped standard type and as the error of the library
    assert isinstance(exc, SyntaxError)
    assert isinstance(exc, SimplibsSignatureError)
