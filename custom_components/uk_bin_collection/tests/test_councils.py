import json
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest

from custom_components.uk_bin_collection.councils import (
    async_fetch_councils,
    missing_details,
)


@pytest.fixture
def published():
    """The response to a request for the list of councils."""
    response = MagicMock(raise_for_status=MagicMock(), text=AsyncMock())
    with patch("aiohttp.ClientSession.get") as get:
        get.return_value.__aenter__.return_value = response
        yield response


async def test_councils_are_sorted_and_include_aliases(published):
    published.text.return_value = json.dumps(
        {
            "ZCouncil": {"uprn": "1"},
            "SharedCouncil": {"supported_councils": ["AshfordCouncil"]},
        }
    )
    councils = await async_fetch_councils()
    assert list(councils) == ["AshfordCouncil", "SharedCouncil", "ZCouncil"]
    assert councils["AshfordCouncil"]["original_parser"] == "SharedCouncil"
    assert councils["AshfordCouncil"]["wiki_name"].startswith("Ashford Council")


@pytest.mark.parametrize(
    "error", [aiohttp.ClientError("offline"), TimeoutError(), ValueError("bad reply")]
)
async def test_a_failed_fetch_gives_no_councils(published, error):
    published.text.side_effect = error
    assert await async_fetch_councils() == {}


@pytest.mark.parametrize(
    "entry_data, missing",
    [
        ({"uprn": "1", "number": "2"}, []),
        ({"uprn": "1"}, ["number"]),
        ({"uprn": "1", "number": None}, ["number"]),
        # Left blank on purpose, as Dover allows.
        ({"uprn": "1", "number": ""}, []),
    ],
)
def test_missing_details(entry_data, missing):
    council = {"uprn": "x", "house_number": "x", "wiki_name": "Any"}
    assert missing_details(council, entry_data) == missing
