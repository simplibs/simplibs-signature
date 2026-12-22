from simplibs.signature.collector._constants import CONTAIN_DEFAULT, WITHOUT_DEFAULT


def test_is_a_non_empty_string() -> None:
    assert isinstance(WITHOUT_DEFAULT, str) and WITHOUT_DEFAULT


def test_differs_from_the_other_tier() -> None:
    assert WITHOUT_DEFAULT != CONTAIN_DEFAULT
