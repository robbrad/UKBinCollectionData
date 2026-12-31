import html
import re
from urllib.parse import parse_qs, unquote, urlsplit

import requests
from bs4 import BeautifulSoup

LOAD_TICKET = re.compile(r'"lookupLoadTicket"\s*:\s*"([^"]+)"')
FORM_URI = re.compile(r'"form_uri"\s*:\s*"([^"]+)"')
CLOSED = re.compile(r"unavailable|(?:essential|down for)[\w ]{0,20}maintenance", re.I)


def visible_text(page: str) -> str:
    """The page's text as a visitor reads it, without its scripts."""
    soup = BeautifulSoup(page, "html.parser")
    for script in soup("script"):
        script.decompose()
    return soup.get_text(" ")


class FormsClosedError(ValueError):
    """The council has taken its online forms offline."""


class AchieveFormsSession(requests.Session):
    """
    A requests session for councils on Granicus AchieveForms.

    Since December 2026 the platform rejects runLookup with 403 missing_context_token unless
    the call carries a token for the form it belongs to. The form's page includes a load
    ticket, and the platform swaps that for the token. This session does so on the first
    lookup, so a scraper keeps its usual steps: isauthenticated, then runLookup.

    The form page is taken from the uri in the isauthenticated call. Pass page_url if that
    is not a page that shows the form.
    """

    def __init__(self, page_url: str = None):
        super().__init__()
        self.headers["User-Agent"] = "Mozilla/5.0"
        self.page_url = page_url
        self.context_token = None

    def request(self, method, url, **kwargs):
        params = kwargs.get("params")
        query = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
        if isinstance(params, dict):
            query.update(params)

        if "/authapi/isauthenticated" in url and not self.page_url:
            # Everything up to hostname: some scrapers leave the form's own query unencoded
            match = re.search(r"(?:^|&)uri=(.*?)(?:&hostname=|$)", urlsplit(url).query)
            page = match.group(1) if match else query.get("uri") or ""
            while page and "://" not in page and "%" in page:  # some are encoded twice
                page = unquote(page)
            self.page_url = page or None

        is_lookup = "/apibroker" in url and (
            "runlookup" in url.lower()
            or str(query.get("api", "")).lower() == "runlookup"
        )
        if not is_lookup or "lookupContextToken" in query:
            return super().request(method, url, **kwargs)

        if not self.context_token:
            self.context_token = self._get_context_token(url, query.get("sid"))
        if self.context_token:
            kwargs["params"] = {
                **(params or {}),
                "lookupContextToken": self.context_token,
            }
        return super().request(method, url, **kwargs)

    def _get_context_token(self, lookup_url, sid):
        if not self.page_url:
            return None
        # Second try: forms that offer a sign-in first show straight away for guests
        for extra in (None, {"accept": "yes", "noLoginPrompt": "1"}):
            page = super().request("GET", self.page_url, params=extra, timeout=30)
            text = html.unescape(page.text)
            ticket = LOAD_TICKET.search(text)
            form_uri = FORM_URI.search(text)
            if ticket and form_uri:
                break
        if not ticket or not form_uri:
            if CLOSED.search(visible_text(page.text)):
                raise FormsClosedError(
                    "The council's online forms are closed at the moment. Try again later."
                )
            return None

        origin = urlsplit(lookup_url)
        response = super().request(
            "GET",
            f"{origin.scheme}://{origin.netloc}/apibroker/issueContextToken",
            params={
                "ctxType": "form",
                "uri": form_uri.group(1).replace("\\/", "/"),
                "lookupLoadTicket": ticket.group(1).replace("\\/", "/"),
                "sid": sid,
            },
            timeout=30,
        )
        response.raise_for_status()
        body = response.json()
        return body.get("lookupContextToken") or (body.get("data") or {}).get(
            "lookupContextToken"
        )
