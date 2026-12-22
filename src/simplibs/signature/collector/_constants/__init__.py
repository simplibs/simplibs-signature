from .BINDING_NAMES import BINDING_NAMES
from .CONTAIN_DEFAULT import CONTAIN_DEFAULT
from .EMPTY import EMPTY
from .KEYWORD_ONLY import KEYWORD_ONLY
from .POSITIONAL_ONLY import POSITIONAL_ONLY
from .POSITIONAL_OR_KEYWORD import POSITIONAL_OR_KEYWORD
from .VAR_KEYWORD import VAR_KEYWORD
from .VAR_POSITIONAL import VAR_POSITIONAL
from .WITHOUT_DEFAULT import WITHOUT_DEFAULT


_DESIGN_NOTES = """
# Collector Constants Sub-Package

## Purpose
The values the collector's logic compares and indexes by: the parameter kinds,
the two storage tiers, the empty marker and the names of bound parameters.
Plain imports, no `__all__`: the package root decides what is public.

## Internal Components Registry

| Component                 | Type     | Description                                              |
| :------------------------ | :------- | :------------------------------------------------------- |
| `BINDING_NAMES`           | Constant | Names of the bound parameters (`self`, `cls`).           |
| `CONTAIN_DEFAULT`         | Constant | Tier of parameters with a default value.                 |
| `EMPTY`                   | Constant | `inspect.Parameter.empty`, the "no default" marker.      |
| `KEYWORD_ONLY`            | Constant | The keyword-only kind.                                   |
| `POSITIONAL_ONLY`         | Constant | The positional-only kind.                                |
| `POSITIONAL_OR_KEYWORD`   | Constant | The ordinary positional-or-keyword kind.                 |
| `VAR_KEYWORD`             | Constant | The `**kwargs` kind.                                     |
| `VAR_POSITIONAL`          | Constant | The `*args` kind.                                        |
| `WITHOUT_DEFAULT`         | Constant | Tier of parameters without a default value.              |
"""
