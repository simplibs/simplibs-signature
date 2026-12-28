from simplibs.signature.exceptions import SimplibsSignatureError
from typing import Any
import inspect

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.exception.testing.tools import Kwargs

from simplibs.signature import create_positional_parameter


def test_builds_an_ordinary_parameter_by_default() -> None:
    param = create_positional_parameter("x", annotation=int, default=3)

    assert isinstance(param, inspect.Parameter)
    assert (param.name, param.kind, param.annotation, param.default) == (
        "x", inspect.Parameter.POSITIONAL_OR_KEYWORD, int, 3,
    )


def test_positional_only_flag() -> None:
    param = create_positional_parameter("x", positional_only=True)

    assert param.kind is inspect.Parameter.POSITIONAL_ONLY


def test_defaults_to_required_and_unannotated() -> None:
    param = create_positional_parameter("x")

    assert param.default is inspect.Parameter.empty
    assert param.annotation is inspect.Parameter.empty


def test_annotation_and_default_must_be_named() -> None:
    with pytest.raises(TypeError):
        create_positional_parameter("x", int)


@pytest.mark.parametrize("positional_only", [False, True])
def test_a_default_that_contradicts_the_annotation_is_refused(subtests: Any, positional_only: Any) -> None:
    exc = assert_exception_function(
        subtests,
        create_positional_parameter,
        exception_type=ParamError,
        invalid_params=Kwargs(name="x", annotation=int, default="text", positional_only=positional_only),
        valid_params=Kwargs(name="x", annotation=int, default=1, positional_only=positional_only),
        error_name="SIGNATURE_PARAMETERS_INVALID_DEFAULT_VALUE_ERROR",
        value="text",
        verbose=False,
    )

    assert isinstance(exc, TypeError)


def test_validation_switch_skips_the_default_check() -> None:
    param = create_positional_parameter("x", annotation=int, default="text", _validate_call=False)

    assert param.default == "text"


@pytest.mark.parametrize("name", ["1x", "class", "a b", ""])
@pytest.mark.parametrize("validate", [True, False])
def test_create_positional_parameter_refuses_an_invalid_name_with_a_card(name: str, validate: bool) -> None:
    with pytest.raises(SimplibsSignatureError) as caught:
        create_positional_parameter(name, _validate_call=validate)

    assert isinstance(caught.value, ValueError)
    assert caught.value.error_name == "SIGNATURE_PARAMETERS_INVALID_NAME_ERROR"
