from typing import Any, Iterable
import inspect
from simplibs.validate import validate_call
from ..exceptions import SimplibsSignatureError
# Inners
from ._validations import (
    raise_signature_composition_value_error,
    raise_signature_composition_attribute_error,
    raise_signature_composition_type_error,
)


@validate_call(materialize_iterators=True, exception=SimplibsSignatureError)
def compose_signature(
    parameters: Iterable[inspect.Parameter],
    return_annotation: Any = inspect.Signature.empty,
    *,
    _validate_call: bool = True,
) -> inspect.Signature:
    """Create an `inspect.Signature` from parameters and a return annotation.

    The structure of the result is always checked: order of kinds, duplicate
    names, defaults (by `inspect`) and a second `*args` or `**kwargs` (here).

    Args:
        parameters: The parameters, in the order they are to appear.
        return_annotation: The return annotation. Default: none.
        _validate_call: Reserved switch of `@validate_call`. False skips the
            validation of the arguments; trusted internal callers pass it.

    Returns:
        The new signature.

    Raises:
        ParamError: If `parameters` is not an iterable (also catchable as
            `TypeError`), contains something that is not a parameter (also
            `AttributeError`) or does not form a valid signature (also
            `ValueError`).
    """

    # 1. Read the parameters once: a generator would be empty for the error message
    try:
        params = tuple(parameters)
    except TypeError as e:
        raise_signature_composition_type_error(parameters, e)

    # 2. Two `*args` or two `**kwargs`: Python refuses them, `inspect` before 3.14 does not
    variadic_kinds = [
        kind for kind in (getattr(p, "kind", None) for p in params)
        if kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)
    ]
    if len(variadic_kinds) != len(set(variadic_kinds)):
        raise_signature_composition_value_error(
            params,
            ValueError("a signature can hold only one *args and one **kwargs"),
        )

    # 3. Signature composition (inspect validates the rest of the structure)
    try:
        signature = inspect.Signature(
            parameters=params,
            return_annotation=return_annotation,
        )

    # 4. Handle structural issues
    except ValueError as e:
        raise_signature_composition_value_error(params, e)

    # 5. Handle duck-typing failures
    except AttributeError as e:
        raise_signature_composition_attribute_error(params, e)

    # 6. Handle invalid types in the parameters or annotations
    except TypeError as e:
        raise_signature_composition_type_error(params, e)

    # 7. A valid signature
    return signature


_DESIGN_NOTES = """
# compose_signature — The One Place a Signature Is Built

## Purpose
Every operation of the library that ends in an `inspect.Signature` ends here, so
there is one set of errors for "these parameters do not form a signature".

## Always Validated
`inspect.Signature(..., __validate_parameters__=False)` is an undocumented
CPython argument. It would save a loop over a handful of parameters, and in
return a duplicate name would be merged silently and the three error branches
below would never run. `_validate_call` therefore controls only `@validate_call`;
the structure is checked every time.

## Materialised Once
`parameters` may be a generator. The first pass would empty it, and the error
would then show an empty collection instead of the parameters that failed. They
are read into a tuple first and that tuple is used for both the signature and
the message.

## Three Failures, Three Errors
| Raised by `inspect`  | Meaning                                    | Error raised                             |
| :------------------- | :----------------------------------------- | :--------------------------------------- |
| `ValueError`         | Wrong order, duplicate name, bad default   | `raise_signature_composition_value_error`|
| `AttributeError`     | An item has no `.name` (not a Parameter)   | `raise_signature_composition_attribute_error` |
| `TypeError`          | Not iterable, or unusable types            | `raise_signature_composition_type_error` |

## One `*args`, One `**kwargs`
`inspect.Signature` before Python 3.14 accepts `(*a, *b)` although Python does
not (`def f(*a, *b)` is a `SyntaxError`). Without an extra check the claim
"always validated" would be untrue for this one shape. The check runs *before*
`inspect.Signature` is called, so every version gives the same card, and a
version that refuses the shape itself (3.14) never gets the chance to give a
different one. It reads `kind` with `getattr`, because the items are not yet
known to be parameters; whatever is not one is left for the next step.
`ParameterCollector` keeps the shape out before this function is reached; this
is the net for parameters assembled by hand.
"""
