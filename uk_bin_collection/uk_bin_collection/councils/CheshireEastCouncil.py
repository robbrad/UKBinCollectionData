import re
from datetime import datetime
from typing import Any, Dict

import requests
import urllib3
from bs4 import BeautifulSoup

from uk_bin_collection.uk_bin_collection.common import check_uprn, date_format
from uk_bin_collection.uk_bin_collection.get_bin_data import AbstractGetBinDataClass

"""
This module provides bin collection data for Cheshire East Council.
"""

JOB_LIST_URL = (
    "https://online.cheshireeast.gov.uk/MyCollectionDay/SearchByAjax/GetBartecJobList"
)


def normalise_bin_type(name: str) -> str:
    """The council names one bin three ways; keep the one sensors already use."""
    return re.sub(r"^(?:Empty (?:Bin )?)?(?=Standard )", "Empty ", name.strip())


def parse_job_list(html: str, today: datetime) -> Dict[str, Any]:
    """Read every collection from today on out of the council's job list.

    The visible table only previews the next few jobs, which weekly food waste
    fills up, so the hidden list behind the calendar download is read instead.
    """
    soup = BeautifulSoup(html, "html.parser")
    jobs = set()
    for row in soup.select("table.full-job-list-for-posting tr"):
        name = row.find("input", {"name": re.compile(r"\.Name$")})
        start = row.find("input", {"name": re.compile(r"\.ScheduledStart$")})
        if not name or not start:
            continue
        day = datetime.strptime(start["value"].split()[0], date_format)
        if day.date() >= today.date():
            jobs.add((day, normalise_bin_type(name["value"])))

    if not jobs:
        raise ValueError("Cheshire East lists no collections for this UPRN")

    return {
        "bins": [
            {"type": bin_type, "collectionDate": day.strftime(date_format)}
            for day, bin_type in sorted(jobs)
        ]
    }


class CouncilClass(AbstractGetBinDataClass):
    """
    A class to fetch and parse bin collection data for Cheshire East Council.
    """

    def parse_data(self, page: Any, **kwargs: Any) -> Dict[str, Any]:
        user_uprn = kwargs.get("uprn")
        if user_uprn:
            url = f"{JOB_LIST_URL}?uprn={user_uprn}"
        elif kwargs.get("url"):
            # Users of the old setup stored the whole job list URL.
            url = kwargs.get("url")
        else:
            check_uprn(user_uprn)  # raises a clear "Invalid UPRN" error

        # The council's certificate chain does not verify.
        urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
        response = requests.get(url, verify=False, timeout=60)
        response.raise_for_status()

        return parse_job_list(response.text, datetime.now())
