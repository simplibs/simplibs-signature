# 🩹 `signature/modifiers` — Change a Signature You Already Have

Three functions that take an `inspect.Signature` and return a **changed copy**: add parameters, delete parameters, replace the
return annotation. The original is never touched.

```python
import inspect
from simplibs.signature import add_params_to_signature, create_keyword_parameter

def original(a: int, b: str = "x", *args, **kwargs) -> bool: ...

sig = inspect.signature(original)
new = add_params_to_signature(sig, [create_keyword_parameter("dry_run", annotation=bool, default=False)])

str(new)     # -> "(a: int, b: str = 'x', *args, dry_run: bool = False, **kwargs) -> bool"
str(sig)     # -> "(a: int, b: str = 'x', *args, **kwargs) -> bool"       the original is as it was
```

Every modifier returns a new `inspect.Signature`; none of them changes its input.

## A note on `_validate_call`

Every public function here has a reserved keyword-only `_validate_call`, the switch of `@validate_call`:
`False` skips the validation of the **arguments** of that call. It exists for the library's own inner calls,
which trust values that were already checked. It never changes what a function does with valid input — the
structure of a composed signature, for example, is **always** checked.

---

## 🧭 Table of Contents

* [`add_params_to_signature`](#add_params_to_signature)
* [`delete_params_from_signature`](#delete_params_from_signature)
* [`replace_return_annotation_in_signature`](#replace_return_annotation_in_signature)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../README.md#-modifiers--change-a-signature-you-already-have)

---

### `add_params_to_signature`

Creates a new signature by **adding parameters** to an existing one; the result is always in a valid order,
whatever the order of the input.

**Parameters:**
* `signature` (*inspect.Signature*): The signature to start from.
* `params_to_add` (*Iterable[inspect.Parameter]*): The parameters to add. Any iterable, also a generator.
* `accept_double` (*bool*, keyword-only, default `True`): If `False`, a collision raises.
* `replace_double` (*bool*, keyword-only, default `True`): The later parameter — here a new one — wins a collision.
* `flat_to_kwargs` (*bool*, keyword-only, default `False`): Flat mode: everything keyword-only.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`.

**Returns:** a new `inspect.Signature` with the merged parameters; the return annotation is kept.

**Raises:**
* `ParamError` (`SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR`): a collision with `accept_double=False`.
* `ParamError` (`SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR`): a positional order Python forbids (a safety net: the collector normally prevents it).
* `ParamError` (`SIGNATURE_MODIFIERS_STRUCTURE_ERROR`): the result is a structure `inspect` refuses (a safety net).
* `ParamError` (`SIGNATURE_MODIFIERS_TYPE_ERROR`): an item is not an `inspect.Parameter` (a safety net).
* `ValidationError`: an argument has the wrong type.

**Example usage:**

```python
import inspect
from simplibs.signature import add_params_to_signature, create_keyword_parameter, create_positional_parameter

def src(a, b=1, *args, k, **kwargs) -> str: ...
sig = inspect.signature(src)

add_params_to_signature(sig, [create_keyword_parameter("extra", default=2)])
                                                   # -> (a, b=1, *args, k, extra=2, **kwargs) -> str       added in its place
add_params_to_signature(sig, [create_positional_parameter("b", default=99)])
                                                   # -> (a, b=99, *args, k, **kwargs) -> str               the new b replaced the old
add_params_to_signature(sig, [create_positional_parameter("b", default=99)], replace_double=False)
                                                   # -> (a, b=1, *args, k, **kwargs) -> str                the old b stays
add_params_to_signature(sig, [create_keyword_parameter("extra")], flat_to_kwargs=True)
                                                   # -> (*, a, b=1, k, extra, **kwargs) -> str
```

**Why only three options.** `include_variadic` and `include_binding` are not offered: the signature is taken as
it is, and nothing is meant to disappear from it.

**Why the new parameters are read once.** `params_to_add` may be a generator. It is read into a tuple first, so the
collector and the error message see the same parameters. `@validate_call(materialize_iterators=True)` already
turns a generator into a tuple before the function starts; the explicit `tuple(...)` keeps the function correct
with `_validate_call=False`, where nothing is converted.

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call(materialize_iterators=True)
def add_params_to_signature(
    signature: inspect.Signature,
    params_to_add: Iterable[inspect.Parameter],
    *,
    accept_double: bool = True,
    replace_double: bool = True,
    flat_to_kwargs: bool = False,
    _validate_call: bool = True
) -> inspect.Signature:
    # 1. Read the new parameters once: a generator would be empty for the error message
    params_to_add = tuple(params_to_add)

    # 2. Initialize collector with duplicate handling rules
    param_collector = ParameterCollector(
        accept_double=accept_double,
        replace_double=replace_double,
        flat_to_kwargs=flat_to_kwargs,
        _validate_call=False,  # Parameters already validated or trusted
    )

    # 3. Load existing signature parameters into the collector
    param_collector.add_params(
        params=signature.parameters.values(),
        _validate_call=False
    )

    # 4. Add new parameters to the collector
    param_collector.add_params(
        params=params_to_add,
        _validate_call=False
    )

    # 5. Get ordered parameters
    ordered_params = param_collector.get_ordered_params()

    # 6. Construct the new signature from ordered parameters
    try:
        return signature.replace(
            parameters=ordered_params
        )

    # 7. Handle structural issues
    except ValueError as e:
        raise_signature_structure_value_error(params_to_add, e)

    # 8. Handle type mismatches during replacement
    except TypeError as e:
        raise_signature_type_error(ordered_params, e)
```

The existing parameters go into the collector first and the new ones second — which is why a new parameter wins a
collision by default. The two `except` branches stay for the cases nobody foresaw: the collector already refuses
duplicates and a wrong order, so `inspect` rarely has anything left to object to.

</details>

[▲ Back to top](#-table-of-contents)

---

### `delete_params_from_signature`

Creates a new signature **without the named parameters**.

**Parameters:**
* `signature` (*inspect.Signature*): The signature to start from.
* `excluded_names` (*str | Iterable[str]*): The names of the parameters to remove. Any iterable, also a generator; one string is one name. Names that are not in the signature are ignored.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`.

**Returns:** a new `inspect.Signature` without the excluded parameters; the return annotation is kept.

**Example usage:**

```python
import inspect
from simplibs.signature import delete_params_from_signature

sig = inspect.signature(src)       # (a, b=1, *args, k, **kwargs) -> str

delete_params_from_signature(sig, ["a", "kwargs", "missing"])     # -> (b=1, *args, k) -> str      "missing" is simply ignored
delete_params_from_signature(sig, ["args", "kwargs"])             # -> (a, b=1, *, k) -> str       variadics go by name here
delete_params_from_signature(sig, (n for n in ["a"]))             # -> (b=1, *args, k, **kwargs) -> str
delete_params_from_signature(sig, "b")                            # -> (a, *args, k, **kwargs) -> str     one string is one name
delete_params_from_signature(sig, ())                             # -> (a, b=1, *args, k, **kwargs) -> str      the same signature: nothing is reordered
```

**Why unknown names are fine.** Excluding a name that is not there does nothing: a delete that has nothing to
delete is already in the state the caller asked for.

**Why no order error is possible.** Removing a parameter can never break the order, so the result is valid
whatever is removed.

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call(materialize_iterators=True)
def delete_params_from_signature(
    signature: inspect.Signature,
    excluded_names: str | Iterable[str],
    *,
    _validate_call: bool = True
) -> inspect.Signature:
    # 1. Initialize collector with exclusion rules
    collector = ParameterCollector(
        excluded_names=excluded_names,
        _validate_call=False,
    )

    # 2. Load signature parameters into the collector
    collector.add_params(
        params=signature.parameters.values(),
        _validate_call=False
    )

    # 3. Retrieve the filtered and ordered parameters
    new_params = collector.get_ordered_params()

    # 4. Construct and return the new signature
    return signature.replace(
        parameters=new_params
    )
```

Deleting is "load the signature into a collector that already excludes these names".

</details>

[▲ Back to top](#-table-of-contents)

---

### `replace_return_annotation_in_signature`

Creates a new signature with **another return annotation** — the counterpart of the two functions above for the
one part of a signature that is not a parameter.

**Parameters:**
* `signature` (*inspect.Signature*): The signature to start from.
* `new_return_annotation` (*Any*): The new annotation: a type, a string, `None`, or `inspect.Signature.empty` to remove it.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`.

**Returns:** a new `inspect.Signature` with the same parameters.

**Example usage:**

```python
import inspect
from simplibs.signature import replace_return_annotation_in_signature

sig = inspect.signature(src)       # (a, b=1, *args, k, **kwargs) -> str

replace_return_annotation_in_signature(sig, int)                        # -> (a, b=1, *args, k, **kwargs) -> int
replace_return_annotation_in_signature(sig, None)                       # -> (a, b=1, *args, k, **kwargs) -> None      None is a real annotation
replace_return_annotation_in_signature(sig, inspect.Signature.empty)    # -> (a, b=1, *args, k, **kwargs)              removed
```

**Why it is not interpreted.** The value is used as it is. `None` means "returns nothing";
`inspect.Signature.empty` is the way to say "no annotation".

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call
def replace_return_annotation_in_signature(
    signature: inspect.Signature,
    new_return_annotation: Any,
    *,
    _validate_call: bool = True
) -> inspect.Signature:
    # 1. Same parameters, new return annotation
    return signature.replace(
        return_annotation=new_return_annotation
    )
```

</details>

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

Every error is a structured [`ParamError`](https://pypi.org/project/simplibs-exception/) card; the name starts with `SIGNATURE_`. Every card is also a `SimplibsSignatureError`, so `except SimplibsSignatureError` catches them all. An argument of the wrong type is a `ValidationError` from `@validate_call`: it has no `SIGNATURE_` name, but it is a `SimplibsSignatureError` too.

| Error name | Card | Wraps | Raised by | When |
|---|---|---|---|---|
| `SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR` | `ParamError` | `ValueError` | `add_params_to_signature` | A name — or a second `*args` / `**kwargs` — collides and `accept_double=False`. |
| `SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR` | `ParamError` | `SyntaxError` | `add_params_to_signature` | A required positional parameter would follow an optional one, or an optional positional-only one would precede a required ordinary one. |
| `SIGNATURE_MODIFIERS_STRUCTURE_ERROR` | `ParamError` | `ValueError` | `add_params_to_signature` | The result is a structure `inspect` refuses (a safety net: the collector normally prevents it). |
| `SIGNATURE_MODIFIERS_TYPE_ERROR` | `ParamError` | `TypeError` | `add_params_to_signature` | An item is not an `inspect.Parameter` (a safety net). |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-modifiers--change-a-signature-you-already-have)
