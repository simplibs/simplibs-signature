import inspect
# Outers
from .._constants import (
    CONTAIN_DEFAULT,
    WITHOUT_DEFAULT,
    EMPTY,
    POSITIONAL_ONLY,
    POSITIONAL_OR_KEYWORD,
)
# Inners
from ._validations import raise_invalid_parameter_order_error


def _positional_empty_order_check(
    param: inspect.Parameter,
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]],
    ignored_names: tuple[str, ...] = ()
) -> None:
    """Refuse a positional order that Python forbids and the storage cannot sort.

    Args:
        param: The parameter that is about to be stored.
        params_map: The tiered storage, read only.
        ignored_names: Stored parameters that `param` is about to replace; they
            are judged as if they were already gone.
    """

    def stored(kind: inspect._ParameterKind, tier: str) -> list[inspect.Parameter]:
        return [p for p in params_map[kind][tier] if p.name not in ignored_names]

    # 1. A required parameter may not follow an optional one
    if param.default is EMPTY:
        if (
            param.kind is POSITIONAL_ONLY
            and stored(POSITIONAL_ONLY, CONTAIN_DEFAULT)
        ) or (
            param.kind is POSITIONAL_OR_KEYWORD
            and (
                stored(POSITIONAL_ONLY, CONTAIN_DEFAULT)
                or stored(POSITIONAL_OR_KEYWORD, CONTAIN_DEFAULT)
            )
        ):
            raise_invalid_parameter_order_error(param)
        return

    # 2. The same rule from the other side: an optional positional-only parameter
    #    always stands before the ordinary ones, so a required one cannot be there
    if param.kind is POSITIONAL_ONLY:
        required_after = stored(POSITIONAL_OR_KEYWORD, WITHOUT_DEFAULT)
        if required_after:
            raise_invalid_parameter_order_error(param, required_after[0])


_DESIGN_NOTES = """
# _positional_empty_order_check — The One Order Rule the Storage Cannot Keep

## Purpose
The tiers sort most of it: kinds come in the right order and, inside a kind,
required before optional. Only the two positional kinds cannot be sorted by
the storage. Python forbids `def f(a=1, b)`, and silently reordering would
change the meaning of a call, so the collector refuses instead.

## What Is Checked
| New parameter                    | Refused if a stored parameter ...                 |
| :------------------------------- | :------------------------------------------------ |
| required `POSITIONAL_ONLY`       | has a default, in `POSITIONAL_ONLY`               |
| required `POSITIONAL_OR_KEYWORD` | has a default, in either positional kind          |
| optional `POSITIONAL_ONLY`       | is required, in `POSITIONAL_OR_KEYWORD`           |

An optional ordinary parameter is always fine, and keyword-only parameters have
no such rule. The third row is the same rule seen from the other side: sorted
by kind, the optional positional-only parameter would stand before the required
ordinary one, which is `def f(a=1, /, b)`.

## Called Before Anything Changes
The check runs before the replaced parameter is removed. A replaced parameter is
passed in `ignored_names` and judged as if it were already gone, so a refusal
leaves the collector exactly as it was.

## Replacement on the Same Tier Skips It
When a parameter replaces one of the same kind and tier, `add_param` puts it in
the old place and does not call this function: the order cannot get worse. A
replacement that changes the tier (required for optional or the other way round)
is still checked, and conservatively: `(a=1, b=2)` with a required `a` is
refused although `(a, b=2)` would be valid, because the check does not know the
positions, only the tiers.
"""
