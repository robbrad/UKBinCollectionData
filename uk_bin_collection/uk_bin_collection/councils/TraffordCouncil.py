"""Trafford Council.

The council's lookup gives each address a PDF calendar. Every date on it carries
a coloured shape for the bin; the green bin or caddy goes out with all of them,
except on the few dates marked as for one bin only.
"""

import io
import json
import re
from datetime import date, datetime

import pdfplumber
from bs4 import BeautifulSoup
from curl_cffi import requests as cffi_requests

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

LOOKUP_URL = "https://apps.trafford.gov.uk/bincollections/"
COLLECTION_DATA = re.compile(
    r'collectionData = JSON\.parse\(("(?:[^"\\]|\\.)*")\)', re.S
)
MONTHS = {date(2000, m, 1).strftime("%B"): m for m in range(1, 13)}

# The calendar's shapes and markers by their CMYK colour
MARKS = {
    (0.4, 0.3, 0.3, 0.25): "Grey bin",
    (0.67, 0.573, 0.52, 0.552): "Black bin",
    (0.712, 0.141, 0.0, 0.0): "Blue bin",
    (0.67, 0.0, 0.863, 0.0): "green only",
    (0.198, 0.975, 0.876, 0.111): "no green",
    (1.0, 0.75, 0.0, 0.111): "no green",
}
GREEN = "Green bin or caddy"
CELL_WIDTH = 30
ROW_TOLERANCE = 6


def read_calendar(words: list, shapes: list) -> list:
    """[(date, bin type)] from the calendar page's words and drawn shapes."""
    labels = [
        (word, following)
        for word, following in zip(words, words[1:])
        if word["text"] in MONTHS and re.fullmatch(r"20\d\d", following["text"])
    ]
    collections = []
    for label, year in labels:
        row = [
            w
            for w in words
            if abs(w["top"] - label["top"]) < ROW_TOLERANCE
            and w["x0"] > year["x0"]
            and re.fullmatch(r"\d\d", w["text"])
        ]
        for number in row:
            centre = number["top"] + number["height"] / 2
            marks = {
                MARKS.get(tuple(round(c, 3) for c in shape["colour"]))
                for shape in shapes
                if abs(shape["top"] + shape["height"] / 2 - centre) < ROW_TOLERANCE
                # a shape sits just before its number, a "one bin only" dot just after
                and -CELL_WIDTH / 2 < shape["x0"] - number["x0"] < CELL_WIDTH * 2 / 3
            } - {None}
            day = date(int(year["text"]), MONTHS[label["text"]], int(number["text"]))
            bins = marks - {"green only", "no green"}
            if not bins and "green only" not in marks:
                raise ValueError(f"Trafford's calendar has no bin marked for {day}")
            if "no green" not in marks:
                bins.add(GREEN)
            collections += [(day, bin_type) for bin_type in sorted(bins)]
    return collections


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        postcode = kwargs.get("postcode")
        uprn = kwargs.get("uprn")
        paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(postcode)

        session = cffi_requests.Session(impersonate="chrome")
        address = self._find_address(session, postcode, uprn, paon)
        links = [
            c["CalendarLink"] for c in address["Collections"] if c.get("CalendarLink")
        ]
        if not links:
            raise ValueError("Trafford publishes no calendar for this address")

        today = datetime.now().date()
        collections = set()
        for link in links:
            response = session.get(link.replace(" ", "%20"), timeout=30)
            response.raise_for_status()
            with pdfplumber.open(io.BytesIO(response.content)) as pdf:
                first = pdf.pages[0]
                shapes = [
                    {**shape, "colour": shape["non_stroking_color"]}
                    for shape in first.curves + first.rects
                    if 3 < shape["width"] < 14
                    and isinstance(shape["non_stroking_color"], (tuple, list))
                ]
                collections.update(read_calendar(first.extract_words(), shapes))

        bins = [
            {"type": bin_type, "collectionDate": day.strftime(date_format)}
            for day, bin_type in sorted(collections)
            if day >= today
        ]
        if not bins:
            raise ValueError("Trafford's calendar has no upcoming collections")
        return {"bins": bins}

    @staticmethod
    def _find_address(session, postcode, uprn, paon):
        """The council's record for the address, by UPRN or house number."""
        response = session.get(LOOKUP_URL, timeout=30)
        response.raise_for_status()
        token = BeautifulSoup(response.text, "html.parser").find(
            "input", {"name": "__RequestVerificationToken"}
        )
        data = {"Postcode": postcode}
        if token:
            data["__RequestVerificationToken"] = token["value"]
        response = session.post(LOOKUP_URL, data=data, timeout=30)
        response.raise_for_status()
        found = COLLECTION_DATA.search(response.text)
        addresses = json.loads(json.loads(found.group(1))) if found else []
        if not addresses:
            raise ValueError(f"No Trafford addresses found for postcode {postcode}")

        if uprn:
            for address in addresses:
                if address["Id"].lstrip("0") == str(uprn).lstrip("0"):
                    return address
            raise ValueError(f"UPRN {uprn} is not at postcode {postcode}")
        check_paon(paon)
        return select_unique_address(addresses, paon, label=lambda a: a["Address"])
