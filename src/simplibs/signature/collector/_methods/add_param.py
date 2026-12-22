import inspect
# Outers
from .._constants import (
    WITHOUT_DEFAULT,
    CONTAIN_DEFAULT,
    EMPTY,
    VAR_POSITIONAL,
    KEYWORD_ONLY,
    VAR_KEYWORD,
)
# Inners
from ._positional_empty_order_check import _positional_empty_order_check
from ._find_colliding_names import _find_colliding_names
from ._flat_params_to_kwargs import _flat_params_to_kwargs
from ._replace_param import _replace_param
from ._remove_param import _remove_param
from ._validations import raise_duplicate_parameter_error, raise_invalid_parameter_kind_error


def add_param(
    param: inspect.Parameter,
    excluded_names: set[str],
    include_variadic: bool,
    flat_to_kwargs: bool,
    accept_double: bool,
    replace_double: bool,
    seen_names: dict[str, tuple[inspect._ParameterKind, str]],
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]]
) -> None:
    """Store one parameter, subject to the exclusion, collision and order rules.

    Args:
        param: The parameter to store.
        excluded_names: Names to leave out.
        include_variadic: If False, `*args` and `**kwargs` are left out by kind.
        flat_to_kwargs: Flat mode: store everything as keyword-only.
        accept_double: If False, a collision raises.
        replace_double: True: the new parameter replaces the stored one.
            False: the stored one stays.
        seen_names: The name index (changed in place).
        params_map: The tiered storage (changed in place).
    """

    # 1. Exclusion by name (the caller's names, `self` and `cls`)
    if param.name in excluded_names:
        return

    # 2. Exclusion by kind: a variadic is recognised by what it is, not by its name
    if not include_variadic and param.kind in (VAR_POSITIONAL, VAR_KEYWORD):
        return

    # 3. Flat mode has its own storage rules
    if flat_to_kwargs:
        _flat_params_to_kwargs(
            param=param,
            params_map=params_map,
            seen_names=seen_names,
            accept_double=accept_double,
            replace_double=replace_double
        )
        return

    # 4. A kind the storage map does not know, refused before anything changes
    try:
        tiers = params_map[param.kind]
    except KeyError as e:
        raise_invalid_parameter_kind_error(param, e)

    # 5. Collision: the same name, or a second variadic of a kind already stored
    colliding_names = _find_colliding_names(param, seen_names, params_map)
    if colliding_names:

        # 5.1 Strict: a collision is an error
        if not accept_double:
            raise_duplicate_parameter_error(param, colliding_names[0])

        # 5.2 The original stays, the new parameter is dropped
        if not replace_double:
            return

    # 6. Pick the tier: with or without a default. Keyword-only parameters have
    #    one tier, so they keep the order in which they arrived
    inner_key = (
        CONTAIN_DEFAULT
        if param.kind is KEYWORD_ONLY or param.default is not EMPTY
        else WITHOUT_DEFAULT
    )

    # 7. Same kind and tier as the one it replaces: take its place, nothing to check
    if (
        len(colliding_names) == 1
        and seen_names[colliding_names[0]] == (param.kind, inner_key)
    ):
        _replace_param(colliding_names[0], param, seen_names, params_map)
        return

    # 8. A positional parameter may not break Python's order rule. The parameters
    #    about to be replaced are judged as gone, and nothing has changed yet
    _positional_empty_order_check(param, params_map, ignored_names=colliding_names)

    # 9. The checks are passed: the replaced parameters go, the new one is stored
    for name in colliding_names:
        _remove_param(name, seen_names, params_map)
    tiers[inner_key].append(param)

    # 10. Index the name
    seen_names[param.name] = (param.kind, inner_key)


_DESIGN_NOTES = """
# add_param — The Single Entry Door of the Collector

## Purpose
Every parameter that reaches the collector goes through this function, and it
decides in a fixed order what happens to it. `ParameterCollector.add_param` only
passes its state in.

## The Order
1. Names the caller excluded, `self` and `cls` are dropped.
2. Variadics are dropped if `include_variadic=False`.
3. Flat mode takes over.
4. A kind the storage has no slot for is refused.
5. A collision is refused, resolved in favour of the old or the new.
6. The tier is picked.
7. A replacement of the same kind and tier takes the old place.
8. A positional parameter that breaks Python's order rule is refused.
9. Replaced parameters are removed and the new one stored; its name is indexed.

## Nothing Changes Before the Last Refusal
Every refusal (steps 4, 5 and 8) comes before the first change to the storage.
A caught `ParamError` therefore leaves the collector as it was. Earlier, the
replaced parameter was removed first and lost when the order check then refused.

## One Tier for Keyword-Only
Keyword-only parameters may follow each other in any order, with or without
defaults, so they all go into `CONTAIN_DEFAULT` and keep the order of arrival,
exactly as flat mode does. Copying or trimming a signature no longer reorders
them. Only the two positional kinds and the order of the kinds themselves are
sorted.

## Replacement Keeps the Place
A replacement of the same kind and tier is stored on the spot. It keeps its
position, and since it changes no tier, it cannot break the order rule, which is
why `a` can be given an annotation in `def f(a, b=2)` without a refusal. A
replacement that changes the tier is removed and stored anew, after the check.

## Variadics by Kind
Names do not identify a variadic: `*a` and `**options` are as variadic as
`*args`. `include_variadic=False` therefore looks at the kind. `self` and `cls`
have no kind of their own, so they stay a matter of names (`BINDING_NAMES`).

## Why Exclusion Comes First
An excluded parameter must leave no trace: no collision, no order check, no
renaming in flat mode.

## Where an Error Points
Every error here is a `ParamError`; see the notes of the package root.
"""
