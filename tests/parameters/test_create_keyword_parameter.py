from simplibs.signature.exceptions import SimplibsSignatureError
from typing import Any
import inspect

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.exception.testing.tools import Kwargs

from simplibs.signature import create_keyword_parameter


def test_builds_a_keyword_only_parameter() -> None:
    param = create_keyword_parameter("x", annotation=int, default=3)

    assert isinstance(param, inspect.Parameter)
    assert (param.name, param.kind, param.annotation, param.default) == (
        "x", inspect.Parameter.KEYWORD_ONLY, int, 3,
    )


def test_defaults_to_required_and_unannotated() -> None:
    param = create_keyword_parameter("x")

    assert param.default is inspect.Parameter.empty
    assert param.annotation is inspect.Parameter.empty


def test_annotation_and_default_must_be_named() -> None:
    with pytest.raises(TypeError):
        create_keyword_parameter("x", int)


def test_a_default_that_contradicts_the_annotation_is_refused(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        create_keyword_parameter,
        exception_type=ParamError,
        invalid_params=Kwargs(name="x", annotation=int, default="text"),
        valid_params=Kwargs(name="x", annotation=int, default=1),
        error_name="SIGNATURE_PARAMETERS_INVALID_DEFAULT_VALUE_ERROR",
        value="text",
        verbose=False,
    )

    assert isinstance(exc, TypeError)


def test_none_is_always_an_acceptable_default() -> None:
    assert create_keyword_parameter("x", annotation=int, default=None).default is None


def test_validation_switch_skips_the_default_check() -> None:
    param = create_keyword_parameter("x", annotation=int, default="text", _validate_call=False)

    assert param.default == "text"


@pytest.mark.parametrize("name", ["1x", "class", "a b", ""])
@pytest.mark.parametrize("validate", [True, False])
def test_create_keyword_parameter_refuses_an_invalid_name_with_a_card(name: str, validate: bool) -> None:
    with pytest.raises(SimplibsSignatureError) as caught:
        create_keyword_parameter(name, _validate_call=validate)

    assert isinstance(caught.value, ValueError)
    assert caught.value.error_name == "SIGNATURE_PARAMETERS_INVALID_NAME_ERROR"
