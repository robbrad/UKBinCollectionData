import importlib
from unittest.mock import MagicMock, patch
from urllib.parse import unquote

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
        "EastCambridgeshireCouncil",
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

    call = session.call_args
    page_url = call.kwargs["page_url"] if "page_url" in call.kwargs else call.args[0]
    assert "form_uri=sandbox-publish://AF-Process-" in unquote(page_url)
