import inspect
from typing import Any, Protocol, TypedDict, runtime_checkable

import pytest
from simplibs.exception import ParamError
from simplibs.exception.testing import assert_exception_function

from simplibs.signature.parameters._validations import validate_default_matches_annotation
from simplibs.signature.exceptions import SimplibsSignatureError

EMPTY = inspect.Parameter.empty


@pytest.mark.parametrize(
    ("default", "annotation", "expected_name"),
    [
        ("text", int, "int"),
        (1, str, "str"),
        ([], dict, "dict"),
        (1.5, int, "int"),
    ],
    ids=["str-for-int", "int-for-str", "list-for-dict", "float-for-int"],
)
def test_validate_default_matches_annotation_contract(
    subtests: Any,
    default: Any,
    annotation: Any,
    expected_name: str,
) -> None:
    exc = assert_exception_function(
        subtests,
        validate_default_matches_annotation,
        invalid_params=(default, annotation),
        valid_params=(None, annotation),
        exception_type=ParamError,
        error_name="SIGNATURE_PARAMETERS_INVALID_DEFAULT_VALUE_ERROR",
        label="default for parameter",
        value=default,
        problem=f"The default value does not match its annotation '{expected_name}'.",
        expected=f"value of type {expected_name}",
        how_to_fix=(
            f"Provide a default value of type {expected_name}.",
            "If unsure, remove the default or adjust the annotation.",
        ),
        exception=(SimplibsSignatureError, TypeError),
        verbose=False,
    )

    # Catchable as the wrapped standard type and as the error of the library
    assert isinstance(exc, TypeError)
    assert isinstance(exc, SimplibsSignatureError)


@pytest.mark.parametrize("default, annotation", [
    (5, int),
    (True, int),
    ("x", str),
    ([], list),
    (5, float | None),
    (5, "int"),
    (5, list[str]),
    (5, Any),
    (5, EMPTY),
    (EMPTY, int),
    (None, int),
    (None, EMPTY),
])
def test_clear_matches_and_undecidable_cases_pass(default: Any, annotation: Any) -> None:
    assert validate_default_matches_annotation(default, annotation) is None


class _NotRuntimeCheckable(Protocol):
    def method(self) -> int: ...


class _Typed(TypedDict):
    a: int


@runtime_checkable
class _RuntimeCheckable(Protocol):
    def method(self) -> int: ...


@pytest.mark.parametrize("annotation, default", [
    (float, 1),
    (float, True),
    (float, 1.5),
    (complex, 1),
    (complex, 1.5),
    (complex, 2 + 1j),
    (int, True),
])
def test_the_numeric_tower_is_respected(annotation: Any, default: Any) -> None:
    assert validate_default_matches_annotation(default, annotation) is None


@pytest.mark.parametrize("annotation, default", [
    (int, 1.5),
    (float, 1 + 2j),
    (float, "1"),
    (complex, "1"),
])
def test_the_numeric_tower_does_not_work_downwards(annotation: Any, default: Any) -> None:
    with pytest.raises(ParamError):
        validate_default_matches_annotation(default, annotation)


@pytest.mark.parametrize("annotation, default", [
    (_NotRuntimeCheckable, object()),
    (_Typed, {"a": 1}),
    (_Typed, "anything"),
])
def test_a_class_that_refuses_isinstance_is_not_judged(annotation: Any, default: Any) -> None:
    assert validate_default_matches_annotation(default, annotation) is None


def test_a_runtime_checkable_protocol_is_judged() -> None:
    class Good:
        def method(self) -> int:
            return 1

    assert validate_default_matches_annotation(Good(), _RuntimeCheckable) is None
    with pytest.raises(ParamError):
        validate_default_matches_annotation(object(), _RuntimeCheckable)
