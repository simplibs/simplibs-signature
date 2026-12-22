from typing import Iterable


def names_to_tuple(names: str | Iterable[str]) -> tuple[str, ...]:
    """Turn a name or a collection of names into a tuple of names.

    Args:
        names: One name, or any iterable of names.

    Returns:
        A one-element tuple for a string, otherwise the names in their order.
    """

    # 1. A single name is one name, not the letters it is made of
    if isinstance(names, str):
        return (names,)

    # 2. Any other iterable
    return tuple(names)


_DESIGN_NOTES = """
# names_to_tuple — A Lone String Is One Name

## Purpose
`excluded_names="self"` reads naturally, but a string is also an iterable of
characters, so `set("self")` would exclude the parameters `s`, `e`, `l` and `f`
and let `self` through, without a word. This function is the one place that
turns what the caller gave into a tuple of names, and it reads a string as a
single name.

## Why Not a Refusal
A single name is unambiguous, and treating it as one is the only reading that
does what the caller meant. Nobody wants the letters.

## Used by
`ParameterCollector` and the decorators `signature` and `signature_copy`.
"""
