from typing import Container


def _find_free_name(
    name: str,
    taken: Container[str]
) -> str:
    """Find a name that nobody uses yet, starting from `name`.

    Args:
        name: The wanted name.
        taken: The names in use: anything that supports `in` (a set, or a dict
            keyed by name).

    Returns:
        `name` itself if it is free, otherwise the first free `name_1`,
        `name_2`, ...
    """

    # 1. The wanted name, then name_1, name_2, ...
    candidate = name
    counter = 1
    while candidate in taken:
        candidate = f"{name}_{counter}"
        counter += 1

    # 2. First free one
    return candidate


_DESIGN_NOTES = """
# _find_free_name — The Next Free `name_N`

## Purpose
Flat mode keeps colliding parameters instead of dropping one, so it needs a
name for the later one. The same search is needed when the folded `**kwargs`
has to step aside for an ordinary parameter called `kwargs`. One function does
both, so the two cannot drift apart.

## Starts With the Name Itself
If the wanted name is free it is returned unchanged. Callers that know the name
is taken still get `name_1` first.
"""
