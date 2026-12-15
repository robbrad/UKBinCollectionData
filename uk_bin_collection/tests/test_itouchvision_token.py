"""Offline test for Buckinghamshire's form-engine token acquisition.

The bearer is minted per run from gdsv5/util/getAccessToken (expireIn 7200)
instead of being hardcoded, so a stale constant cannot break the scraper again.
"""

from uk_bin_collection.uk_bin_collection.councils.BuckinghamshireCouncil import (
    CouncilClass,
)


class _Response:
    def __init__(self, text):
        self.text = text
        self.status_code = 200

    def raise_for_status(self):
        pass


class _Session:
    """Records the request and replies with an encrypted token payload."""

    def __init__(self, council):
        self.council = council
        self.url = None
        self.headers = None

    def get(self, url, headers=None, timeout=None):
        self.url = url
        self.headers = headers
        return _Response(
            self.council.encode_body({"token": "fresh==", "expireIn": 7200})
        )


def test_token_is_minted_from_the_access_token_endpoint():
    council = CouncilClass()
    session = _Session(council)

    assert council._fetch_token(session) == "fresh=="
    assert session.url.endswith("/util/getAccessToken")
    assert session.headers["p_parameter"]
