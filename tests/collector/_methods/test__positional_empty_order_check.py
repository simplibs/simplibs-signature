from typing import Any, Callable
import inspect

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.collector._constants import (
    KEYWORD_ONLY,
    POSITIONAL_ONLY,
    POSITIONAL_OR_KEYWORD,
    VAR_KEYWORD,
    VAR_POSITIONAL,
)
from simplibs.signature.collector._constants import CONTAIN_DEFAULT, WITHOUT_DEFAULT
from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.collector._methods._positional_empty_order_check import _positional_empty_order_check


def _with_optional(storage, make_param, kind):
    """Storage that already holds one optional parameter of `kind`."""
    _, params_map = storage
    params_map[kind][CONTAIN_DEFAULT].append(make_param("stored", kind, default=1))
    return params_map


@pytest.mark.parametrize("stored_kind, new_kind", [
    (POSITIONAL_OR_KEYWORD, POSITIONAL_OR_KEYWORD),
    (POSITIONAL_ONLY, POSITIONAL_OR_KEYWORD),
    (POSITIONAL_ONLY, POSITIONAL_ONLY),
])
def test_required_after_optional_is_refused(
    subtests: Any,
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
    stored_kind: Any,
    new_kind: Any,
) -> None:
    params_map = _with_optional(storage, make_param, stored_kind)

    exc = assert_exception_function(
        subtests,
        _positional_empty_order_check,
        exception_type=ParamError,
        invalid_params=(make_param("late", new_kind), params_map),
        valid_params=(make_param("late", new_kind, default=2), params_map),
        error_name="SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR",
        label="param.name",
        value="late",
        exception=(SimplibsSignatureError, SyntaxError),
        verbose=False,
    )

    assert isinstance(exc, SyntaxError) and isinstance(exc, SimplibsSignatureError)


@pytest.mark.parametrize("stored_kind, new_kind", [
    (POSITIONAL_OR_KEYWORD, POSITIONAL_ONLY),
    (POSITIONAL_OR_KEYWORD, KEYWORD_ONLY),
    (POSITIONAL_ONLY, KEYWORD_ONLY),
    (POSITIONAL_OR_KEYWORD, VAR_POSITIONAL),
    (POSITIONAL_OR_KEYWORD, VAR_KEYWORD),
    (KEYWORD_ONLY, POSITIONAL_OR_KEYWORD),
    (KEYWORD_ONLY, KEYWORD_ONLY),
])
def test_other_combinations_are_fine(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
    stored_kind: Any,
    new_kind: Any,
) -> None:
    params_map = _with_optional(storage, make_param, stored_kind)

    assert _positional_empty_order_check(make_param("late", new_kind), params_map) is None


def test_a_parameter_with_a_default_is_always_fine(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    params_map = _with_optional(storage, make_param, POSITIONAL_OR_KEYWORD)

    assert _positional_empty_order_check(make_param("late", default=2), params_map) is None


def test_empty_storage_is_fine(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _, params_map = storage

    assert _positional_empty_order_check(make_param("x"), params_map) is None


def test_a_replaced_parameter_is_judged_as_if_it_were_gone(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    params_map = _with_optional(storage, make_param, POSITIONAL_OR_KEYWORD)

    assert _positional_empty_order_check(
        make_param("stored"), params_map, ignored_names=("stored",)
    ) is None


def test_an_ignored_name_does_not_hide_other_optional_parameters(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    _, params_map = storage
    params_map[POSITIONAL_OR_KEYWORD][CONTAIN_DEFAULT].append(make_param("a", default=1))
    params_map[POSITIONAL_OR_KEYWORD][CONTAIN_DEFAULT].append(make_param("b", default=1))

    with pytest.raises(ParamError):
        _positional_empty_order_check(make_param("a"), params_map, ignored_names=("a",))


def _with_required(storage, make_param, kind):
    _, params_map = storage
    params_map[kind][WITHOUT_DEFAULT].append(make_param("stored", kind))
    return params_map


def test_an_optional_positional_only_parameter_before_a_required_ordinary_one_is_refused(
    subtests: Any,
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    params_map = _with_required(storage, make_param, POSITIONAL_OR_KEYWORD)
    required = params_map[POSITIONAL_OR_KEYWORD][WITHOUT_DEFAULT][0]

    exc = assert_exception_function(
        subtests,
        _positional_empty_order_check,
        exception_type=ParamError,
        invalid_params=(make_param("late", POSITIONAL_ONLY, default=1), params_map),
        valid_params=(make_param("late", POSITIONAL_ONLY), params_map),
        error_name="SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR",
        label="param.name",
        value="late",
        problem="Positional-only parameter 'late' has a default value, so the required parameter 'stored' would follow it.",
        exception=(SimplibsSignatureError, SyntaxError),
        verbose=False,
    )

    assert isinstance(exc, SyntaxError) and required.name == "stored"


@pytest.mark.parametrize("stored_kind, new_kind", [
    (POSITIONAL_ONLY, POSITIONAL_ONLY),
    (POSITIONAL_ONLY, POSITIONAL_OR_KEYWORD),
    (KEYWORD_ONLY, POSITIONAL_ONLY),
    (POSITIONAL_OR_KEYWORD, POSITIONAL_OR_KEYWORD),
])
def test_an_optional_parameter_is_fine_in_every_other_case(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
    stored_kind: Any,
    new_kind: Any,
) -> None:
    params_map = _with_required(storage, make_param, stored_kind)

    assert _positional_empty_order_check(make_param("late", new_kind, default=1), params_map) is None


def test_the_required_parameter_it_replaces_does_not_count(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    params_map = _with_required(storage, make_param, POSITIONAL_OR_KEYWORD)

    assert _positional_empty_order_check(
        make_param("stored", POSITIONAL_ONLY, default=1), params_map, ignored_names=("stored",)
    ) is None
