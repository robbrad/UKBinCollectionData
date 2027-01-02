"""Sites that print day and month only must get the year nearest to today."""

from unittest.mock import MagicMock, patch

import pytest
from freezegun import freeze_time

from uk_bin_collection.uk_bin_collection.councils import (
    CeredigionCountyCouncil,
    NeathPortTalbotCouncil,
    WestSuffolkCouncil,
)

COUNCILS = "uk_bin_collection.uk_bin_collection.councils"


def west_suffolk(day, month):
    response = MagicMock()
    response.text = f"""
    <body><div class="atPanelContent">
      <h4>Bin collection days</h4>
      <div class="atPanelData"><strong>Black Bins:</strong> Friday {day} {month}</div>
    </div></body>
    """
    with patch(f"{COUNCILS}.WestSuffolkCouncil.requests.get", return_value=response):
        return WestSuffolkCouncil.CouncilClass().parse_data("", uprn="1")


def selenium_parse(module, html):
    element = MagicMock()
    element.get_attribute.return_value = html
    driver = MagicMock()
    driver.page_source = html
    wait = MagicMock()
    wait.return_value.until.return_value = element
    path = module.__name__
    with patch(f"{path}.create_webdriver", return_value=driver), patch(
        f"{path}.WebDriverWait", wait
    ), patch(f"{path}.EC"), patch(f"{path}.check_paon"), patch(
        f"{path}.check_postcode"
    ):
        return module.CouncilClass().parse_data(
            "", paon="1", postcode="AA1 1AA", headless=True
        )


def ceredigion(day, month):
    html = (
        f'<div><div class="mb-3"><span>Next collection: Friday {day} {month}</span></div>'
        '<div class="waste_image"><span>Food Waste</span></div></div>'
    )
    with patch(f"{COUNCILS}.CeredigionCountyCouncil.sleep"), patch(
        f"{COUNCILS}.CeredigionCountyCouncil.Select"
    ):
        return selenium_parse(CeredigionCountyCouncil, html)


def neath_port_talbot(day, month):
    pages = [
        '<form action="/finder"><input id="PostCode" name="PostCode"></form>',
        '<form action="/finder"><select id="Address" name="Address">'
        '<option value="">Select address</option>'
        '<option value="100">1, EXAMPLE STREET</option></select></form>',
        f'<div id="contentInner"><h2>Friday, {day.rstrip("stndrh")} {month}</h2>'
        '<div><div class="bin-card-body"><a>Recycling</a><span>Weekly</span></div></div></div>',
    ]
    start, addresses, result = [MagicMock(text=html) for html in pages]
    session = MagicMock(headers={})
    session.get.return_value = start
    session.post.side_effect = [addresses, result]
    path = f"{COUNCILS}.NeathPortTalbotCouncil"
    with patch(f"{path}.requests.Session", return_value=session), patch(
        f"{path}.check_postcode"
    ):
        return NeathPortTalbotCouncil.CouncilClass().parse_data(
            "", paon="1", postcode="AA1 1AA"
        )


@pytest.mark.parametrize("council", [west_suffolk, ceredigion, neath_port_talbot])
@pytest.mark.parametrize(
    "today, day, month, expected",
    [
        ("2026-12-24", "2nd", "January", "02/01/2027"),
        ("2027-01-02", "31st", "December", "31/12/2026"),
        ("2026-06-10", "12th", "June", "12/06/2026"),
        ("2026-06-10", "9th", "June", "09/06/2026"),
    ],
)
def test_year_is_the_one_nearest_to_today(council, today, day, month, expected):
    with freeze_time(today):
        bins = council(day, month)["bins"]
    assert [b["collectionDate"] for b in bins] == [expected]


def test_29_february_in_a_leap_year():
    with freeze_time("2028-02-20"):
        bins = west_suffolk("29th", "February")["bins"]
    assert [b["collectionDate"] for b in bins] == ["29/02/2028"]
