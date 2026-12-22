from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature import create_positional_parameter
from typing import Any, Callable, NewType
import inspect
from functools import partial

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.exception.testing.tools import Kwargs

from simplibs.signature import create_signature

P = inspect.Parameter


def _f(a, *args, b=1):
    ...


def _g(c, *rest):
    ...


def _h(x, *a, **kw) -> list:
    ...


def _typed() -> int:
    ...


def test_no_sources_make_an_empty_signature() -> None:
    assert str(create_signature()) == "()"


def test_a_single_function() -> None:
    assert create_signature(_f) == inspect.signature(_f)


def test_parameters_and_functions_mix(names_of: Callable[[Any], list[str]]) -> None:
    result = create_signature(P("first", P.POSITIONAL_ONLY), _g, P("last", P.KEYWORD_ONLY))

    assert names_of(result) == ["first", "c", "rest", "last"]


def test_the_result_is_always_in_a_valid_order(names_of: Callable[[Any], list[str]]) -> None:
    result = create_signature(P("k", P.KEYWORD_ONLY), P("kw", P.VAR_KEYWORD), P("a", P.POSITIONAL_OR_KEYWORD))

    assert names_of(result) == ["a", "k", "kw"]


def test_a_second_args_replaces_the_first_by_default() -> None:
    assert str(create_signature(_f, _g)) == "(a, c, *rest, b=1)"


def test_a_second_args_is_dropped_without_replace_double() -> None:
    assert str(create_signature(_f, _g, replace_double=False)) == "(a, c, *args, b=1)"


def test_a_second_args_is_refused_without_accept_double(subtests: Any) -> None:
    assert_exception_function(
        subtests,
        partial(create_signature, accept_double=False),
        exception_type=ParamError,
        invalid_params=(_f, _g),
        valid_params=(_f, P("other", P.KEYWORD_ONLY)),
        error_name="SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR",
        problem="collides with the already defined variadic positional parameter 'args'",
        verbose=False,
    )


def test_a_name_collision_is_refused_without_accept_double(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        partial(create_signature, accept_double=False),
        exception_type=ParamError,
        invalid_params=(P("x", P.KEYWORD_ONLY), P("x", P.KEYWORD_ONLY)),
        error_name="SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR",
        value="x",
        verbose=False,
    )

    assert isinstance(exc, ValueError)


def test_no_return_source_means_no_annotation() -> None:
    assert create_signature(_f).return_annotation is inspect.Signature.empty


@pytest.mark.parametrize("source, expected", [
    (int, int),
    (None, None),
    ("later", "later"),
    (list[int], list[int]),
    (_typed, int),
])
def test_return_source(source: Any, expected: Any) -> None:
    assert create_signature(_f, return_source=source).return_annotation == expected


def test_excluded_names(names_of: Callable[[Any], list[str]]) -> None:
    assert names_of(create_signature(_f, _g, excluded_names=["a", "c"])) == ["rest", "b"]


def test_include_variadic_false(names_of: Callable[[Any], list[str]]) -> None:
    assert names_of(create_signature(_h, include_variadic=False)) == ["x"]


def test_include_binding_false(names_of: Callable[[Any], list[str]]) -> None:
    class Thing:
        def method(self, x): ...

    assert names_of(create_signature(Thing.method, include_binding=False)) == ["x"]


def test_flat_mode() -> None:
    assert str(create_signature(_f, _h, flat_to_kwargs=True)) == "(*, a, b=1, x, **kwargs)"


def test_a_source_that_is_neither_is_refused(subtests: Any) -> None:
    exc = assert_exception_function(
        subtests,
        partial(create_signature, _validate_call=False),
        exception_type=ParamError,
        invalid_params=(_f, 5),
        error_name="SIGNATURE_ORCHESTRATORS_INVALID_PARAMETER_SOURCE_ERROR",
        label="param_sources[1]",
        value=5,
        verbose=False,
    )

    assert isinstance(exc, TypeError)


def test_a_signature_that_cannot_be_read_is_refused(subtests: Any) -> None:
    looped = lambda: None
    looped.__wrapped__ = looped

    exc = assert_exception_function(
        subtests,
        create_signature,
        exception_type=ParamError,
        invalid_params=(looped,),
        error_name="SIGNATURE_OPERATIONS_INTROSPECTION_ERROR",
        verbose=False,
    )

    assert isinstance(exc, ValueError)


@pytest.mark.parametrize("names", [["a", "c"], ("a", "c"), {"a", "c"}, (n for n in ["a", "c"])])
def test_excluded_names_accept_any_iterable(names: Any, names_of: Callable[[Any], list[str]]) -> None:
    assert names_of(create_signature(_f, _g, excluded_names=names)) == ["rest", "b"]


def test_a_parameter_can_be_given_an_annotation_in_front_of_an_optional_one() -> None:
    def function(a, b=2):
        ...

    result = create_signature(function, create_positional_parameter("a", annotation=int))

    assert str(result) == "(a: int, b=2)"


def test_the_replacement_keeps_the_place_of_the_replaced_parameter() -> None:
    def function(a, b, c):
        ...

    result = create_signature(function, create_positional_parameter("b", annotation=str))

    assert str(result) == "(a, b: str, c)"


def test_an_optional_positional_only_parameter_after_a_required_one_is_refused() -> None:
    with pytest.raises(ParamError) as info:
        create_signature(P("b", P.POSITIONAL_OR_KEYWORD), P("a", P.POSITIONAL_ONLY, default=1))

    exc = info.value
    assert isinstance(exc, SyntaxError) and isinstance(exc, SimplibsSignatureError)
    assert "SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR" in str(exc)


def test_a_single_string_is_one_excluded_name() -> None:
    result = create_signature(P("s", P.POSITIONAL_OR_KEYWORD), P("self", P.POSITIONAL_OR_KEYWORD), excluded_names="self")

    assert str(result) == "(s)"


def test_a_new_args_replaces_both_the_parameter_of_its_name_and_the_stored_args() -> None:
    result = create_signature(
        P("other", P.VAR_POSITIONAL), P("args", P.POSITIONAL_OR_KEYWORD), P("args", P.VAR_POSITIONAL)
    )

    assert str(result) == "(*args)"


@pytest.mark.parametrize("sources", [
    (P("kwargs", P.POSITIONAL_OR_KEYWORD), P("options", P.VAR_KEYWORD)),
    (P("options", P.VAR_KEYWORD), P("kwargs", P.POSITIONAL_OR_KEYWORD)),
])
def test_flat_mode_with_an_ordinary_parameter_called_kwargs(sources: Any) -> None:
    result = create_signature(*sources, flat_to_kwargs=True)

    assert str(result) == "(*, kwargs, **kwargs_1)"


def test_flat_mode_refuses_a_second_kwargs_in_strict_mode() -> None:
    with pytest.raises(ParamError):
        create_signature(P("a", P.VAR_KEYWORD), P("b", P.VAR_KEYWORD), flat_to_kwargs=True, accept_double=False)


def test_flat_mode_folds_kwargs_when_collisions_are_accepted() -> None:
    result = create_signature(P("a", P.VAR_KEYWORD), P("b", P.VAR_KEYWORD), flat_to_kwargs=True)

    assert str(result) == "(**kwargs)"


def test_keyword_only_parameters_keep_the_order_they_came_in() -> None:
    def function(*, a=1, b):
        ...

    assert str(create_signature(function)) == "(*, a=1, b)"


def test_a_new_type_is_an_annotation_not_a_function_to_copy_from() -> None:
    UserId = NewType("UserId", int)

    assert create_signature(return_source=UserId).return_annotation is UserId
