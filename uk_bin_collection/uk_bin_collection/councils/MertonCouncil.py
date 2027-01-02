import re
from datetime import date, timedelta

from bs4 import BeautifulSoup
from icalevents.icalparser import parse_events

from uk_bin_collection.uk_bin_collection.common import (
    date_format,
    select_unique_address,
)
from uk_bin_collection.uk_bin_collection.councils.SocietyWorks import SocietyWorksClass


class CouncilClass(SocietyWorksClass):
    """
    Merton specific CouncilClass

    The page works out its dates in the background, which takes at least five
    seconds of reloading. The calendar feed gives the same dates in one request.
    """

    BASE_URL = "https://fixmystreet.merton.gov.uk/"

    def _address_to_property_id(self, postcode, addr):
        """Takes a postcode and house number or name and looks up its property ID"""
        resp = self.session.post(
            f"{self.BASE_URL}waste", data={"postcode": postcode}, timeout=30
        )
        resp.raise_for_status()
        select = BeautifulSoup(resp.text, "html.parser").find(
            "select", {"id": "address"}
        )
        if not select:
            raise ValueError(f"No addresses found for postcode {postcode}")
        options = [
            (option["value"], option.get_text(strip=True))
            for option in select.find_all("option")
            if option.get("value") not in (None, "", "missing")
        ]
        return select_unique_address(options, addr, label=lambda o: o[1])[0]

    def parse_data(self, page: str, **kwargs) -> dict:
        uprn = kwargs.get("uprn")
        postcode = kwargs.get("postcode")
        paon = kwargs.get("paon") or kwargs.get("house_number")

        if postcode and paon:
            property_id = self._address_to_property_id(postcode, paon)
        elif uprn and str(uprn).isdigit():
            # A UPRN, or the council's own property ID
            property_id = self._uprn_to_property_id(uprn)
        else:
            raise ValueError(
                "Could not resolve property. Provide postcode and house number, or a UPRN."
            )

        resp = self._get(f"waste/{property_id}/calendar.ics")
        resp.raise_for_status()
        if "VCALENDAR" not in resp.text:
            raise ValueError(f"No calendar for property {property_id}")

        # The next collection of each service, as the page shows
        today = date.today()
        next_dates = {}
        for event in parse_events(
            resp.text, start=today, end=today + timedelta(days=180)
        ):
            service = re.sub(r"\s+collection$", "", event.summary or "").strip()
            when = event.start.date()
            if not service or when < today:
                continue
            next_dates[service] = min(when, next_dates.get(service, when))

        if not next_dates:
            raise ValueError(f"No upcoming collections for property {property_id}")

        return {
            "bins": [
                {
                    "type": service.capitalize(),
                    "collectionDate": when.strftime(date_format),
                }
                for service, when in sorted(next_dates.items(), key=lambda x: x[1])
            ]
        }
