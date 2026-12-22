from .SimplibsSignatureError import SimplibsSignatureError


_DESIGN_NOTES = """
# Signature Exceptions Sub-Package

## Purpose
The library's own exception type. Plain imports, no `__all__`: the package root
decides what is public.

## Internal Components Registry

| Component                | Type  | Description                                              |
| :----------------------- | :---- | :------------------------------------------------------- |
| `SimplibsSignatureError` | Class | Common base of every error this library raises.          |

## Lowest Layer
It imports nothing from the rest of the library, so every other sub-package may
import it. Every raise function does.
"""
