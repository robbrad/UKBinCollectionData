import re
from datetime import datetime

import requests

from uk_bin_collection.uk_bin_collection.common import check_uprn, date_format
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

# Cardiff's "When are my bins collected?" form is an iframe served by this
# proxy. From 11 Dec 2026 the old authwebservice.cardiff.gov.uk / api.cardiff.gov.uk
# pair resets every connection, and the new API wants the anti-forgery token the
# iframe page embeds (sent as a VerificationToken header) plus a fixed bearer.
PROXY_URL = "https://app-cprd-webformsproxy-prd.azurewebsites.net"
FORM_URL = f"{PROXY_URL}/WASTE_wc"
COLLECTION_URL = f"{PROXY_URL}/api/WasteManagement/api/WasteCollection"
FIXED_BEARER = "cardiff"  # the page's own script sets this literal as its token
REQUEST_TIMEOUT = 30

_TOKEN_PATTERN = re.compile(r"verificationToken\s*=\s*'([^']+)'")


def extract_verification_token(form_html: str) -> str:
    """Return the anti-forgery token embedded in the form page, or raise."""
    match = _TOKEN_PATTERN.search(form_html)
    if not match:
        raise ValueError(
            "Cardiff form page has no verificationToken - the page has changed."
        )
    return match.group(1)


def parse_collections(result: dict) -> dict:
    """Turn a WasteCollection reply into the standard {"bins": [...]} shape."""
    weeks = result.get("collectionWeeks")
    if not weeks:
        raise ValueError(f"Cardiff returned no collection weeks: {str(result)[:200]}")

    bins = []
    for week in weeks:
        collection_date = datetime.strptime(week["date"], "%Y-%m-%dT%H:%M:%S").strftime(
            date_format
        )
        for bin_entry in week.get("bins", []):
            bins.append({"type": bin_entry["type"], "collectionDate": collection_date})

    if not bins:
        raise ValueError("Cardiff collection weeks contained no bins.")
    return {"bins": bins}


class CouncilClass(AbstractGetBinDataClass):
    """Cardiff Council: UPRN lookup against the council's waste collection API."""

    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        check_uprn(uprn)

        session = requests.Session()
        form_page = session.get(FORM_URL, timeout=REQUEST_TIMEOUT)
        form_page.raise_for_status()
        token = extract_verification_token(form_page.text)

        response = session.post(
            COLLECTION_URL,
            json={
                "systemReference": "web",
                "language": "eng",
                "uprn": int(uprn),
                "includecancelled": True,
            },
            headers={
                "VerificationToken": token,
                "Authorization": f"Bearer {FIXED_BEARER}",
                "Origin": "https://www.cardiff.gov.uk",
                "Referer": FORM_URL,
            },
            timeout=REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        return parse_collections(response.json())
