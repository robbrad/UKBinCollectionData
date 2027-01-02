"""Offline tests for the iTouchVision plain-HTTP client and council parsers."""

from unittest.mock import patch

import pytest

from uk_bin_collection.uk_bin_collection import itouchvision
from uk_bin_collection.uk_bin_collection.councils import (
    EpsomandEwellBoroughCouncil,
    HyndburnBoroughCouncil,
    NewportCityCouncil,
    TestValleyBoroughCouncil,
    TorfaenCouncil,
)
from uk_bin_collection.uk_bin_collection.itouchvision import (
    ITouchVisionClient,
    PORTAL_API_URL,
    bins_from_collections,
    decrypt_response,
    encrypt_payload,
)

CLIENT = {
    "P_IS_VALID": 1,
    "P_CLIENT_ID": 94,
    "P_COUNCIL_ID": 390,
    "P_ACCESS_KEY": "example-key",
}
ADDRESSES = {
    "ADDRESS": [
        {"FULL_ADDRESS": "1 Example Road, Town, AB1 2CD", "UPRN": "1001"},
        {"FULL_ADDRESS": "10 Example Road, Town, AB1 2CD", "UPRN": "1010"},
        {"FULL_ADDRESS": "21 Example Road, Town, AB1 2CD", "UPRN": "1021"},
    ]
}
COLLECTIONS = {
    "collectionDay": [
        {
            "binType": "REFUSE",
            "collectionDay": "14-12-2026",
            "followingDay": "28-12-2026",
        },
        {
            "binType": "RECYCLING",
            "collectionDay": "07-12-2026",
            "followingDay": "21-12-2026",
        },
    ]
}
# Test Valley reads the printable schedule, which lists every date of the year
SCHEDULE_PATH = "gdsv5/service/getkmbdcalendar"
SCHEDULE = {
    "COLLECTION": [
        {"BIN_TYPE": "REFUSE", "DATE": "2026-12-14"},
        {"BIN_TYPE": "RECYCLING", "DATE": "2026-12-07"},
        {"BIN_TYPE": "FOOD", "DATE": "2026-12-28"},
        {"BIN_TYPE": "FOOD", "DATE": "2027-01-04"},
        {"BIN_TYPE": "FOOD ", "DATE": "2026-12-21"},
        {"BIN_TYPE": "FOOD", "DATE": "2026-12-21"},
    ]
}


def run(council_cls, schedule=SCHEDULE, **kwargs):
    calls = []

    def fake_call(self, path, payload):
        calls.append((path, payload))
        return {
            "gdsv5/util/igetclientdetails": CLIENT,
            "kmbd/address": ADDRESSES,
            "kmbd/collectionDay": COLLECTIONS,
            SCHEDULE_PATH: schedule,
        }[path]

    with patch.object(ITouchVisionClient, "_call", fake_call), patch.object(
        itouchvision, "check_postcode"
    ):
        result = council_cls().parse_data("", **kwargs)
    return result, calls


def uprn_requested(calls, dates_path="kmbd/collectionDay"):
    return next(p["P_UPRN"] for path, p in calls if path == dates_path)


def test_the_rotated_key_round_trips():
    payload = {"P_UPRN": "1"}

    assert decrypt_response(encrypt_payload(payload)) == payload


def test_a_house_number_picks_only_that_property():
    result, calls = run(
        TestValleyBoroughCouncil.CouncilClass, postcode="AB1 2CD", paon="1"
    )

    assert uprn_requested(calls, SCHEDULE_PATH) == "1001"
    assert result["bins"][0] == {"type": "RECYCLING", "collectionDate": "07/12/2026"}
    assert result["bins"][1] == {"type": "REFUSE", "collectionDate": "14/12/2026"}
    assert calls[0][1] == {"P_UID": TestValleyBoroughCouncil.TEST_VALLEY_UUID}


def test_a_number_that_only_appears_later_in_an_address_matches_nothing():
    with pytest.raises(ValueError, match="No address starting with '2'"):
        run(TestValleyBoroughCouncil.CouncilClass, postcode="AB1 2CD", paon="2")


def test_several_addresses_and_no_house_number_lists_them():
    with pytest.raises(ValueError, match="house number is needed") as error:
        run(TestValleyBoroughCouncil.CouncilClass, postcode="AB1 2CD")

    assert "10 Example Road" in str(error.value)


def test_test_valley_lists_every_scheduled_date_once_and_in_order():
    result, calls = run(TestValleyBoroughCouncil.CouncilClass, uprn="5555")

    assert result["bins"] == [
        {"type": "RECYCLING", "collectionDate": "07/12/2026"},
        {"type": "REFUSE", "collectionDate": "14/12/2026"},
        {"type": "FOOD", "collectionDate": "21/12/2026"},
        {"type": "FOOD", "collectionDate": "28/12/2026"},
        {"type": "FOOD", "collectionDate": "04/01/2027"},
    ]
    assert [path for path, _ in calls] == [
        "gdsv5/util/igetclientdetails",
        SCHEDULE_PATH,
    ]
    payload = calls[-1][1]
    assert payload["P_UPRN"] == "5555"
    for field in ("P_CLIENT_ID", "P_COUNCIL_ID", "P_ACCESS_KEY"):
        assert payload[field] == CLIENT[field]


@pytest.mark.parametrize("schedule", [{}, {"COLLECTION": None}, {"COLLECTION": []}])
def test_test_valley_without_any_dates_is_an_error(schedule):
    with pytest.raises(ValueError, match="No collection data found"):
        run(TestValleyBoroughCouncil.CouncilClass, schedule=schedule, uprn="5555")


def test_test_valley_skips_rows_without_a_date_or_bin():
    schedule = {
        "COLLECTION": [
            {"BIN_TYPE": "GARDEN", "DATE": None},
            {"BIN_TYPE": "GARDEN"},
            {"BIN_TYPE": None, "DATE": "2026-12-14"},
            {"BIN_TYPE": "REFUSE", "DATE": "2026-12-14"},
        ]
    }
    result, _ = run(
        TestValleyBoroughCouncil.CouncilClass, schedule=schedule, uprn="5555"
    )
    assert result["bins"] == [{"type": "REFUSE", "collectionDate": "14/12/2026"}]


def test_test_valley_uses_portal_api_and_house_number():
    with patch.object(TestValleyBoroughCouncil, "ITouchVisionClient") as client_cls:
        client = client_cls.return_value
        client._call.return_value = SCHEDULE
        TestValleyBoroughCouncil.CouncilClass().parse_data(
            "", postcode="AB1 2CD", house_number="1"
        )

    args, kwargs = client_cls.call_args
    assert args == (TestValleyBoroughCouncil.TEST_VALLEY_UUID,)
    assert kwargs.get("base_url", PORTAL_API_URL) == PORTAL_API_URL
    client.resolve_uprn.assert_called_once_with(
        postcode="AB1 2CD", paon="1", uprn=None
    )


def test_a_given_uprn_skips_the_address_lookup():
    _, calls = run(EpsomandEwellBoroughCouncil.CouncilClass, uprn="5555")

    assert [path for path, _ in calls] == [
        "gdsv5/util/igetclientdetails",
        "kmbd/collectionDay",
    ]


def test_newport_uses_explicit_client_and_council_ids():
    result, calls = run(NewportCityCouncil.CouncilClass, uprn="100100688819")

    assert [path for path, _ in calls] == ["kmbd/collectionDay"]
    assert calls[0][1]["P_CLIENT_ID"] == NewportCityCouncil.NEWPORT_CLIENT_ID
    assert calls[0][1]["P_COUNCIL_ID"] == NewportCityCouncil.NEWPORT_COUNCIL_ID
    assert result["bins"]


def test_torfaen_uses_portal_api_and_house_number():
    result, calls = run(
        TorfaenCouncil.CouncilClass,
        postcode="NP4 5AA",
        house_number="1 Example Road",
    )

    assert calls[0][1] == {"P_UID": TorfaenCouncil.TORFAEN_UUID}
    assert uprn_requested(calls) == "1001"
    assert result["bins"]


@pytest.mark.parametrize(
    "module, uuid_attr, base_attr",
    [
        (EpsomandEwellBoroughCouncil, "EPSOM_AND_EWELL_UUID", "PORTAL_API_URL"),
        (TorfaenCouncil, "TORFAEN_UUID", "PORTAL_API_URL"),
        (HyndburnBoroughCouncil, "HYNDBURN_UUID", "APP_API_URL"),
    ],
)
def test_council_parser_passes_uuid_and_base_url(module, uuid_attr, base_attr):
    with patch.object(module, "fetch_collections", return_value={"bins": []}) as fetch:
        module.CouncilClass().parse_data("", postcode="AB1 2CD", house_number="1")

    args, kwargs = fetch.call_args
    assert args == (getattr(module, uuid_attr),)
    assert kwargs["base_url"] == getattr(module, base_attr)
    assert kwargs["postcode"] == "AB1 2CD"
    assert kwargs["paon"] == "1"


def test_newport_parser_passes_explicit_ids():
    with patch.object(
        NewportCityCouncil, "fetch_collections", return_value={"bins": []}
    ) as fetch:
        NewportCityCouncil.CouncilClass().parse_data("", uprn="123")

    args, kwargs = fetch.call_args
    assert args == ()
    assert kwargs["base_url"] == PORTAL_API_URL
    assert kwargs["client_id"] == NewportCityCouncil.NEWPORT_CLIENT_ID
    assert kwargs["council_id"] == NewportCityCouncil.NEWPORT_COUNCIL_ID
    assert kwargs["uprn"] == "123"


def test_council_uuids_are_distinct():
    uuids = {
        TestValleyBoroughCouncil.TEST_VALLEY_UUID,
        EpsomandEwellBoroughCouncil.EPSOM_AND_EWELL_UUID,
        TorfaenCouncil.TORFAEN_UUID,
        HyndburnBoroughCouncil.HYNDBURN_UUID,
    }

    assert len(uuids) == 4


def test_client_requires_uuid_or_explicit_ids():
    with pytest.raises(ValueError, match="UUID or explicit client/council ids"):
        ITouchVisionClient()


def test_client_rejects_partial_explicit_ids():
    with pytest.raises(ValueError, match="must be provided together"):
        ITouchVisionClient("uuid", client_id=1)
    with pytest.raises(ValueError, match="must be provided together"):
        ITouchVisionClient("uuid", council_id=1)


def test_rejected_council_uuid_is_reported():
    with patch.object(
        ITouchVisionClient, "_call", lambda self, path, payload: {"P_IS_VALID": 0}
    ):
        with pytest.raises(ValueError, match="rejected the council UUID"):
            ITouchVisionClient("uuid").client_details()


def test_addresses_validates_postcode_before_lookup():
    with patch.object(
        itouchvision, "check_postcode", side_effect=ValueError("bad postcode")
    ), patch.object(ITouchVisionClient, "_call") as call:
        with pytest.raises(ValueError, match="bad postcode"):
            ITouchVisionClient("uuid").addresses("bad")
    call.assert_not_called()


def test_collection_day_validates_uprn_before_lookup():
    with patch.object(ITouchVisionClient, "_call") as call:
        with pytest.raises(ValueError, match="Invalid UPRN"):
            ITouchVisionClient("uuid").collection_day(None)
    call.assert_not_called()


def test_bins_from_collections_dedupes_and_sorts():
    bins = bins_from_collections(
        [
            {
                "binType": "Garden Waste",
                "collectionDay": "08-01-2027",
                "followingDay": None,
            },
            {
                "binType": "Food Waste",
                "collectionDay": "29-12-2026",
                "followingDay": "05-01-2027",
            },
            {
                "binType": "Food Waste",
                "collectionDay": "29-12-2026",
                "followingDay": "not-a-date",
            },
            {"binType": "", "collectionDay": "29-12-2026"},
        ]
    )

    assert bins == [
        {"type": "Food Waste", "collectionDate": "29/12/2026"},
        {"type": "Food Waste", "collectionDate": "05/01/2027"},
        {"type": "Garden Waste", "collectionDate": "08/01/2027"},
    ]


def test_bins_from_collections_raises_when_empty():
    with pytest.raises(ValueError, match="No collection data found"):
        bins_from_collections([{"binType": "REFUSE", "collectionDay": None}])


class _Response:
    status_code = 200

    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        pass


class _Session:
    def __init__(self, text):
        self.text = text
        self.headers = {}
        self.urls = []

    def get(self, url, headers=None, timeout=None):
        self.urls.append(url)
        return _Response(self.text)


def test_client_calls_the_configured_base_url():
    session = _Session(encrypt_payload({"ok": True}))
    client = ITouchVisionClient(
        "uuid", base_url="https://example.test/portal/", session=session
    )

    assert client._call("kmbd/collectionDay", {"P_UPRN": "1"}) == {"ok": True}
    assert session.urls == ["https://example.test/portal/kmbd/collectionDay"]


def test_html_error_page_is_reported_clearly():
    client = ITouchVisionClient("uuid", session=_Session("<html>error</html>"))

    with pytest.raises(ValueError, match="returned HTML"):
        client._call("kmbd/address", {})


def test_non_hex_response_is_reported_clearly():
    client = ITouchVisionClient("uuid", session=_Session("not-hex!"))

    with pytest.raises(ValueError, match="Unexpected response"):
        client._call("kmbd/address", {})


NAMED_ADDRESSES = [
    {"FULL_ADDRESS": "2A, Weyhill Road, Andover, SP10 3AA", "UPRN": "2"},
    {"FULL_ADDRESS": "Beggars Roost, 6 Weyhill Road, Andover, SP10 3AA", "UPRN": "6"},
    {"FULL_ADDRESS": "Post Box, 8 Weyhill Road, Andover, SP10 3AA", "UPRN": "81"},
    {"FULL_ADDRESS": "Dentist, 8 Weyhill Road, Andover, SP10 3AA", "UPRN": "82"},
    {"FULL_ADDRESS": "9 Weyhill Road, Andover, SP10 3AA", "UPRN": "9"},
    {"FULL_ADDRESS": "Annexe, 9 Weyhill Road, Andover, SP10 3AA", "UPRN": "91"},
]


def resolve(paon):
    with patch.object(ITouchVisionClient, "addresses", return_value=NAMED_ADDRESSES):
        return ITouchVisionClient("uuid").resolve_uprn(postcode="SP10 3AA", paon=paon)


@pytest.mark.parametrize(
    "paon, uprn",
    [
        ("6", "6"),  # the house has a name in front of its number
        ("Beggars Roost", "6"),
        ("6 Weyhill Road", "6"),
        ("9", "9"),  # an address that starts with the number comes first
        ("Annexe, 9", "91"),
    ],
)
def test_a_number_behind_a_house_name_is_found(paon, uprn):
    assert resolve(paon) == uprn


def test_a_number_behind_several_names_is_not_guessed():
    with pytest.raises(ValueError) as error:
        resolve("8")

    message = str(error.value)
    assert "Post Box, 8 Weyhill Road" in message
    assert "Dentist, 8 Weyhill Road" in message
    assert "Beggars Roost" not in message


@pytest.mark.parametrize("paon", ["2", "SP10 3A", "10"])
def test_part_of_a_number_or_postcode_is_not_a_match(paon):
    with pytest.raises(ValueError, match="No address"):
        resolve(paon)
