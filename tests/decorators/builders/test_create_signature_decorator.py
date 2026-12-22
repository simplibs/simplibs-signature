import asyncio
import inspect

import pytest
from simplibs.exception import ValidationError

from simplibs.signature import create_signature_decorator

P = inspect.Parameter


def _signature():
    return inspect.Signature([P("only", P.KEYWORD_ONLY)])


def test_decorates_with_the_fixed_signature() -> None:
    decorator = create_signature_decorator(_signature())

    @decorator
    def function(a, b):
        return a + b

    assert inspect.signature(function) == _signature()
    assert function(1, 2) == 3


def test_one_decorator_serves_many_functions() -> None:
    decorator = create_signature_decorator(_signature())

    first = decorator(lambda: 1)
    second = decorator(lambda: 2)

    assert inspect.signature(first) == inspect.signature(second) == _signature()
    assert (first(), second()) == (1, 2)


def test_works_for_a_coroutine_function() -> None:
    @create_signature_decorator(_signature())
    async def function():
        return "done"

    assert inspect.iscoroutinefunction(function)
    assert asyncio.run(function()) == "done"


def test_validation_switch_is_accepted() -> None:
    decorator = create_signature_decorator(_signature(), _validate_call=False)

    assert decorator(lambda: 1)() == 1


@pytest.mark.parametrize("validate_call", [True, False])
def test_the_decorated_object_is_checked_whatever_the_switch_says(validate_call: bool) -> None:
    decorator = create_signature_decorator(_signature(), _validate_call=validate_call)

    with pytest.raises(ValidationError):
        decorator(42)
