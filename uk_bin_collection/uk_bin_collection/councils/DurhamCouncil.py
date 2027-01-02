"""Bin collection scraper for Durham County Council."""

import logging
import re
import warnings
from datetime import datetime

import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

_LOGGER = logging.getLogger(__name__)


class CouncilClass(AbstractGetBinDataClass):
    """Scraper for Durham County Council bin collection data.

    Durham's public bin lookup page (durham.gov.uk/bincollections) is
    rendered client-side from a JSON-RPC endpoint. This scraper bypasses
    the rendered page and calls the JSON-RPC backend directly, parsing
    the XML payload it returns.

    The `page` argument to `parse_data` is unused; `input.json` sets
    `skip_get_url=true` for this council so no upstream GET is made.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        """Fetch and parse upcoming bin collections for a Durham UPRN.

        Args:
            page: Unused. Required by the abstract base class signature
                but ignored here — see class docstring.
            **kwargs: `uprn` (Unique Property Reference Number), or
                `postcode` and `paon` (house number or name) to find it
                with the council's own address search.

        Returns:
            A dict in the project's standard schema:
            ``{"bins": [{"type": str, "collectionDate": str}, ...]}``
            where `collectionDate` is formatted per `common.date_format`,
            with every upcoming collection in the council's calendar.

        Raises:
            ValueError: If the JSON-RPC endpoint returns an error
                response or an unexpected payload shape, if no single
                address matches, or if nothing is upcoming.
        """
        uprn = kwargs.get("uprn")
        if not uprn:
            uprn = self._find_uprn(
                kwargs.get("postcode"),
                kwargs.get("paon") or kwargs.get("house_number"),
            )
        check_uprn(uprn)

        soup = self._call("GetBartecCalendar", {"uprn": str(uprn)})

        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        # Optional "Empty Bin " prefix, capture bin label, optional " 240L"
        # volume suffix. Whitespace is flexible throughout. fullmatch() is
        # used so unexpected leading/trailing content surfaces as a warning
        # rather than being silently absorbed.
        name_pattern = re.compile(
            r"(?:Empty\s+Bin\s+)?(.+?)(?:\s+\d+\s*[Ll])?"
        )

        # The calendar can list the same job twice
        collections = set()
        for job in soup.find_all("job"):
            name_tag = job.find("name")
            start_tag = job.find("scheduledstart")
            if not name_tag or not start_tag:
                continue

            raw_name = name_tag.get_text(strip=True)
            match = name_pattern.fullmatch(raw_name)
            if not match:
                _LOGGER.warning("Could not parse bin name %r", raw_name)
                continue
            label = match.group(1).strip()

            try:
                scheduled = datetime.strptime(
                    start_tag.get_text(strip=True)[:10], "%Y-%m-%d"
                )
            except ValueError:
                _LOGGER.warning(
                    "Could not parse scheduled date %r for bin %r",
                    start_tag.get_text(strip=True),
                    raw_name,
                )
                continue

            if scheduled < today:
                continue
            collections.add((scheduled, label))

        if not collections:
            raise ValueError(f"Durham has no upcoming collections for UPRN {uprn}")

        data = {"bins": []}
        for collection_date, bin_type in sorted(collections):
            data["bins"].append({
                "type": bin_type,
                "collectionDate": collection_date.strftime(date_format),
            })

        return data

    @staticmethod
    def _call(method: str, params: dict) -> BeautifulSoup:
        """Call one of the page's JSON-RPC methods and parse its XML result."""
        response = requests.post(
            "https://www.durham.gov.uk/apiserver/ajaxlibrary/",
            json={
                "jsonrpc": "2.0",
                "method": f"durham.Localities.{method}",
                "params": params,
                "id": "21",
                "name": "V2 AJAX End Point Library Worker",
            },
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        if "error" in payload:
            raise ValueError(f"Durham JSON-RPC error: {payload['error']}")
        xml_string = payload.get("result")
        if not isinstance(xml_string, str):
            raise ValueError("Unexpected Durham JSON-RPC response: missing result")

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", XMLParsedAsHTMLWarning)
            return BeautifulSoup(xml_string, "html.parser")

    def _find_uprn(self, postcode: str, paon: str) -> str:
        """The UPRN of a house, from the address search of the council's page."""
        check_postcode(postcode)
        check_paon(paon)
        # html.parser lowercases the tag names
        addresses = [
            (row.uprn.get_text(strip=True), row.formatted_address.get_text(strip=True))
            for row in self._call(
                "PostcodeLookup", {"postcode": postcode}
            ).find_all("searchresults")
            if row.uprn and row.formatted_address
        ]
        if not addresses:
            raise ValueError(f"No addresses were found for {postcode}")
        return select_unique_address(addresses, paon, label=lambda a: a[1])[0]
