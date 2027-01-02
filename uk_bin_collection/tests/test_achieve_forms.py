import importlib
from unittest.mock import MagicMock, patch

import pytest
import requests

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession

HOST = "https://council-self.achieveservice.com"
AUTH = (
    f"{HOST}/authapi/isauthenticated?uri=https%253A%252F%252Fcouncil-self.achieveservice.com"
    "%252Fservice%252FBins&hostname=council-self.achieveservice.com&withCredentials=true"
)
FORM = (
    '{"form_uri":"sandbox-publish:\\/\\/AF-Process-1\\/AF-Stage-2\\/definition.json",'
    '"lookupLoadTicket":"ticket"}'
)


def run(page):
    calls = []

    def fake(self, method, url, **kwargs):
        calls.append((method, url, kwargs.get("params")))
        response = MagicMock(text=page)
        response.json.return_value = {"lookupContextToken": "token"}
        return response

    with patch.object(requests.Session, "request", fake):
        session = AchieveFormsSession()
        session.get(AUTH)
        for _ in range(2):
            session.post(f"{HOST}/apibroker/runLookup", params={"id": "1", "sid": "s"})
    return calls


def test_lookup_carries_the_form_token():
    calls = run(FORM)
    assert calls[1][1] == f"{HOST}/service/Bins"
    assert calls[2][1] == f"{HOST}/apibroker/issueContextToken"
    assert calls[2][2] == {
        "ctxType": "form",
        "uri": "sandbox-publish://AF-Process-1/AF-Stage-2/definition.json",
        "lookupLoadTicket": "ticket",
        "sid": "s",
    }
    lookups = [c for c in calls if c[1].endswith("runLookup")]
    assert [c[2]["lookupContextToken"] for c in lookups] == ["token", "token"]
    assert len(calls) == 5  # the token is fetched once


@pytest.mark.parametrize(
    "notice",
    [
        "Online forms and payments unavailable",
        "Sorry this site is down for maintenance, please try again later.",
    ],
)
def test_closed_forms_say_so(notice):
    with pytest.raises(ValueError, match="closed at the moment"):
        run(f"<h1>{notice}</h1>")


@pytest.mark.parametrize(
    "council",
    [
        "CheshireWestAndChesterCouncil",
        "IsleOfAngleseyCouncil",
        "PlymouthCouncil",
        "TorridgeDistrictCouncil",
    ],
)
def test_councils_whose_session_call_has_no_form_page_name_it(council):
    """Without a form page no token is fetched and the lookup is refused."""
    module = importlib.import_module(
        f"uk_bin_collection.uk_bin_collection.councils.{council}"
    )
    with patch.object(
        module, "AchieveFormsSession", side_effect=RuntimeError("stop")
    ) as session, pytest.raises(RuntimeError):
        module.CouncilClass().parse_data("", uprn="100090000000")

    assert "form_uri=sandbox-publish://AF-Process-" in session.call_args.args[0]


def test_east_cambridgeshire_lookups_carry_the_token_of_the_service_page():
    """Its session call names the form page, so the session finds the token itself."""
    module = importlib.import_module(
        "uk_bin_collection.uk_bin_collection.councils.EastCambridgeshireCouncil"
    )
    rows = {
        module.LOOKUP_AUTH: {"0": {"AuthenticateResponse": "auth"}},
        module.LOOKUP_COMMUNAL: {"0": {"HasCommunal": "false"}},
        module.LOOKUP_COLLECTIONS: {
            "0": {"name": "GREY BIN", "ScheduledStart": "12/06/2026"}
        },
    }
    calls = []

    def fake(self, method, url, **kwargs):
        params = kwargs.get("params") or {}
        calls.append((url, params))
        response = MagicMock(text=FORM if url == module.SERVICE_URL else "")
        response.json.return_value = {
            "auth-session": "s",
            "lookupContextToken": "token",
            "status": "done",
            "integration": {"transformed": {"rows_data": rows.get(params.get("id"))}},
        }
        return response

    with patch.object(requests.Session, "request", fake):
        result = module.CouncilClass().parse_data("", uprn="100090000000")

    assert result == {"bins": [{"type": "Grey Bin", "collectionDate": "12/06/2026"}]}
    lookups = [params for url, params in calls if url.endswith("/runLookup")]
    assert {params["id"] for params in lookups} == set(rows)
    assert {params.get("lookupContextToken") for params in lookups} == {"token"}
    assert [url for url, _ in calls].count(module.SERVICE_URL) == 1
