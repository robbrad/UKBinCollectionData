import re

import requests

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

# The services behind https://www.leeds.gov.uk/bins-and-recycling/check-your-bin-day
API_URL = "https://api.leeds.gov.uk/public/"
API_KEY = "ad8dd80444fe45fcad376f82cf9a5ab4"
# The address search also covers places just outside Leeds. Its own start with this code
LEEDS_PREFIX = "4720L"
# How many flats at one house number to compare before asking for the flat
MAX_FLATS = 8


def tidy(text: str) -> str:
    """'Flat 3,  12 St. John's Road' -> 'FLAT 3 12 ST JOHNS ROAD'"""
    return " ".join(re.sub(r"['.]", "", str(text or "")).replace(",", " ").split()).upper()


def strip_ending(text: str, ending: str) -> str:
    """Take a postcode, town or locality off the end, unless nothing would be left."""
    return text[: -len(ending) - 1] if ending and text.endswith(" " + ending) else text


def address_parts(item: dict) -> list:
    """The comma separated parts of an address up to and including the street."""
    parts = [tidy(part) for part in item["displayAddress"].split(",")]
    street = tidy(item.get("street"))
    for i, part in enumerate(parts):
        if street and (part == street or part.endswith(" " + street)):
            return parts[: i + 1]
    return parts


def starting_points(item: dict) -> list:
    """
    The ways an address can be written, whole address first. The council puts a business,
    flat or house name before the number: 'FOX LAIR, 3 BRACKEN PARK' is also
    '3 BRACKEN PARK'. The street on its own is left out, as it says nothing about the home.
    """
    parts = address_parts(item)
    street = tidy(item.get("street"))
    texts = [" ".join(parts[i:]) for i in range(len(parts)) if i == 0 or parts[i] != street]
    # 'FIRST FLOOR FLAT 3' is also 'FLAT 3'
    return texts + [
        re.sub(r"^\w+ FLOOR (?=FLAT \w)", "", text)
        for text in texts
        if re.match(r"\w+ FLOOR FLAT \w", text)
    ]


def find_matches(addresses: list, wanted: str) -> list:
    """(address, matching text) for every address that `wanted` is the start of."""
    found = []
    for item in addresses:
        text = strip_ending(tidy(wanted), tidy(item.get("postcode")))
        text = strip_ending(text, tidy(item.get("postcode")).replace(" ", ""))
        text = strip_ending(text, tidy(item.get("town")))
        text = strip_ending(text, tidy(item.get("locality")))
        pattern = re.compile(rf"{re.escape(text)}(?![\w-])")
        match = next((t for t in starting_points(item) if pattern.match(t)), None)
        if match:
            found.append((item, match))
    return found


def choose_addresses(addresses: list, wanted: str) -> list:
    """
    Find the address the user asked for, or raise ValueError.
        :param addresses: the council's address records
        :param wanted: house number, name, or the start of the address
        :return: one address, or all those in the one building with that number or name
    """
    matches = find_matches(addresses, wanted)
    flat = re.match(r"(?:FLAT|APARTMENT|APT|UNIT) (\d+[A-Z]? .+)$", tidy(wanted))
    if not matches and flat:
        # Some blocks are listed as '56 ARENA VILLAGE, JACOB STREET' and not 'FLAT 56'.
        # 'Flat 2, Newton Road' must not get the house at 2 Newton Road
        matches = [
            (item, text)
            for item, text in find_matches(addresses, flat.group(1))
            if not re.fullmatch(rf"\d+[A-Z]? {re.escape(tidy(item.get('street')))}", text)
        ]

    listed = [item["displayAddress"] for item, _ in matches]
    if not matches:
        raise ValueError(
            f"No address starting with '{wanted}' was found. Addresses found: "
            + "; ".join(item["displayAddress"] for item in addresses[:10])
        )
    if len({text for _, text in matches}) > 1:
        raise ValueError(
            f"'{wanted}' matches {len(matches)} addresses, so give more of the address: "
            + "; ".join(listed[:10])
        )
    # The house itself goes before the flats and businesses in it
    whole = [item for item, text in matches if " ".join(address_parts(item)) == text]
    return whole if len(whole) == 1 else [item for item, _ in matches]


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the base
    class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        session = requests.Session()
        session.headers.update(
            {
                "ocp-apim-subscription-key": API_KEY,
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36",
            }
        )

        uprn = kwargs.get("uprn")
        if uprn:
            bins = self.get_bins(session, uprn)
        else:
            bins = self.find_bins(
                session,
                kwargs.get("postcode"),
                kwargs.get("paon") or kwargs.get("house_number"),
            )
        if not bins:
            raise ValueError("The council has no bin collection dates for this address")
        return {"bins": bins}

    def find_bins(self, session, postcode: str, house: str) -> list:
        """Find the home with the address search of the council's bin day page."""
        if not postcode:
            raise ValueError("Give a UPRN, or a postcode and house number or name.")
        if not tidy(house):
            raise ValueError("Invalid house number. Please check the provided PAON.")

        response = session.get(
            API_URL + "addresses/v1/addresses", params={"query": postcode}, timeout=30
        )
        response.raise_for_status()
        compact = re.sub(r"\s", "", postcode).upper()
        addresses = [
            item
            for item in response.json()
            if item["lpiKey"].startswith(LEEDS_PREFIX)
            and re.sub(r"\s", "", item["postcode"] or "").upper() == compact
        ]
        if not addresses:
            raise ValueError(f"No addresses found for postcode {postcode}")

        chosen = {item["uprn"]: item for item in choose_addresses(addresses, house)}
        listed = "; ".join(item["displayAddress"] for item in list(chosen.values())[:10])
        if len(chosen) > MAX_FLATS:
            raise ValueError(
                f"'{house}' matches {len(chosen)} addresses, so give more of the address: {listed}"
            )

        # Several flats at one number are fine as long as they all have the same dates
        answers = []
        for uprn, item in chosen.items():
            bins = self.get_bins(session, uprn)
            if not bins and item.get("organisation") and len(chosen) > 1:
                continue  # a business without council bins
            if bins not in answers:
                answers.append(bins)
        if len(answers) > 1:
            raise ValueError(
                f"'{house}' matches {len(chosen)} addresses with different collections, "
                f"so give more of the address: {listed}"
            )
        return answers[0] if answers else []

    def get_bins(self, session, uprn: str) -> list:
        """Collections in the next eight weeks, in date order."""
        today = datetime.now()
        response = session.get(
            API_URL + "waste/v1/BinsDays",
            params={
                "uprn": uprn,
                "startDate": today.strftime("%Y-%m-%d"),
                "endDate": (today + timedelta(weeks=8)).strftime("%Y-%m-%d"),
            },
            timeout=30,
        )
        response.raise_for_status()
        collections = sorted(response.json(), key=lambda c: (c["date"], c["type"]))
        return [
            {
                "type": collection["type"],
                "collectionDate": datetime.strptime(
                    collection["date"], "%Y-%m-%dT%H:%M:%S"
                ).strftime(date_format),
            }
            for collection in collections
        ]
