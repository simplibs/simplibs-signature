# 🔖 `signature/constants` — Ready-Made `*args` and `**kwargs`

Two ready-made `inspect.Parameter` objects, so that nobody has to spell out a variadic parameter by hand.

```python
from simplibs.signature import ARGS, KWARGS, create_signature

str(create_signature(ARGS, KWARGS))     # -> '(*args, **kwargs)'
```

Both are module-level constants and are never changed: a `Parameter` is immutable.

---

## 🧭 Table of Contents

* [`ARGS` and `KWARGS`](#args-and-kwargs)

[⬅️ Back to main README](../README.md#-constants--ready-made-args-and-kwargs)

---

### `ARGS` and `KWARGS`

Two **ready-made parameters**: a `*args` and a `**kwargs`. Building `inspect.Parameter(name="args",
kind=VAR_POSITIONAL, ...)` by hand takes four arguments for something that is always the same.

**Definition:**

| Constant | Is                                       |
|----------|------------------------------------------|
| `ARGS`   | `inspect.Parameter` named `args`, kind `VAR_POSITIONAL`   |
| `KWARGS` | `inspect.Parameter` named `kwargs`, kind `VAR_KEYWORD`    |

**Example usage:**

```python
import inspect
from simplibs.signature import ARGS, KWARGS, create_keyword_parameter, create_signature

str(ARGS)                                  # -> '*args'
str(KWARGS)                                # -> '**kwargs'
str(inspect.Signature([ARGS, KWARGS]))     # -> '(*args, **kwargs)'

create_signature(create_keyword_parameter("x"), KWARGS)       # -> (*, x, **kwargs)      an open-ended signature
```

**Why `KWARGS` matters more.** Flat mode merges every `**kwargs` it meets, under whatever name, into this one
parameter, so a flattened signature always ends in a plain `**kwargs`. The library itself never needs `ARGS` — flat
mode drops `*args` — it is exported as its counterpart, for callers who want an open-ended signature.

**Why sharing one instance is safe.** `inspect.Parameter` is immutable.

<details>
<summary>🔍 Under the hood</summary>

```python
ARGS: Final[inspect.Parameter] = inspect.Parameter(
    name="args",
    kind=inspect.Parameter.VAR_POSITIONAL,
    default=inspect.Parameter.empty,
    annotation=inspect.Parameter.empty,
)

KWARGS: Final[inspect.Parameter] = inspect.Parameter(
    name="kwargs",
    kind=inspect.Parameter.VAR_KEYWORD,
    default=inspect.Parameter.empty,
    annotation=inspect.Parameter.empty,
)
```

</details>

[▲ Back to top](#-table-of-contents)

---

[⬅️ Back to main README](../README.md#-constants--ready-made-args-and-kwargs)
