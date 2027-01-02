import io
import json
import re
from datetime import date, datetime, timedelta

import pdfplumber
import requests
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

SITE = "https://hertsmere-services.onmats.com"
AJAX = {"X-Requested-With": "XMLHttpRequest"}
# Each calendar PDF labels its weeks W1 or W2 and gives this key
WEEK_BINS = {"W1": {"Refuse", "Food"}, "W2": {"Recycling", "Green", "Food"}}
MONTHS = {date(2000, m, 1).strftime("%B"): m for m in range(1, 13)}
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday")
# A row of the Christmas table, e.g. "Tuesday 22 December Monday 21 or Tuesday 22 December*"
CHRISTMAS_ROW = re.compile(
    rf"^(?:{'|'.join(WEEKDAYS)}) (\d{{1,2}}) (December|January) "
    r"(No change|\w+day (\d{1,2}).*)$"
)


def read_weeks(words: list, page_width: float) -> dict:
    """Map each week's Monday to "W1" or "W2" from a calendar page's words.

    The page holds two columns of month grids, each row led by its week label.
    """
    weeks = {}
    for left in (True, False):
        column = [w for w in words if (w["x0"] < page_width / 2) == left]
        rows = {}
        for word in sorted(column, key=lambda w: (round(w["top"]), w["x0"])):
            rows.setdefault(round(word["top"]), []).append(word["text"])
        month = None
        for row in rows.values():
            if len(row) >= 2 and row[0] in MONTHS and row[1].isdigit():
                month = (int(row[1]), MONTHS[row[0]])
            elif month and len(row) >= 2 and row[0] in WEEK_BINS and row[1].isdigit():
                first = date(*month, int(row[1]))
                weeks[first - timedelta(days=first.weekday())] = row[0]
    return weeks


def read_christmas_changes(text: str, new_year: int) -> dict:
    """Map usual dates to revised ones from the Christmas table.

    Where the council gives two days, the first is used: that is when it asks
    for the bin to be put out.
    """
    changes = {}
    for line in text.splitlines():
        row = CHRISTMAS_ROW.match(line.strip())
        if not row:
            continue
        day, month, revised, revised_day = row.groups()
        year = new_year - 1 if month == "December" else new_year
        usual = date(year, MONTHS[month], int(day))
        if revised == "No change":
            changes[usual] = usual
            continue
        revised_month = re.search(r"December|January", revised).group()
        year = new_year - 1 if revised_month == "December" else new_year
        changes[usual] = date(year, MONTHS[revised_month], int(revised_day))
    return changes


def collection_date(usual: date) -> date:
    """Move a collection a day later for each bank holiday up to it that week."""
    monday = usual - timedelta(days=usual.weekday())
    holidays_so_far = sum(
        bool(is_holiday(monday + timedelta(days=offset), Region.ENG))
        for offset in range(usual.weekday() + 1)
    )
    return usual + timedelta(days=holidays_so_far)


def build_collections(rounds: dict, weeks: dict, changes: dict, today: date) -> list:
    """Dated collections for rounds given as {bin type: usual weekday name}."""
    bins = []
    for monday, week in sorted(weeks.items()):
        for bin_type, weekday in rounds.items():
            if bin_type not in WEEK_BINS[week]:
                continue
            usual = monday + timedelta(days=WEEKDAYS.index(weekday))
            if usual in changes:
                # The council collects no garden waste over the Christmas weeks
                if bin_type == "Green":
                    continue
                collected = changes[usual]
            else:
                collected = collection_date(usual)
            if collected >= today:
                bins.append((collected, bin_type))
    return [
        {"type": bin_type, "collectionDate": collected.strftime(date_format)}
        for collected, bin_type in sorted(bins)
    ]


def calendar_letter(round_names: list) -> str:
    """Which of the council's calendars (A, B or NARROW) the rounds follow."""
    if any("narrow" in name.lower() for name in round_names):
        return "NARROW"
    letters = {name.split()[-1] for name in round_names if name.split()} & {"A", "B"}
    if len(letters) != 1:
        raise ValueError(f"Cannot tell which calendar applies to {round_names}")
    return letters.pop()


def read_calendar(url: str) -> tuple:
    """(weeks, Christmas changes) from one calendar PDF."""
    response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    response.raise_for_status()
    weeks, texts = {}, []
    with pdfplumber.open(io.BytesIO(response.content)) as pdf:
        for page in pdf.pages:
            weeks.update(read_weeks(page.extract_words(), page.width))
            texts.append(page.extract_text() or "")
    if not weeks:
        raise ValueError(f"No collection weeks found in {url}")
    text = "\n".join(texts)
    if "Christmas" not in url:
        return weeks, {}
    changes = read_christmas_changes(text, min(weeks).year + (min(weeks).month == 12))
    if not changes:
        raise ValueError(f"No Christmas changes found in {url}")
    return weeks, changes


def load_content(session: requests.Session, url: str) -> tuple:
    """(soup, token) of a page: the portal sends an empty page, then its content as JSON."""
    response = session.get(url, timeout=30)
    response.raise_for_status()
    token = re.search(r"var CSRF = '([0-9a-f]+)'", response.text)
    if not token:
        raise ValueError("The council's round search has changed or is unavailable.")
    content = session.post(
        response.url,
        data={"_update_page_content_request": 1, "form_check_ajax": token.group(1)},
        headers=AJAX,
        timeout=30,
    )
    content.raise_for_status()
    return BeautifulSoup(content.json()["data"], "html.parser"), token.group(1)


def find_addresses(session, form, token: str, postcode: str) -> list:
    """(id, address) pairs that the address box suggests for a postcode."""
    box = form.find(attrs={"data-instance_name": re.compile("type_ahead")})
    params = json.loads(box["data-params"])
    query = form["data-submit_destination"].split("?", 1)[1]
    response = session.post(
        f"{SITE}/w/ajax?{query}&ajax_action=html_get_type_ahead_results",
        data={
            "levels": params["levels"],
            "search_string": postcode,
            "display_limit": 200,  # the page asks for 15 at a time,
            "form_check_ajax": token,
        },
        headers=AJAX,
        timeout=30,
    )
    response.raise_for_status()
    results = BeautifulSoup(response.text, "html.parser")
    return [
        (item["data-id"], item.get_text(" ", strip=True))
        for item in results.select("li[data-id]")
        if item["data-id"] != "load_more"
    ]


def find_rounds(session, form, token: str, address_id: str) -> BeautifulSoup:
    """Submit the form for one address and return the page with its rounds."""
    fields = {
        field["name"]: field.get("value", "")
        for field in form.find_all("input", attrs={"name": True})
    }
    fields[form.find("input", class_="relation_path_value")["name"]] = address_id
    fields.update({"_update_page_content_request": 1, "form_check_ajax": token})
    response = session.post(
        SITE + form["data-submit_destination"],
        data=fields,
        headers=AJAX,
        timeout=30,
    )
    response.raise_for_status()
    return BeautifulSoup(response.json().get("data") or "", "html.parser")


class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    def parse_data(self, page: str, **kwargs) -> dict:
        paon = kwargs.get("paon") or kwargs.get("house_number")
        postcode = kwargs.get("postcode")
        check_paon(paon)
        check_postcode(postcode)
        # The search only finds postcodes written with a space
        postcode = re.sub(r"\s+", "", postcode).upper()
        postcode = f"{postcode[:-3]} {postcode[-3:]}"

        session = requests.Session()
        session.headers["User-Agent"] = "Mozilla/5.0"
        soup, token = load_content(session, f"{SITE}/w/webpage/round-search")
        form = soup.find("form", attrs={"data-submit_destination": True})
        if not form:
            raise ValueError("The council's round search shows no address search.")
        addresses = find_addresses(session, form, token, postcode)
        address_id, _ = select_unique_address(addresses, paon, lambda a: a[1])
        soup = find_rounds(session, form, token, address_id)

        # The table structure is: [Bin Type, Collection Day, Round Name]
        table = soup.find("table", class_="table listing table-striped")
        if not table:
            raise ValueError("Collection schedule table not found.")
        rows = [
            [cell.get_text(strip=True) for cell in row.find_all("td")]
            for row in table.find("tbody").find_all("tr")
        ]
        # A home without a round, such as garden waste, has "Not entered-" as its day
        rows = [
            row for row in rows if len(row) >= 3 and not row[1].startswith("Not entered")
        ]
        rounds = {row[0]: row[1] for row in rows}
        letter = calendar_letter([row[2] for row in rows])

        links = [
            link["href"]
            for link in soup.find_all("a", href=True)
            if re.search(rf"Calendar {letter}\b", link.get_text(" ", strip=True))
        ]
        if not links:
            raise ValueError(f"No calendar {letter} found on the council's page")
        weeks, changes = {}, {}
        for url in links:
            calendar_weeks, calendar_changes = read_calendar(url)
            weeks.update(calendar_weeks)
            changes.update(calendar_changes)

        bins = build_collections(rounds, weeks, changes, datetime.now().date())
        if not bins:
            raise ValueError("The council's calendars hold no upcoming collections")
        return {"bins": bins}
