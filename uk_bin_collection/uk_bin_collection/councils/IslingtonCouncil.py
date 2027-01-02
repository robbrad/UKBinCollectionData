import re
from datetime import date, datetime, timedelta
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import (
    check_postcode,
    check_uprn,
    date_format,
    matching_addresses,
)
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

URL = "https://www.islington.gov.uk/your-area"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
}
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MAX_HOMES = 8  # homes to compare when a house number covers several flats
HOLIDAY = re.compile(r"christmas|new year|easter|bank holiday", re.I)


def parse_day(text, today):
    """Turn "Friday 8 January" into the date nearest to today that is on that weekday."""
    match = re.search(rf"({'|'.join(WEEKDAYS)})\s+(\d{{1,2}})\s+([A-Za-z]+)", text)
    if not match:
        return None
    candidates = []
    for year in (today.year - 1, today.year, today.year + 1):
        try:
            day = datetime.strptime(
                f"{match.group(2)} {match.group(3)} {year}", "%d %B %Y"
            ).date()
        except ValueError:
            continue
        if day.weekday() == WEEKDAYS.index(match.group(1)):
            candidates.append(day)
    return min(candidates, key=lambda d: abs(d - today), default=None)


def tidy(text):
    """The council writes 15-17 Exmouth Market as "15 17, EXMOUTH MARKET"."""
    return re.sub(r"(?<=\d)\s*-\s*(?=\d)", " ", str(text or "")).strip()


def building_numbers(address):
    """
    The building's number with its street, without the flat or name in front of it:
    "UNIT 1, 397 399, HORNSEY ROAD, LONDON, N19 4DX" gives "397, HORNSEY ROAD, ..." and
    "399, HORNSEY ROAD, ...". Empty if the part before the street is a flat's own number.
    """
    parts = [part.strip() for part in tidy(address).split(",")]
    if len(parts) < 4 or re.search(r"\b(flat|apartment|unit|room|studio)\b", parts[-4], re.I):
        return []
    numbers = re.search(r"(?:\b\d+[A-Z]? )?\b\d+[A-Z]?$", parts[-4], re.I)
    return [", ".join([n] + parts[-3:]) for n in numbers.group().split()] if numbers else []


def select_homes(options, paon):
    """
    The (uprn, address) pairs a house number or name can mean: several if it is a building
    with flats. Addresses read "FLAT 3, 12, HIGH STREET, LONDON, N1 1AA".
    """
    wanted = tidy(paon)
    if not wanted:
        raise ValueError("A house number or name is needed to choose an address.")
    homes = matching_addresses(options, wanted, lambda o: tidy(o[1]))

    # "Flat 70, Bennett Court" is listed as "70, BENNETT COURT, AXMINSTER ROAD, LONDON, N7 6BD"
    flat = re.match(r"(?:flat|apartment|apt)\s+(\w+[\s,]+\w.*)", wanted, re.I)
    if not homes and flat:
        in_building = [o for o in options if len(o[1].split(",")) >= 5]
        homes = matching_addresses(in_building, flat.group(1), lambda o: o[1])

    if not homes and wanted[0].isdigit():
        homes = [o for o in options if matching_addresses(building_numbers(o[1]), wanted)]

    if not homes:
        raise ValueError(
            f"No address matching '{wanted}' was found. Addresses found: "
            + "; ".join(address for _, address in options[:10])
        )
    return homes


class CouncilClass(AbstractGetBinDataClass):
    def get_page(self, **params):
        response = requests.get(URL, params=params, headers=HEADERS, timeout=30)
        response.raise_for_status()
        return BeautifulSoup(response.text, "html.parser")

    def find_homes(self, postcode, paon):
        """Look the home up in the address list the council's own page gives for a postcode."""
        select = self.get_page(Postcode=postcode).find("select", {"name": "Uprn"})
        options = [
            (option["value"], option.get_text(" ", strip=True))
            for option in (select.find_all("option") if select else [])
            if option.get("value")
        ]
        if not options:
            raise ValueError(f"No addresses found for postcode {postcode}")
        return select_homes(options, paon)

    def get_services(self, soup):
        """The weekly collections on a home's page, as (bin type, weekdays) pairs."""
        heading = soup.find(string="Waste and recycling collections")
        content = (
            heading.find_next("div", class_="m-toggle-content") if heading else None
        )
        # e.g. "Mixed dry recycling - recycling bags, collected every week on Thursday, Saturday"
        services = set()
        for item in content.find_all("li") if content else []:
            text = re.sub(r"\s+", " ", item.get_text(" ", strip=True))
            match = re.match(r"(.+?) - .*collected every week on (.+)", text)
            if match:
                days = tuple(d for d in WEEKDAYS if d in match.group(2))
                services.add((match.group(1), days))
        return services

    def get_changed_days(self, soup, today):
        """
        Around holidays the page links to a notice with a table of usual and changed
        collection days. Returns {usual date: changed date}, with None for a day in
        that period that the table says nothing about.
        """
        links = [
            link["href"]
            for alert in soup.find_all("div", class_="m-alert")
            if "bin collection" in alert.get_text(" ").lower()
            and HOLIDAY.search(alert.get_text(" "))
            for link in alert.find_all("a", href=True)
        ]
        if not links:
            return {}

        response = requests.get(urljoin(URL, links[0]), headers=HEADERS, timeout=30)
        response.raise_for_status()
        changes = {}
        for table in BeautifulSoup(response.text, "html.parser").find_all("table"):
            if "usual collection day" not in table.get_text(" ").lower():
                continue
            for row in table.find_all("tr"):
                cells = [c.get_text(" ", strip=True) for c in row.find_all(["td", "th"])]
                usual = parse_day(cells[0], today) if len(cells) == 2 else None
                if not usual:
                    continue
                changed = parse_day(cells[1], today)
                if not changed and "no change" not in cells[1].lower():
                    raise ValueError(f"Could not read the changed day: {cells}")
                changes[usual] = changed or usual
        if not changes:
            raise ValueError("Could not read Islington's holiday collection days")
        # Often only Monday to Friday are listed. Other days may have moved as well.
        day, last = min(changes), max(changes.values())
        while day <= last:
            changes.setdefault(day, None)
            day += timedelta(days=1)
        return changes

    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        postcode = kwargs.get("postcode")
        paon = kwargs.get("paon") or kwargs.get("house_number")
        check_postcode(postcode)
        if uprn or not paon:
            check_uprn(uprn)
            homes = [(uprn, f"UPRN {uprn}")]
        else:
            homes = self.find_homes(postcode, paon)
        names = "; ".join(address for _, address in homes[:10])
        if len(homes) > MAX_HOMES:
            raise ValueError(
                f"'{paon}' matches {len(homes)} addresses, so give more of the address: {names}"
            )

        # A building's number without the flat is enough if its flats have the same
        # collections. Some flats have none listed.
        services = set()
        for home_uprn, _ in homes:
            soup = self.get_page(Postcode=postcode, Uprn=home_uprn)
            found = self.get_services(soup)
            if services and found and found != services:
                raise ValueError(
                    f"'{paon}' matches addresses with different collections, "
                    f"so give more of the address: {names}"
                )
            services = services or found
        if not services:
            raise ValueError(f"No weekly collections found for {names}")

        # The council gives weekdays, not dates: list the next two weeks. Start in the
        # past, as a collection due last week may have moved to a day still to come.
        today = date.today()
        end = today + timedelta(days=14)
        changes = self.get_changed_days(soup, today)
        collections = set()
        for offset in range(-7, 15):
            usual = today + timedelta(days=offset)
            actual = changes.get(usual, usual)
            if actual and today <= actual <= end:
                for bin_type, days in services:
                    if WEEKDAYS[usual.weekday()] in days:
                        collections.add((actual, bin_type))

        if not collections:
            raise ValueError(f"No collection dates found for {names}")

        return {
            "bins": [
                {"type": bin_type, "collectionDate": day.strftime(date_format)}
                for day, bin_type in sorted(collections)
            ]
        }
