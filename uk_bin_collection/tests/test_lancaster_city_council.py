"""Unit tests for the Lancaster City Council scheduled-collections parser."""

from unittest.mock import MagicMock, patch

from uk_bin_collection.uk_bin_collection.councils.LancasterCityCouncil import (
    CouncilClass,
)

MODULE_PATH = "uk_bin_collection.uk_bin_collection.councils.LancasterCityCouncil"

# The portal's search for "1" finds "11" too
ADDRESS_HTML = """
<div id="property_list"><ul>
  <li><a href="mop.php?serviceID=A&amp;seq=3&amp;pIndex=1">1, TEST STREET, LANCASTER</a></li>
  <li><a href="mop.php?serviceID=A&amp;seq=3&amp;pIndex=2">11, TEST STREET, LANCASTER</a></li>
</ul></div>
"""


def collection(date: str, service: str) -> str:
    """Return the portal markup for a single scheduled collection."""
    return f"""
    <ul class="displayinlineblock">
      <li><img src="img/{service}.png" alt="Collection Item" /></li>
      <li><p>{date}</p></li>
      <li><p>{service}</p></li>
    </ul>
    """


def schedule_html(*items: tuple[str, str]) -> str:
    """Return a scheduled-collections section containing the given collections."""
    body = "".join(collection(date, service) for date, service in items)
    return f'<section id="scheduled-collections">{body}</section>'


def parse_fixture(html: str):
    """Run the parser with the portal requests mocked to return the given schedule."""
    session = MagicMock()
    session.post.return_value = MagicMock(text=ADDRESS_HTML)
    session.get.return_value = MagicMock(text=html)
    with (
        patch(f"{MODULE_PATH}.requests.Session", return_value=session),
        patch(f"{MODULE_PATH}.check_postcode"),
    ):
        result = CouncilClass().parse_data("", paon="1", postcode="LA1 1AA")

    # The schedule is the one of number 1, not of the last address in the list
    session.get.assert_called_once_with(
        "https://lcc-wrp.whitespacews.com/mop.php?serviceID=A&seq=3&pIndex=1",
        timeout=30,
    )
    return result


def test_parse_data_keeps_recycling_streams_separate():
    """Red and Yellow recycling streams are reported as distinct bin types."""
    result = parse_fixture(
        schedule_html(
            ("29/10/2026", "Domestic Waste Collection Service"),
            ("29/10/2026", "Food Waste Collection Service"),
            ("05/11/2026", "Recycling Red Collection Service"),
            ("12/11/2026", "Recycling Yellow Collection Service"),
        )
    )

    assert result == {
        "bins": [
            {"type": "Domestic Waste", "collectionDate": "29/10/2026"},
            {"type": "Food Waste", "collectionDate": "29/10/2026"},
            {"type": "Recycling Red", "collectionDate": "05/11/2026"},
            {"type": "Recycling Yellow", "collectionDate": "12/11/2026"},
        ]
    }


def test_parse_data_maps_unspecified_recycling_stream_to_recycling():
    """The "refer to calendar for stream" wording still maps to Recycling."""
    result = parse_fixture(
        schedule_html(
            (
                "05/11/2026",
                "Recycling Collection - refer to calendar for stream",
            ),
        )
    )

    assert result == {
        "bins": [{"type": "Recycling", "collectionDate": "05/11/2026"}]
    }
