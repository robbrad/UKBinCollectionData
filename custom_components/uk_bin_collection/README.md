# UK Bin Collection Integration Configuration

This integration allows you to configure the collection details for your local UK council. The configuration flow is divided into several steps, and some fields are dynamically shown based on your selected council’s requirements.

---

## Table of Contents

- [UK Bin Collection Integration Configuration](#uk-bin-collection-integration-configuration)
  - [Table of Contents](#table-of-contents)
  - [Step 1: Basic Setup](#step-1-basic-setup)
  - [Step 2: Council-Specific Details](#step-2-council-specific-details)
    - [Checking Your Details](#checking-your-details)
    - [Selenium \& Chromium Checks](#selenium--chromium-checks)
  - [Changing Things Later](#changing-things-later)
  - [Icons and Colours](#icons-and-colours)
  - [When a Council Changes a Bin's Name](#when-a-council-changes-a-bins-name)
  - [When Dates Are Missing](#when-dates-are-missing)
  - [Action Needed Sensor](#action-needed-sensor)
    - [Example Automation to Be Told About a Repair](#example-automation-to-be-told-about-a-repair)
  - [Validation Requirements](#validation-requirements)
  - [Icon Color Mapping JSON Example](#icon-color-mapping-json-example)
  - [Service: `uk_bin_collection.manual_refresh`](#service-uk_bin_collectionmanual_refresh)
    - [Service Data](#service-data)
    - [How the Service Works](#how-the-service-works)
  - [Example Automation to Refresh Bin Data (Manual Refresh Mode)](#example-automation-to-refresh-bin-data-manual-refresh-mode)

---

## Step 1: Basic Setup

In the initial configuration step you must provide the following:

| Field Name              | Requirement | Type    | Description |
|-------------------------|-------------|---------|-------------|
| **name**                | Required    | String  | A unique identifier for your configuration entry. This is used to distinguish different configurations. |
| **council**             | Required    | Select  | A drop-down selection that displays available councils by their *wiki name*. Your selection will later be mapped to the corresponding council key. |
| **auto_refresh_enabled** | Optional   | Boolean | Fetch new dates automatically. If unticked, dates are only fetched at startup and by the `manual_refresh` action. Defaults to `True`. |
| **icon_color_mapping**  | Optional    | String  | A text field for entering a JSON-formatted mapping for icon colors. If provided, the JSON must be valid. |

> **Note:** The list of available councils is dynamically loaded from an external data source.

---

## Step 2: Council-Specific Details

After you provide the basic details, the next step requests council-specific information. The fields displayed depend on the selected council’s requirements. Below is a summary of possible fields:

| Field Name         | Requirement                  | Type    | Description |
|--------------------|------------------------------|---------|-------------|
| **url**            | Required (if applicable)     | String  | The URL to access the bin collection data. Some councils require this field; however, if the council’s configuration has `skip_get_url` enabled, this field may be pre-filled or skipped. |
| **uprn**           | Required (if applicable)     | String  | The Unique Property Reference Number, if the council supports it. |
| **postcode**       | Required (if applicable)     | String  | The postcode for the address in question. |
| **number**         | Required (if applicable)     | String  | The house number. (This corresponds to the `"house_number"` key in the council configuration.) |
| **usrn**           | Required (if applicable)     | String  | The Unique Street Reference Number, if required by the council. |
| **web_driver**     | Optional (if applicable)     | String  | If the council requires Selenium for data fetching, you may provide the web driver command. |
| **headless**       | Optional (if applicable)     | Boolean | Indicates whether to run the browser in headless mode (default is `True`). Only shown if `web_driver` is applicable. |
| **local_browser**  | Optional (if applicable)     | Boolean | Choose whether to use a local browser instance (default is `False`). Only shown if `web_driver` is applicable. |
| **timeout**        | Optional                     | Integer | Sets the request timeout in seconds. Defaults to `60` seconds and must be at least `10`. |
| **update_interval**| Optional                     | Integer | The refresh frequency in hours. Defaults to `12` hours and must be at least `1`. |

The form shows how to find each value for your council.

### Checking Your Details

Before anything is saved, the integration asks the council for your collections and shows the bins it found with their next dates. This can take a minute, or longer for a council that needs a browser.

If the bins aren't yours, or none were found, you can go back and change the details. You can also save anyway, for example if the council's website is down. The integration then keeps trying.

### Selenium & Chromium Checks

For councils that require Selenium (i.e. if the council configuration contains a `"web_driver"` key):

- **Selenium Server Check:**  
  The integration checks several remote Selenium server URLs (and an optional custom URL, if provided) to determine if they are accessible. The results are displayed as part of the informational message.

- **Chromium Installation Check:**  
  A check is performed to ensure that a local Chromium browser is installed. The result is shown to help troubleshoot if Selenium is required.

The combined status of these checks is presented as an HTML-formatted message in the council-specific form.

---

## Changing Things Later

There are two places to change your settings, both under **Settings > Devices & services > UK Bin Collection Data**:

| Where | What for |
|-------|----------|
| **Reconfigure** (in the entry's menu) | The council, your address, the timeout and how often dates are fetched. |
| **Configure** | How your bins are shown: merging names, icons and colours, and what happens when dates are missing. |

Both reload the integration when you save.

If you change your council or address in **Reconfigure**, the new details are checked first, as in setup. If you choose a different council, you are asked for its own details, and nothing from the old council is kept. The old council's sensors stay, unavailable, until you delete them.

---

## Icons and Colours

1. Choose **Configure > Set a bin's icon and colour**, then the bin.
2. Pick an icon.
3. Pick a colour from the list, or type your own word or code, such as `navy` or `#2e7d32`.

The colour is the state of `sensor.<name>_<bin>_colour`, for your automations and dashboards. It does not tint the icon. A colour from the list is saved as its English word in lower case, such as `green`, whatever language you use. Without a choice, it is `black`.

Clear a box to go back to the default. The [JSON](#icon-color-mapping-json-example) in **Reconfigure** holds the same choices, so you can edit them in either place.

---

## When a Council Changes a Bin's Name

Some councils rename a bin for a while, for example `Green general waste bin` becomes `Green general waste bin (Christmas and New Year)`. The integration can't be sure that they are the same bin, so it never merges them by itself:

1. The new name gets its own sensors straight away, so you don't miss a date.
2. A notice appears in **Settings > Repairs** asking whether it is one of your bins.
3. Choose **It's one of my bins** to merge them. You see the resulting dates and which sensors stop updating before anything changes. Choose **It's a different bin** if it isn't, or **Ignore** to leave it.

After merging, the sensors you kept show the earliest date from either name, and carry on when the council changes the name back. Their entity IDs stay the same, so automations and dashboards keep working. The sensors of the other name are left in place, unavailable, unless you tick the box to delete them. Past history is not combined.

You can also do this at any time in **Configure**:

- **Merge two names for the same bin**, with the same preview first.
- **Undo a merge.** The name becomes its own bin again, and its sensors start updating again.

---

## When Dates Are Missing

These are off unless you turn them on in **Configure > Choose what happens when dates are missing**:

| Setting | What it does |
|---------|--------------|
| Treat these bins as the same when the council adds a note in brackets | `Blue bin (Easter)` counts as `Blue bin` without asking. |
| Keep these bins' sensors while nothing is scheduled | For a service that stops for a while, such as garden waste in winter. The sensor says `No collections scheduled` after a restart instead of becoming unavailable. |
| Keep showing the last known dates when the council can't be reached | Dates already fetched stay until they pass. |

---

## Action Needed Sensor

`binary_sensor.<name>_bins_action_needed` is on while there is something for you to do. It turns off by itself when that is sorted out, or when you ignore the notice in Repairs. It keeps working while the council can't be reached.

| `reason` attribute | Meaning |
|--------------------|---------|
| `details_missing` | The council needs a detail that your entry doesn't have. Use **Reconfigure**. |
| `council_unavailable` | No dates could be fetched for 24 hours. |
| `new_bin_name` | A new name may be one of your bins. See **Settings > Repairs**. |

If there is more than one, `reason` is the first in this order and `notices` is how many there are. Other attributes are `since`, `last_successful_update` and `showing_saved_dates`, plus `new_name` and `could_be` for a new name, or `missing_details`.

If nothing could be fetched since Home Assistant started, the sensors can't load, so this one is unavailable too, unless you keep the last known dates. The notice in Repairs still appears.

### Example Automation to Be Told About a Repair

This sends a notification when a new notice appears in Repairs, and again at each restart while one is still open. It covers every reason above, for all your entries, and skips notices that you chose to ignore. Change `notify.notify` to your own notifier.

It watches Repairs rather than the sensor, because a problem that starts during a restart or an update would not turn the sensor from off to on.

```yaml
automation:
  - alias: "Bins need attention"
    triggers:
      - trigger: event
        event_type: repairs_issue_registry_updated
        event_data:
          action: create
          domain: uk_bin_collection
      - trigger: homeassistant
        event: start
    variables:
      notices: >
        {{ issues().values()
           | selectattr('domain', 'eq', 'uk_bin_collection')
           | selectattr('dismissed_version', 'none')
           | map(attribute='issue_id') | join(' ') }}
    conditions:
      - "{{ notices != '' }}"
    actions:
      - action: notify.notify
        data:
          title: "Bin collections need attention"
          message: >
            {% if 'details_missing' in notices %}The council needs more details. {% endif %}
            {% if 'council_unavailable' in notices %}No dates from the council for over a day. {% endif %}
            {% if 'new_bin_name' in notices %}A new bin name may be one of your bins. {% endif %}
            See Settings > Repairs.
```

---

## Validation Requirements

- **Unique Name & Duplicate Check:**  
  The system checks to ensure that the provided `name` or combination of `council` and `url` is unique. If a duplicate entry exists, an error is shown.

- **JSON Format:**  
  Any input provided in the **icon_color_mapping** field must be valid JSON. If the JSON is invalid, you will be prompted to correct the input.

- **Numeric Ranges:**  
  - **Timeout:** Must be an integer and at least `10` seconds.
  - **Update Interval:** Must be an integer and at least `1` hour.

- **Council-Specific Fields:**  
  The required fields in the council-specific step (such as `url`, `uprn`, `postcode`, etc.) depend on the selected council's configuration. Only the fields relevant to the chosen council will be presented.

---

## Icon Color Mapping JSON Example

Below is an example of a valid JSON configuration for the **icon_color_mapping** field. This mapping allows you to customize the icons and colors for different bin types in the sensor platform. The bin name **must match** the name of the bin returned from the council. You can also set these one bin at a time in [**Configure**](#icons-and-colours), without writing JSON. If you have merged bins, use the name whose sensors you kept.

```json
{
  "general": {
    "icon": "mdi:trash-can",
    "color": "green"
  },
  "recycling": {
    "icon": "mdi:recycle",
    "color": "blue"
  },
  "food": {
    "icon": "mdi:food",
    "color": "red"
  },
  "garden": {
    "icon": "mdi:leaf",
    "color": "brown"
  }
}
```

## Service: `uk_bin_collection.manual_refresh`

This service triggers a manual refresh of the bin collection data for a specific configuration entry. It is particularly useful when automatic refresh is turned off (the `auto_refresh_enabled` option is unticked). When called, the service will instruct the data coordinator to fetch the latest bin collection data immediately.

### Service Data

| Field     | Type   | Description |
|-----------|--------|-------------|
| `entry_id` | String | **Required.** The unique identifier of the configuration entry. You can find this value in the integration details or in Home Assistant's configuration registry. |

### How the Service Works

1. **Input Verification:**  
   The service checks whether the `entry_id` is provided in the service call data.

2. **Configuration Entry Lookup:**  
   It verifies that a configuration entry exists for the provided `entry_id` in Home Assistant's data storage.

3. **Coordinator Check:**  
   It ensures that the corresponding data coordinator (which is responsible for fetching bin collection data) is available.

4. **Data Refresh:**  
   The service calls `async_request_refresh()` on the coordinator to fetch the latest data.

If any of these steps fail, error messages will be logged to help diagnose the issue.

---

## Example Automation to Refresh Bin Data (Manual Refresh Mode)

Below is an example automation that triggers a manual refresh of the bin collection data every day at 7:00 AM. This is useful if your integration is configured for manual refresh only. Be sure to replace `"YOUR_CONFIG_ENTRY_ID"` with the actual entry ID of your configuration.

```yaml
automation:
  - alias: "Daily Manual Refresh for UK Bin Collection"
    description: "Triggers a manual refresh of the bin collection data every day at 7 AM for integrations set to manual refresh only."
    trigger:
      - platform: time
        at: "07:00:00"
    action:
      - service: uk_bin_collection.manual_refresh
        data:
          entry_id: "YOUR_CONFIG_ENTRY_ID"
    mode: single
```