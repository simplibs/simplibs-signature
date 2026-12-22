from typing import Any

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.exceptions import SimplibsSignatureError
from simplibs.signature.orchestrators._helpers._validations import raise_invalid_parameter_source_error


@pytest.mark.parametrize(
    ("index", "item", "type_name"),
    [(0, "a", "str"), (3, 42, "int"), (1, None, "NoneType"), (2, [1, 2], "list")],
    ids=["string", "integer", "none", "list"],
)
def test_raise_invalid_parameter_source_error_contract(
    subtests: Any,
    index: int,
    item: Any,
    type_name: str,
) -> None:
    exc = assert_exception_function(
        subtests,
        raise_invalid_parameter_source_error,
        invalid_params=(index, item),
        exception_type=ParamError,
        error_name="SIGNATURE_ORCHESTRATORS_INVALID_PARAMETER_SOURCE_ERROR",
        label=f"param_sources[{index}]",
        value=item,
        problem=f"Item at index {index} is of type '{type_name}', which is not a valid source for parameters.",
        expected="an inspect.Parameter or a callable (function/method)",
        how_to_fix=(
            "Ensure all positional arguments are either Parameter instances or callables.",
            "If you are passing a list of sources, remember to unpack it: create_signature(*my_list).",
            "Use create_keyword_parameter() or create_positional_parameter() to build parameters.",
        ),
        exception=(SimplibsSignatureError, TypeError),
        verbose=False,
    )

    # Catchable as the wrapped standard type and as the error of the library
    assert isinstance(exc, TypeError)
    assert isinstance(exc, SimplibsSignatureError)
