from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import OxfordCityCouncil

TOKEN_PAGE = '<input name="__token" value="t">'


def run(*paragraphs):
    body = "".join(f"<p>{p}</p>" for p in paragraphs)
    session = MagicMock()
    session.get.return_value.text = TOKEN_PAGE
    session.post.return_value.text = f'<div class="editor">{body}</div>'
    with patch.object(
        OxfordCityCouncil.requests, "Session", return_value=session
    ), patch.object(OxfordCityCouncil, "check_postcode"):
        return OxfordCityCouncil.CouncilClass().parse_data(
            "", uprn="100120820172", postcode="OX2 7JT"
        )


def test_a_blank_first_date_is_skipped():
    result = run(
        "Your next garden collections:    , Friday 15 January 2027",
        "Your next food collections: Friday 01 January 2027, Friday 08 January 2027",
    )

    assert result["bins"] == [
        {"type": "food", "collectionDate": "01/01/2027"},
        {"type": "garden", "collectionDate": "15/01/2027"},
    ]


def test_no_dates_at_all_is_an_error_not_an_empty_list():
    with pytest.raises(ValueError, match="No collections"):
        run("Your next garden collections:    ,    ")
