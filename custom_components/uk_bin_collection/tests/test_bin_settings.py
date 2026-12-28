import pytest

from custom_components.uk_bin_collection.bin_settings import (
    BinSettings,
    is_name_with_note,
)


@pytest.mark.parametrize(
    "name, bin_name, expected",
    [
        ("Blue bin (Easter)", "Blue bin", True),
        ("Blue bin(Easter)", "Blue bin", True),
        ("Blue bin (a) (b)", "Blue bin", True),
        ("Blue bin", "Blue bin", False),
        ("Blue binder (Easter)", "Blue bin", False),
        ("Blue bin Easter", "Blue bin", False),
        ("Green bin (Easter)", "Blue bin", False),
        ("Blue bin", "Blue bin (Easter)", False),
    ],
)
def test_is_name_with_note(name, bin_name, expected):
    assert is_name_with_note(name, bin_name) is expected


def test_no_options_changes_nothing():
    settings = BinSettings.from_options({})
    bins = [{"type": "A", "collectionDate": "01/01/2027"}]
    assert settings == BinSettings()
    assert settings.merge(bins) == bins


def test_options_survive_a_round_trip():
    settings = BinSettings({"A": "B"}, frozenset("B"), frozenset("BC"), True)
    assert BinSettings.from_options(settings.to_options()) == settings


def test_merging_leaves_the_councils_own_data_alone():
    bins = [{"type": "A", "collectionDate": "01/01/2027"}, {"collectionDate": "x"}]
    merged = BinSettings({"A": "B"}).merge(bins)
    assert merged == [{"type": "B", "collectionDate": "01/01/2027"}, bins[1]]
    assert bins[0]["type"] == "A"


def test_merging_into_a_merged_bin_goes_to_where_that_went():
    settings = BinSettings().with_merge("B", "C").with_merge("A", "B")
    assert settings.merged == {"B": "C", "A": "C"}


def test_merging_a_bin_brings_along_what_was_merged_into_it():
    settings = BinSettings().with_merge("A", "B").with_merge("B", "C")
    assert settings.merged == {"A": "C", "B": "C"}


@pytest.mark.parametrize("name, into", [("A", "A"), ("B", "A")])
def test_a_bin_cannot_be_merged_into_itself(name, into):
    with pytest.raises(ValueError):
        BinSettings({"A": "B"} if name == "B" else {}).with_merge(name, into)


def test_merging_a_kept_bin_keeps_the_bin_it_joins():
    settings = BinSettings(keep_paused=frozenset("A")).with_merge("A", "B")
    assert settings.keep_paused == {"B"}


def test_undoing_one_merge_leaves_the_others():
    settings = BinSettings({"A": "C", "B": "C"}).without_merges(["A", "unknown"])
    assert settings.merged == {"B": "C"}


def test_matching_notes_only_applies_to_the_chosen_bin():
    settings = BinSettings(match_notes=frozenset(["Blue bin"]))
    assert settings.bin_for("Blue bin (Xmas 2027)") == "Blue bin"
    assert settings.bin_for("Green bin (Xmas 2027)") == "Green bin (Xmas 2027)"


def test_a_note_match_uses_the_closest_name_and_follows_its_merge():
    names = ["Bin", "Bin (blue)"]
    settings = BinSettings({"Bin (blue)": "Recycling"}, frozenset(names))
    assert settings.bin_for("Bin (blue) (Easter)") == "Recycling"
    assert settings.bin_for("Bin (Easter)") == "Bin"


def test_an_explicit_merge_wins_over_a_note_match():
    settings = BinSettings({"Bin (glass)": "Glass"}, frozenset(["Bin"]))
    assert settings.bin_for("Bin (glass)") == "Glass"
