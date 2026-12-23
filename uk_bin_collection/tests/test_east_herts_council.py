"""East Herts reads bin days from the Cloud9 CitizenMobile API; these pin that flow."""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import EastHertsCouncil

MODULE_PATH = "uk_bin_collection.uk_bin_collection.councils.EastHertsCouncil"
TEST_UPRN = "10023088183"


def _run_with(payload):
    response = MagicMock()
    response.json.return_value = payload
    with patch(f"{MODULE_PATH}.requests.get", return_value=response) as mock_get:
        result = EastHertsCouncil.CouncilClass().parse_data("", uprn=TEST_UPRN)
    return result, mock_get


LIVE_PAYLOAD = {
    "WasteCollectionDates": {
        "UPRN": "010023088183",
        "Container1CollectionDetails": {
            "ContainerDescription": "Non-recyclable refuse bin",
            "CollectionDate": "2027-01-13T00:00:00",
        },
        "Container2CollectionDetails": {
            "ContainerDescription": "Mixed recycling bin",
            "CollectionDate": "2026-12-31T00:00:00",
        },
        "Container3CollectionDetails": None,
    }
}


def test_it_queries_the_cloud9_openapi_endpoint():
    _, mock_get = _run_with(LIVE_PAYLOAD)

    called_url = mock_get.call_args.args[0]
    assert called_url == (
        "https://apps.cloud9technologies.com/eastherts/citizenmobile/"
        f"openapi/wastecollections/{TEST_UPRN}"
    )


def test_bins_are_parsed_and_sorted_by_collection_date():
    result, _ = _run_with(LIVE_PAYLOAD)

    assert result["bins"] == [
        {"type": "Mixed recycling bin", "collectionDate": "31/12/2026"},
        {"type": "Non-recyclable refuse bin", "collectionDate": "13/01/2027"},
    ]


def test_empty_collections_raise_value_error():
    empty_payload = {
        "WasteCollectionDates": {
            "UPRN": "000000000000",
            "Container1CollectionDetails": None,
        }
    }
    with pytest.raises(ValueError, match="returned no collections"):
        _run_with(empty_payload)


def test_whitespace_description_falls_back_to_unknown_bin():
    payload = {
        "WasteCollectionDates": {
            "Container1CollectionDetails": {
                "ContainerDescription": "   ",
                "CollectionDate": "2027-01-13T00:00:00",
            }
        }
    }
    result, _ = _run_with(payload)
    assert result["bins"] == [
        {"type": "Unknown Bin", "collectionDate": "13/01/2027"},
    ]


@pytest.mark.parametrize("malformed_root", [None, [], "error"])
def test_non_dict_root_raises_value_error(malformed_root):
    with pytest.raises(ValueError, match="Invalid data returned"):
        _run_with(malformed_root)
