import inspect
# Outers
from .._constants import WITHOUT_DEFAULT, VAR_POSITIONAL, VAR_KEYWORD


def _find_colliding_names(
    param: inspect.Parameter,
    seen_names: dict[str, tuple[inspect._ParameterKind, str]],
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]]
) -> tuple[str, ...]:
    """Find the stored parameters that a new parameter collides with.

    Args:
        param: The parameter that is about to be stored.
        seen_names: The name index of the collector.
        params_map: The tiered storage of the collector.

    Returns:
        The names of the stored parameters in the way, without repeats; empty if
        there is no collision. A collision is the same name, or a second
        `*args` / `**kwargs` under any other name. A new `*args` can meet both
        at once: a stored parameter called `args` and a stored `*other`.
    """

    names: list[str] = []

    # 1. The same name is always a collision
    if param.name in seen_names:
        names.append(param.name)

    # 2. A signature holds one variadic of each kind, whatever it is called
    if param.kind in (VAR_POSITIONAL, VAR_KEYWORD):
        stored = params_map[param.kind][WITHOUT_DEFAULT]
        if stored and stored[0].name not in names:
            names.append(stored[0].name)

    # 3. Nothing in the way gives an empty tuple
    return tuple(names)


_DESIGN_NOTES = """
# _find_colliding_names — Who Is Already Sitting There

## Purpose
`add_param` has one rule for "this parameter meets one that is already stored":
accept or refuse, keep or replace. This function decides *whether* they meet,
and with whom.

## Variadics Are One Slot Per Kind
`inspect.Signature` accepts `(*a, *b)` even with validation on, so nothing
downstream would catch it. Treating `*args` as one slot (and `**kwargs` as one)
gives the existing policy a meaning for them: refuse, keep the first, or let the
later one replace the earlier. Flat mode folds `**kwargs` the same way.

## Up to Two Collisions
A new `*args` can collide by name with an ordinary stored `args` and, at the
same time, by slot with a stored `*other`. Both are in the way, so both are
returned. Handling only the first would leave `(*other, *args)` behind.

## Why the Stored Names Are Returned
The caller removes the stored parameters by name, and for a variadic that name
is not the name of the new parameter.
"""
