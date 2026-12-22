import inspect
from typing import Any, Callable

import pytest

from simplibs.signature.collector._constants import (
    KEYWORD_ONLY,
    POSITIONAL_ONLY,
    POSITIONAL_OR_KEYWORD,
    VAR_KEYWORD,
    VAR_POSITIONAL,
)
from simplibs.signature.collector._constants import CONTAIN_DEFAULT, WITHOUT_DEFAULT


@pytest.fixture
def make_param() -> Callable[..., inspect.Parameter]:
    """A factory of `inspect.Parameter`; the kind is an ordinary parameter by default."""

    def make(
        name: str,
        kind: Any = inspect.Parameter.POSITIONAL_OR_KEYWORD,
        default: Any = inspect.Parameter.empty,
        annotation: Any = inspect.Parameter.empty,
    ) -> inspect.Parameter:
        return inspect.Parameter(name, kind, default=default, annotation=annotation)

    return make


@pytest.fixture
def storage() -> tuple[dict, dict]:
    """A fresh `(seen_names, params_map)`, exactly as a collector builds them."""
    params_map = {
        kind: {WITHOUT_DEFAULT: [], CONTAIN_DEFAULT: []}
        for kind in (POSITIONAL_ONLY, POSITIONAL_OR_KEYWORD, VAR_POSITIONAL, KEYWORD_ONLY, VAR_KEYWORD)
    }
    return {}, params_map


@pytest.fixture
def names_of() -> Callable[[Any], list[str]]:
    """A function that turns parameters (or a signature) into their names."""

    def names(source: Any) -> list[str]:
        params = source.parameters.values() if isinstance(source, inspect.Signature) else source
        return [p.name for p in params]

    return names
