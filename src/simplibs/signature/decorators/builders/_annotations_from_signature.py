import inspect
from typing import Any


def _annotations_from_signature(signature: inspect.Signature) -> dict[str, Any]:
    """Build the `__annotations__` dict that a signature describes.

    Args:
        signature: The signature to read.

    Returns:
        The annotation of every parameter that has one, and under `"return"`
        the return annotation if there is one. The same shape as the
        `__annotations__` of a function written with these annotations.
    """

    # 1. Parameters with an annotation
    annotations = {
        param.name: param.annotation
        for param in signature.parameters.values()
        if param.annotation is not inspect.Parameter.empty
    }

    # 2. The return annotation
    if signature.return_annotation is not inspect.Signature.empty:
        annotations["return"] = signature.return_annotation

    # 3. Done
    return annotations


_DESIGN_NOTES = """
# _annotations_from_signature — Annotations That Agree With the Signature

## Purpose
`functools.wraps` copies the original function's `__annotations__` onto the
wrapper, while the wrapper reports a different `__signature__`. Tools that read
the annotations directly (`typing.get_type_hints`, runtime type checkers) then
see the old function and not the signature the wrapper advertises. This turns
the signature into the matching dict, so both views agree.

## Same Shape as a Written Function
Only annotated parameters appear, and `"return"` only when there is a return
annotation. An unannotated wrapper `(*args, **kwargs)` given an annotated
signature gets the annotations it is described to have.
"""
