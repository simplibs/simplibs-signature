from typing import Any, Callable
import inspect

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function
from simplibs.exception.testing.tools import Kwargs

from simplibs.signature.collector._constants import (
    KEYWORD_ONLY,
    POSITIONAL_ONLY,
    POSITIONAL_OR_KEYWORD,
    VAR_KEYWORD,
    VAR_POSITIONAL,
)
from simplibs.signature.collector._constants import CONTAIN_DEFAULT, WITHOUT_DEFAULT
from simplibs.signature.collector._methods._flat_params_to_kwargs import _flat_params_to_kwargs
from simplibs.signature.constants import KWARGS
from simplibs.signature.exceptions import SimplibsSignatureError


def _flat(storage, param, *, accept_double=True, replace_double=True):
    seen, params_map = storage
    _flat_params_to_kwargs(
        param=param,
        params_map=params_map,
        seen_names=seen,
        accept_double=accept_double,
        replace_double=replace_double,
    )


def _stored(storage):
    return storage[1][KEYWORD_ONLY][CONTAIN_DEFAULT]


@pytest.mark.parametrize("kind", [POSITIONAL_ONLY, POSITIONAL_OR_KEYWORD, KEYWORD_ONLY])
def test_regular_parameters_become_keyword_only(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
    kind: Any,
) -> None:
    _flat(storage, make_param("x", kind))

    [stored] = _stored(storage)
    assert stored.name == "x" and stored.kind is KEYWORD_ONLY


def test_default_and_annotation_survive(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _flat(storage, make_param("x", default=5, annotation=int))

    [stored] = _stored(storage)
    assert stored.default == 5 and stored.annotation is int


def test_goes_to_one_tier_and_is_indexed(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _flat(storage, make_param("x"))

    seen, params_map = storage
    assert seen["x"] == (KEYWORD_ONLY, CONTAIN_DEFAULT)
    assert params_map[KEYWORD_ONLY][WITHOUT_DEFAULT] == []


def test_arrival_order_is_kept(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    for name in ("c", "a", "b"):
        _flat(storage, make_param(name))

    assert [p.name for p in _stored(storage)] == ["c", "a", "b"]


def test_args_is_dropped(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _flat(storage, make_param("args", VAR_POSITIONAL))

    seen, params_map = storage
    assert seen == {}
    assert params_map[VAR_POSITIONAL][WITHOUT_DEFAULT] == []
    assert _stored(storage) == []


def test_kwargs_becomes_the_placeholder(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _flat(storage, make_param("options", VAR_KEYWORD))

    seen, params_map = storage
    assert params_map[VAR_KEYWORD][WITHOUT_DEFAULT] == [KWARGS]
    assert seen["kwargs"] == (VAR_KEYWORD, WITHOUT_DEFAULT)


def test_all_kwargs_merge_into_one(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _flat(storage, make_param("kw", VAR_KEYWORD))
    _flat(storage, make_param("options", VAR_KEYWORD))

    assert storage[1][VAR_KEYWORD][WITHOUT_DEFAULT] == [KWARGS]


def test_all_kwargs_merge_into_one_whatever_replace_double_says(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    _flat(storage, make_param("kw", VAR_KEYWORD), replace_double=False)
    _flat(storage, make_param("options", VAR_KEYWORD), replace_double=False)

    assert storage[1][VAR_KEYWORD][WITHOUT_DEFAULT] == [KWARGS]


def test_a_second_kwargs_is_refused_without_accept_double(
    subtests: Any,
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    _flat(storage, make_param("kw", VAR_KEYWORD))
    seen, params_map = storage

    exc = assert_exception_function(
        subtests,
        _flat_params_to_kwargs,
        exception_type=ParamError,
        invalid_params=Kwargs(
            param=make_param("options", VAR_KEYWORD), params_map=params_map, seen_names=seen,
            accept_double=False, replace_double=True,
        ),
        error_name="SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR",
        value="options",
        problem="Parameter 'options' collides with the already defined variadic keyword parameter 'kwargs'; a signature can have only one of each.",
        verbose=False,
    )

    assert isinstance(exc, SimplibsSignatureError)


def test_the_first_kwargs_is_not_a_collision_in_strict_mode(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    _flat(storage, make_param("kw", VAR_KEYWORD), accept_double=False)

    assert storage[1][VAR_KEYWORD][WITHOUT_DEFAULT] == [KWARGS]


def test_the_placeholder_yields_to_an_ordinary_kwargs_that_came_first(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    _flat(storage, make_param("kwargs"))
    _flat(storage, make_param("options", VAR_KEYWORD))

    seen, params_map = storage
    [placeholder] = params_map[VAR_KEYWORD][WITHOUT_DEFAULT]
    assert placeholder.name == "kwargs_1" and placeholder.kind is VAR_KEYWORD
    assert [p.name for p in _stored(storage)] == ["kwargs"]
    assert seen == {"kwargs": (KEYWORD_ONLY, CONTAIN_DEFAULT), "kwargs_1": (VAR_KEYWORD, WITHOUT_DEFAULT)}


def test_the_placeholder_yields_to_an_ordinary_kwargs_that_came_later(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    _flat(storage, make_param("options", VAR_KEYWORD))
    _flat(storage, make_param("kwargs", default=5))

    seen, params_map = storage
    [placeholder] = params_map[VAR_KEYWORD][WITHOUT_DEFAULT]
    assert placeholder.name == "kwargs_1"
    assert [(p.name, p.default) for p in _stored(storage)] == [("kwargs", 5)]
    assert seen == {"kwargs": (KEYWORD_ONLY, CONTAIN_DEFAULT), "kwargs_1": (VAR_KEYWORD, WITHOUT_DEFAULT)}


def test_the_placeholder_yields_even_with_strict_mode_and_replace_double_false(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    _flat(storage, make_param("options", VAR_KEYWORD), accept_double=False, replace_double=False)
    _flat(storage, make_param("kwargs"), accept_double=False, replace_double=False)

    assert [p.name for p in _stored(storage)] == ["kwargs"]
    assert storage[1][VAR_KEYWORD][WITHOUT_DEFAULT][0].name == "kwargs_1"


def test_the_placeholder_takes_the_next_free_name(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _flat(storage, make_param("kwargs"))
    _flat(storage, make_param("kwargs_1"))
    _flat(storage, make_param("options", VAR_KEYWORD))

    assert storage[1][VAR_KEYWORD][WITHOUT_DEFAULT][0].name == "kwargs_2"


def test_a_collision_is_refused_without_accept_double(
    subtests: Any,
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    _flat(storage, make_param("x"))
    seen, params_map = storage

    exc = assert_exception_function(
        subtests,
        _flat_params_to_kwargs,
        exception_type=ParamError,
        invalid_params=Kwargs(
            param=make_param("x"), params_map=params_map, seen_names=seen,
            accept_double=False, replace_double=True,
        ),
        error_name="SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR",
        value="x",
        verbose=False,
    )

    assert isinstance(exc, ValueError)


def test_replace_double_replaces_the_stored_parameter(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _flat(storage, make_param("x", default=1))
    _flat(storage, make_param("x", default=2), replace_double=True)

    [stored] = _stored(storage)
    assert stored.default == 2


def test_the_replacement_keeps_the_place_of_the_replaced(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    for name in ("a", "b", "c"):
        _flat(storage, make_param(name, default=1))
    _flat(storage, make_param("a", default=2), replace_double=True)

    assert [(p.name, p.default) for p in _stored(storage)] == [("a", 2), ("b", 1), ("c", 1)]


def test_without_replace_double_both_are_kept_and_the_later_is_renamed(
    storage: tuple[dict, dict],
    make_param: Callable[..., inspect.Parameter],
) -> None:
    _flat(storage, make_param("x", default=1))
    _flat(storage, make_param("x", default=2), replace_double=False)

    assert [(p.name, p.default) for p in _stored(storage)] == [("x", 1), ("x_1", 2)]


def test_renaming_skips_names_that_are_taken(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _flat(storage, make_param("x"))
    _flat(storage, make_param("x_1"))
    _flat(storage, make_param("x"), replace_double=False)

    assert [p.name for p in _stored(storage)] == ["x", "x_1", "x_2"]


def test_a_replaced_name_is_still_indexed_once(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _flat(storage, make_param("x"))
    _flat(storage, make_param("x"), replace_double=True)

    assert list(storage[0]) == ["x"]
