from typing import Any
from simplibs.signature.exceptions import SimplibsSignatureError
import inspect
from types import SimpleNamespace

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.exception.testing.tools import Kwargs

from simplibs.signature import compose_signature

P = inspect.Parameter


def _p(name, kind=P.POSITIONAL_OR_KEYWORD, default=P.empty):
    return P(name, kind, default=default)


def test_composes_a_signature() -> None:
    signature = compose_signature([_p("a"), _p("b", default=1)], int)

    assert str(signature) == "(a, b=1) -> int"


def test_return_annotation_is_optional() -> None:
    assert compose_signature([_p("a")]).return_annotation is inspect.Signature.empty


def test_none_is_a_return_annotation() -> None:
    assert compose_signature([_p("a")], None).return_annotation is None


def test_empty_parameters_make_an_empty_signature() -> None:
    assert str(compose_signature([])) == "()"


def test_accepts_a_generator() -> None:
    assert str(compose_signature(_p(name) for name in "xy")) == "(x, y)"


@pytest.mark.parametrize("parameters", [
    pytest.param([_p("a", default=1), _p("b")], id="required-after-optional"),
    pytest.param([_p("a"), _p("a", P.KEYWORD_ONLY)], id="duplicate-name"),
    pytest.param([_p("k", P.KEYWORD_ONLY), _p("a")], id="wrong-kind-order"),
])
def test_a_structure_that_is_not_a_signature_is_refused(subtests: Any, parameters: Any) -> None:
    exc = assert_exception_function(
        subtests,
        compose_signature,
        exception_type=ParamError,
        invalid_params=Kwargs(parameters=parameters),
        valid_params=Kwargs(parameters=[_p("ok")]),
        error_name="SIGNATURE_OPERATIONS_COMPOSITION_ERROR",
        label="parameters",
        value=tuple(parameters),
        expected="a collection of valid, uniquely named inspect.Parameter instances",
        verbose=False,
    )

    assert isinstance(exc, ValueError)


def test_the_error_shows_the_parameters_even_when_they_came_from_a_generator(subtests: Any) -> None:
    parameters = [_p("a"), _p("a")]

    assert_exception_function(
        subtests,
        compose_signature,
        exception_type=ParamError,
        invalid_params=Kwargs(parameters=(p for p in parameters)),
        value=tuple(parameters),
        verbose=False,
    )


def test_the_structure_is_checked_even_when_validation_is_off(subtests: Any) -> None:
    parameters = [_p("a"), _p("a", P.KEYWORD_ONLY)]

    assert_exception_function(
        subtests,
        compose_signature,
        exception_type=ParamError,
        invalid_params=Kwargs(parameters=parameters, _validate_call=False),
        error_name="SIGNATURE_OPERATIONS_COMPOSITION_ERROR",
        value=tuple(parameters),
        verbose=False,
    )


def test_an_item_that_is_not_a_parameter_is_refused(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        compose_signature,
        exception_type=ParamError,
        invalid_params=Kwargs(parameters=["x"], _validate_call=False),
        error_name="SIGNATURE_OPERATIONS_COMPOSITION_ERROR",
        label="parameters",
        value=("x",),
        expected="a collection of inspect.Parameter instances",
        verbose=False,
    )

    assert isinstance(exc, AttributeError)


def test_something_that_is_not_iterable_is_refused(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        compose_signature,
        exception_type=ParamError,
        invalid_params=Kwargs(parameters=5, _validate_call=False),
        error_name="SIGNATURE_OPERATIONS_COMPOSITION_ERROR",
        label="parameters",
        value=5,
        expected="an iterable of inspect.Parameter instances",
        verbose=False,
    )

    assert isinstance(exc, TypeError)


def test_a_parameter_with_an_unusable_kind_is_refused(subtests: Any) -> None:
    broken = SimpleNamespace(name="x", kind="not-a-kind", default=P.empty)

    exc = assert_exception_function(
        subtests,
        compose_signature,
        exception_type=ParamError,
        invalid_params=Kwargs(parameters=[broken], _validate_call=False),
        error_name="SIGNATURE_OPERATIONS_COMPOSITION_ERROR",
        label="parameters",
        value=(broken,),
        expected="an iterable of inspect.Parameter instances",
        verbose=False,
    )

    assert isinstance(exc, TypeError)


@pytest.mark.parametrize("kind", [P.VAR_POSITIONAL, P.VAR_KEYWORD])
def test_a_second_variadic_of_one_kind_is_refused(kind: Any) -> None:
    with pytest.raises(ParamError) as info:
        compose_signature([_p("a", kind), _p("b", kind)])

    exc = info.value
    assert isinstance(exc, ValueError) and isinstance(exc, SimplibsSignatureError)
    assert "SIGNATURE_OPERATIONS_COMPOSITION_ERROR" in str(exc)


def test_one_args_and_one_kwargs_are_fine() -> None:
    signature = compose_signature([_p("a", P.VAR_POSITIONAL), _p("b", P.VAR_KEYWORD)])

    assert str(signature) == "(*a, **b)"


def test_the_variadic_check_does_not_hide_a_lazy_iterable_error() -> None:
    signature = compose_signature(iter([_p("a", P.VAR_POSITIONAL)]))

    assert str(signature) == "(*a)"
