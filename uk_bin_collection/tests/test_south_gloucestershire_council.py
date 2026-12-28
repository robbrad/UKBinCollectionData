"""Unit tests for South Gloucestershire's service-name mapping."""

from datetime import datetime, timedelta

import pytest
from freezegun import freeze_time

from uk_bin_collection.uk_bin_collection.councils import (
    SouthGloucestershireCouncil as sg,
)

FAKE_UPRN = "100000000000"


def _iso(days_ahead):
    day = datetime.today() + timedelta(days=days_ahead)
    return day.strftime("%Y-%m-%dT07:00:00+00:00")


def _service(name, days_ahead):
    # Shape of one item in the API's "value" list (only the fields the scraper reads).
    return {
        "hso_servicename": name,
        "hso_nextcollection": _iso(days_ahead) if days_ahead is not None else None,
    }


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


@pytest.fixture
def run(monkeypatch):
    def _run(services):
        monkeypatch.setattr(
            sg.requests, "get", lambda *a, **k: _FakeResponse({"value": services})
        )
        return {
            b["type"]: b["collectionDate"]
            for b in sg.CouncilClass().parse_data("", uprn=FAKE_UPRN)["bins"]
        }

    return _run


def test_existing_services_keep_their_names(run):
    bins = run(
        [
            _service("Recycling", 2),
            _service("Refuse", 9),
            _service("Garden", 3),
            _service("Food", 2),
        ]
    )
    assert set(bins) == {
        "Recycling",
        "General Waste (Black Bin)",
        "Garden Waste (Green Bin)",
        "Food Waste",
    }


@freeze_time("2026-12-28")
def test_ahp_collection_is_returned(run):
    bins = run([_service("AHP", 4)])
    expected = (datetime.today() + timedelta(days=4)).strftime("%d/%m/%Y")
    assert bins == {"Absorbent Hygiene Products (Purple Sacks)": expected}


def test_other_dated_service_is_kept_under_its_own_name(run):
    bins = run([_service("Clinical", 5)])
    assert list(bins) == ["Clinical"]


def test_services_without_a_date_are_skipped(run):
    bins = run(
        [
            _service("Bulky", None),
            _service("Medical", None),
            _service("Recycling", 2),
        ]
    )
    assert list(bins) == ["Recycling"]


def test_service_without_a_name_is_skipped(run):
    bins = run([_service(None, 2), _service("Food", 2)])
    assert list(bins) == ["Food Waste"]


def test_household_without_garden_or_ahp_service(run):
    # Garden waste (paid subscription) and AHP (registration-only) are not used by
    # every household. The API still lists them, but with no next collection date,
    # so they must produce no entry at all, exactly like an unsubscribed garden bin.
    bins = run(
        [
            _service("Recycling", 2),
            _service("Food", 2),
            _service("Refuse", 9),
            _service("Garden", None),
            _service("AHP", None),
        ]
    )
    assert set(bins) == {"Recycling", "Food Waste", "General Waste (Black Bin)"}
