"""Gloucester must only look up bins for an address offered for the postcode."""

from unittest.mock import MagicMock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import GloucesterCityCouncil

MODULE_PATH = "uk_bin_collection.uk_bin_collection.councils.GloucesterCityCouncil"
UPRN = "10000000009"
POSTCODE = "GL1 1ZZ"
REFUSE_LOOKUP = GloucesterCityCouncil.ROUND_LOOKUPS["RefuseId"][0]


def _response(body):
    response = MagicMock()
    response.json.return_value = body
    return response


def _run(offered, uprn=UPRN):
    """Run the scraper against a form that offers these UPRNs.

    Returns the result and the lookups made, as (lookup id, fields) pairs.
    Every address has one black bin, on round R1.
    """
    rows = {
        GloucesterCityCouncil.ADDRESS_LOOKUP: [{"uprn": u} for u in offered],
        GloucesterCityCouncil.CONTAINERS_LOOKUP: [{"RefuseId": "C1"}],
        REFUSE_LOOKUP: [{"Refuse1": "R1", "Refuse2": ""}],
        GloucesterCityCouncil.NEXT_DATE_LOOKUP: [
            {"NextRecycling1DateISO": "2027-01-04"}
        ],
    }
    lookups = []

    def post(url, params, json, **kwargs):
        fields = json["formValues"]["Your waste collections"]
        lookups.append((params["id"], {k: v["value"] for k, v in fields.items()}))
        found = rows.get(params["id"], [])
        # The platform sends an empty list, not an empty object, for no rows
        data = {str(i): row for i, row in enumerate(found)} or []
        return _response({"integration": {"transformed": {"rows_data": data}}})

    session = MagicMock()
    session.get.return_value = _response({"auth-session": "anonymous-session"})
    session.post.side_effect = post

    with patch(f"{MODULE_PATH}.AchieveFormsSession", return_value=session), patch(
        f"{MODULE_PATH}.check_postcode", return_value=True
    ):
        try:
            result = GloucesterCityCouncil.CouncilClass().parse_data(
                "", uprn=uprn, postcode=POSTCODE
            )
        except ValueError as error:
            error.lookups = lookups
            raise
    return result, lookups


def test_an_empty_address_list_is_an_error_before_any_bin_lookup():
    with pytest.raises(ValueError, match="0 address") as excinfo:
        _run([])

    assert excinfo.value.lookups == [
        (GloucesterCityCouncil.ADDRESS_LOOKUP, {"find_postcode": POSTCODE})
    ]


@pytest.mark.parametrize("uprn", [UPRN, f"  {UPRN}", UPRN.zfill(12)])
def test_an_offered_uprn_is_the_one_looked_up(uprn):
    result, lookups = _run(["100000000001", UPRN], uprn=uprn)

    assert (GloucesterCityCouncil.CONTAINERS_LOOKUP, {"binUprn": UPRN}) in lookups
    assert result == {
        "bins": [
            {"type": "Household waste (black bin)", "collectionDate": "04/01/2027"}
        ]
    }


def test_a_uprn_that_is_never_offered_is_a_clear_error():
    with pytest.raises(ValueError, match="was not offered for postcode"):
        _run(["100000000001", "100000000002"])


def test_the_error_names_the_uprn_and_the_count_of_addresses_offered():
    with pytest.raises(ValueError) as excinfo:
        _run(["100000000001", "100000000002"])

    message = str(excinfo.value)
    assert UPRN in message
    assert POSTCODE in message
    assert "2 address" in message
