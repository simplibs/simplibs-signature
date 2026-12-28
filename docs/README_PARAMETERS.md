# 🧱 `signature/parameters` — Short Constructors of Parameters

Two functions that build an `inspect.Parameter` and say only what a caller means. `inspect.Parameter("x", inspect.Parameter.KEYWORD_ONLY,
default=1)` hides the interesting part — the name and the default — behind the kind. In both, `annotation` and `default` must be
**named**, so a call never has to be decoded by position.

```python
from simplibs.signature import create_positional_parameter, create_keyword_parameter

str(create_positional_parameter("a", annotation=int))      # -> 'a: int'
str(create_keyword_parameter("dry_run", default=False))    # -> 'dry_run=False'
```

Both return the `inspect.Parameter` itself and check that a default value fits a plain-class annotation.

## A note on `_validate_call`

Every public function here has a reserved keyword-only `_validate_call`, the switch of `@validate_call`:
`False` skips the validation of the **arguments** of that call. It exists for the library's own inner calls,
which trust values that were already checked. It never changes what a function does with valid input — the
structure of a composed signature, for example, is **always** checked.

---

## 🧭 Table of Contents

* [`create_positional_parameter`](#create_positional_parameter)
* [`create_keyword_parameter`](#create_keyword_parameter)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../README.md#-parameters--short-constructors-of-parameters)

---

### `create_positional_parameter`

Creates a **positional** parameter: ordinary (passed by position or by name) by default, positional-only on request.

**Parameters:**
* `name` (*str*): The parameter name.
* `annotation` (*Any*, keyword-only, default `inspect.Parameter.empty`): The annotation.
* `default` (*Any*, keyword-only, default `inspect.Parameter.empty`): The default value; without it the parameter is required.
* `positional_only` (*bool*, keyword-only, default `False`): If `True`, the parameter can only be passed by position.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`; also gates the default check.

**Returns:** an `inspect.Parameter` of kind `POSITIONAL_OR_KEYWORD`, or `POSITIONAL_ONLY` with `positional_only=True`.

**Raises:**
* `ParamError` (`SIGNATURE_PARAMETERS_INVALID_DEFAULT_VALUE_ERROR`): `default` does not fit a plain-class `annotation`.
* `ParamError` (`SIGNATURE_PARAMETERS_INVALID_NAME_ERROR`): `name` is not a valid parameter name.
* `ValidationError`: an argument has the wrong type.

**Example usage:**

```python
import inspect
from simplibs.signature import create_positional_parameter

create_positional_parameter("x", annotation=int, default=3)             # -> x: int = 3
create_positional_parameter("x", positional_only=True).kind             # -> <_ParameterKind.POSITIONAL_ONLY: 0>
create_positional_parameter("x", annotation=int, default="text")        # raises: SIGNATURE_PARAMETERS_INVALID_DEFAULT_VALUE_ERROR — a default of type str for an annotation int
create_positional_parameter("x", annotation=int, default="text", _validate_call=False)   # -> x: int = 'text'      the check is skipped
```

**Why one function for both kinds.** The two positional kinds share everything but a flag, and
`positional_only=False` is the common case.

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call
def create_positional_parameter(
    name: str,
    *,
    annotation: Any = inspect.Parameter.empty,
    default: Any = inspect.Parameter.empty,
    positional_only: bool = False,
    _validate_call: bool = True
) -> inspect.Parameter:
    # 1. A default that contradicts its annotation is refused (unless validation is off)
    if _validate_call:
        validate_default_matches_annotation(default, annotation)

    # 2. Resolve the parameter kind
    kind = (
        inspect.Parameter.POSITIONAL_ONLY
        if positional_only
        else inspect.Parameter.POSITIONAL_OR_KEYWORD
    )

    # 3. Build the parameter
    return inspect.Parameter(
        name=name,
        kind=kind,
        default=default,
        annotation=annotation,
    )
```

The default is checked by `validate_default_matches_annotation`, which is **deliberately light**: it judges only a
real default against a plain class annotation. `None`, `Any`, a missing annotation, unions, generics and strings are
not judged — judging `list[int]` or `int | None` means reimplementing a type checker, and a wrong "no" would block a
valid signature. Two details follow from that rule:

* **The numeric tower.** `float` accepts an `int` and `complex` an `int` or `float`, as type checkers do
  (`create_keyword_parameter("x", annotation=float, default=1)` is fine). A `bool` is an `int`.
* **Classes that refuse the question.** A `Protocol` that is not `@runtime_checkable` and a `TypedDict` are classes,
  but `isinstance` raises for them. The default is then let through, like any other annotation that is not judged.
  A runtime-checkable `Protocol` answers and is judged.

```python
# What a default may be besides the annotated class itself (PEP 484 numeric tower)
_NUMERIC_TOWER: dict[type, tuple[type, ...]] = {
    float: (float, int),
    complex: (complex, float, int),
}

def validate_default_matches_annotation(
    default_value: Any,
    annotation: Any,
) -> None:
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
```

</details>

[▲ Back to top](#-table-of-contents)

---

### `create_keyword_parameter`

Creates a **keyword-only** parameter — one that can only be passed by name and stands after `*args` (or a bare
`*`) in a signature.

**Parameters:**
* `name` (*str*): The parameter name.
* `annotation` (*Any*, keyword-only, default `inspect.Parameter.empty`): The annotation.
* `default` (*Any*, keyword-only, default `inspect.Parameter.empty`): The default value; without it the parameter is required.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`; also gates the default check.

**Returns:** an `inspect.Parameter` of kind `KEYWORD_ONLY`.

**Raises:**
* `ParamError` (`SIGNATURE_PARAMETERS_INVALID_DEFAULT_VALUE_ERROR`): `default` does not fit a plain-class `annotation`.
* `ParamError` (`SIGNATURE_PARAMETERS_INVALID_NAME_ERROR`): `name` is not a valid parameter name.
* `ValidationError`: an argument has the wrong type.

**Example usage:**

```python
from simplibs.signature import create_keyword_parameter

create_keyword_parameter("x")                                  # -> x
create_keyword_parameter("x", annotation=int, default=3)       # -> x: int = 3
create_keyword_parameter("x", annotation=int, default=None)    # -> x: int = None      None is always an acceptable default
create_keyword_parameter("x", annotation=int, default="text")  # raises: SIGNATURE_PARAMETERS_INVALID_DEFAULT_VALUE_ERROR
```

**Why `_validate_call` is used twice.** It bypasses `@validate_call`'s own checks, and it also gates the
default/annotation check in the body, so one switch turns off every check of this function.

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call
def create_keyword_parameter(
    name: str,
    *,
    annotation: Any = inspect.Parameter.empty,
    default: Any = inspect.Parameter.empty,
    _validate_call: bool = True
) -> inspect.Parameter:
    # 1. A default that contradicts its annotation is refused (unless validation is off)
    if _validate_call:
        validate_default_matches_annotation(default, annotation)

    # 2. Build the parameter
    return inspect.Parameter(
        name=name,
        kind=inspect.Parameter.KEYWORD_ONLY,
        default=default,
        annotation=annotation,
    )
```

</details>

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

Every error is a structured [`ParamError`](https://pypi.org/project/simplibs-exception/) card; the name starts with `SIGNATURE_`. Every card is also a `SimplibsSignatureError`, so `except SimplibsSignatureError` catches them all. An argument of the wrong type is a `ValidationError` from `@validate_call`: it has no `SIGNATURE_` name, but it is a `SimplibsSignatureError` too.

| Error name | Card | Wraps | Raised by | When |
|---|---|---|---|---|
| `SIGNATURE_PARAMETERS_INVALID_NAME_ERROR` | `ParamError` | `ValueError` | `create_positional_parameter`, `create_keyword_parameter` | A parameter name is not an identifier or is a keyword |
| `SIGNATURE_PARAMETERS_INVALID_DEFAULT_VALUE_ERROR` | `ParamError` | `TypeError` | `create_positional_parameter`, `create_keyword_parameter` | A default value contradicts a plain-class annotation (a `str` default for `int`). |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-parameters--short-constructors-of-parameters)
