from unittest.mock import Mock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import (
    DarlingtonBoroughCouncil as darlington,
)

HTML = """
<div class="refuse-results">
  <div class="card-header"><h2>Refuse</h2></div>
  <div class="card-footer"><div class="collectionDate"><p>{date}</p></div></div>
</div>
"""


@pytest.mark.parametrize(
    "raw_date",
    [
        "Monday 28 December 2026",
        "Monday 28 December 2026 (Today)",
        "Monday 28 December 2026 (Tomorrow)",
    ],
)
def test_parse_data_ignores_notes_after_the_date(raw_date):
    response = Mock(text=HTML.format(date=raw_date))
    with patch.object(darlington.requests, "get", return_value=response):
        result = darlington.CouncilClass().parse_data("", uprn="100000000000")

    assert result == {"bins": [{"type": "Refuse", "collectionDate": "28/12/2026"}]}
