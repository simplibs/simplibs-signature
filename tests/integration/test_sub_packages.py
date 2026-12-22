import importlib

import pytest

PACKAGE_NAME = "signature"

SUB_PACKAGES = [
    "_commons",
    "collector",
    "constants",
    "decorators",
    "decorators.builders",
    "exceptions",
    "modifiers",
    "operations",
    "orchestrators",
    "orchestrators._helpers",
    "parameters",
]


@pytest.mark.parametrize("name", SUB_PACKAGES)
def test_a_sub_package_imports_and_defines_no_all(name: str) -> None:
    module = importlib.import_module(f"simplibs.{PACKAGE_NAME}.{name}")

    assert not hasattr(module, "__all__")
