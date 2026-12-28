import inspect
from typing import Callable
from simplibs.validate import validate_call
from ..exceptions import SimplibsSignatureError
# Inners
from ._validations import (
    raise_signature_introspection_name_error,
    raise_signature_introspection_type_error,
    raise_signature_introspection_value_error,
)


@validate_call(exception=SimplibsSignatureError)
def get_signature(
    function: Callable,
    *,
    _validate_call: bool = True
) -> inspect.Signature:
    """Get the `inspect.Signature` of a callable.

    Args:
        function: A function, method, class or other callable.
        _validate_call: Reserved switch of `@validate_call`. False skips the
            validation of the arguments; trusted internal callers pass it.

    Returns:
        The signature of `function`.

    Raises:
        ParamError: If the callable has no introspectable signature (also
            catchable as `ValueError`), is not a supported callable (also
            `TypeError`) or has an annotation that cannot be evaluated (also
            `NameError`). Always also catchable as `SimplibsSignatureError`.
    """

    # 1. Introspect
    try:
        return inspect.signature(function)

    # 2. Handle callables lacking signature metadata
    except ValueError as e:
        raise_signature_introspection_value_error(function, e)

    # 3. Handle objects that cannot be introspected as callables
    except TypeError as e:
        raise_signature_introspection_type_error(function, e)

    # 4. Handle annotations that name something that does not exist (Python 3.14)
    except NameError as e:
        raise_signature_introspection_name_error(function, e)


_DESIGN_NOTES = """
# get_signature — `inspect.signature` With a Readable Failure

## Purpose
`inspect.signature` raises a bare `ValueError` for built-ins such as `len`, a
bare `TypeError` for objects that are not callables and, since Python 3.14, a
bare `NameError` when an annotation names something that is not defined (the
annotations are evaluated lazily there). The messages say little about which
argument was wrong. This wrapper turns them into `ParamError` cards that name
the object and suggest a way out.

## The Original Types Survive
The errors carry the original type in their MRO next to `SimplibsSignatureError`,
so code that already catches `ValueError`, `TypeError` or `NameError` keeps
working.

## Annotations Are Evaluated, Not Postponed
On 3.14 a missing name is an error here. Reading the signature with forward
references kept as they are would need a version-dependent argument to
`inspect.signature`; it is not offered, so one more option does not enter the
public API. The card says what to do instead.

## Used by
`copy_signature`, `load_param_sources` and `resolve_return_annotation`, which
call it with `_validate_call=False` because they have checked the argument.
"""
