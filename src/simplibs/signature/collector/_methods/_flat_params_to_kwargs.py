import inspect
# Outers
from ...constants import KWARGS
from .._constants import WITHOUT_DEFAULT, CONTAIN_DEFAULT, VAR_POSITIONAL, KEYWORD_ONLY, VAR_KEYWORD
# Inners
from ._find_free_name import _find_free_name
from ._replace_param import _replace_param
from ._validations import raise_duplicate_parameter_error


def _flat_params_to_kwargs(
    param: inspect.Parameter,
    params_map: dict[inspect._ParameterKind, dict[str, list[inspect.Parameter]]],
    seen_names: dict[str, tuple[inspect._ParameterKind, str]],
    accept_double: bool,
    replace_double: bool,
) -> None:
    """Store a parameter for flat mode: everything keyword-only.

    Args:
        param: The parameter to store.
        params_map: The tiered storage (changed in place).
        seen_names: The name index (changed in place).
        accept_double: If False, a name collision raises, and so does a second
            `**kwargs`.
        replace_double: True: the new parameter replaces the stored one.
            False: both are kept, the new one renamed to `name_1`, `name_2`, ...
    """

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


_DESIGN_NOTES = """
# _flat_params_to_kwargs — Many Signatures, One Keyword-Only API

## Purpose
Merging unrelated signatures usually ends in clashes of kinds and defaults.
Flat mode removes the problem: every regular parameter becomes `KEYWORD_ONLY`.
Keyword-only parameters may follow each other in any order, with or without
defaults, so nothing can be in the wrong place.

## What Happens to Each Kind
| Kind                     | Result                                                |
| :----------------------- | :---------------------------------------------------- |
| `VAR_POSITIONAL`         | Dropped: a keyword-only API has no place for it.      |
| `VAR_KEYWORD`            | All merge into one `KWARGS` placeholder.              |
| Everything else          | Stored as `KEYWORD_ONLY`.                             |

## Smart Renaming
With `replace_double=False` the normal mode drops the later duplicate. Flat mode
exists to merge without losing anything, so it keeps both and renames the later
one to `name_1`, `name_2`, ... until the name is free. This difference is
intended and is documented on `replace_double` in every public function.

## One Tier
Every parameter goes into `CONTAIN_DEFAULT`, even one without a default. Keeping
a single list preserves the order in which the parameters arrived; the order
inside keyword-only parameters does not matter to Python. The normal mode stores
keyword-only parameters the same way.

## A Replacement Keeps the Place
With `replace_double=True` the later parameter is stored where the earlier one
stood, not at the end.

## `**kwargs` and `accept_double`
With `accept_double=True` all `**kwargs` fold into one, whatever they are called
and whatever `replace_double` says. With `accept_double=False` a second one is
refused like any other collision, so the option means the same in every mode.

## An Ordinary Parameter Called `kwargs`
The folded `**kwargs` is called `kwargs`. If an ordinary parameter has that name
too, the placeholder is the one that yields: it is renamed to the next free name
(`kwargs_1`, ...), whichever of the two arrived first. Nobody calls a variadic by
its name, but callers do pass `kwargs=...` to the ordinary parameter. This is not
a collision in the sense of `accept_double`: no caller asked for it.
"""
