import inspect
from typing import Callable
from simplibs.signature.collector._constants import KEYWORD_ONLY, POSITIONAL_OR_KEYWORD, VAR_POSITIONAL
from simplibs.signature.collector._constants import CONTAIN_DEFAULT, WITHOUT_DEFAULT
from simplibs.signature.collector._methods._replace_param import _replace_param


def _put(storage, param, tier):
    seen, params_map = storage
    params_map[param.kind][tier].append(param)
    seen[param.name] = (param.kind, tier)


def test_the_new_parameter_takes_the_exact_position(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    for name in ("a", "b", "c"):
        _put(storage, make_param(name), WITHOUT_DEFAULT)
    seen, params_map = storage

    _replace_param("b", make_param("b", annotation=int), seen, params_map)

    tier = params_map[POSITIONAL_OR_KEYWORD][WITHOUT_DEFAULT]
    assert [p.name for p in tier] == ["a", "b", "c"]
    assert tier[1].annotation is int


def test_the_index_is_kept_for_the_same_name(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _put(storage, make_param("a"), WITHOUT_DEFAULT)
    seen, params_map = storage

    _replace_param("a", make_param("a", default=1), seen, params_map)

    assert seen == {"a": (POSITIONAL_OR_KEYWORD, WITHOUT_DEFAULT)}


def test_a_new_name_replaces_the_old_name_in_the_index(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _put(storage, make_param("a", VAR_POSITIONAL), WITHOUT_DEFAULT)
    seen, params_map = storage

    _replace_param("a", make_param("b", VAR_POSITIONAL), seen, params_map)

    assert seen == {"b": (VAR_POSITIONAL, WITHOUT_DEFAULT)}
    assert [p.name for p in params_map[VAR_POSITIONAL][WITHOUT_DEFAULT]] == ["b"]


def test_other_tiers_are_not_touched(storage: tuple[dict, dict], make_param: Callable[..., inspect.Parameter]) -> None:
    _put(storage, make_param("a", KEYWORD_ONLY), CONTAIN_DEFAULT)
    _put(storage, make_param("b"), WITHOUT_DEFAULT)
    seen, params_map = storage

    _replace_param("a", make_param("a", KEYWORD_ONLY, default=2), seen, params_map)

    assert [p.name for p in params_map[POSITIONAL_OR_KEYWORD][WITHOUT_DEFAULT]] == ["b"]
