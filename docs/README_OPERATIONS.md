# 🔬 `signature/operations` — Read, Attach and Compose a Signature

Three functions that work on a signature as an object: read the signature of a callable with a readable failure, build an
`inspect.Signature` that is always checked, and attach a finished signature to a function.

```python
import inspect
from simplibs.signature import get_signature, compose_signature, set_signature

def function(a: int, b: str = "x") -> bool: ...

signature = get_signature(function)
str(signature)                                             # -> "(a: int, b: str = 'x') -> bool"
str(compose_signature(signature.parameters.values()))      # -> "(a: int, b: str = 'x')"
```

Only `set_signature` changes anything: it writes `__signature__` into the function you give it, and says so in its name.

## A note on `_validate_call`

Every public function here has a reserved keyword-only `_validate_call`, the switch of `@validate_call`:
`False` skips the validation of the **arguments** of that call. It exists for the library's own inner calls,
which trust values that were already checked. It never changes what a function does with valid input — the
structure of a composed signature, for example, is **always** checked.

---

## 🧭 Table of Contents

* [`get_signature`](#get_signature)
* [`compose_signature`](#compose_signature)
* [`set_signature`](#set_signature)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../README.md#-operations--read-attach-and-compose-a-signature)

---

### `get_signature`

Reads the `inspect.Signature` of a callable — `inspect.signature` with a **readable failure**.

**Parameters:**
* `function` (*Callable*): A function, method, class or other callable.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`.

**Returns:** the signature of `function`.

**Raises:**
* `ParamError` (`SIGNATURE_OPERATIONS_INTROSPECTION_ERROR`): the callable has no readable signature (also a `ValueError`), the object is not supported (also a `TypeError`), or an annotation names something that is not defined (also a `NameError`; since Python 3.14 annotations are evaluated lazily, so the missing name shows up here).
* `ValidationError`: `function` is not callable.

**Example usage:**

```python
from simplibs.signature import get_signature

def src(a, b=1, *args, k, **kwargs) -> str: ...

class Point:
    def __init__(self, x, y=0): ...

get_signature(src)                    # -> (a, b=1, *args, k, **kwargs) -> str
get_signature(Point)                  # -> (x, y=0)                        a class: the signature of its constructor
get_signature(Point(1).__init__)      # -> (x, y=0)                        a bound method: without self
```

**Why it exists.** `inspect.signature` raises a bare `ValueError` for built-ins such as `len` and a bare
`TypeError` for objects that are not callables. Neither says which argument was wrong. This wrapper turns them into
a card that names the object and suggests a way out; the original type stays in the card's MRO, so
`except ValueError` keeps working.

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call
def get_signature(
    function: Callable,
    *,
    _validate_call: bool = True
) -> inspect.Signature:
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
```

</details>

[▲ Back to top](#-table-of-contents)

---

### `compose_signature`

Builds an `inspect.Signature` from parameters and a return annotation — **the one place** where every
operation of the library ends in a signature.

**Parameters:**
* `parameters` (*Iterable[inspect.Parameter]*): The parameters, in the order they are to appear. Any iterable, also a generator.
* `return_annotation` (*Any*, default `inspect.Signature.empty`): The return annotation. `None` is a real annotation.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`.

**Returns:** the new `inspect.Signature`.

**Raises:**
* `ParamError` (`SIGNATURE_OPERATIONS_COMPOSITION_ERROR`): the parameters do not form a valid signature (also a `ValueError`: wrong order, duplicate name, a second `*args` or `**kwargs`), an item is not a parameter (also an `AttributeError`), or the input is not an iterable (also a `TypeError`).

**Example usage:**

```python
import inspect
from simplibs.signature import compose_signature

P = inspect.Parameter

compose_signature([P("a", P.POSITIONAL_OR_KEYWORD), P("b", P.POSITIONAL_OR_KEYWORD, default=1)], int)   # -> (a, b=1) -> int
compose_signature([])                                                                                    # -> ()
compose_signature(P(n, P.KEYWORD_ONLY) for n in "xy")                                                    # -> (*, x, y)      a generator is fine

compose_signature([P("a", P.POSITIONAL_OR_KEYWORD, default=1), P("b", P.POSITIONAL_OR_KEYWORD)])
                                                  # raises: SIGNATURE_OPERATIONS_COMPOSITION_ERROR — non-default argument follows default argument
```

**Why it is always validated.** Skipping the checks would need `inspect.Signature(...,
__validate_parameters__=False)`, an undocumented CPython argument. It would save a loop over a handful of
parameters and cost a lot: a duplicate name would be merged silently and the error branches would never run.
`_validate_call` therefore only controls `@validate_call`; the structure is checked every time.

**Why the parameters are read once.** `parameters` may be a generator. The first pass would empty it, and the
error would then show an empty collection instead of the parameters that failed. They are read into a tuple first
and that tuple serves both the signature and the message. `@validate_call(materialize_iterators=True)` already
turns a generator into a tuple before the function starts; the explicit `tuple(...)` keeps the function correct
with `_validate_call=False`, where nothing is converted.

**One `*args`, one `**kwargs`.** Before Python 3.14 `inspect.Signature` accepts `(*a, *b)` although Python does not
(`def f(*a, *b)` is a `SyntaxError`). A second variadic of one kind is therefore refused here, with the same card as
any other invalid structure; 3.14 refuses it itself and the card is the same. The
[collector](README_PARAMETERCOLLECTOR.md#one-args-one-kwargs) keeps it out earlier, so this is the net
for parameters assembled by hand.

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call(materialize_iterators=True)
def compose_signature(
    parameters: Iterable[inspect.Parameter],
    return_annotation: Any = inspect.Signature.empty,
    *,
    _validate_call: bool = True,
) -> inspect.Signature:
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
```

</details>

[▲ Back to top](#-table-of-contents)

---

### `set_signature`

Attaches a signature to a function through `__signature__` — the only function here that **changes the object
it is given**.

**Parameters:**
* `function` (*Callable*): The function to change.
* `signature` (*inspect.Signature*): The signature to attach.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`.

**Returns:** the **same** `function`, now reporting `signature` to `inspect`.

**Raises:**
* `ParamError` (`SIGNATURE_OPERATIONS_ATTACH_ERROR`): the object does not accept a new attribute, as a bound method, a built-in function or a built-in type does not (also an `AttributeError` or a `TypeError`).

**Example usage:**

```python
import inspect
from simplibs.signature import set_signature

function = lambda: None
set_signature(function, inspect.Signature([inspect.Parameter("only", inspect.Parameter.KEYWORD_ONLY)]))

str(inspect.signature(function))     # -> '(*, only)'
function()                           # still works — only what inspect reports has changed

set_signature(len, inspect.Signature())              # raises: SIGNATURE_OPERATIONS_ATTACH_ERROR — the object does not allow `__signature__` to be set
```

For an object that refuses the attribute use [`signature_set`](README_DECORATORS.md#signature_set) or
[`apply_signature_to_wraps`](README_DECORATORS.md#apply_signature_to_wraps): they attach the signature to a
wrapper instead.

**Why it exists beside the decorators.** `inspect.signature` looks at `__signature__` first, so assigning it changes
what tools, editors and documentation generators see while the code stays as it is. Where a *separate* callable is
wanted, use [`signature_set`](README_DECORATORS.md#signature_set), which wraps instead.

**Not checked further.** The signature is not compared with what the function really accepts. That is the caller's
responsibility; this function only attaches.

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call
def set_signature(
    function: Callable,
    signature: inspect.Signature,
    *,
    _validate_call: bool = True
) -> Callable:
    # 1. Assign signature to function (`Callable` has no `__signature__` for a type checker)
    try:
        cast(Any, function).__signature__ = signature

    # 2. An object that refuses the attribute
    except (AttributeError, TypeError) as e:
        raise_signature_attach_error(function, e)

    # 3. Return the modified function
    return function
```

</details>

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

Every error is a structured [`ParamError`](https://pypi.org/project/simplibs-exception/) card; the name starts with `SIGNATURE_`. Every card is also a `SimplibsSignatureError`, so `except SimplibsSignatureError` catches them all. An argument of the wrong type is a `ValidationError` from `@validate_call`: it has no `SIGNATURE_` name, but it is a `SimplibsSignatureError` too.

| Error name | Card | Wraps | Raised by | When |
|---|---|---|---|---|
| `SIGNATURE_OPERATIONS_INTROSPECTION_ERROR` | `ParamError` | `ValueError`, `TypeError`, `NameError` | `get_signature` | `inspect.signature` cannot read the object, or an annotation names something undefined (Python 3.14). |
| `SIGNATURE_OPERATIONS_COMPOSITION_ERROR` | `ParamError` | `ValueError`, `AttributeError`, `TypeError` | `compose_signature` | The parameters do not form a signature (wrong order, a duplicate name, a second `*args` / `**kwargs`), an item is not a parameter, or the input is not an iterable. |
| `SIGNATURE_OPERATIONS_ATTACH_ERROR` | `ParamError` | `AttributeError`, `TypeError` | `set_signature` | The object refuses a new `__signature__` attribute (a bound method, a built-in). |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-operations--read-attach-and-compose-a-signature)
