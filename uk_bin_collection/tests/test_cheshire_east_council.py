"""Cheshire East's full job list is read, not the short preview table."""

from datetime import datetime

import pytest

from uk_bin_collection.uk_bin_collection.councils.CheshireEastCouncil import (
    parse_job_list,
)

TODAY = datetime(2026, 12, 28, 15, 0)


def job_list(*jobs):
    rows = "".join(
        f'<tr><td><input name="BartecSimplifiedJobList[{i}].Name" value="{name}"/>'
        f'<input name="BartecSimplifiedJobList[{i}].ScheduledStart" '
        f'value="{day} 07:00:00"/></td></tr>'
        for i, (day, name) in enumerate(jobs)
    )
    return f'<table class="full-job-list-for-posting">{rows}</table>'


def test_every_collection_from_today_is_returned_in_date_order():
    html = job_list(
        ("04/02/2027", "Empty Bin Standard Garden Waste"),
        ("21/12/2026", "Empty Standard General Waste"),
        ("28/12/2026", "Standard General Waste"),
        ("04/02/2027", "Empty Bin 23L Kerbside Caddy"),
        ("31/12/2026", "Empty Standard Mixed Recycling"),
    )

    assert parse_job_list(html, TODAY)["bins"] == [
        {"type": "Empty Standard General Waste", "collectionDate": "28/12/2026"},
        {"type": "Empty Standard Mixed Recycling", "collectionDate": "31/12/2026"},
        {"type": "Empty Bin 23L Kerbside Caddy", "collectionDate": "04/02/2027"},
        {"type": "Empty Standard Garden Waste", "collectionDate": "04/02/2027"},
    ]


def test_trade_bin_names_are_left_alone():
    html = job_list(("29/12/2026", "Empty Large Trade General Waste Ref Bin"))

    assert parse_job_list(html, TODAY)["bins"][0]["type"] == (
        "Empty Large Trade General Waste Ref Bin"
    )


def test_an_address_with_no_collections_is_an_error():
    with pytest.raises(ValueError, match="no collections"):
        parse_job_list("<html></html>", TODAY)
