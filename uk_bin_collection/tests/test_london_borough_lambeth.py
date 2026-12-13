"""Offline tests for Lambeth's postcode + house number lookup (invented addresses)."""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import LondonBoroughLambeth as lambeth

MODULE = "uk_bin_collection.uk_bin_collection.councils.LondonBoroughLambeth"


def result(uprn, number="", suffix="", pao_text="", street="TEST STREET", sao_text=""):
    return {
        "UPRN": uprn,
        "PAO_START_NUMBER": number,
        "PAO_START_SUFFIX": suffix,
        "PAO_TEXT": pao_text,
        "STREET": street,
        "SAO_TEXT": sao_text,
        "SAO_START_NUMBER": "",
    }


RESULTS = [
    result("101", "1"),
    result("110", "10"),
    result("111", "11"),
    result("102", "1A"[0], "A"),
    result("205", "5", street="MILL LANE", sao_text="FLAT 2"),
    result("301", "3", street="SAMPLE ROAD"),
    result("302", "3", street="SAMPLE ROAD"),
    result("400", pao_text="TEST LIBRARY"),
]
SERVICES = {
    "SiteServices": [
        {
            "NextCollectionDate": "14/12/2026",
            "Container": {"DisplayPhrase": "refuse bin", "Name": "Refuse"},
        }
    ]
}


def json_response(payload) -> MagicMock:
    mock = MagicMock(status_code=200)
    mock.json.return_value = payload
    return mock


def search_reply(results=RESULTS) -> MagicMock:
    return json_response({"payload": {"results": [dict(r) for r in results]}})


def find(paon: str) -> str:
    with patch(f"{MODULE}.requests.post", return_value=search_reply()):
        return lambeth.CouncilClass().find_uprn("SW0 0AA", paon)


def test_house_number_picks_exactly_that_address():
    assert find("1") == "101"
    assert find("10") == "110"
    assert find("1A") == "102"


def test_a_building_name_matches():
    assert find("Test Library") == "400"


def test_number_found_only_later_in_the_label_is_not_a_match():
    with pytest.raises(ValueError, match="No address starting with '2'"):
        find("2")


def test_a_house_and_its_flats_are_ambiguous_and_listed():
    flats = RESULTS + [result("303", "3", street="SAMPLE ROAD", sao_text="FLAT 1")]
    with patch(f"{MODULE}.requests.post", return_value=search_reply(flats)):
        with pytest.raises(
            ValueError, match="matches 3 addresses.*3 SAMPLE ROAD FLAT 1"
        ):
            lambeth.CouncilClass().find_uprn("SW0 0AA", "3")


def test_two_identical_addresses_are_ambiguous_and_listed():
    with pytest.raises(ValueError, match="matches 2 addresses.*3 SAMPLE ROAD"):
        find("3")


def test_no_addresses_for_the_postcode_is_a_clear_error():
    with patch(f"{MODULE}.requests.post", return_value=search_reply([])):
        with pytest.raises(ValueError, match="No addresses found for postcode"):
            lambeth.CouncilClass().find_uprn("SW0 0AA", "1")


def test_lookup_has_a_timeout():
    with patch(f"{MODULE}.requests.post", return_value=search_reply()) as post:
        lambeth.CouncilClass().find_uprn("SW0 0AA", "1")
    assert post.call_args.kwargs["timeout"] > 0


def test_a_uprn_skips_the_address_lookup():
    with patch(f"{MODULE}.requests.post", return_value=json_response(SERVICES)) as post:
        data = lambeth.CouncilClass().parse_data(
            "", uprn="999", postcode="SW0 0AA", paon="1"
        )
    assert post.call_count == 1
    assert '"uprn": "999"' in post.call_args.kwargs["data"]
    assert post.call_args.kwargs["timeout"] > 0
    assert data["bins"] == [{"type": "refuse bin", "collectionDate": "14/12/2026"}]


def test_postcode_and_house_number_resolve_the_uprn_then_fetch_services():
    replies = [search_reply(), json_response(SERVICES)]
    with patch(f"{MODULE}.requests.post", side_effect=replies) as post:
        lambeth.CouncilClass().parse_data("", postcode="SW0 0AA", house_number="10")
    assert '"uprn": "110"' in post.call_args.kwargs["data"]


def test_no_bins_is_an_error_not_an_empty_list():
    with patch(
        f"{MODULE}.requests.post", return_value=json_response({"SiteServices": []})
    ):
        with pytest.raises(ValueError, match="No bin collections"):
            lambeth.CouncilClass().parse_data("", uprn="999")
