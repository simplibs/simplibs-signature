class SimplibsSignatureError(Exception):
    """The common base of every error raised by `simplibs-signature`.

    Every `ParamError` this library raises has it in its MRO, next to the
    standard error that describes the failure (`ValueError`, `TypeError`, ...),
    and so does the `ValidationError` for a refused argument.
    `except SimplibsSignatureError` therefore catches exactly the errors of this
    library and nothing else.
    """


_DESIGN_NOTES = """
# SimplibsSignatureError — The Library's Own Error Type

## Purpose
A `ParamError` says what kind of failure happened (a bad parameter), not which
library it came from. A caller that wants to handle "anything `simplibs-signature`
refused" had no single type to catch. This class is that type.

## Not Raised on Its Own
It is never raised directly. Every raise function of the library passes it to
`ParamError` through `exception=(SimplibsSignatureError, <standard error>)`, so
it joins the MRO next to the standard error:

    ParamError  ->  SimplibsSignatureError  ->  ValueError  ->  ...

Existing `except ValueError` / `except TypeError` / `except SyntaxError` clauses
keep working, and `except SimplibsSignatureError` is the new, narrower net.

## Argument Validation
Every `@validate_call` of the library is given `exception=SimplibsSignatureError`,
so a refused argument is caught by the same `except` clause. It stays a
`ValidationError` with its own `error_name`.

## Plain `Exception` Base
It inherits only from `Exception`. The standard error in the tuple decides the
rest of the hierarchy, and a second base here would make that MRO ambiguous.

## Public
Exported from the package root, because callers need it to write `except`
clauses.
"""
