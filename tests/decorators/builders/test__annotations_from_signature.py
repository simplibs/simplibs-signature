import inspect

from simplibs.signature.decorators.builders._annotations_from_signature import _annotations_from_signature

P = inspect.Parameter


def test_annotated_parameters_and_the_return_annotation_appear() -> None:
    signature = inspect.Signature([P("a", P.POSITIONAL_OR_KEYWORD, annotation=int)], return_annotation=str)

    assert _annotations_from_signature(signature) == {"a": int, "return": str}


def test_unannotated_parameters_are_left_out() -> None:
    signature = inspect.Signature([P("a", P.POSITIONAL_OR_KEYWORD), P("b", P.KEYWORD_ONLY, annotation=bytes)])

    assert _annotations_from_signature(signature) == {"b": bytes}


def test_no_return_annotation_means_no_return_key() -> None:
    assert "return" not in _annotations_from_signature(inspect.Signature([P("a", P.POSITIONAL_OR_KEYWORD, annotation=int)]))


def test_none_is_a_real_return_annotation() -> None:
    assert _annotations_from_signature(inspect.Signature(return_annotation=None)) == {"return": None}


def test_an_empty_signature_gives_an_empty_dict() -> None:
    assert _annotations_from_signature(inspect.Signature()) == {}


def test_variadics_are_included_by_their_names() -> None:
    signature = inspect.Signature([P("args", P.VAR_POSITIONAL, annotation=int), P("kw", P.VAR_KEYWORD, annotation=str)])

    assert _annotations_from_signature(signature) == {"args": int, "kw": str}
