# 🧺 `signature/collector` — One Valid, Ordered Set of Parameters

The `collector` package holds `ParameterCollector`: the class that takes parameters from any number of places
and ends with **one set that is a valid signature body**. Every builder of the library —
[`create_signature`](README_ORCHESTRATORS.md#create_signature),
[`copy_signature`](README_ORCHESTRATORS.md#copy_signature), the
[modifiers](README_MODIFIERS.md) and, through them, the
[decorators](README_DECORATORS.md) — does the same chore: take parameters from several sources, drop
some, settle name collisions and end with an order Python accepts. The collector is that chore, in one place,
and it is public, so you can use it directly when the builders are not enough.

```python
import inspect
from simplibs.signature import ParameterCollector

P = inspect.Parameter

collector = ParameterCollector()
for param in (P("kw", P.VAR_KEYWORD), P("k", P.KEYWORD_ONLY), P("req", P.POSITIONAL_OR_KEYWORD),
              P("a", P.VAR_POSITIONAL), P("p", P.POSITIONAL_ONLY), P("opt", P.POSITIONAL_OR_KEYWORD, default=1)):
    collector.add_param(param)

[p.name for p in collector.get_ordered_params()]     # -> ['p', 'req', 'opt', 'a', 'k', 'kw']
```

You added them in a scrambled order; you got them back in the order Python requires. That is the whole idea.

## The four jobs

| Job                  | What the collector does                                                                           |
|----------------------|---------------------------------------------------------------------------------------------------|
| **Exclude**          | Leaves out the names you list, `self` / `cls` on request, and every `*args` / `**kwargs` on request. |
| **Settle collisions**| A name that is already there — or a second `*args` / `**kwargs` — is refused, replaced or ignored, as you chose. |
| **Keep the order**   | Stores each parameter by kind and (for the positional kinds) by "has a default"; reads them back in the order Python requires. |
| **Flatten**          | In flat mode, turns everything into one keyword-only API.                                          |

## A note on the order

Inside the collector every kind has **two lists**: parameters **without** a default and parameters **with** one.
`get_ordered_params` reads the kinds in the order Python requires, and inside each positional kind the required list first.
Keyword-only parameters use **one** list and keep the order they arrived in — Python lets them stand in any order, and
a copy of a signature should look like the original:

| # | Kind                    | Written as      |
|---|-------------------------|-----------------|
| 1 | `POSITIONAL_ONLY`       | before the `/`  |
| 2 | `POSITIONAL_OR_KEYWORD` | an ordinary `x` |
| 3 | `VAR_POSITIONAL`        | `*args`         |
| 4 | `KEYWORD_ONLY`          | after the `*`   |
| 5 | `VAR_KEYWORD`           | `**kwargs`      |

Because the order comes from the storage and not from the order of insertion, sources can be loaded in any
order — with **one exception**. A *required* positional parameter that arrives after an *optional* one
(`def f(a=1, b)`) cannot be put anywhere valid: moving it would change the meaning of a call. The collector
refuses it with an `SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR` card. The same card refuses the mirror image: an *optional
positional-only* parameter that arrives after a *required ordinary* one, because sorted by kind it would stand in
front of it (`def f(a=1, /, b)`). Keyword-only parameters have no such rule. A refusal happens **before** anything
is changed, so the collector can be used again afterwards.

```python
collector = ParameterCollector()
collector.add_param(P("kw", P.KEYWORD_ONLY, default=1))
collector.add_param(P("req", P.KEYWORD_ONLY))
[p.name for p in collector.get_ordered_params()]     # -> ['kw', 'req']        keyword-only: the order they came in

collector = ParameterCollector()
collector.add_param(P("a", P.POSITIONAL_OR_KEYWORD, default=1))
collector.add_param(P("b", P.POSITIONAL_OR_KEYWORD))    # raises: SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR — 'b' cannot follow parameters with defaults
```

## A note on collisions

A **collision** is a parameter that meets one with the same name — or a second `*args`, or a second
`**kwargs`, whatever it is called. What happens is decided by two options:

| `accept_double` | `replace_double` | The result                                                           |
|-----------------|------------------|----------------------------------------------------------------------|
| `False`         | *(ignored)*      | a `SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR` card                                    |
| `True` (default)| `True` (default) | the **later** parameter replaces the stored one                       |
| `True`          | `False`          | the **earlier** parameter stays; the new one is dropped               |

```python
collector = ParameterCollector()
collector.add_params([P("x", P.POSITIONAL_OR_KEYWORD, default=1), P("x", P.POSITIONAL_OR_KEYWORD, default=2)])
[(p.name, p.default) for p in collector.get_ordered_params()]     # -> [('x', 2)]

collector = ParameterCollector(replace_double=False)
collector.add_params([P("x", P.POSITIONAL_OR_KEYWORD, default=1), P("x", P.POSITIONAL_OR_KEYWORD, default=2)])
[(p.name, p.default) for p in collector.get_ordered_params()]     # -> [('x', 1)]
```

A replacement of the **same kind and tier** (required for required, optional for optional) takes the **place** of
the stored parameter. That is what makes the everyday change possible — giving a parameter an annotation or another
default without moving it:

```python
collector = ParameterCollector()
collector.add_params([P("a", P.POSITIONAL_OR_KEYWORD), P("b", P.POSITIONAL_OR_KEYWORD, default=2)])
collector.add_param(P("a", P.POSITIONAL_OR_KEYWORD, annotation=int))
[str(p) for p in collector.get_ordered_params()]     # -> ['a: int', 'b=2']
```

A replacement may also change the kind or the default status: the stored parameter is then removed and the new one
is stored where *it* belongs, after the order check. That check is conservative: `(a=1, b=2)` with a *required* `a`
is refused although `(a, b=2)` would be valid, because the collector knows the tiers, not the positions.

### One `*args`, one `**kwargs`

`inspect.Signature` accepts `(*a, *b)` and `(**x, **y)` without complaint, so nothing downstream would catch
them. The collector treats the variadic of each kind as **one slot**, and the table above applies to it as
well:

```python
collector = ParameterCollector()
collector.add_params([P("a", P.VAR_POSITIONAL), P("b", P.VAR_POSITIONAL)])
[p.name for p in collector.get_ordered_params()]     # -> ['b']                  the later *b replaced *a

collector = ParameterCollector(accept_double=False)
collector.add_param(P("a", P.VAR_POSITIONAL))
collector.add_param(P("b", P.VAR_POSITIONAL))        # raises: SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR — 'b' collides with the already defined variadic positional parameter 'a'
```

`*args` and `**kwargs` never collide with each other: they are different kinds.

## A note on exclusion

Two options leave things out, and they work in **different** ways on purpose.

| Option                  | Leaves out …                                  | Recognised by          |
|-------------------------|-----------------------------------------------|------------------------|
| `excluded_names`        | the names you list                            | **name**               |
| `include_binding=False` | `self` and `cls`                              | **name** (a convention) |
| `include_variadic=False`| every `*args` and `**kwargs`                  | **kind**               |

`self` and `cls` are ordinary parameters — nothing but the convention marks them — so they can only be found
by name. Variadics have a kind of their own, so they are found by it: `*a` and `**options` go as well as
`*args` and `**kwargs`, and a regular parameter that merely *happens* to be called `args` stays.

```python
collector = ParameterCollector(include_variadic=False)
collector.add_params([P("x", P.POSITIONAL_OR_KEYWORD), P("a", P.VAR_POSITIONAL), P("options", P.VAR_KEYWORD)])
[p.name for p in collector.get_ordered_params()]     # -> ['x']
```

An excluded parameter leaves **no trace**: it takes part in no collision, no order check and, in flat mode,
no renaming.

## A note on flat mode

`flat_to_kwargs=True` is for merging unrelated signatures. Clashes of kinds and defaults disappear because
every regular parameter becomes **keyword-only**: those may follow each other in any order, with or without
defaults.

| Kind              | Result in flat mode                                    |
|-------------------|--------------------------------------------------------|
| `VAR_POSITIONAL`  | **dropped** — a keyword-only API has no place for it   |
| `VAR_KEYWORD`     | all merge into one `**kwargs` (the `KWARGS` constant)  |
| everything else   | stored as `KEYWORD_ONLY`, in the order they arrived    |

```python
collector = ParameterCollector(flat_to_kwargs=True)
collector.add_params([P("p", P.POSITIONAL_ONLY), P("x", P.POSITIONAL_OR_KEYWORD, default=1),
                      P("a", P.VAR_POSITIONAL), P("options", P.VAR_KEYWORD)])
str(inspect.Signature(collector.get_ordered_params()))     # -> '(*, p, x=1, **kwargs)'
```

**Smart renaming.** Flat mode exists to merge *without losing anything*, so with `replace_double=False`
the collision rule is different from the normal mode: **both** parameters are kept and the later one is
renamed to `name_1`, `name_2`, … until the name is free.

```python
collector = ParameterCollector(flat_to_kwargs=True, replace_double=False)
collector.add_params([P("x", P.POSITIONAL_OR_KEYWORD), P("x", P.POSITIONAL_OR_KEYWORD), P("x", P.POSITIONAL_OR_KEYWORD)])
[p.name for p in collector.get_ordered_params()]     # -> ['x', 'x_1', 'x_2']
```

Two `**kwargs` are folded into one — whatever they are called — and, as everywhere, `accept_double=False` turns the
second one into a `SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR` (the option means the same in every mode).

**An ordinary parameter called `kwargs`.** The folded `**kwargs` is called `kwargs`. If an ordinary parameter has that
name too, the folded one steps aside and takes the next free name (`kwargs_1`, …), whichever of the two came first —
nobody calls a `**` by its name, but callers do pass `kwargs=...` to the ordinary parameter:

```python
collector = ParameterCollector(flat_to_kwargs=True)
collector.add_params([P("options", P.VAR_KEYWORD), P("kwargs", P.POSITIONAL_OR_KEYWORD)])
str(inspect.Signature(collector.get_ordered_params()))     # -> '(*, kwargs, **kwargs_1)'
```

With `replace_double=True` a replacing parameter takes the place of the one it replaces, in flat mode too.

---

## 🧭 Table of Contents

* [`ParameterCollector`](#parametercollector)
* [`add_param`](#add_param)
* [`add_params`](#add_params)
* [`get_ordered_params`](#get_ordered_params)
* [Errors of this package](#errors-of-this-package)

[⬅️ Back to main README](../README.md#-collector--one-valid-ordered-set-of-parameters)

---

### `ParameterCollector`

Creates a collector with its **exclusion, collision and mode rules**. The rules are fixed for the life of the
collector; parameters are added afterwards.

**Parameters:**
* `excluded_names` (*str | Iterable[str]*, keyword-only, default `()`): Names to leave out. Any iterable: list, set, tuple, generator; one string is one name.
* `accept_double` (*bool*, keyword-only, default `True`): If `False`, a collision raises. If `True`, `replace_double` decides.
* `replace_double` (*bool*, keyword-only, default `True`): `True`: the later parameter replaces the earlier one. `False`: the earlier one stays (flat mode: both are kept, the later one renamed).
* `include_variadic` (*bool*, keyword-only, default `True`): If `False`, every `*args` and `**kwargs` is left out, by kind.
* `include_binding` (*bool*, keyword-only, default `True`): If `False`, parameters named `self` and `cls` are left out.
* `flat_to_kwargs` (*bool*, keyword-only, default `False`): Flat mode: everything keyword-only.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`.

**Returns:** the collector, empty.

**Raises:**
* `ValidationError`: an argument has the wrong type.

**Example usage:**

```python
from simplibs.signature import ParameterCollector

ParameterCollector()                                              # keep everything, the later parameter wins
ParameterCollector(excluded_names=["secret"], include_binding=False)
ParameterCollector(accept_double=False)                           # strict: a collision is an error
ParameterCollector(flat_to_kwargs=True, include_variadic=False)   # merge into plain keyword-only parameters

collector = ParameterCollector(excluded_names=["secret"], include_binding=False)
collector.add_params([P("self", P.POSITIONAL_OR_KEYWORD), P("x", P.POSITIONAL_OR_KEYWORD), P("secret", P.KEYWORD_ONLY)])
[p.name for p in collector.get_ordered_params()]                  # -> ['x']
```

**Why two lists per kind.** The storage is `kind → (without default | with default) → list`. A parameter is
filed once, when it arrives, and the order falls out of reading the storage back — nothing is sorted, and a
parameter is found again by name in constant time through an index (`name → (kind, tier)`).

**Why the behaviour is not in the class.** The rules live in plain functions (`add_param` and its parts, in the
`_methods` sub-package); the class only holds the state and hands it over. That keeps every rule testable
without building a collector.

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call(materialize_iterators=True)
def __init__(
    self,
    *,
    excluded_names: str | Iterable[str] = (),
    accept_double: bool = True,
    replace_double: bool = True,
    include_variadic: bool = True,
    include_binding: bool = True,
    flat_to_kwargs: bool = False,
    _validate_call: bool = True
) -> None:
    # 1. Build excluded names set (variadics are excluded by kind, not by name)
    self._excluded_names = set(names_to_tuple(excluded_names))
    if not include_binding:
        self._excluded_names.update(BINDING_NAMES)

    # 2. Store configuration
    self._include_variadic = include_variadic
    self._accept_double = accept_double
    self._replace_double = replace_double
    self._flat_to_kwargs = flat_to_kwargs

    # 3. Initialize name tracking (maps name to its location for O(1) replacement)
    self._seen_names = {}

    # 4. Initialize tiered storage map using constants
    self._params_map = {
        kind: {WITHOUT_DEFAULT: [], CONTAIN_DEFAULT: []}
        for kind in (
            POSITIONAL_ONLY,
            POSITIONAL_OR_KEYWORD,
            VAR_POSITIONAL,
            KEYWORD_ONLY,
            VAR_KEYWORD
        )
    }
```

`excluded_names` is read into a `set` once. `include_variadic` is **not** folded into it — variadics are not
excluded by name — it is stored and checked by kind for every parameter.

</details>

[▲ Back to top](#-table-of-contents)

---

### `add_param`

Adds **one parameter**, subject to the exclusion, collision and order rules.

**Parameters:**
* `param` (*inspect.Parameter*): The parameter to add.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`.

**Returns:** `None`.

**Raises:**
* `ParamError` (`SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR`): a collision with `accept_double=False`.
* `ParamError` (`SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR`): a positional order Python forbids.
* `ParamError` (`SIGNATURE_COLLECTOR_INVALID_PARAMETER_KIND_ERROR`): a kind the storage has no slot for.
* `ValidationError`: `param` is not an `inspect.Parameter`.

**Example usage:**

```python
collector = ParameterCollector(accept_double=False)
collector.add_param(P("x", P.POSITIONAL_OR_KEYWORD))             # stored
collector.add_param(P("x", P.KEYWORD_ONLY))                      # raises: SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR — 'x' is already defined in this signature
collector.add_param("x")                                         # raises ValidationError — not a Parameter
```

**The order of the decisions.** For every parameter, in this order:

1. A name you excluded, and `self` / `cls` if asked, is dropped.
2. A variadic is dropped if `include_variadic=False`.
3. In flat mode, the flat rules take over.
4. A kind the storage has no slot for is refused.
5. A collision (same name, or a second variadic of a kind) is refused, or settled for the old or the new one.
6. The tier is picked (keyword-only parameters have one tier).
7. A replacement of the same kind and tier takes the old place, and nothing else is checked.
8. A positional order Python forbids is refused.
9. The replaced parameters are removed, the new one is filed under its kind and tier, and its name is indexed.

Exclusion comes first so that an excluded parameter leaves no trace — no collision, no order check.

<details>
<summary>🔍 Under the hood</summary>

```python
def add_param(
    param: inspect.Parameter,
    excluded_names: set[str],
    include_variadic: bool,
    flat_to_kwargs: bool,
    accept_double: bool,
    replace_double: bool,
    seen_names: dict[str, tuple[inspect._ParameterKind, str]],
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]]
) -> None:
    # 1. Exclusion by name (the caller's names, `self` and `cls`)
    if param.name in excluded_names:
        return

    # 2. Exclusion by kind: a variadic is recognised by what it is, not by its name
    if not include_variadic and param.kind in (VAR_POSITIONAL, VAR_KEYWORD):
        return

    # 3. Flat mode has its own storage rules
    if flat_to_kwargs:
        _flat_params_to_kwargs(
            param=param,
            params_map=params_map,
            seen_names=seen_names,
            accept_double=accept_double,
            replace_double=replace_double
        )
        return

    # 4. A kind the storage map does not know, refused before anything changes
    try:
        tiers = params_map[param.kind]
    except KeyError as e:
        raise_invalid_parameter_kind_error(param, e)

    # 5. Collision: the same name, or a second variadic of a kind already stored
    colliding_names = _find_colliding_names(param, seen_names, params_map)
    if colliding_names:

        # 5.1 Strict: a collision is an error
        if not accept_double:
            raise_duplicate_parameter_error(param, colliding_names[0])

        # 5.2 The original stays, the new parameter is dropped
        if not replace_double:
            return

    # 6. Pick the tier: with or without a default. Keyword-only parameters have
    #    one tier, so they keep the order in which they arrived
    inner_key = (
        CONTAIN_DEFAULT
        if param.kind is KEYWORD_ONLY or param.default is not EMPTY
        else WITHOUT_DEFAULT
    )

    # 7. Same kind and tier as the one it replaces: take its place, nothing to check
    if (
        len(colliding_names) == 1
        and seen_names[colliding_names[0]] == (param.kind, inner_key)
    ):
        _replace_param(colliding_names[0], param, seen_names, params_map)
        return

    # 8. A positional parameter may not break Python's order rule. The parameters
    #    about to be replaced are judged as gone, and nothing has changed yet
    _positional_empty_order_check(param, params_map, ignored_names=colliding_names)

    # 9. The checks are passed: the replaced parameters go, the new one is stored
    for name in colliding_names:
        _remove_param(name, seen_names, params_map)
    tiers[inner_key].append(param)

    # 10. Index the name
    seen_names[param.name] = (param.kind, inner_key)
```

The steps of the code are the decisions above. Every refusal (steps 4, 5 and 8) comes before the first change to the
storage, so a refused parameter leaves the collector exactly as it was. The rules that need a function of their own:

```python
def _find_colliding_names(
    param: inspect.Parameter,
    seen_names: dict[str, tuple[inspect._ParameterKind, str]],
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]]
) -> tuple[str, ...]:
    names: list[str] = []

    # 1. The same name is always a collision
    if param.name in seen_names:
        names.append(param.name)

    # 2. A signature holds one variadic of each kind, whatever it is called
    if param.kind in (VAR_POSITIONAL, VAR_KEYWORD):
        stored = params_map[param.kind][WITHOUT_DEFAULT]
        if stored and stored[0].name not in names:
            names.append(stored[0].name)

    # 3. Nothing in the way gives an empty tuple
    return tuple(names)
```

It returns the **stored** names, not the name of the new parameter, because for a second `*b` the stored one is `a`
and that is what has to be removed. A new `*args` can meet two parameters at once (an ordinary `args` and a stored
`*other`); both are returned, or `(*other, *args)` would be left behind.

```python
def _replace_param(
    old_name: str,
    new_param: inspect.Parameter,
    seen_names: dict[str, tuple[inspect._ParameterKind, str]],
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]]
) -> None:
    # 1. Find the tier and the position of the old parameter
    kind_key, default_key = seen_names.pop(old_name)
    tier = params_map[kind_key][default_key]
    index = next(i for i, p in enumerate(tier) if p.name == old_name)

    # 2. Replace it on the spot and index the new name
    tier[index] = new_param
    seen_names[new_param.name] = (kind_key, default_key)
```

A replacement of the same kind and tier is put **in the old place**. It keeps its position, and since it changes no
tier it cannot break the order rule, which is why `a` can be re-annotated in `def f(a, b=2)`.

```python
def _remove_param(
    name: str,
    seen_names: dict[str, tuple[inspect._ParameterKind, str]],
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]]
) -> None:
    # 1. Unknown name, nothing to remove
    if name not in seen_names:
        return

    # 2. Forget the name, and take the parameter out of its tier
    kind_key, default_key = seen_names.pop(name)
    params_map[kind_key][default_key] = [
        p for p in params_map[kind_key][default_key]
        if p.name != name
    ]
```

`_remove_param` also forgets the name, so a real parameter `a` can follow a replaced `*a` without being taken for a
duplicate. It is used when a replacement changes the tier, after the order check has passed.

```python
def _positional_empty_order_check(
    param: inspect.Parameter,
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]],
    ignored_names: tuple[str, ...] = ()
) -> None:
    def stored(kind: inspect._ParameterKind, tier: str) -> list[inspect.Parameter]:
        return [p for p in params_map[kind][tier] if p.name not in ignored_names]

    # 1. A required parameter may not follow an optional one
    if param.default is EMPTY:
        if (
            param.kind is POSITIONAL_ONLY
            and stored(POSITIONAL_ONLY, CONTAIN_DEFAULT)
        ) or (
            param.kind is POSITIONAL_OR_KEYWORD
            and (
                stored(POSITIONAL_ONLY, CONTAIN_DEFAULT)
                or stored(POSITIONAL_OR_KEYWORD, CONTAIN_DEFAULT)
            )
        ):
            raise_invalid_parameter_order_error(param)
        return

    # 2. The same rule from the other side: an optional positional-only parameter
    #    always stands before the ordinary ones, so a required one cannot be there
    if param.kind is POSITIONAL_ONLY:
        required_after = stored(POSITIONAL_OR_KEYWORD, WITHOUT_DEFAULT)
        if required_after:
            raise_invalid_parameter_order_error(param, required_after[0])
```

The check has two sides: a required parameter may not follow an optional one, and an optional positional-only
parameter may not stand in front of a required ordinary one (sorted by kind it would, giving `def f(a=1, /, b)`).
`ignored_names` are the parameters about to be replaced; they are judged as if they were already gone.

```python
def _find_free_name(
    name: str,
    taken: Container[str]
) -> str:
    # 1. The wanted name, then name_1, name_2, ...
    candidate = name
    counter = 1
    while candidate in taken:
        candidate = f"{name}_{counter}"
        counter += 1

    # 2. First free one
    return candidate
```

```python
def _flat_params_to_kwargs(
    param: inspect.Parameter,
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]],
    seen_names: dict[str, tuple[inspect._ParameterKind, str]],
    accept_double: bool,
    replace_double: bool,
) -> None:
    # 1. Variadic positional (*args) is dropped as it has no place in a flat signature.
    if param.kind is VAR_POSITIONAL:
        return

    # 2. Variadic keyword (**kwargs) is unified into a single clean placeholder.
    placeholders = params_map[VAR_KEYWORD][WITHOUT_DEFAULT]
    if param.kind is VAR_KEYWORD:

        # 2.1 A second one: folded into the first, or refused in strict mode
        if placeholders:
            if not accept_double:
                raise_duplicate_parameter_error(param, placeholders[0].name)
            return

        # 2.2 The first one: `**kwargs`, or the next free name if an ordinary
        #     parameter already uses `kwargs`
        name = _find_free_name(KWARGS.name, seen_names)
        placeholders.append(KWARGS if name == KWARGS.name else KWARGS.replace(name=name))
        seen_names[name] = (VAR_KEYWORD, WITHOUT_DEFAULT)
        return

    # 3. Transform regular parameters to KEYWORD_ONLY
    param = param.replace(kind=KEYWORD_ONLY)

    # 4. The folded `**kwargs` steps aside for an ordinary parameter of its name:
    #    nobody calls a `**` by name, but callers do use `kwargs=...`
    if placeholders and placeholders[0].name == param.name:
        stored_name = placeholders[0].name
        free_name = _find_free_name(stored_name, seen_names)
        _replace_param(stored_name, placeholders[0].replace(name=free_name), seen_names, params_map)

    # 5. Handle Name Collisions and Replacement Strategy
    if param.name in seen_names:

        # 5.1 Strict Duplicate Check
        if not accept_double:
            raise_duplicate_parameter_error(param)

        # 5.2 Replacement Strategy: the new parameter takes the stored one's place
        if replace_double:
            _replace_param(param.name, param, seen_names, params_map)
            return

        # 5.3 Replacement Strategy: Keep & Rename (Smart Renaming)
        param = param.replace(name=_find_free_name(param.name, seen_names))

    # 6. Routing to Internal Storage
    params_map[KEYWORD_ONLY][CONTAIN_DEFAULT].append(param)

    # 7. Index Mapping Update
    seen_names[param.name] = (KEYWORD_ONLY, CONTAIN_DEFAULT)
```

</details>

[▲ Back to top](#-table-of-contents)

---

### `add_params`

Adds **several parameters**, one after another, in the order given. Each is treated exactly as `add_param`
would treat it.

**Parameters:**
* `params` (*Iterable[inspect.Parameter]*): The parameters to add. Any iterable, also a generator.
* `_validate_call` (*bool*, keyword-only, default `True`): Reserved switch of `@validate_call`.

**Returns:** `None`.

**Raises:**
* The same as [`add_param`](#add_param), for the first parameter that is refused.

**Example usage:**

```python
collector = ParameterCollector()
collector.add_params(inspect.signature(original).parameters.values())     # all parameters of a function
collector.add_params(P(name, P.KEYWORD_ONLY) for name in ("x", "y"))      # a generator is fine
```

**Why the order still matters a little.** The result is always in the valid order, but *who wins a collision*
depends on which parameter arrives later — so the order you give is the priority.

<details>
<summary>🔍 Under the hood</summary>

```python
@validate_call(materialize_iterators=True)
def add_params(
    self,
    params: Iterable[inspect.Parameter],
    *,
    _validate_call: bool = True
) -> None:
    for param in params:
        self.add_param(param, _validate_call=False)
```

Each parameter goes through `add_param` with `_validate_call=False`: the iterable was already checked once.
`materialize_iterators=True` turns a generator into a tuple before the method starts, so it is read exactly once.

</details>

[▲ Back to top](#-table-of-contents)

---

### `get_ordered_params`

Returns the stored parameters **in the order Python requires**.

**Parameters:** none.

**Returns:** a `tuple[inspect.Parameter, ...]`, ordered by kind and, inside the two positional kinds, required
before optional (keyword-only parameters keep the order they were added in). A new tuple on every call; the collector is not changed, so you can keep adding and read again.

**Example usage:**

```python
collector = ParameterCollector()
collector.add_params([P("req", P.POSITIONAL_OR_KEYWORD), P("a", P.VAR_POSITIONAL), P("k", P.KEYWORD_ONLY)])

collector.get_ordered_params()                         # -> (<Parameter "req">, <Parameter "*a">, <Parameter "k">)
inspect.Signature(collector.get_ordered_params())      # always valid — or this raises
```

**Why a tuple.** An immutable result that nobody can change under the collector's feet — and exactly what
[`compose_signature`](README_OPERATIONS.md#compose_signature) and `inspect.Signature` accept.

<details>
<summary>🔍 Under the hood</summary>

```python
def get_ordered_params(
    self
) -> tuple[inspect.Parameter, ...]:
    return tuple(
        param
        for category_map in self._params_map.values()
        for param_list in category_map.values()
        for param in param_list
    )
```

The storage is created in the order of the kinds, so reading it back in insertion order of the map **is** the
valid order; nothing is sorted at the end.

</details>

[▲ Back to top](#-table-of-contents)

---

### Errors of this package

Every error is a structured [`ParamError`](https://pypi.org/project/simplibs-exception/) card; the name starts with `SIGNATURE_`. Every card is also a `SimplibsSignatureError`, so `except SimplibsSignatureError` catches them all. An argument of the wrong type is a `ValidationError` from `@validate_call`: it has no `SIGNATURE_` name, but it is a `SimplibsSignatureError` too.

| Error name | Card | Wraps | Raised by | When |
|---|---|---|---|---|
| `SIGNATURE_COLLECTOR_DUPLICATE_PARAMETER_ERROR` | `ParamError` | `ValueError` | `add_param`, `add_params` | A name — or a second `*args` / `**kwargs` — collides and `accept_double=False`. |
| `SIGNATURE_COLLECTOR_INVALID_PARAMETER_ORDER_ERROR` | `ParamError` | `SyntaxError` | `add_param`, `add_params` | A required positional parameter would follow an optional one, or an optional positional-only one would precede a required ordinary one. |
| `SIGNATURE_COLLECTOR_INVALID_PARAMETER_KIND_ERROR` | `ParamError` | `KeyError` | `add_param`, `add_params` | A parameter has a kind the collector cannot store. |

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-collector--one-valid-ordered-set-of-parameters)
