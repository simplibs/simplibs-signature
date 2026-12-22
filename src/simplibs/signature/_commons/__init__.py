from .names_to_tuple import names_to_tuple


_DESIGN_NOTES = """
# Commons Sub-Package

## Purpose
Small bricks that more than one domain of the library uses and that belong to
none of them. Plain imports, no `__all__`: the package root decides what is
public.

## Internal Components Registry

| Component        | Type     | Description                                              |
| :--------------- | :------- | :------------------------------------------------------- |
| `names_to_tuple` | Function | One name or many names, as a tuple (a string is one).    |

## Lowest Layer
It imports nothing from the rest of the library, so every domain may use it.
"""
