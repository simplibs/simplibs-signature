import inspect


def _replace_param(
    old_name: str,
    new_param: inspect.Parameter,
    seen_names: dict[str, tuple[inspect._ParameterKind, str]],
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]]
) -> None:
    """Put a parameter in the exact place of a stored one.

    Args:
        old_name: The name of the stored parameter. It must be stored, and
            `new_param` must belong to the same kind and tier.
        new_param: The parameter that takes the place.
        seen_names: The name index of the collector (changed in place).
        params_map: The tiered storage of the collector (changed in place).
    """

    # 1. Find the tier and the position of the old parameter
    kind_key, default_key = seen_names.pop(old_name)
    tier = params_map[kind_key][default_key]
    index = next(i for i, p in enumerate(tier) if p.name == old_name)

    # 2. Replace it on the spot and index the new name
    tier[index] = new_param
    seen_names[new_param.name] = (kind_key, default_key)


_DESIGN_NOTES = """
# _replace_param — Same Place, New Parameter

## Purpose
When a later parameter replaces an earlier one of the same kind and tier, it
takes over the position as well. Removing the old one and appending the new one
would move it to the end of its tier, and for the required positional tier that
looked like a reordering the order check then had to refuse.

## Name Index
The old name is forgotten and the new one remembered. They differ only for a
variadic (`*b` replacing `*a`) and when the folded `**kwargs` of flat mode is
renamed.

## Precondition
The caller has checked that the old parameter exists and that both belong to
the same kind and tier; this function does not look.
"""
