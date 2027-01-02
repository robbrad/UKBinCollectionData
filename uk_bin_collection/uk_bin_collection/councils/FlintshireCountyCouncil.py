from collections import Counter

import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass
from uk_bin_collection.uk_bin_collection.intermediate_certificate import (
    IntermediateCertificateAdapter,
)

# Flintshire's server does not send the intermediate that signed its certificate:
# Sectigo Public Server Authentication CA OV R36, valid to March 2036.
SECTIGO_OV_R36_INTERMEDIATE = """-----BEGIN CERTIFICATE-----
MIIGTDCCBDSgAwIBAgIQLBo8dulD3d3/GRsxiQrtcTANBgkqhkiG9w0BAQwFADBf
MQswCQYDVQQGEwJHQjEYMBYGA1UEChMPU2VjdGlnbyBMaW1pdGVkMTYwNAYDVQQD
Ey1TZWN0aWdvIFB1YmxpYyBTZXJ2ZXIgQXV0aGVudGljYXRpb24gUm9vdCBSNDYw
HhcNMjEwMzIyMDAwMDAwWhcNMzYwMzIxMjM1OTU5WjBgMQswCQYDVQQGEwJHQjEY
MBYGA1UEChMPU2VjdGlnbyBMaW1pdGVkMTcwNQYDVQQDEy5TZWN0aWdvIFB1Ymxp
YyBTZXJ2ZXIgQXV0aGVudGljYXRpb24gQ0EgT1YgUjM2MIIBojANBgkqhkiG9w0B
AQEFAAOCAY8AMIIBigKCAYEApkMtJ3R06jo0fceI0M52B7K+TyMeGcv2BQ5AVc3j
lYt76TvHIu/nNe22W/RJXX9rWUD/2GE6GF5x0V4bsY7K3IeJ8E7+KzG/TGboySfD
u+F52jqQBbY62ofhYjMeiAbLI02+FqwHeM8uIrUtcX8b2RCxF358TB0NHVccAXZc
FYgZndZCeXxjuca7pJJ20LLUnXtgXcjAE1vY4WvbReW0W6mkeZyNGdmpTcFs5Y+s
yy6LtE5Zocji9J9NlNnReox2RWVyEXpA1ChZ4gqN+ZpVSIQ0HBorVFbBKyhdZyEX
gZgNSNtBRwxqwIzJePJhYd4ZUhO1vk+/uP3nwDk0p95q/j7naXNCSvESnrHPypaB
WRK066nKfPRPi9m9kIOhMdYfS8giFRTcdgL24Ycilj7ecAK9Trh0VbjwouJ4WH+x
bt47u68ZFCD/ac55I0DNHkCpaPruj6e9Rmr7K46wZDAYXuEAqB7tGG/jd6JAA+H2
O44CV98NRsU213f1kScIZntNAgMBAAGjggGBMIIBfTAfBgNVHSMEGDAWgBRWc1hk
lfmSGrASKgRieaFAFYghSTAdBgNVHQ4EFgQU42Z0u3BojSxdTg6mSo+bNyKcgpIw
DgYDVR0PAQH/BAQDAgGGMBIGA1UdEwEB/wQIMAYBAf8CAQAwHQYDVR0lBBYwFAYI
KwYBBQUHAwEGCCsGAQUFBwMCMBsGA1UdIAQUMBIwBgYEVR0gADAIBgZngQwBAgIw
VAYDVR0fBE0wSzBJoEegRYZDaHR0cDovL2NybC5zZWN0aWdvLmNvbS9TZWN0aWdv
UHVibGljU2VydmVyQXV0aGVudGljYXRpb25Sb290UjQ2LmNybDCBhAYIKwYBBQUH
AQEEeDB2ME8GCCsGAQUFBzAChkNodHRwOi8vY3J0LnNlY3RpZ28uY29tL1NlY3Rp
Z29QdWJsaWNTZXJ2ZXJBdXRoZW50aWNhdGlvblJvb3RSNDYucDdjMCMGCCsGAQUF
BzABhhdodHRwOi8vb2NzcC5zZWN0aWdvLmNvbTANBgkqhkiG9w0BAQwFAAOCAgEA
BZXWDHWC3cubb/e1I1kzi8lPFiK/ZUoH09ufmVOrc5ObYH/XKkWUexSPqRkwKFKr
7r8OuG+p7VNB8rifX6uopqKAgsvZtZsq7iAFw04To6vNcxeBt1Eush3cQ4b8nbQR
MQLChgEAqwhuXp9P48T4QEBSksYav7+aFjNySsLYlPzNqVM3RNwvBdvp6vgDtGwc
xlKQZVuuNVIaoYyls8swhxDeSHKpRdxRauTLZ+pl+wGvy0pnrLEJGSz9mOEmfbod
e/XopR2NGqaHJ6bIjyxPu6UtyQGI26En7UAEozACrHz06Nx2jTAY9E6NeB6XuobE
wLK025ZRmvglcURG1BrV24tGHHTgxCe8M3oGlpUSMTKQ2dkgljZVYt+gKdFtWELZ
MuRdi+X3XsrR8LFz+aLUiDRfQqhmw3RxjIyVKvvu9UPYY1nsvxYmFnUSeM+2q1z/
iPUry+xDY9MC6+IhleKT094VKdFVp7LXH42+wvU+17lRolQ2mK2N/nBLVBwaIhib
QXw4VYKwB86Bc6eS6iqsc94KEgD/U4VsjmgfhK+Xp4NM+VYzTTa3QeV3p8xOM0cw
q1p8oZFA+OBcz3FYWpDIe5j0NWKlw9hXsTyPY/HeZUV59akskSOSRSmDfe8wJDPX
58uB9/7lud0G3x0pxQAcffP0ayKavNwDTw4UfJ34cEw=
-----END CERTIFICATE-----
"""
FLINTSHIRE_URL = "https://digital.flintshire.gov.uk"
REQUEST_TIMEOUT = 30
# The bin day lookup keeps showing the usual dates over Christmas: the changed ones are here
CHRISTMAS_URL = (
    "https://www.flintshire.gov.uk/en/Resident/Contact-Us/"
    "Christmas-and-New-Year-Opening-Times.aspx"
)


def flintshire_session() -> requests.Session:
    session = requests.Session()
    session.mount(
        FLINTSHIRE_URL, IntermediateCertificateAdapter(SECTIGO_OV_R36_INTERMEDIATE)
    )
    return session


def address_labels(row: dict) -> list:
    """The ways to write one address from the council list."""
    full = row["FULLADD"]
    labels = [full]
    # A named house with a number is listed as "Name,6, Street": also match from the number
    house = row.get("HOUSENUMBER") or ""
    name, _, number = house.rpartition(",")
    if name and number.strip()[:1].isdigit():
        labels.append(full.replace(house, number.strip(), 1))
    return labels


def find_uprn(session: requests.Session, postcode: str, paon: str) -> str:
    """Find the UPRN of one home with the address search of the bin day page."""
    # A search by postcode alone leaves homes out of a long list without saying so
    response = session.get(
        f"{FLINTSHIRE_URL}/FCC_BinDay/Home/FindAddresses",
        params={"part": paon, "pcode": postcode},
        timeout=REQUEST_TIMEOUT,
    )
    # The search answers with this server error when it finds nothing
    if response.status_code == 500 and "Parameter name: source" in response.text:
        raise ValueError(f"No address '{paon}' found in {postcode}")
    response.raise_for_status()

    # The search also returns postcodes that only start with the one asked for
    wanted_postcode = postcode.replace(" ", "").upper()
    rows = [
        row
        for row in response.json()
        if (row.get("POSTCODE") or "").replace(" ", "").upper() == wanted_postcode
    ]

    # Every home is listed twice, in English and in Welsh, with the same UPRN
    matches = {
        row["UNIQUEIDENTIFIER"]: row["FULLADD"]
        for row in rows
        if matching_addresses(address_labels(row), paon)
    }
    if not matches:
        raise ValueError(f"No address starting with '{paon}' found in {postcode}")
    if len(matches) > 1:
        raise ValueError(
            f"'{paon}' matches {len(matches)} addresses, so give more of the address: "
            + "; ".join(list(matches.values())[:10])
        )
    return next(iter(matches))


def read_day(text: str, today: datetime):
    """Read "Friday 25 December": the weekday tells which year it is. None if no year fits."""
    words = " ".join(text.split())
    for year in (today.year, today.year + 1, today.year - 1):
        try:
            day = datetime.strptime(f"{words} {year}", "%A %d %B %Y")
        except ValueError:
            continue
        # strptime accepts a weekday that does not belong to the date
        if day.strftime("%A").lower() == words.split()[0].lower():
            if abs((day - today).days) <= 180:
                return day
    return None


def read_christmas_changes(html: str, today: datetime) -> dict:
    """{usual day: changed day} from the table on the Christmas page."""
    changes = {}
    for table in BeautifulSoup(html, "html.parser").find_all("table"):
        if "collections fall on" not in table.get_text(" ", strip=True).lower():
            continue
        for row in table.find_all("tr"):
            cells = [cell.get_text(" ", strip=True) for cell in row.find_all("td")]
            if len(cells) != 2:
                continue
            usual, changed = (read_day(cell, today) for cell in cells)
            if usual and changed and abs((changed - usual).days) <= 14:
                changes[usual] = changed
    return changes


def apply_christmas_changes(bins: list) -> None:
    """Move the collections that the council changed over Christmas and New Year."""
    days = [datetime.strptime(item["collectionDate"], date_format) for item in bins]
    if not any(
        (day.month == 12 and day.day >= 20) or (day.month == 1 and day.day <= 15)
        for day in days
    ):
        return
    response = requests.get(CHRISTMAS_URL, timeout=REQUEST_TIMEOUT)
    if response.status_code == 404:  # taken down outside the season
        return
    response.raise_for_status()
    changes = read_christmas_changes(response.text, datetime.now())

    # Only move a date on the usual weekday: any other one has been changed already
    weekdays = {}
    for item, day in zip(bins, days):
        weekdays.setdefault(item["type"], Counter())[day.weekday()] += 1
    for item, day in zip(bins, days):
        usual_weekday = weekdays[item["type"]].most_common(1)[0][0]
        if day in changes and day.weekday() == usual_weekday:
            item["collectionDate"] = changes[day].strftime(date_format)


# import the wonderful Beautiful Soup and the URL grabber
class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:

        session = flintshire_session()
        user_uprn = kwargs.get("uprn")
        if not user_uprn:
            user_postcode = (kwargs.get("postcode") or "").strip()
            user_paon = str(
                kwargs.get("paon") or kwargs.get("house_number") or ""
            ).strip()
            if not user_postcode or not user_paon:
                raise ValueError(
                    "Give a UPRN, or a postcode and a house number or name."
                )
            user_uprn = find_uprn(session, user_postcode, user_paon)
        check_uprn(user_uprn)
        bindata = {"bins": []}

        URI = f"{FLINTSHIRE_URL}/FCC_BinDay/Home/Details2/{user_uprn}"

        # Make the GET request
        response = session.get(URI, timeout=REQUEST_TIMEOUT)
        response.raise_for_status()

        # Parse the HTML content
        soup = BeautifulSoup(response.content, "html.parser")

        # Adjust these tags and classes based on actual structure
        # Example for finding collection dates and types
        bin_collections = soup.find_all(
            "div", class_="col-md-12 col-lg-12 col-sm-12 col-xs-12"
        )  # Replace with actual class name

        # Read the date and bins from each row
        for collection in bin_collections:
            dates = collection.find_all("div", class_="col-lg-2 col-md-2 col-sm-2")
            bin_type = collection.find("div", class_="col-lg-3 col-md-3 col-sm-3")

            if dates[0].text.strip() == "Date of Collection":
                continue

            bin_types = bin_type.text.strip().split(" / ")
            date = dates[0].text.strip()

            # Loop through the dates for each collection type
            for bin_type in bin_types:
                # Rows like "*New Round* - Tuesday AHP" are schedule notices,
                # not an actual bin type - skip them.
                if bin_type.startswith("*"):
                    continue

                dict_data = {
                    "type": bin_type,
                    "collectionDate": date,
                }
                bindata["bins"].append(dict_data)

        if not bindata["bins"]:
            raise ValueError("No collection dates found for this address.")

        apply_christmas_changes(bindata["bins"])
        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x.get("collectionDate"), "%d/%m/%Y")
        )
        return bindata
