"""Both councils replaced their AchieveForms bin day form in December 2026."""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import LincolnCouncil, PlymouthCouncil

LINCOLN_ENTRIES = """<table>
<tr><td><strong>Black (Refuse)</strong></td></tr>
<tr><td><strong>Collection On: </strong>Wednesday 06 January 2027<p></p></td></tr>
<tr><td> </td></tr>
<tr><td><strong>Orange (Food)</strong></td></tr>
<tr><td><strong>Collection On: </strong>Wednesday 06 January 2027<p></p></td></tr>
</table>"""


def run(module, lookups: dict, **kwargs):
    """parse_data, and the values sent to each lookup."""
    sent = {}

    def post(url, params, json, **_):
        values = json["formValues"]["Section 1"]
        sent[params["id"]] = {k: v["value"] for k, v in values.items()}
        response = MagicMock()
        response.json.return_value = {
            "integration": {"transformed": {"rows_data": lookups[params["id"]]}}
        }
        return response

    with patch.object(module, "AchieveFormsSession") as session:
        session.return_value.get.return_value.json.return_value = {"auth-session": "s"}
        session.return_value.post = post
        return module.CouncilClass().parse_data("", **kwargs), sent


def plymouth(rows):
    return run(
        PlymouthCouncil,
        {
            PlymouthCouncil.KEY_LOOKUP_ID: {"0": {"collectiveKey": "key"}},
            PlymouthCouncil.COLLECTIONS_LOOKUP_ID: rows,
        },
        uprn="100040420582",
    )


def test_plymouth_keeps_its_sensor_names():
    types = ["Empty Residual 240L", "Empty Recycling 240L", "Empty Food 23L", "Garden"]
    rows = {
        str(n): {
            "collectiveWasteType": waste_type,
            "collectiveCollectionDate": f"0{n + 1}/02/2027",
        }
        for n, waste_type in enumerate(types)
    }
    result, sent = plymouth(rows)
    assert result["bins"] == [
        {"type": "Brown Domestic Bin", "collectionDate": "01/02/2027"},
        {"type": "Green Recycling Bin", "collectionDate": "02/02/2027"},
        {"type": "Food Waste Bin", "collectionDate": "03/02/2027"},
        {"type": "Garden Waste Bin", "collectionDate": "04/02/2027"},
    ]
    values = sent[PlymouthCouncil.COLLECTIONS_LOOKUP_ID]
    assert values["collectiveKey"] == "key"
    assert values["collectiveUPRN"] == "100040420582"


@pytest.mark.parametrize(
    "rows",
    [
        [],
        {"0": {"collectiveWasteType": "No jobs found", "collectiveCollectionDate": ""}},
    ],
)
def test_plymouth_without_collections_says_so(rows):
    with pytest.raises(ValueError, match="no upcoming collections"):
        plymouth(rows)


ADDRESSES = {
    "111": {"display": "12 Bailgate Lincoln LN1 3AE"},
    "222": {"display": "2 Bailgate Lincoln LN1 3AE"},
}


@pytest.mark.parametrize(
    "details, uprn",
    [
        ({"uprn": "000235056871"}, "235056871"),  # as saved for the old form
        ({"postcode": "LN1 3AE", "paon": "2"}, "222"),
    ],
)
def test_lincoln_reads_the_new_form(details, uprn):
    with patch.object(LincolnCouncil, "check_postcode"):
        result, sent = run(
            LincolnCouncil,
            {
                LincolnCouncil.ADDRESS_LOOKUP_ID: ADDRESSES,
                LincolnCouncil.COLLECTIONS_LOOKUP_ID: {
                    "0": {"entries": LINCOLN_ENTRIES}
                },
            },
            **details,
        )
    assert sent[LincolnCouncil.COLLECTIONS_LOOKUP_ID]["uprndisplay"] == uprn
    assert result["bins"] == [
        {"type": "Black Bin", "collectionDate": "06/01/2027"},
        {"type": "Orange Bin", "collectionDate": "06/01/2027"},
    ]


def test_lincoln_without_collections_says_so():
    with pytest.raises(ValueError, match="no upcoming collections"):
        run(LincolnCouncil, {LincolnCouncil.COLLECTIONS_LOOKUP_ID: []}, uprn="1")


@pytest.mark.parametrize(
    "paon, message",
    [
        ("3", "No address starting with '3'"),  # also in the postcode
        ("LINCOLN", "No address starting with 'LINCOLN'"),
        (None, "Invalid house number"),
    ],
)
def test_lincoln_never_guesses_the_house(paon, message):
    with patch.object(LincolnCouncil, "check_postcode"):
        with pytest.raises(ValueError, match=message):
            run(
                LincolnCouncil,
                {LincolnCouncil.ADDRESS_LOOKUP_ID: ADDRESSES},
                postcode="LN1 3AE",
                paon=paon,
            )
