from simplibs.signature.collector._methods._find_free_name import _find_free_name


def test_a_free_name_is_returned_unchanged() -> None:
    assert _find_free_name("x", {"y": 1}) == "x"


def test_a_taken_name_gets_the_first_free_suffix() -> None:
    assert _find_free_name("x", {"x": 1}) == "x_1"


def test_taken_suffixes_are_skipped() -> None:
    assert _find_free_name("x", {"x", "x_1", "x_2"}) == "x_3"


def test_a_gap_in_the_suffixes_is_not_filled_past_the_first_free_one() -> None:
    assert _find_free_name("x", {"x", "x_2"}) == "x_1"


def test_it_accepts_a_set_and_a_dict() -> None:
    assert _find_free_name("x", {"x"}) == _find_free_name("x", {"x": (1, 2)})


def test_the_taken_names_are_not_changed() -> None:
    taken = {"x": 1}
    _find_free_name("x", taken)

    assert taken == {"x": 1}
