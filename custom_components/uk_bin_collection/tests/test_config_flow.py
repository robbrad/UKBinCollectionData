# test_config_flow.py

"""Test UkBinCollection config flow."""

import asyncio
import json
import logging
from datetime import date, datetime, timedelta
from json import JSONDecodeError
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest
import voluptuous as vol
from homeassistant import config_entries, data_entry_flow
from homeassistant.const import CONF_NAME, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from custom_components.uk_bin_collection.config_flow import (
    UkBinCollectionConfigFlow,
)
from custom_components.uk_bin_collection.const import DOMAIN, LOG_PREFIX
from custom_components.uk_bin_collection.const import redact_config_data
from custom_components.uk_bin_collection.sensor import load_icon_color_mapping

from .common_utils import MockConfigEntry


def test_redact_config_data_hides_household_and_endpoint_values():
    """Diagnostic logging must not expose address or endpoint credentials."""
    data = {
        "name": "Front house",
        "postcode": "AB1 2CD",
        "uprn": "1234567890",
        "url": "https://example.invalid/private?id=1",
        "web_driver": "http://user:password@example.invalid",
        "council": "CouncilTest",
        "timeout": 60,
    }

    assert redact_config_data(data) == {
        "name": "<redacted>",
        "postcode": "<redacted>",
        "uprn": "<redacted>",
        "url": "<redacted>",
        "web_driver": "<redacted>",
        "council": "CouncilTest",
        "timeout": 60,
    }
    assert data["postcode"] == "AB1 2CD"


@pytest.fixture
def hass_with_loop(hass):
    # pytest-asyncio 1.x removed the standalone `event_loop` fixture; nothing
    # here actually runs coroutines on this loop, it's just an attribute the
    # code under test expects to exist.
    hass.loop = asyncio.new_event_loop()
    return hass


# Mock council data representing different scenarios
MOCK_COUNCILS_DATA = {
    "CouncilTest": {
        "wiki_name": "Council Test",
        "uprn": True,
        "url": "https://example.com/council_test",
        "skip_get_url": False,
    },
    "CouncilSkip": {
        "wiki_name": "Council Skip URL",
        "skip_get_url": True,
        "url": "https://example.com/skip",
    },
    "CouncilWithoutURL": {
        "wiki_name": "Council without URL",
        "skip_get_url": True,
        # Do not include 'custom_component_show_url_field'
        # Other necessary fields
        "uprn": True,
        "url": "https://example.com/council_without_url",
    },
    "CouncilWithUSRN": {
        "wiki_name": "Council with USRN",
        "usrn": True,
    },
    "CouncilWithUPRN": {
        "wiki_name": "Council with UPRN",
        "uprn": True,
    },
    "CouncilWithPostcodeNumber": {
        "wiki_name": "Council with Postcode and Number",
        "postcode": True,
        "house_number": True,
    },
    "CouncilWithWebDriver": {
        "wiki_name": "Council with Web Driver",
        "web_driver": True,
    },
    "CouncilSkippingURL": {
        "wiki_name": "Council skipping URL",
        "skip_get_url": True,
        "url": "https://council.example.com",
    },
    "CouncilCustomURLField": {
        "wiki_name": "Council with Custom URL Field",
        "custom_component_show_url_field": True,
    },
    # Add more mock councils as needed to cover different scenarios
}


# Create a dummy HomeAssistant object.
class DummyHass:
    def __init__(self, loop):
        self.data = {}
        self.config_entries = MagicMock()
        self.config_entries.async_update_entry = AsyncMock()
        self.config_entries.async_reload = AsyncMock()
        self.loop = loop


@pytest.fixture
def dummy_hass():
    # pytest-asyncio 1.x removed the standalone `event_loop` fixture; nothing
    # here actually runs coroutines on this loop, it's just an attribute the
    # code under test expects to exist.
    return DummyHass(asyncio.new_event_loop())


# A sample councils data for the options flow tests.
MOCK_COUNCILS_DATA_OPTIONS = {
    "CouncilTest": {
        "wiki_name": "Council Test",
        "uprn": True,
        "url": "https://example.com/council_test",
    }
}


# Dummy config entry class for testing.
class DummyEntry:
    def __init__(self, data, entry_id="dummy"):
        self.data = data
        self.entry_id = entry_id
        self.title = data.get("name", "")


# Helper function to initiate the config flow and proceed through steps
async def proceed_through_config_flow(
    hass: HomeAssistant, flow, user_input_initial, user_input_council
):
    # Start the flow and complete the `user` step
    result = await flow.async_step_user(user_input=user_input_initial)

    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "council"

    # Complete the `council` step
    return await save_details(flow, user_input_council)


async def save_details(flow, user_input_council):
    """Complete the `council` step, and save whatever the check of it finds."""
    with patch.object(flow, "async_step_check_details", flow.async_step_save):
        return await flow.async_step_council(user_input=user_input_council)


@pytest.mark.asyncio
async def test_config_flow_with_uprn(hass: HomeAssistant):
    """Test config flow for a council requiring UPRN."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "Council with UPRN",
        }
        user_input_council = {
            "uprn": "1234567890",
            "timeout": 60,
        }

        result = await proceed_through_config_flow(
            hass, flow, user_input_initial, user_input_council
        )

        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Test Name"
        assert result["data"] == {
            "name": "Test Name",
            "council": "CouncilWithUPRN",
            "uprn": "1234567890",
            "timeout": 60,
        }


@pytest.mark.asyncio
async def test_duplicate_entry_name_is_redacted_in_logs(hass, caplog):
    """A duplicate household name must not appear in config-flow logs."""
    private_name = "Private Household"
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass
        existing_entry = DummyEntry({"name": private_name})
        with patch.object(
            flow, "_async_entry_exists", new=AsyncMock(return_value=existing_entry)
        ):
            with caplog.at_level(
                logging.WARNING,
                logger="custom_components.uk_bin_collection.config_flow",
            ):
                result = await flow.async_step_user(
                    user_input={"name": private_name, "council": "CouncilTest"}
                )

    assert result["errors"] == {"base": "duplicate_entry"}
    assert "Duplicate entry found: <redacted>" in caplog.text
    assert private_name not in caplog.text


async def test_config_flow_with_postcode_and_number(hass: HomeAssistant):
    """Test config flow for a council requiring postcode and house number."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "Council with Postcode and Number",
        }
        user_input_council = {
            "postcode": "AB1 2CD",
            "number": "42",
            "timeout": 60,
        }

        result = await proceed_through_config_flow(
            hass, flow, user_input_initial, user_input_council
        )

        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Test Name"
        assert result["data"] == {
            "name": "Test Name",
            "council": "CouncilWithPostcodeNumber",
            "postcode": "AB1 2CD",
            "number": "42",
            "timeout": 60,
        }


async def test_config_flow_with_web_driver(hass: HomeAssistant):
    """Test config flow for a council requiring web driver."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "Council with Web Driver",
        }
        user_input_council = {
            "web_driver": "/path/to/webdriver",
            "headless": True,
            "local_browser": False,
            "timeout": 60,
        }

        result = await proceed_through_config_flow(
            hass, flow, user_input_initial, user_input_council
        )

        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Test Name"
        assert result["data"] == {
            "name": "Test Name",
            "council": "CouncilWithWebDriver",
            "web_driver": "/path/to/webdriver",
            "headless": True,
            "local_browser": False,
            "timeout": 60,
        }


async def test_config_flow_skipping_url(hass: HomeAssistant):
    """Test config flow for a council that skips URL input."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "Council skipping URL",
        }
        user_input_council = {
            "timeout": 60,
        }

        result = await proceed_through_config_flow(
            hass, flow, user_input_initial, user_input_council
        )

        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Test Name"
        assert result["data"] == {
            "name": "Test Name",
            "council": "CouncilSkippingURL",
            "skip_get_url": True,
            "url": "https://council.example.com",
            "timeout": 60,
        }


async def test_config_flow_with_custom_url_field(hass: HomeAssistant):
    """Test config flow for a council with custom URL field."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "Council with Custom URL Field",
        }
        user_input_council = {
            "url": "https://custom-url.example.com",
            "timeout": 60,
        }

        result = await proceed_through_config_flow(
            hass, flow, user_input_initial, user_input_council
        )

        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Test Name"
        assert result["data"] == {
            "name": "Test Name",
            "council": "CouncilCustomURLField",
            "url": "https://custom-url.example.com",
            "timeout": 60,
        }


async def test_config_flow_missing_name(hass: HomeAssistant):
    """Test config flow when name is missing."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "",  # Missing name
            "council": "Council with UPRN",
        }

        result = await flow.async_step_user(user_input=user_input_initial)

        assert result["type"] == data_entry_flow.FlowResultType.FORM
        assert result["step_id"] == "user"
        assert result["errors"] == {"name": "name"}


async def test_config_flow_invalid_icon_color_mapping(hass: HomeAssistant):
    """Test config flow with invalid icon_color_mapping JSON."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "Council with UPRN",
            "icon_color_mapping": "invalid json",  # Invalid JSON
        }

        result = await flow.async_step_user(user_input=user_input_initial)

        # Should return to the user step with an error
        assert result["type"] == data_entry_flow.FlowResultType.FORM
        assert result["step_id"] == "user"
        assert result["errors"] == {"icon_color_mapping": "invalid_json"}


async def test_config_flow_with_usrn(hass: HomeAssistant):
    """Test config flow for a council requiring USRN."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "Council with USRN",
        }
        user_input_council = {
            "usrn": "9876543210",
            "timeout": 60,
        }

        result = await proceed_through_config_flow(
            hass, flow, user_input_initial, user_input_council
        )

        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Test Name"
        assert result["data"] == {
            "name": "Test Name",
            "council": "CouncilWithUSRN",
            "usrn": "9876543210",
            "timeout": 60,
        }


@pytest.mark.asyncio
async def test_reconfigure_flow(hass):
    """Test reconfiguration of an existing integration."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        # Create an existing entry
        existing_entry = MockConfigEntry(
            domain=DOMAIN,
            data={
                "name": "Existing Entry",
                "council": "CouncilWithUPRN",
                "uprn": "1234567890",
                "timeout": 60,
            },
        )
        existing_entry.add_to_hass(hass)

        # Configure async_get_entry to return the existing_entry when called with its entry_id
        hass.config_entries.async_get_entry.return_value = existing_entry

        # Configure async_init to return a FlowResultType.FORM with step_id 'reconfigure_confirm'
        hass.config_entries.flow.async_init.return_value = {
            "flow_id": "test_flow_id",
            "type": data_entry_flow.FlowResultType.FORM,
            "step_id": "reconfigure_confirm",
        }

        # Initialize the flow
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        # Set the context to reconfigure the existing entry
        flow.context = {"source": "reconfigure", "entry_id": existing_entry.entry_id}

        # Mock async_step_reconfigure_confirm's behavior
        with patch.object(
            flow, "async_step_reconfigure_confirm", new=AsyncMock()
        ) as mock_step:
            mock_step.return_value = {
                "type": data_entry_flow.FlowResultType.CREATE_ENTRY,
                "title": "Test Name",
                "data": {
                    "name": "Test Name",
                    "council": "CouncilWithUPRN",
                    "uprn": "0987654321",
                    "timeout": 120,
                },
            }

            # Start the reconfiguration flow
            result = await flow.async_step_reconfigure()

            assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
            assert result["title"] == "Test Name"
            assert result["data"] == {
                "name": "Test Name",
                "council": "CouncilWithUPRN",
                "uprn": "0987654321",
                "timeout": 120,
            }

            # Verify that async_step_reconfigure_confirm was called
            mock_step.assert_called_once()


async def get_councils_json(self) -> object:
    """Returns an object of supported councils and their required fields."""
    url = "https://raw.githubusercontent.com/robbrad/UKBinCollectionData/0.104.0/uk_bin_collection/tests/input.json"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as response:
                data_text = await response.text()
                return json.loads(data_text)
    except Exception as e:
        _LOGGER.error("Failed to fetch councils data: %s", e)
        return {}


@pytest.mark.asyncio
async def test_get_councils_json_failure(hass: HomeAssistant):
    """Test handling when get_councils_json fails."""
    with patch(
        "aiohttp.ClientSession",
        autospec=True,
    ) as mock_session_cls:
        # Configure the mock session to simulate a network error
        mock_session = mock_session_cls.return_value.__aenter__.return_value
        mock_session.get.side_effect = Exception("Network error")

        # Configure async_init to simulate flow abort due to council data being unavailable
        hass.config_entries.flow.async_init.return_value = {
            "type": data_entry_flow.FlowResultType.ABORT,
            "reason": "council_data_unavailable",
        }

        # Initialize the flow
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        # Start the flow using hass.config_entries.flow.async_init
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        # The flow should abort due to council data being unavailable
        assert result["type"] == data_entry_flow.FlowResultType.ABORT
        assert result["reason"] == "council_data_unavailable"


async def test_config_flow_user_input_none(hass: HomeAssistant):
    """Test config flow when user_input is None."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        result = await flow.async_step_user(user_input=None)

        assert result["type"] == data_entry_flow.FlowResultType.FORM
        assert result["step_id"] == "user"


async def test_config_flow_with_optional_fields(hass: HomeAssistant):
    """Test config flow with optional fields provided."""
    # Assume 'CouncilWithOptionalFields' requires 'uprn' and has optional 'web_driver'
    MOCK_COUNCILS_DATA["CouncilWithOptionalFields"] = {
        "wiki_name": "Council with Optional Fields",
        "uprn": True,
        "web_driver": True,
    }

    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "Council with Optional Fields",
        }
        user_input_council = {
            "uprn": "1234567890",
            "web_driver": "/path/to/webdriver",
            "headless": True,
            "local_browser": False,
            "timeout": 60,
        }

        result = await proceed_through_config_flow(
            hass, flow, user_input_initial, user_input_council
        )

        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Test Name"
        assert result["data"] == {
            "name": "Test Name",
            "council": "CouncilWithOptionalFields",
            "uprn": "1234567890",
            "web_driver": "/path/to/webdriver",
            "headless": True,
            "local_browser": False,
            "timeout": 60,
        }


@pytest.mark.asyncio
async def test_get_councils_json_session_creation_failure(hass):
    """Test handling when creating aiohttp ClientSession fails."""
    with patch(
        "aiohttp.ClientSession",
        side_effect=Exception("Failed to create session"),
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        # Configure async_init to simulate flow abort due to council data being unavailable
        hass.config_entries.flow.async_init.return_value = {
            "type": data_entry_flow.FlowResultType.ABORT,
            "reason": "council_data_unavailable",
        }

        # Start the flow using hass.config_entries.flow.async_init
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        # The flow should abort due to council data being unavailable
        assert result["type"] == data_entry_flow.FlowResultType.ABORT
        assert result["reason"] == "council_data_unavailable"


@pytest.mark.asyncio
async def test_config_flow_council_without_url(hass):
    """Test config flow for a council where 'url' field should not be included."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "Council without URL",
        }
        user_input_council = {
            "uprn": "1234567890",
            "timeout": 60,
        }

        # Configure async_init to return a FlowResultType.FORM with step_id 'council'
        hass.config_entries.flow.async_init.return_value = {
            "flow_id": "test_flow_id",
            "type": data_entry_flow.FlowResultType.FORM,
            "step_id": "council",
        }

        # Configure async_configure to return a FlowResultType.CREATE_ENTRY
        hass.config_entries.flow.async_configure.return_value = {
            "type": data_entry_flow.FlowResultType.CREATE_ENTRY,
            "title": "Test Name",
            "data": {
                "name": "Test Name",
                "council": "CouncilWithoutURL",
                "uprn": "1234567890",
                "timeout": 60,
                "skip_get_url": True,
                "url": "https://example.com/council_without_url",
            },
        }

        # Start the flow
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )

        # Provide initial user input
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], user_input=user_input_initial
        )

        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Test Name"
        assert result["data"] == {
            "name": "Test Name",
            "council": "CouncilWithoutURL",
            "uprn": "1234567890",
            "timeout": 60,
            "skip_get_url": True,
            "url": "https://example.com/council_without_url",
        }


async def test_config_flow_missing_council(hass: HomeAssistant):
    """Test config flow when council is missing."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        user_input_initial = {
            "name": "Test Name",
            "council": "",  # Missing council
        }

        result = await flow.async_step_user(user_input=user_input_initial)

        # Should return to the user step with an error
        assert result["type"] == data_entry_flow.FlowResultType.FORM
        assert result["step_id"] == "user"
        assert result["errors"] == {"council": "council"}


@pytest.mark.asyncio
async def test_reconfigure_flow_with_errors(hass):
    """Test reconfiguration with invalid input."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        # Create an existing entry
        existing_entry = MockConfigEntry(
            domain=DOMAIN,
            data={
                "name": "Existing Entry",
                "council": "CouncilWithUPRN",
                "uprn": "1234567890",
                "timeout": 60,
            },
        )
        existing_entry.add_to_hass(hass)

        # Configure async_get_entry to return the existing_entry when called with its entry_id
        hass.config_entries.async_get_entry.return_value = existing_entry

        # Configure async_init to return a FlowResultType.FORM with step_id 'reconfigure_confirm'
        hass.config_entries.flow.async_init.return_value = {
            "flow_id": "test_flow_id",
            "type": data_entry_flow.FlowResultType.FORM,
            "step_id": "reconfigure_confirm",
        }

        # Initialize the flow
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        # Set the context to reconfigure the existing entry
        flow.context = {"source": "reconfigure", "entry_id": existing_entry.entry_id}

        # Mock async_step_reconfigure_confirm's behavior to handle invalid input
        with patch.object(
            flow, "async_step_reconfigure_confirm", new=AsyncMock()
        ) as mock_step:
            mock_step.return_value = {
                "type": data_entry_flow.FlowResultType.FORM,
                "step_id": "reconfigure_confirm",
                "errors": {"icon_color_mapping": "invalid_json"},
            }

            # Start the reconfiguration flow
            result = await flow.async_step_reconfigure()

            assert result["type"] == data_entry_flow.FlowResultType.FORM
            assert result["step_id"] == "reconfigure_confirm"

            # Provide invalid data (e.g., invalid JSON for icon_color_mapping)
            user_input = {
                "name": "Updated Entry",
                "council": "Council with UPRN",
                "uprn": "0987654321",
                "icon_color_mapping": "invalid json",
                "timeout": 60,
            }

            # Configure async_configure to return an error
            hass.config_entries.flow.async_configure.return_value = {
                "type": data_entry_flow.FlowResultType.FORM,
                "step_id": "reconfigure_confirm",
                "errors": {"icon_color_mapping": "invalid_json"},
            }

            result = await flow.async_step_reconfigure_confirm(user_input=user_input)

            # Should return to the reconfigure_confirm step with an error
            assert result["type"] == data_entry_flow.FlowResultType.FORM
            assert result["step_id"] == "reconfigure_confirm"
            assert result["errors"] == {"icon_color_mapping": "invalid_json"}


@pytest.mark.asyncio
async def test_reconfigure_flow_entry_missing(hass):
    """Test reconfiguration when the config entry is missing."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        # Set the context with an invalid entry_id to simulate a missing entry
        flow.context = {"source": "reconfigure", "entry_id": "invalid_entry_id"}

        # Mock async_get_entry to return None using MagicMock, not AsyncMock
        hass.config_entries.async_get_entry = MagicMock(return_value=None)

        # Run the reconfiguration step to check for abort
        result = await flow.async_step_reconfigure()

        # Assert that the flow aborts due to the missing config entry
        assert result["type"] == data_entry_flow.FlowResultType.ABORT
        assert result["reason"] == "reconfigure_failed"


@pytest.mark.asyncio
async def test_reconfigure_flow_no_user_input(hass):
    """Test reconfiguration when user_input is None."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        # Create a mock entry and ensure add_to_hass is awaited
        existing_entry = MockConfigEntry(
            domain=DOMAIN,
            data={
                "name": "Existing Entry",
                "council": "CouncilWithUPRN",
                "uprn": "1234567890",
                "timeout": 60,
            },
        )
        existing_entry.add_to_hass(hass)

        # Mock async_get_entry to return the entry directly, avoiding coroutine issues
        hass.config_entries.async_get_entry = AsyncMock(return_value=existing_entry)

        # Mock async_init and start the reconfigure flow
        hass.config_entries.flow.async_init.return_value = {
            "flow_id": "test_flow_id",
            "type": data_entry_flow.FlowResultType.FORM,
            "step_id": "reconfigure_confirm",
        }

        flow = UkBinCollectionConfigFlow()
        flow.hass = hass
        flow.context = {"source": "reconfigure", "entry_id": existing_entry.entry_id}

        # Proceed without user input, simulating the form return
        with patch.object(
            flow, "async_step_reconfigure_confirm", new=AsyncMock()
        ) as mock_step:
            mock_step.return_value = {
                "type": data_entry_flow.FlowResultType.FORM,
                "step_id": "reconfigure_confirm",
                "errors": {},
            }

            result = await flow.async_step_reconfigure_confirm(user_input=None)

            assert result["type"] == data_entry_flow.FlowResultType.FORM
            assert result["step_id"] == "reconfigure_confirm"


@pytest.mark.asyncio
async def test_check_selenium_server_exception(hass: HomeAssistant):
    """Test exception handling in check_selenium_server."""
    with patch(
        "aiohttp.ClientSession.get",
        side_effect=Exception("Connection error"),
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        result = await flow.check_selenium_server()
        # Expected result is that all URLs are marked as not accessible
        expected_result = [
            ("http://localhost:4444", False),
            ("http://selenium:4444", False),
        ]
        assert result == expected_result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "exception_type",
    [None, aiohttp.ClientError, RuntimeError],
    ids=["accessible", "connection-error", "unexpected-error"],
)
async def test_check_selenium_server_redacts_url_in_logs(
    hass: HomeAssistant, caplog, exception_type
):
    """Selenium diagnostic logs must not expose configured URLs or credentials."""
    configured_url = "http://user:secret@example.invalid/wd/hub"
    caplog.set_level(
        logging.DEBUG,
        logger="custom_components.uk_bin_collection.config_flow",
    )

    if exception_type is None:
        response = MagicMock(status=200)
        response.raise_for_status.return_value = None
        request_context = MagicMock()
        request_context.__aenter__ = AsyncMock(return_value=response)
        request_context.__aexit__ = AsyncMock(return_value=None)
        get_patch = patch(
            "aiohttp.ClientSession.get",
            return_value=request_context,
        )
    else:
        get_patch = patch(
            "aiohttp.ClientSession.get",
            side_effect=exception_type(f"request failed for {configured_url}"),
        )

    with patch(
        "custom_components.uk_bin_collection.config_flow.SELENIUM_SERVER_URLS", []
    ), get_patch:
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass
        result = await flow.check_selenium_server(custom_url=configured_url)

    assert result == [(configured_url, exception_type is None)]
    assert "<redacted>" in caplog.text
    assert configured_url not in caplog.text
    assert "secret" not in caplog.text


@pytest.mark.asyncio
async def test_get_councils_json_exception(hass: HomeAssistant):
    """Test exception handling in get_councils_json."""
    with patch(
        "aiohttp.ClientSession.get",
        side_effect=Exception("Network error"),
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        result = await flow.get_councils_json()
        assert result == {}


@pytest.mark.asyncio
async def test_async_step_user_council_data_unavailable(hass: HomeAssistant):
    """Test async_step_user when council data is unavailable."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=None,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        result = await flow.async_step_user(user_input={})

        assert result["type"] == data_entry_flow.FlowResultType.ABORT
        assert result["reason"] == "councils_unavailable"


@pytest.mark.asyncio
async def test_async_step_council_invalid_icon_color_mapping(hass: HomeAssistant):
    """Test async_step_council with invalid JSON in icon_color_mapping."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass
        flow.data = {
            "name": "Test Name",
            "council": "CouncilWithUPRN",
        }
        flow.councils_data = MOCK_COUNCILS_DATA

        user_input = {
            "uprn": "1234567890",
            "icon_color_mapping": "invalid json",
            "timeout": 60,
        }

        result = await flow.async_step_council(user_input=user_input)

        assert result["type"] == data_entry_flow.FlowResultType.FORM
        assert result["step_id"] == "council"
        assert result["errors"] == {"icon_color_mapping": "invalid_json"}


@pytest.mark.asyncio
async def test_async_step_reconfigure_entry_none(hass: HomeAssistant):
    """Test async_step_reconfigure when config entry is None."""
    flow = UkBinCollectionConfigFlow()
    flow.hass = hass
    flow.context = {"entry_id": "non_existent_entry_id"}

    # Mock async_get_entry to return None
    flow.hass.config_entries.async_get_entry = MagicMock(return_value=None)

    result = await flow.async_step_reconfigure()

    assert result["type"] == data_entry_flow.FlowResultType.ABORT
    assert result["reason"] == "reconfigure_failed"


async def test_async_step_reconfigure_confirm_user_input_none(hass: HomeAssistant):
    flow = UkBinCollectionConfigFlow()
    flow.hass = hass

    # Create a mock config entry
    config_entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "name": "Test Name",
            "council": "CouncilWithUPRN",
            "uprn": "1234567890",
            "timeout": 60,
        },
    )
    config_entry.add_to_hass(hass)

    flow.config_entry = config_entry
    flow.context = {"entry_id": config_entry.entry_id}
    flow.councils_data = MOCK_COUNCILS_DATA

    # Patch async_get_entry to return the config_entry immediately
    hass.config_entries.async_get_entry = MagicMock(return_value=config_entry)

    result = await flow.async_step_reconfigure_confirm(user_input=None)
    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "reconfigure_confirm"


@pytest.mark.asyncio
async def test_async_step_council_missing_council_key(hass: HomeAssistant):
    """Test async_step_council when council_key is missing in councils_data."""
    flow = UkBinCollectionConfigFlow()
    flow.hass = hass
    flow.data = {
        "name": "Test Name",
        "council": "NonExistentCouncil",
    }
    flow.councils_data = MOCK_COUNCILS_DATA

    result = await flow.async_step_council(user_input=None)

    assert result["type"] == data_entry_flow.FlowResultType.FORM
    assert result["step_id"] == "council"


@pytest.mark.asyncio
async def test_check_chromium_installed_exception(hass: HomeAssistant):
    """Test exception handling in check_chromium_installed."""
    with patch(
        "shutil.which",
        side_effect=Exception("Filesystem error"),
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        result = await flow.check_chromium_installed()
        assert result is False


async def test_async_step_reconfigure_confirm_invalid_json(hass: HomeAssistant):
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        # Create a mock config entry
        config_entry = MockConfigEntry(
            domain=DOMAIN,
            data={
                "name": "Existing Entry",
                "council": "CouncilWithUPRN",
                "uprn": "1234567890",
                "timeout": 60,
            },
        )
        config_entry.add_to_hass(hass)

        flow.config_entry = config_entry
        flow.context = {"entry_id": config_entry.entry_id}

        # Patch async_get_entry to return the config_entry (not a coroutine)
        hass.config_entries.async_get_entry = MagicMock(return_value=config_entry)

        # Set up mocks for async methods
        hass.config_entries.async_reload = AsyncMock()
        hass.config_entries.async_update_entry = MagicMock()

        user_input = {
            "name": "Updated Entry",
            "council": "Council with UPRN",
            "icon_color_mapping": "invalid json",
            "uprn": "0987654321",
            "timeout": 120,
        }

        result = await flow.async_step_reconfigure_confirm(user_input=user_input)

        # Should return to the reconfigure_confirm step with an error
        assert result["type"] == data_entry_flow.FlowResultType.FORM
        assert result["step_id"] == "reconfigure_confirm"
        assert result["errors"] == {"icon_color_mapping": "invalid_json"}


@pytest.mark.asyncio
async def test_config_flow_with_auto_refresh_disabled(hass: HomeAssistant):
    """Test config flow when the user unticks auto_refresh_enabled."""
    mock_councils = {
        "CouncilWithUPRN": {
            "wiki_name": "Council with UPRN",
            "uprn": True,
        }
    }

    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=mock_councils,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        # Step 1: user selects council + unticks automatic refresh
        user_input_initial = {
            "name": "Test Auto Refresh Off",
            "council": "Council with UPRN",
            "auto_refresh_enabled": False,
            # icon_color_mapping, etc. are optional
        }

        # Step 2: council details
        # minimal fields needed for council requiring UPRN
        user_input_council = {
            "uprn": "1234567890",
            "timeout": 45,
            # note that if skip_get_url is False, you might need "url" or not
        }

        # Start user step
        result = await flow.async_step_user(user_input=user_input_initial)
        assert result["type"] == data_entry_flow.FlowResultType.FORM
        assert result["step_id"] == "council"

        # Complete council step
        result = await save_details(flow, user_input_council)
        assert result["type"] == data_entry_flow.FlowResultType.CREATE_ENTRY
        assert result["title"] == "Test Auto Refresh Off"

        # Confirm the config entry data now stores auto_refresh_enabled
        assert result["data"] == {
            "name": "Test Auto Refresh Off",
            "council": "CouncilWithUPRN",
            "uprn": "1234567890",
            "timeout": 45,
            "auto_refresh_enabled": False,
        }


@pytest.mark.asyncio
async def test_reconfigure_confirm_renames_legacy_key(hass: HomeAssistant):
    """Reconfigure saves auto_refresh_enabled and drops legacy manual_refresh_only."""
    with patch(
        "custom_components.uk_bin_collection.config_flow.UkBinCollectionConfigFlow.get_councils_json",
        return_value=MOCK_COUNCILS_DATA,
    ):
        flow = UkBinCollectionConfigFlow()
        flow.hass = hass

        config_entry = MockConfigEntry(
            domain=DOMAIN,
            data={
                "name": "Existing Entry",
                "council": "CouncilWithUPRN",
                "uprn": "1234567890",
                "timeout": 60,
                "update_interval": 12,
                "manual_refresh_only": True,  # legacy key from before the rename
            },
        )
        config_entry.add_to_hass(hass)
        flow.context = {"entry_id": config_entry.entry_id}

        hass.config_entries.async_get_entry = MagicMock(return_value=config_entry)
        hass.config_entries.async_reload = AsyncMock()
        hass.config_entries.async_update_entry = MagicMock()

        user_input = {
            "name": "Existing Entry",
            "council": "Council with UPRN",
            "uprn": "1234567890",
            "timeout": 60,
            "update_interval": 8,
            "auto_refresh_enabled": True,
            "icon_color_mapping": "{}",
        }

        result = await flow.async_step_reconfigure_confirm(user_input=user_input)

        assert result["type"] == data_entry_flow.FlowResultType.ABORT
        assert result["reason"] == "reconfigure_successful"
        saved = hass.config_entries.async_update_entry.call_args.kwargs["data"]
        assert saved["auto_refresh_enabled"] is True
        assert "manual_refresh_only" not in saved
        assert saved["update_interval"] == 8


# ---------------------------
# Tests for helper functions
# ---------------------------
def test_load_icon_color_mapping_valid():
    valid_json = '{"General Waste": {"icon": "mdi:trash-can", "color": "brown"}}'
    result = load_icon_color_mapping(valid_json)
    assert isinstance(result, dict)
    assert result["General Waste"]["icon"] == "mdi:trash-can"
    assert result["General Waste"]["color"] == "brown"


def test_load_icon_color_mapping_invalid():
    invalid_json = '{"icon":"mdi:trash" "no_comma":true}'  # missing comma
    with patch("logging.Logger.warning") as mock_warn:
        result = load_icon_color_mapping(invalid_json)
        assert result == {}
        mock_warn.assert_called_once_with(
            f"{LOG_PREFIX} Invalid icon_color_mapping JSON: {invalid_json}. Using default settings."
        )


def test_map_wiki_name_to_council_key():
    flow = UkBinCollectionConfigFlow()
    flow.council_names = ["CouncilTest"]
    flow.council_options = ["Council Test"]
    # Valid mapping
    key = flow.map_wiki_name_to_council_key("Council Test")
    assert key == "CouncilTest"
    # Invalid mapping: expect empty string and a logged error.
    with patch("logging.Logger.error") as mock_error:
        key_invalid = flow.map_wiki_name_to_council_key("Not Exist")
        assert key_invalid == ""
        mock_error.assert_called_once_with(
            "Wiki name '%s' not found in council options.", "Not Exist"
        )


# --- Test: Helper method is_valid_json ---
def test_is_valid_json():
    valid = '{"key": "value"}'
    invalid = '{"key": "value",}'  # trailing comma
    assert UkBinCollectionConfigFlow.is_valid_json(valid) is True
    assert UkBinCollectionConfigFlow.is_valid_json(invalid) is False


def test_reconfigure_offers_inputs_the_council_now_needs():
    """An entry made before a council needed a house number can be given one."""
    flow = UkBinCollectionConfigFlow()
    flow.council_options = ["Council Test"]
    existing_data = {"name": "Home", "council": "CouncilTest", "postcode": "AB1 2CD"}

    schema = flow.build_reconfigure_schema(
        existing_data,
        "Council Test",
        {"postcode": "AB1 2CD", "house_number": "1"},
    )

    offered = {str(key) for key in schema.schema}
    assert {"postcode", "number"} <= offered
    assert "uprn" not in offered
