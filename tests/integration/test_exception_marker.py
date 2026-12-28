import ast
import inspect
from pathlib import Path
from typing import Any, Callable

import pytest
from simplibs.exception.exceptions.validations_errors.ValidationError import ValidationError

import simplibs.signature as package
from simplibs.signature import SimplibsSignatureError

SIG = inspect.Signature()

REFUSED: dict[str, Callable[[], Any]] = {
    "create_signature": lambda: package.create_signature(123),
    "copy_signature": lambda: package.copy_signature(123),
    "create_positional_parameter": lambda: package.create_positional_parameter(1),
    "create_keyword_parameter": lambda: package.create_keyword_parameter(1),
    "get_signature": lambda: package.get_signature(5),
    "set_signature": lambda: package.set_signature(print, "x"),
    "compose_signature": lambda: package.compose_signature(5),
    "add_params_to_signature": lambda: package.add_params_to_signature(SIG, [1]),
    "delete_params_from_signature": lambda: package.delete_params_from_signature("x", "a"),
    "replace_return_annotation_in_signature": lambda: package.replace_return_annotation_in_signature("x", int),
    "signature": lambda: package.signature(accept_double="x"),
    "signature()(42)": lambda: package.signature()(42),
    "signature_set": lambda: package.signature_set("x"),
    "signature_set(...)(42)": lambda: package.signature_set(SIG)(42),
    "signature_copy": lambda: package.signature_copy(123),
    "signature_copy(...)(42)": lambda: package.signature_copy(print)(42),
    "create_signature_decorator": lambda: package.create_signature_decorator("x"),
    "create_signature_decorator(...)(42)": lambda: package.create_signature_decorator(SIG)(42),
    "apply_signature_to_wraps": lambda: package.apply_signature_to_wraps(42, SIG),
    "ParameterCollector": lambda: package.ParameterCollector(accept_double=1),
    "ParameterCollector.add_param": lambda: package.ParameterCollector().add_param(1),
    "ParameterCollector.add_params": lambda: package.ParameterCollector().add_params(1),
}


@pytest.mark.parametrize("call", REFUSED.values(), ids=REFUSED.keys())
def test_a_refused_argument_carries_the_library_marker(call: Callable[[], Any]) -> None:
    with pytest.raises(SimplibsSignatureError) as caught:
        call()

    assert isinstance(caught.value, ValidationError)


def test_every_validate_call_of_the_library_is_given_the_marker() -> None:
    missing = []
    for path in Path(package.__file__).parent.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            for decorator in getattr(node, "decorator_list", []):
                call = decorator if isinstance(decorator, ast.Call) else None
                target = call.func if call else decorator
                if getattr(target, "id", "") != "validate_call":
                    continue
                marks = [k.value.id for k in call.keywords if k.arg == "exception"] if call else []
                if marks != ["SimplibsSignatureError"]:
                    missing.append(f"{path.name}:{decorator.lineno}")

    assert missing == []
