from .collector import ParameterCollector
from .constants import (
    ARGS,
    KWARGS,
)
from .decorators import (
    apply_signature_to_wraps,
    create_signature_decorator,
    signature,
    signature_copy,
    signature_set,
)
from .exceptions import SimplibsSignatureError
from .modifiers import (
    add_params_to_signature,
    delete_params_from_signature,
    replace_return_annotation_in_signature,
)
from .operations import (
    compose_signature,
    get_signature,
    set_signature,
)
from .orchestrators import (
    copy_signature,
    create_signature,
)
from .parameters import (
    create_keyword_parameter,
    create_positional_parameter,
)


__all__ = [
    # Builders
    "create_signature",
    "copy_signature",
    # Decorators
    "signature",
    "signature_copy",
    "signature_set",
    # Parameter collector
    "ParameterCollector",
    # Signature operations
    "get_signature",
    "set_signature",
    "compose_signature",
    # Signature modifiers
    "add_params_to_signature",
    "delete_params_from_signature",
    "replace_return_annotation_in_signature",
    # Parameter creators
    "create_positional_parameter",
    "create_keyword_parameter",
    # Decorator builders
    "apply_signature_to_wraps",
    "create_signature_decorator",
    # Constants
    "ARGS",
    "KWARGS",
    # Exceptions
    "SimplibsSignatureError",
]


_DESIGN_NOTES = """
# simplibs.signature — Build, Copy and Attach Function Signatures

## Purpose
A wrapper that takes `(*args, **kwargs)` hides what it really accepts from IDEs,
documentation tools and `inspect`. This package builds the signature the wrapper
should report: from parameters, from other functions or from both, merged in a
valid order, and attaches it.

## Public API
This file is the only place where the public API is decided (`__all__`); every
sub-package uses plain imports.

| Name                                     | Type      | Description                                            |
| :--------------------------------------- | :-------- | :----------------------------------------------------- |
| `create_signature`                       | Function  | A signature from any mix of parameters and callables.  |
| `copy_signature`                         | Function  | A changed copy of one callable's signature.            |
| `signature`                              | Decorator | Assembles a signature from several sources.            |
| `signature_copy`                         | Decorator | Copies another callable's signature, with changes.     |
| `signature_set`                          | Decorator | Attaches a finished signature.                         |
| `ParameterCollector`                     | Class     | Collects parameters into one valid, ordered set.       |
| `get_signature`                          | Function  | Reads a signature with a readable failure.             |
| `set_signature`                          | Function  | Attaches a signature through `__signature__`.          |
| `compose_signature`                      | Function  | Builds an `inspect.Signature`, always validated.       |
| `add_params_to_signature`                | Function  | A copy of a signature with parameters added.           |
| `delete_params_from_signature`           | Function  | A copy of a signature without the named parameters.    |
| `replace_return_annotation_in_signature` | Function  | A copy of a signature with another return annotation.  |
| `create_positional_parameter`            | Function  | A positional-only or ordinary parameter.               |
| `create_keyword_parameter`               | Function  | A keyword-only parameter.                              |
| `apply_signature_to_wraps`               | Function  | A transparent wrapper reporting a given signature.     |
| `create_signature_decorator`             | Function  | A decorator that applies a fixed signature.            |
| `ARGS`, `KWARGS`                         | Constants | Ready-made `*args` and `**kwargs` parameters.          |
| `SimplibsSignatureError`                 | Exception | Common base of every error this library raises.        |

## Internal Components Registry

| Component       | Type        | Description                                                  |
| :-------------- | :---------- | :----------------------------------------------------------- |
| `_commons`      | Sub-package | Small bricks several domains use (`names_to_tuple`).         |
| `collector`     | Sub-package | `ParameterCollector`: exclusion, collisions and order.       |
| `constants`     | Sub-package | `ARGS` and `KWARGS`.                                         |
| `decorators`    | Sub-package | The three decorators and the builders they are made of.      |
| `exceptions`    | Sub-package | `SimplibsSignatureError`, the library's own error type.      |
| `modifiers`     | Sub-package | Copies of a signature with parameters added or removed.      |
| `operations`    | Sub-package | Reading, attaching and composing a signature.                |
| `orchestrators` | Sub-package | `create_signature` and `copy_signature`.                     |
| `parameters`    | Sub-package | The two parameter creators.                                  |

## How the Layers Fit
`decorators` use `orchestrators`; `orchestrators` use the `collector` and
`operations`; `modifiers` use the `collector`; `operations` and `parameters`
use nothing but the exceptions. Nothing points back up, so every layer can be
used and tested without the ones above it. `exceptions`, `constants` and
`_commons` stand below all of them and import nothing from the library.

## Rules Shared by Every Builder
The same options mean the same thing in `create_signature`, `copy_signature`, the
decorators and (where offered) the modifiers.

| Option             | Meaning                                                                  |
| :----------------- | :----------------------------------------------------------------------- |
| `accept_double`    | If False, a collision raises `ParamError` (a second `**kwargs` too).     |
| `replace_double`   | Who wins a collision: the later parameter (True) or the earlier one.     |
| `include_variadic` | If False, every `*args` and `**kwargs` is left out, whatever its name.   |
| `include_binding`  | If False, parameters named `self` and `cls` are left out.                |
| `flat_to_kwargs`   | Everything keyword-only; `*args` dropped, all `**kwargs` merged into one.|

A signature holds one `*args` and one `**kwargs`. A second one counts as a
collision even under another name. With `replace_double=False` flat mode keeps
both colliding parameters and renames the later one to `name_1`, `name_2`, ...
With `accept_double=True` flat mode folds all `**kwargs` into one; with
`accept_double=False` a second one is refused, as in every other mode.

## Replacement and Order
A parameter that replaces another of the same kind and tier takes its place, so
re-annotating `a` in `def f(a, b=2)` is always possible. The two positional kinds
are ordered required before optional; keyword-only parameters keep the order they
arrived in. A refusal (a collision with `accept_double=False`, a positional order
Python forbids) is raised before anything is changed.

## Names to Leave Out
`excluded_names` / `excepts` take a collection of names or a single string, which
is one name.

## `_validate_call`
Every public function is decorated with `@validate_call` and has the reserved
keyword `_validate_call`. False skips the validation of that call's arguments.
Internal calls pass False, because the outermost call has already validated them.
It never changes what a function does with valid input. `compose_signature` is
the example: the structure of the result is always checked. It concerns the
arguments of the call only: a function that a decorator is applied to is another
input, and it is always checked.

## Errors
Every error of the library's own is a `ParamError` from `simplibs-exception` and also a
`SimplibsSignatureError`, so `except SimplibsSignatureError` catches exactly the
errors of this library. That includes the `ValidationError` for an argument of
the wrong type, because every `@validate_call` gets the marker too. Where an error wraps a standard one (`ValueError`,
`TypeError`, `SyntaxError`, ...), the standard type is in its MRO as well and
existing `except` clauses keep working:

    ParamError -> SimplibsSignatureError -> ValueError -> ...

## Error Names
A name is the prefix `SIGNATURE_`, the domain that raises it and what happened,
and it ends with `_ERROR`: `SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR`. Raisers
of one kind of failure share a name (the three composition errors are one
`SIGNATURE_OPERATIONS_COMPOSITION_ERROR`); the standard exception in the MRO tells
them apart.

## Where an Error Points
It leaves all simplibs
frames out of the reported location, so the message points at the code that
called the library; only if no other frame is left does it fall back to the
last one. That is why no file here sets `skip_locations`.
"""
