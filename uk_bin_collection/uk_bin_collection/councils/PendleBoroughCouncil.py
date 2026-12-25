import io
import re
from datetime import datetime, timedelta

import pdfplumber
import requests

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

ADDRESS_URL = "https://opus4.co.uk/api/v1/address-search"
MAP_URL = "https://opus4.co.uk/wms"
MAP_LAYER = "o:10870"
CALENDAR_URL = "https://www.pendle.gov.uk/download/downloads/id/{0}/calendar.pdf"

# First word of each column heading in the calendar -> name shown to the user
COLUMNS = {
    "General": "General waste (grey bin)",
    "Glass/plastic/cans/foil": "Glass, plastic, cans and foil (brown bin)",
    "Paper": "Paper and cardboard (blue bin)",
    "Garden": "Garden waste (green bin)",
}
MONTHS = {
    m: i + 1
    for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())
}
WEEKDAYS = "Monday Tuesday Wednesday Thursday Friday Saturday Sunday".split()


class CouncilClass(AbstractGetBinDataClass):
    """
    Pendle has a map that says which of ten zones an address is in, and a calendar (PDF) for
    each zone. The dates come from the calendar, because it includes the changes for
    Christmas and New Year and the map does not.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        user_postcode = kwargs.get("postcode")
        user_paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(user_postcode)
        check_paon(user_paon)

        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"

        address = self._find_address(session, user_postcode, user_paon)
        zone, calendar_id = self._find_zone(session, address)

        response = session.get(CALENDAR_URL.format(calendar_id), timeout=30)
        response.raise_for_status()
        if not response.content.startswith(b"%PDF"):
            raise ValueError(f"Pendle's calendar for zone {zone} is not available.")
        collections = self._read_calendar(response.content, zone)

        today = datetime.now().date()
        bins = [
            {"type": bin_type, "collectionDate": date.strftime(date_format)}
            for date, bin_type in sorted(collections)
            if date >= today
        ]
        if not bins:
            raise ValueError(f"Pendle's calendar for zone {zone} has no dates left.")
        return {"bins": bins}

    @staticmethod
    def _find_address(session, postcode, paon):
        addresses = []
        number, pages = 1, 1
        while number <= pages:
            response = session.get(
                ADDRESS_URL,
                params={
                    "address": "",
                    "postcode": postcode,
                    "page": number,
                    "size": 25,
                    "client": "pendle",
                },
                timeout=30,
            )
            response.raise_for_status()
            results = response.json().get("Results") or {}
            found = (results.get("Addresses") or {}).get("Address") or []
            addresses += found if isinstance(found, list) else [found]
            pages = int((results.get("MetaData") or {}).get("TotalPages") or 1)
            number += 1
        if not addresses:
            raise ValueError(f"Pendle has no addresses for postcode {postcode}")

        # "PENDLE STOVES, 40, ALBERT ROAD": a business name can come before the number, so
        # read the address from the part the user gave. Flats keep their full address.
        def from_wanted_part(item):
            parts = item["FullAddress"].split(", ")
            if re.match(r"(FLAT|APARTMENT|UNIT)\b", parts[0], re.IGNORECASE):
                return item["FullAddress"]
            wanted = re.split(r"[\s,]", str(paon).strip())[0].upper()
            for i, part in enumerate(parts[:-1]):
                if part.split(" ")[0].upper() == wanted:
                    return ", ".join(parts[i:])
            return item["FullAddress"]

        try:
            return select_unique_address(
                addresses, paon, label=lambda item: item["FullAddress"]
            )
        except ValueError:
            return select_unique_address(addresses, paon, label=from_wanted_part)

    @staticmethod
    def _find_zone(session, address):
        x, y = float(address["X"]), float(address["Y"])
        response = session.get(
            MAP_URL,
            params={
                "service": "WMS",
                "version": "1.1.1",
                "request": "GetFeatureInfo",
                "layers": "none",
                "styles": "",
                "srs": "EPSG:27700",
                "bbox": f"{x - 50},{y - 50},{x + 50},{y + 50}",
                "width": 1000,
                "height": 1000,
                "query_layers": f"rasters:0,annotations:0,{MAP_LAYER}",
                "info_format": "application/json",
                "x": 500,
                "y": 500,
            },
            timeout=30,
        )
        response.raise_for_status()
        zones = set()
        for feature in response.json():
            link = re.search(r"/downloads/file/(\d+)/", feature.get("urls") or "")
            if feature.get("layerId") == MAP_LAYER and link:
                zones.add((str(feature["location"]).strip(), link.group(1)))
        if len(zones) != 1:
            raise ValueError(
                f"Pendle's map shows {len(zones) or 'no'} collection zones for "
                f"{address['FullAddress']}"
            )
        return zones.pop()

    @staticmethod
    def _read_calendar(content, zone):
        with pdfplumber.open(io.BytesIO(content)) as pdf:
            page = pdf.pages[0]
            text = page.extract_text()
            # The table is on the left half; upright text only (there is a tilted sticker)
            table = page.crop((0, 0, page.width / 2, page.height)).filter(
                lambda o: o["object_type"] != "char" or o["upright"]
            )
            words = table.extract_words()

        if not re.search(rf"\bZone {re.escape(zone)}\b", text):
            raise ValueError(f"Pendle's calendar is not the one for zone {zone}")
        day = re.search(r"collection day is (\w+day)", text)
        if not day:
            raise ValueError("Pendle's calendar does not say which day it is for")
        weekday = WEEKDAYS.index(day.group(1))

        headings = {}
        for word in words:
            if word["text"] in COLUMNS and word["text"] not in headings:
                headings[word["text"]] = word
        if len(headings) != len(COLUMNS):
            raise ValueError("Pendle's calendar has a different layout")
        # Middle of a column: the headings differ in width, so use the line they are on
        columns = {}
        for name, word in headings.items():
            line = [w for w in words if abs(w["top"] - word["top"]) < 3]
            following = [
                h["x0"] for h in headings.values() if h["x0"] > word["x0"]
            ]
            limit = min(following, default=page.width)
            right = max(w["x1"] for w in line if word["x0"] <= w["x0"] < limit)
            columns[name] = (word["x0"] + right) / 2

        collections = []
        months = []
        for word in words:
            month = MONTHS.get(word["text"][:3].lower())
            row = [w for w in words if abs(w["top"] - word["top"]) < 5]
            year = [
                w
                for w in row
                if re.fullmatch(r"20\d\d", w["text"])
                and 0 < w["x0"] - word["x0"] < 60
            ]
            if not month or not year:
                continue
            year = year[0]
            months.append((int(year["text"]), month))
            for item in row:
                if item["x0"] <= year["x1"] or not item["text"].strip("/"):
                    continue
                if not re.fullmatch(r"/?\d{1,2}(/\d{1,2})*/?", item["text"]):
                    raise ValueError("Pendle's calendar has a different layout")
                middle = (item["x0"] + item["x1"]) / 2
                name = min(columns, key=lambda c: abs(columns[c] - middle))
                for number in re.findall(r"\d+", item["text"]):
                    date = datetime(int(year["text"]), month, int(number)).date()
                    collections.append((date, COLUMNS[name]))
        if not collections:
            raise ValueError("No dates found in Pendle's calendar")

        # Food waste goes every week on the usual day. In a week when the other bin moves
        # for a holiday the calendar does not say when food waste goes, so leave that out.
        if re.search(r"Food waste collection EVERY", text):
            moved = [d for d, _ in collections if d.weekday() != weekday]
            first, last = min(months), max(months)
            date = datetime(first[0], first[1], 1).date()
            date += timedelta(days=(weekday - date.weekday()) % 7)
            while (date.year, date.month) <= last:
                if not any(abs((date - other).days) <= 3 for other in moved):
                    collections.append((date, "Food waste"))
                date += timedelta(days=7)
        return collections
