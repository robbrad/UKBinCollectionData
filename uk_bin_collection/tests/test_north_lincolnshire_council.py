import json
from datetime import datetime
from unittest.mock import Mock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import (
    NorthLincolnshireCouncil as north_lincolnshire,
)


def _parse(raw_date):
    collection = {"BinCodeDescription": "General Waste", "BinCollectionDate": raw_date}
    response = Mock(status_code=200, text=json.dumps({"Collections": [collection]}))
    with patch.object(north_lincolnshire.requests, "get", return_value=response):
        return north_lincolnshire.CouncilClass().parse_data("", uprn="100000000000")


@pytest.mark.parametrize(
    "raw_date",
    [
        "Monday 28 December",
        "Monday 28 December (*)",
        "Monday 28 December (BH)",
        "Monday 28th December (BH)",
    ],
)
def test_parse_data_ignores_notes_after_the_date(raw_date):
    bins = _parse(raw_date)["bins"]

    assert [b["type"] for b in bins] == ["General Waste"]
    collection_date = datetime.strptime(bins[0]["collectionDate"], "%d/%m/%Y")
    assert (collection_date.day, collection_date.month) == (28, 12)


def test_parse_data_rejects_an_unknown_date_format():
    """A changed format should fail visibly rather than give a wrong date."""
    with pytest.raises(ValueError):
        _parse("Monday 28 December BH")
