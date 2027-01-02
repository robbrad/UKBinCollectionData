import re
from datetime import datetime

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import (
    check_uprn,
    date_format,
    matching_addresses,
    select_unique_address,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

BASE_URL = "https://www.carmarthenshire.gov.wales/umbraco"
ADDRESS_URL = f"{BASE_URL}/Api/ApiNewAddress/Get"
COLLECTIONS_URL = (
    f"{BASE_URL}/Surface/SurfaceKerbsiteRecyclingChecker/GetRecyclingInfo/"
)


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        if not uprn:
            uprn = self._find_uprn(
                kwargs.get("postcode"),
                kwargs.get("paon") or kwargs.get("house_number"),
            )
        check_uprn(uprn)

        response = requests.get(
            COLLECTIONS_URL, params={"uprn": uprn, "lang": "en-GB"}, timeout=30
        )
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")

        # Only homes that applied get the hygiene collection, and the page hides it until asked
        for section in soup.select(".nappy-waste-container"):
            section.extract()

        garden = []
        for section in soup.select(".garden-waste-container"):
            garden += self._bins("Garden waste", section.extract())

        bins = []
        for container in soup.select(".recycling-outer-container"):
            bins += self._bins(self._container_name(container), container)
        if not bins:
            raise ValueError(f"The council gives no collection dates for UPRN {uprn}")

        bins += garden
        bins.sort(key=lambda b: datetime.strptime(b["collectionDate"], date_format))
        return {"bins": bins}

    @staticmethod
    def _find_uprn(postcode: str, paon: str) -> str:
        """Find the home with the address search of the council's bin day page."""
        if not postcode or not paon:
            raise ValueError("Give a UPRN, or a postcode and a house number or name.")

        response = requests.get(
            ADDRESS_URL, params={"postcode": postcode, "lang": "en-GB"}, timeout=30
        )
        response.raise_for_status()
        rows = response.json()
        if not rows:
            raise ValueError(f"The council lists no addresses for postcode {postcode}")

        def plain(text: str) -> str:
            return re.sub(r"\s*-\s*", " ", text)

        # "BRYN SIRIOL, 12A GELLI NEWYDD" is also 12A, so match from a later number too
        wanted = plain(str(paon))
        matches, places = [], set()
        for row in rows:
            parts = plain(row["text"]).split(", ")
            for i, part in enumerate(parts):
                place = ", ".join(parts[i:])
                if (i == 0 or part[:1].isdigit()) and matching_addresses(
                    [place], wanted
                ):
                    matches.append(row)
                    places.add(place)
                    break

        if len(matches) == 1:
            return matches[0]["value"]
        if len(places) > 1:
            raise ValueError(
                f"'{paon}' matches {len(matches)} addresses, so give more of the address: "
                + "; ".join(row["text"] for row in matches[:10])
            )
        # Flats share the number of their building: only the plain address may win
        return select_unique_address(
            matches or rows, wanted, lambda row: plain(row["text"])
        )["value"]

    @staticmethod
    def _container_name(container) -> str:
        """'Blue sack (Paper)', without the instructions some containers add."""
        lines = [
            re.sub(r"\s+", " ", line)
            for p in container.find_all("p")
            for line in p.stripped_strings
        ]
        if not lines:
            return ""
        if len(lines) > 1 and lines[1].startswith("("):
            contents = re.split(r"\.\s", lines[1].strip("()"))[0]
            return f"{lines[0]} ({contents})"
        return lines[0]

    @staticmethod
    def _bins(bin_type: str, element) -> list:
        """One entry for every date the element shows."""
        return [
            {
                "type": bin_type,
                "collectionDate": datetime.strptime(found, "%d/%m/%Y").strftime(
                    date_format
                ),
            }
            for strong in element.find_all("strong")
            for found in re.findall(r"\b\d{2}/\d{2}/\d{4}\b", strong.get_text())
        ]
