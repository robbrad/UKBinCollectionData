"""Trafford's bins are read from the shapes on its PDF calendar."""

from datetime import date

import pytest

from uk_bin_collection.uk_bin_collection.councils.TraffordCouncil import read_calendar

GREY = (0.4, 0.3, 0.3, 0.25)
BLUE = (0.712, 0.141, 0.0, 0.0)
GREEN_ONLY = (0.67, 0.0, 0.863, 0.0)
NO_GREEN = (0.198, 0.975, 0.876, 0.111)


def word(text, x0, top):
    return {"text": text, "x0": x0, "top": top, "height": 8}


def shape(colour, x0, top):
    return {"colour": colour, "x0": x0, "top": top, "height": 9}


WORDS = [
    word("December", 36, 130),
    word("2026", 90, 130),
    word("18", 238, 129),
    word("28", 280, 129),
    word("30", 323, 129),
]


def test_each_date_takes_its_shape_and_the_marked_exceptions():
    shapes = [
        shape(GREY, 226, 127),
        shape(GREEN_ONLY, 268, 127),
        shape(BLUE, 311, 127),
        shape(NO_GREEN, 338, 129),
    ]

    assert read_calendar(WORDS, shapes) == [
        (date(2026, 12, 18), "Green bin or caddy"),
        (date(2026, 12, 18), "Grey bin"),
        (date(2026, 12, 28), "Green bin or caddy"),
        (date(2026, 12, 30), "Blue bin"),
    ]


def test_a_date_without_a_shape_is_an_error():
    with pytest.raises(ValueError, match="no bin marked"):
        read_calendar(WORDS, [])


def test_an_unknown_bin_beside_a_marker_is_an_error_not_a_dropped_date():
    with pytest.raises(ValueError, match="no bin marked"):
        read_calendar(
            WORDS[:3],
            [shape((0.5, 0.5, 0.5, 0.5), 226, 127), shape(NO_GREEN, 253, 129)],
        )
