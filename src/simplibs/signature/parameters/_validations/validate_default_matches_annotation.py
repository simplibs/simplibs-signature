from typing import Any
import inspect
from simplibs.exception import ParamError
# Outers
from ...exceptions import SimplibsSignatureError


# What a default may be besides the annotated class itself (PEP 484 numeric tower)
_NUMERIC_TOWER: dict[type, tuple[type, ...]] = {
    float: (float, int),
    complex: (complex, float, int),
}


def validate_default_matches_annotation(
    default_value: Any,
    annotation: Any,
) -> None:
    """Check a default value against its annotation, in the clear cases only.

    The check runs only when the answer is certain: the default is given and
    is not `None`, and the annotation is a plain class. `Any`, unions,
    `Optional` and other typing constructs are not judged, and neither is a class
    that cannot be used with `isinstance` (a `Protocol` that is not runtime
    checkable, a `TypedDict`). `float` also accepts an `int` and `complex` an
    `int` or `float`, as type checkers do.

    Args:
        default_value: The default to check.
        annotation: The annotation to check it against.

    Raises:
        ParamError: If the default is not an instance of the annotated class
            (also catchable as `SimplibsSignatureError` and `TypeError`).
    """

    # 1. Skip validation if nothing to check or annotation not suitable
    if (
        default_value is inspect.Parameter.empty
        or default_value is None
        or annotation is inspect.Parameter.empty
        or annotation is Any
    ):
        return  # Nothing deterministic to validate

    if isinstance(annotation, type):

        # 2. Ask `isinstance`; a class that refuses the question is not judged
        try:
            matches = isinstance(default_value, _NUMERIC_TOWER.get(annotation, annotation))
        except TypeError:
            return

        # 3. A clear mismatch
        if not matches:
            raise ParamError(
                error_name="SIGNATURE_PARAMETERS_INVALID_DEFAULT_VALUE_ERROR",
                label="default for parameter",
                value=default_value,
                expected=f"value of type {annotation.__name__}",
                problem=f"The default value does not match its annotation {annotation.__name__!r}.",
                how_to_fix=(
                    f"Provide a default value of type {annotation.__name__}.",
                    "If unsure, remove the default or adjust the annotation.",
                ),
                exception=(SimplibsSignatureError, TypeError),
            )


_DESIGN_NOTES = """
# validate_default_matches_annotation — A Light Sanity Check

## Purpose
`create_keyword_parameter(name, annotation=int, default="x")` is almost
certainly a typo, and it is cheap to catch while the parameter is being built.

## Deliberately Light
Only a plain class annotation and a real default are judged. Judging
`list[int]`, `int | None` or a `Protocol` means reimplementing a type checker,
and a wrong "no" would block a valid signature. `None` is skipped because it is
the usual default of an optional parameter whatever its annotation says.

## Numeric Tower
`x: float = 1` is valid for every type checker: PEP 484 lets `int` stand for
`float` and both for `complex`. Plain `isinstance(1, float)` says no, so these
two annotations accept the narrower numbers too. `bool` needs no entry, it is
an `int`.

## A Class That Refuses `isinstance`
A `Protocol` without `@runtime_checkable` and a `TypedDict` are classes, but
`isinstance` raises `TypeError` for them. The question cannot be answered, so
it is not asked: the default is let through, as for any other annotation that
is not judged. A runtime-checkable `Protocol` answers and is judged.

## Also a `TypeError`
`exception=(SimplibsSignatureError, TypeError)` puts both into the MRO, so `except TypeError` still works.
"""
