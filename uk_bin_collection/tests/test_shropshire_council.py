"""Offline tests for the Shropshire scraper's pure logic.

Fixtures are hand-built in the shape of the council's /api/getPropertySearch and
/api/getCollectionDays responses (Next.js site, 2026). The browser is not used.
"""

from unittest.mock import Mock, patch

import pytest
import requests

from uk_bin_collection.uk_bin_collection.councils.ShropshireCouncil import (
    CouncilClass,
    choose_property,
    parse_collection_days,
    property_id_from_url,
)

PROPERTIES = [
    {"name": "17A HIGH STREET, TOWN, AB1 2CD", "id": "101", "uprn": "9001"},
    {"name": "17B HIGH STREET, TOWN, AB1 2CD", "id": "102", "uprn": "9002"},
    {"name": "1 HIGH STREET, TOWN, AB1 2CD", "id": "103", "uprn": "9003"},
    {"name": "3 HIGH STREET, TOWN, AB1 2CD", "id": "104", "uprn": "9004"},
]


def test_property_id_from_url():
    url = "https://bins.shropshire.gov.uk/recycling-rubbish/property-search/5210704/your-collection-days"
    assert property_id_from_url(url) == "5210704"
    assert property_id_from_url("https://bins.shropshire.gov.uk/property/100") is None


def test_choose_property_by_uprn():
    assert choose_property(PROPERTIES, "9002", None)["id"] == "102"


def test_choose_property_unknown_uprn_raises():
    with pytest.raises(ValueError, match="UPRN 1"):
        choose_property(PROPERTIES, "1", None)


def test_choose_property_house_number_is_whole_word():
    assert choose_property(PROPERTIES, None, "1")["id"] == "103"
    assert choose_property(PROPERTIES, None, "17A")["id"] == "101"


def test_choose_property_ambiguous_lists_candidates():
    with pytest.raises(ValueError, match="17A HIGH STREET"):
        choose_property(PROPERTIES, None, "HIGH")


def test_choose_property_no_match_raises():
    with pytest.raises(ValueError, match="No address starting with '9'"):
        choose_property(PROPERTIES, None, "9")


def _service(name, schedules):
    return {"serviceName": name, "serviceSchedules": schedules}


def test_parse_keeps_upcoming_only():
    payload = {
        "activeServices": [
            _service(
                "Recycling Collection",
                [
                    {
                        "currentScheduledDate": "2026-12-03T07:00:00+00:00",
                        "completedDate": "2026-12-03T08:41:43+00:00",
                    },
                    {"currentScheduledDate": "2026-12-17T00:00:00+00:00"},
                ],
            ),
            _service(
                "General Waste Collection",
                [{"originalScheduledDate": "2026-12-18T00:00:00+00:00"}],
            ),
        ]
    }
    assert parse_collection_days(payload) == {
        "bins": [
            {"type": "Recycling Collection", "collectionDate": "17/12/2026"},
            {"type": "General Waste Collection", "collectionDate": "18/12/2026"},
        ]
    }


def test_parse_no_services_raises():
    with pytest.raises(ValueError, match="no bin services"):
        parse_collection_days({"message": "OK", "activeServices": []})


def test_parse_only_completed_raises():
    payload = {
        "activeServices": [
            _service(
                "X",
                [
                    {
                        "currentScheduledDate": "2026-12-03T07:00:00+00:00",
                        "completedDate": "x",
                    }
                ],
            )
        ]
    }
    with pytest.raises(ValueError, match="no upcoming"):
        parse_collection_days(payload)


def test_legacy_url_gives_reconfigure_message():
    with pytest.raises(ValueError, match="old bins.shropshire.gov.uk/property"):
        CouncilClass().parse_data(
            "", url="https://bins.shropshire.gov.uk/property/100070034731"
        )


def test_no_inputs_raises():
    with pytest.raises(ValueError, match="postcode and house number"):
        CouncilClass().parse_data("", url="https://bins.shropshire.gov.uk/")


def test_a_postcode_the_council_search_does_not_know_says_so():
    # The council's search returns nothing for some real postcodes (seen for SY4 4FH).
    # The user must be told the postcode found nothing, not that their house name is wrong.
    with pytest.raises(ValueError, match="found no properties for postcode SY4 4FH"):
        choose_property([], None, "Rose Cottage", postcode="SY4 4FH")


MODULE = "uk_bin_collection.uk_bin_collection.councils.ShropshireCouncil"
SCHEDULE = {
    "message": "OK",
    "activeServices": [
        {
            "serviceName": "Recycling Collection",
            "serviceSchedules": [{"currentScheduledDate": "2099-12-23T00:00:00"}],
        }
    ],
}


def _response(payload, status=200):
    response = Mock(status_code=status, ok=status == 200)
    response.json.return_value = payload
    response.raise_for_status = Mock(
        side_effect=None if status == 200 else requests.HTTPError(f"HTTP {status}")
    )
    return response


def _run(post_side_effect, **kwargs):
    with patch(f"{MODULE}.requests.post", side_effect=post_side_effect) as post, patch(
        f"{MODULE}.check_postcode"
    ):
        result = CouncilClass().parse_data("", **kwargs)
    return result, post


def test_postcode_and_house_name_use_the_two_api_calls_without_a_browser():
    search = {"message": "OK", "data": PROPERTIES}
    result, post = _run(
        [_response(search), _response(SCHEDULE)],
        url="https://bins.shropshire.gov.uk/",
        postcode="AB1 2CD",
        paon="1",
    )

    search_call, days_call = post.call_args_list
    assert search_call.args[0].endswith("/api/getPropertySearch")
    assert search_call.kwargs["json"] == {"councilId": "32", "searchQuery": "AB1 2CD"}
    assert days_call.args[0].endswith("/api/getCollectionDays")
    assert days_call.kwargs["json"]["pointId"] == "103"
    assert all(call.kwargs["timeout"] == 30 for call in post.call_args_list)
    assert result == {
        "bins": [{"type": "Recycling Collection", "collectionDate": "23/12/2099"}]
    }


def test_the_collection_days_link_needs_only_the_schedule_call():
    url = "https://bins.shropshire.gov.uk/recycling-rubbish/property-search/5210704/your-collection-days"
    _, post = _run([_response(SCHEDULE)], url=url)

    (days_call,) = post.call_args_list
    assert days_call.kwargs["json"]["pointId"] == "5210704"


def test_an_api_error_is_reported_not_swallowed():
    with pytest.raises(ValueError, match="getPropertySearch"):
        _run(
            [_response({"message": "Server error"}, status=500)],
            url="https://bins.shropshire.gov.uk/",
            postcode="AB1 2CD",
            paon="1",
        )
