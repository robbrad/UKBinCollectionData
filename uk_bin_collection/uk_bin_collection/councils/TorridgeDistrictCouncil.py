from datetime import timedelta

from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.achieve_forms import AchieveFormsSession
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass


class CouncilClass(AbstractGetBinDataClass):
    """
    Torridge District Council — the old direct SOAP API at
    collections-torridge.azurewebsites.net/WebService2.asmx was retired
    (that host now only serves a staff "Digital Depot" login). The same
    underlying getRoundCalendarForUPRN webservice is now reached through
    the council's Granicus/AchieveForms self-service broker instead.

    Response changed from explicit "Mon 14 Apr" dates to relative phrases
    ("Tomorrow then every Mon", "Today then every Tue", etc.) plus an embedded
    calendar table. This parser handles the relative summary lines and the
    explicit date format ("Mon 14 Apr then every Mon"). Later dates come from
    the calendar table. Both already include bank holiday changes. A weekday on
    its own is not turned into a date.
    """

    HOSTNAME = "torridgedc-self.achieveservice.com"
    PROCESS_ID = "bb925b16-12f7-4233-9b77-c644617535f6"
    STAGE_ID = "a963b8c5-2715-4d5d-805c-18e16c033612"
    ADDRESS_LOOKUP_ID = "5a3aefaf052d9"
    CALENDAR_LOOKUP_ID = "65956fdb70ea4"

    def parse_data(self, page, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        postcode = kwargs.get("postcode")
        house = kwargs.get("paon") or kwargs.get("house_number")
        if not uprn and not (postcode and house):
            raise ValueError("A UPRN, or a postcode and house number, is required")

        initial_url = f"https://{self.HOSTNAME}/AchieveForms/"

        page_url = requests.Request(
            "GET",
            initial_url,
            params={
                "mode": "fill",
                "consentMessage": "yes",
                "form_uri": f"sandbox-publish://AF-Process-{self.PROCESS_ID}/AF-Stage-{self.STAGE_ID}/definition.json",
                "process": "1",
                "process_uri": f"sandbox-processes://AF-Process-{self.PROCESS_ID}",
                "process_id": f"AF-Process-{self.PROCESS_ID}",
            },
        ).prepare().url

        # The lookup needs a token for this form, which the session gets from page_url
        s = AchieveFormsSession(page_url=page_url)
        s.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )

        # Step 1 - session priming
        r = s.get(page_url, timeout=30)
        r.raise_for_status()
        sid_match = re.search(r'"auth-session":"([^"]+)"', r.text)
        if not sid_match:
            raise ValueError("Torridge: could not obtain AchieveForms auth session")
        sid = sid_match.group(1)

        # Step 2 - find the UPRN in the council's address list if it wasn't given
        if not uprn:
            addresses = self._run_lookup(
                s,
                sid,
                self.ADDRESS_LOOKUP_ID,
                {"Search": {"postcode_search": {"value": postcode}}},
            )
            uprn = select_unique_address(
                list(addresses.values()), house, lambda a: a["display"]
            )["uprn"]

        # Step 3 - calendar lookup by UPRN
        rows_data = self._run_lookup(
            s,
            sid,
            self.CALENDAR_LOOKUP_ID,
            {"Section 1": {"uprn": {"value": str(uprn)}}},
        )
        inner_html = rows_data.get("0", {}).get("getRoundCalendarForUPRNResponse", "")
        if not inner_html:
            raise ValueError(f"Torridge: no calendar data returned for UPRN {uprn}")

        soup = BeautifulSoup(inner_html, features="html.parser")
        data = {"bins": []}

        today = datetime.today().date()

        for b in soup.find_all(["b", "B"]):
            bin_type = b.get_text(strip=True)
            if not bin_type:
                continue
            if bin_type.lower().startswith("key"):
                break
            if re.match(r"^[A-Za-z]+\s+\d{4}$", bin_type):
                continue

            nxt = b.next_sibling
            if not isinstance(nxt, str):
                continue
            raw = nxt.strip()
            if not raw.startswith(":"):
                continue
            value = raw.lstrip(":").strip()

            if re.search(r"\bNo\b.*collection", value, re.IGNORECASE):
                continue

            base_date = self._extract_base_date(value, today)
            if base_date is None:
                continue

            data["bins"].append(
                {
                    "type": bin_type,
                    "collectionDate": base_date.strftime(date_format),
                }
            )

        for bin_type, collection_date in self._calendar_dates(soup):
            entry = {
                "type": bin_type,
                "collectionDate": collection_date.strftime(date_format),
            }
            if collection_date >= today and entry not in data["bins"]:
                data["bins"].append(entry)

        if not data["bins"]:
            raise ValueError(f"Torridge: no collection dates found for UPRN {uprn}")

        data["bins"].sort(
            key=lambda x: datetime.strptime(x.get("collectionDate"), date_format)
        )

        return data

    def _run_lookup(self, session, sid, lookup_id, form_values):
        response = session.post(
            f"https://{self.HOSTNAME}/apibroker/runLookup",
            params={
                "id": lookup_id,
                "repeat_against": "",
                "noRetry": "true",
                "getOnlyTokens": "undefined",
                "log_id": "",
                "app_name": "AF-Renderer::Self",
                "sid": sid,
            },
            json={"formValues": form_values},
            timeout=30,
        )
        response.raise_for_status()
        transformed = response.json().get("integration", {}).get("transformed", {})
        return transformed.get("rows_data") or {}

    @staticmethod
    def _colours(svg):
        fills = {shape["fill"].upper() for shape in svg.find_all(fill=True)}
        return fills - {"#FFFFFF"}

    def _calendar_dates(self, soup):
        """
        Yield (bin type, date) for every collection in the month tables. A collection day
        has a pie chart in place of its number, with a slice in the colour of each bin due.
        """
        key = {}
        for svg in soup.find_all("svg"):
            if not svg.find_parent("table"):
                for colour in self._colours(svg):
                    key[colour] = svg.title.get_text(strip=True)

        for table in soup.find_all("table", class_="newCalendarTable"):
            month = datetime.strptime(table.th.get_text(strip=True), "%B %Y").date()
            day = 0
            for row in table.find_all("tr")[2:]:  # after the month and weekday names
                for cell in row.find_all("td")[1:]:
                    svg = cell.find("svg")
                    text = "" if svg else cell.get_text(strip=True)
                    if not svg and not text:
                        continue
                    day += 1
                    if text and text != str(day):
                        raise ValueError("Torridge: the calendar layout has changed")
                    if svg:
                        for colour in self._colours(svg):
                            yield key[colour], month.replace(day=day)

    def _extract_base_date(self, value, today):
        vl = value.lower()

        if vl.startswith("today"):
            return today
        if vl.startswith("tomorrow"):
            return today + timedelta(days=1)

        explicit = re.match(r"([A-Za-z]+)\s+(\d{1,2})\s+([A-Za-z]+)", value)
        if explicit:
            day_num = explicit.group(2)
            month = explicit.group(3)
            for year in (today.year, today.year + 1):
                try:
                    parsed = datetime.strptime(
                        f"{day_num} {month} {year}", "%d %b %Y"
                    ).date()
                except ValueError:
                    continue
                if parsed >= today:
                    return parsed

        return None
