import logging
import time
from datetime import datetime

import requests

from uk_bin_collection.uk_bin_collection.achieve_forms import (
    AchieveFormsSession,
    FormsClosedError,
)
from uk_bin_collection.uk_bin_collection.common import *
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

logger = logging.getLogger(__name__)

# The lookups give the usual day, not the one the council moves it to at Christmas.
# These are the changes published at https://www.sandwell.gov.uk/christmasbins
HOLIDAY_CHANGES = {
    "25/12/2026": "27/12/2026",
    "01/01/2027": "03/01/2027",
}


# import the wonderful Beautiful Soup and the URL grabber
class CouncilClass(AbstractGetBinDataClass):
    """
    Concrete classes have to implement all abstract operations of the
    base class. They can also override some operations with a default
    implementation.
    """

    PAGE_URL = "https://my.sandwell.gov.uk/en/AchieveForms/?form_uri=sandbox-publish://AF-Process-ebaa26a2-393c-4a3c-84f5-e61564192a8a/AF-Stage-e4c2cb32-db55-4ff5-845c-8b27f87346c4/definition.json&redirectlink=/en&cancelRedirectLink=/en&consentMessage=yes"
    SESSION_URL = "https://my.sandwell.gov.uk/authapi/isauthenticated?uri=https%253A%252F%252Fmy.sandwell.gov.uk%252Fen%252F..."
    API_URL = "https://my.sandwell.gov.uk/apibroker/runLookup"
    HEADERS = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "Mozilla/5.0",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://my.sandwell.gov.uk/fillform/?iframe_id=fillform-frame-1&db_id=",
    }
    LOOKUPS = [
        ("686295a88a750", "GWDate", ["Garden Waste (Green)"]),
        ("686294de50729", "DWDate", ["Household Waste (Grey)"]),
        ("6863a78a1dd8e", "FWDate", ["Food Waste (Brown)"]),
        ("68629dd642423", "MDRDate", ["Recycling (Blue)"]),
    ]

    def parse_data(self, page: str, **kwargs) -> dict:
        """
        Parse bin collection data for a given UPRN using the Sandwell API.

        Args:
            page (str): Unused HTML page content.
            **kwargs: Must include 'uprn'.

        Returns:
            dict: A dictionary with bin collection types and dates.
        """
        user_uprn = kwargs.get("uprn")
        check_uprn(user_uprn)
        bindata = {"bins": []}

        session = AchieveFormsSession(page_url=self.PAGE_URL)
        # Establish a session and grab the session ID
        r = session.get(self.SESSION_URL)
        r.raise_for_status()
        session_data = r.json()
        sid = session_data["auth-session"]
        timestamp = str(int(time.time() * 1000))

        # A collection moved off a holiday is still to come after its usual day, so ask
        # from the usual day until the new one has passed
        today = datetime.today().date()
        from_date = today
        for usual, moved in HOLIDAY_CHANGES.items():
            usual_date = datetime.strptime(usual, date_format).date()
            if usual_date <= today <= datetime.strptime(moved, date_format).date():
                from_date = usual_date

        payload = {
            "formValues": {
                "Property details": {
                    "Uprn": {
                        "value": user_uprn,
                    },
                    "NextCollectionFromDate": {"value": from_date.strftime("%Y-%m-%d")},
                },
            },
        }
        base_params = {
            "repeat_against": "",
            "noRetry": "false",
            "getOnlyTokens": "undefined",
            "log_id": "",
            "app_name": "AF-Renderer::Self",
            # unix_timestamp
            "_": timestamp,
            "sid": sid,
        }
        # (request_id, date field to use from response, bin type labels)

        for request_id, date_key, bin_types in self.LOOKUPS:
            params = {"id": request_id, **base_params}

            try:
                resp = session.post(
                    self.API_URL, json=payload, headers=self.HEADERS, params=params
                )
                resp.raise_for_status()
                result = resp.json()

                rows_data = result["integration"]["transformed"]["rows_data"]

                if not isinstance(rows_data, dict):
                    logger.warning("Unexpected rows_data format: %s", rows_data)
                    continue

                for row in rows_data.values():
                    date = row.get(date_key)
                    if not date:
                        logger.warning(
                            "Date key '%s' missing in row: %s", date_key, row
                        )
                        continue
                    date = HOLIDAY_CHANGES.get(date, date)
                    if datetime.strptime(date, date_format).date() < today:
                        continue

                    for bin_type in bin_types:
                        bindata["bins"].append(
                            {"type": bin_type, "collectionDate": date}
                        )

            except FormsClosedError:
                raise
            except requests.RequestException as e:
                logger.error("API request failed: %s", e)
                continue
            except (KeyError, ValueError, TypeError) as e:
                logger.warning("Unexpected structure in response: %s", e)
                continue

        if not bindata["bins"]:
            raise ValueError(f"No upcoming collections found for UPRN {user_uprn}")
        bindata["bins"].sort(
            key=lambda x: datetime.strptime(x["collectionDate"], date_format)
        )

        logger.info("Parsed bins: %s", bindata["bins"])
        return bindata
