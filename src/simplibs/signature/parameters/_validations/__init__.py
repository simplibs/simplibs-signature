from .raise_signature_parameter_name_error import raise_signature_parameter_name_error
from .validate_default_matches_annotation import validate_default_matches_annotation


_DESIGN_NOTES = """
# Parameter Validations Sub-Package

## Purpose
The sanity check and the error behind the parameter creators. Plain imports, no `__all__`:
the package root decides what is public.

## Internal Components Registry

| Component                             | Type     | Description                                        |
| :------------------------------------ | :------- | :------------------------------------------------- |
| `raise_signature_parameter_name_error` | Function | A name no parameter can have.                      |
| `validate_default_matches_annotation` | Function | A default must fit a plain class annotation.       |
"""
