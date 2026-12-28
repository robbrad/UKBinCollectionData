"""What an upgrade must not change for people already using the integration.

`entities_0_175_0.json` was recorded from the released 0.175.0 code. Do not regenerate it
to make a test pass: a difference means someone's dashboard or automation would break.
"""

import json
import pathlib

from homeassistant.config_entries import ConfigEntryState

from .home_assistant import add_entry, entities

RECORDED = json.loads(
    (pathlib.Path(__file__).parent / "entities_0_175_0.json").read_text()
)
ICONS = json.dumps({"Blue recycling bin": {"icon": "mdi:recycle", "color": "blue"}})


def list_the_recorded_bins(council):
    council.lists_dates(
        [
            ("Green general waste bin", 3),
            ("Green general waste bin", 17),
            ("Blue recycling bin", 10),
        ]
    )


async def test_existing_entities_keep_their_ids_states_and_attributes(
    real_hass, council
):
    list_the_recorded_bins(council)
    entry = await add_entry(real_hass, data={"icon_color_mapping": ICONS})

    assert entry.state is ConfigEntryState.LOADED
    found = entities(real_hass)
    assert {unique_id: found.get(unique_id) for unique_id in RECORDED} == RECORDED
