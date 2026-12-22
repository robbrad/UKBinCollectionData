from contextlib import redirect_stdout
from io import StringIO
from unittest import mock
from unittest.mock import MagicMock, mock_open, patch

import pytest
from selenium.common.exceptions import WebDriverException
from uk_bin_collection.common import *
from urllib3.exceptions import MaxRetryError


def test_check_postcode_valid():
    valid_postcode = "SW1A 1AA"
    result = check_postcode(valid_postcode)
    assert result is True


def test_check_postcode_invalid():
    invalid_postcode = "BADPOSTCODE"
    with pytest.raises(ValueError) as exc_info:
        result = check_postcode(invalid_postcode)
    assert exc_info._excinfo[1].args[0] == "Exception: Invalid postcode Status: 404"
    assert exc_info.type == ValueError


def test_check_postcode_gives_up_on_a_server_that_never_answers():
    with patch("uk_bin_collection.common.requests.get") as get:
        get.return_value.status_code = 200
        assert check_postcode("SW1A 1AA") is True
    assert get.call_args.kwargs["timeout"] > 0


def test_check_paon():
    valid_house_num = "1"
    result = check_paon(valid_house_num)
    assert result is True


@pytest.mark.parametrize("invalid_house_num", [None, ""])
def test_check_paon_invalid(invalid_house_num, capfd):
    """A missing house number raises, rather than terminating the process.

    The Home Assistant integration runs the scraper in-process, so an `exit()`
    here took the update coroutine down instead of surfacing a config error.
    """
    with pytest.raises(ValueError) as exc_info:
        check_paon(invalid_house_num)
    assert "Invalid house number" in str(exc_info.value)
    out, err = capfd.readouterr()
    assert out == ""


def test_get_data_check_uprn():
    uprn = "1"
    result = check_uprn(uprn)
    assert result is True


@pytest.mark.parametrize("uprn", [None, ""])
def test_get_data_check_uprn_exception(uprn, capfd):
    """A missing UPRN raises, rather than printing and returning None."""
    with pytest.raises(ValueError) as exc_info:
        check_uprn(uprn)
    assert "Invalid UPRN" in str(exc_info.value)
    out, err = capfd.readouterr()
    assert out == ""


def test_get_data_check_usrn():
    usrn = "1"
    result = check_usrn(usrn)
    assert result is True


@pytest.mark.parametrize("usrn", [None, ""])
def test_get_data_check_usrn_exception(usrn, capfd):
    """A missing USRN raises, rather than printing and returning None."""
    with pytest.raises(ValueError) as exc_info:
        check_usrn(usrn)
    assert "Invalid USRN" in str(exc_info.value)
    out, err = capfd.readouterr()
    assert out == ""


def test_get_date_with_ordinal():
    date_number = 1
    result = get_date_with_ordinal(date_number)
    assert result == "1st"


def test_get_date_with_ordinal_exception():
    date_number = "a"
    with pytest.raises(TypeError) as exc_info:
        result = get_date_with_ordinal(date_number)
    assert exc_info.type == TypeError
    assert (
        exc_info.value.args[0] == "not all arguments converted during string formatting"
    )


def test_parse_header():
    input_header = "i:am|:a:test:header|value:test"
    result = parse_header(input_header)
    assert result == {"i": "am", ":a": "test:header", "value": "test"}
    assert type(result) is dict


# Mock data for holidays
mock_holidays = {
    datetime(2023, 1, 1): "New Year's Day",
    datetime(2023, 12, 25): "Christmas Day",
    datetime(2023, 12, 26): "Boxing Day",
}


@patch("holidays.country_holidays")
def test_is_holiday_when_true(mock_holidays_func):
    # Setting up the mock to return specific holidays
    mock_holidays_func.return_value = mock_holidays

    # Christmas Day is a holiday
    assert is_holiday(datetime(2023, 12, 25), Region.ENG) is True


@patch("holidays.country_holidays")
def test_is_holiday_when_false(mock_holidays_func):
    # Setting up the mock to return specific holidays
    mock_holidays_func.return_value = mock_holidays

    # January 2nd is not a holiday
    assert is_holiday(datetime(2023, 1, 2), Region.ENG) is False


def holiday_effect(country_code, subdiv=None):
    if subdiv == "ENG":
        return {
            datetime(2023, 12, 25): "Christmas Day",
            datetime(2023, 12, 26): "Boxing Day",
        }
    elif subdiv == "SCT":
        return {datetime(2023, 11, 30): "St Andrew's Day"}
    return {}


@patch("holidays.country_holidays", side_effect=holiday_effect)
def test_is_holiday_different_region(mock_holidays_func):
    # St Andrew's Day in Scotland
    assert is_holiday(datetime(2023, 11, 30), Region.SCT) is True

    # St Andrew's Day is not observed in England
    assert is_holiday(datetime(2023, 11, 30), Region.ENG) is False


def test_is_weekend_when_true():
    weekend_date = datetime(2024, 12, 7)
    assert is_weekend(weekend_date) is True


def test_is_weekend_when_false():
    weekend_date = datetime(2024, 12, 6)
    assert is_weekend(weekend_date) is False


def test_is_working_day_when_true():
    working_day_date = datetime(2024, 12, 6)
    assert is_working_day(working_day_date) is True


def test_is_working_day_when_false():
    working_day_date = datetime(2024, 12, 7)
    assert is_working_day(working_day_date) is False


def test_get_next_working_day():
    sample_date = datetime(2024, 12, 7)
    next_working_day = get_next_working_day(sample_date)
    assert next_working_day == datetime(2024, 12, 9)


def test_remove_alpha_characters():
    test_string = "12345abc12345"
    result = remove_alpha_characters(test_string)
    assert result == "1234512345"


def test_remove_alpha_characters_bad():
    test_string = "12345abc12345"
    result = remove_alpha_characters(test_string)
    assert result != "12345abc12345"


def test_get_dates_every_x_days():
    now = datetime(2023, 2, 25, 7, 7, 17, 748661)
    result = get_dates_every_x_days(now, 5, 7)
    assert len(result) == 7
    assert result[6] == "27/03/2023"


def test_get_dates_every_x_days_bad():
    now = datetime(2023, 2, 25, 7, 7, 17, 748661)
    result = get_dates_every_x_days(now, 5, 7)
    assert len(result) != 8
    assert result[6] != "27/03/2022"


@pytest.mark.parametrize("anchor_years_ago", [0, 1, 3])
@pytest.mark.parametrize("step", [7, 14])
def test_get_dates_every_x_days_ahead_never_runs_out(anchor_years_ago, step):
    anchor = datetime.now() - timedelta(days=365 * anchor_years_ago)
    result = get_dates_every_x_days_ahead(anchor, step, 400)
    last = datetime.strptime(result[-1], date_format).date()
    assert last >= (datetime.now() + timedelta(days=400)).date()
    assert result[0] == anchor.strftime(date_format)


def test_get_dates_every_x_days_ahead_future_anchor():
    anchor = datetime.now() + timedelta(days=1000)
    assert len(get_dates_every_x_days_ahead(anchor, 14, 400)) == 1


def test_remove_ordinal_indicator_from_date_string():
    test_string = "June 12th 2022"
    result = remove_ordinal_indicator_from_date_string(test_string)
    assert result == "June 12 2022"


def test_remove_ordinal_indicator_from_date_string_bad():
    test_string = "June 12th 2022"
    result = remove_ordinal_indicator_from_date_string(test_string)
    assert result != "June 12th 2022"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Monday 28 December", "Monday 28 December"),
        ("Monday 28 December (BH)", "Monday 28 December"),
        ("Monday 28 December (*)", "Monday 28 December"),
        ("Monday 28 December(BH)", "Monday 28 December"),
        ("Monday 28 December (BH) (*)", "Monday 28 December"),
        ("Monday (BH) 28 December", "Monday 28 December"),
        ("Monday 28 December (was Friday 25)", "Monday 28 December"),
        (" Monday 28 December (BH) ", "Monday 28 December"),
        # An unclosed bracket isn't a note we understand, so leave it alone
        ("Monday 28 December (BH", "Monday 28 December (BH"),
        ("", ""),
    ],
)
def test_remove_bracketed_text(text, expected):
    assert remove_bracketed_text(text) == expected


def test_get_weekday_dates_in_period():
    now = datetime(2023, 2, 25, 7, 7, 17, 748661)
    result = get_weekday_dates_in_period(now, 5, 7)
    assert len(result) == 7
    assert result[6] == "08/04/2023"


def test_get_weekday_dates_in_period_bad():
    now = datetime(2023, 2, 25, 7, 7, 17, 748661)
    result = get_weekday_dates_in_period(now, 5, 7)
    assert len(result) != 8
    assert result[6] != "08/04/20232"


def test_get_next_occurrence_from_day_month_false(freezer):
    freezer.move_to("2023-11-30")
    result = get_next_occurrence_from_day_month(datetime(2023, 12, 1))
    assert result == datetime(2023, 12, 1, 0, 0)


def test_get_next_occurrence_from_day_month_true(freezer):
    freezer.move_to("2023-11-30")
    result = get_next_occurrence_from_day_month(datetime(2023, 1, 1))
    assert result == pd.Timestamp("2024-01-01 00:00:00")


@patch("uk_bin_collection.common.load_data", return_value={})
@patch("uk_bin_collection.common.save_data")
def test_update_input_json(mock_save_data, mock_load_data):
    update_input_json(
        "test_council",
        "TEST_URL",
        "path/to/input.json",
        postcode="TEST_POSTCODE",
        uprn="TEST_UPRN",
        web_driver="TEST_WEBDRIVER",
        skip_get_url=True,
    )
    # Check that save_data was called with expected data
    expected_data = {
        "test_council": {
            "wiki_name": "test_council",
            "url": "TEST_URL",
            "postcode": "TEST_POSTCODE",
            "uprn": "TEST_UPRN",
            "web_driver": "TEST_WEBDRIVER",
            "skip_get_url": True,
        }
    }
    mock_save_data.assert_called_once_with("path/to/input.json", expected_data)


@patch("uk_bin_collection.common.load_data")
@patch("uk_bin_collection.common.save_data")
def test_update_input_json_ioerror(mock_save_data, mock_load_data):
    mock_load_data.side_effect = IOError("Unable to access file")

    with patch("builtins.print") as mock_print:
        update_input_json("test_council", "TEST_URL", "path/to/input.json")
        mock_print.assert_called_once_with(
            "Error updating the JSON file: Unable to access file"
        )


@patch("uk_bin_collection.common.load_data")
@patch("uk_bin_collection.common.save_data")
def test_update_input_json_jsondecodeerror(mock_save_data, mock_load_data):
    mock_load_data.side_effect = json.JSONDecodeError("Expecting value", "doc", 0)

    with patch("builtins.print") as mock_print:
        update_input_json("test_council", "TEST_URL", "path/to/input.json")
        mock_print.assert_called_once_with(
            "Failed to decode JSON, check the integrity of the input file."
        )


def test_load_data_existing_file():
    # Create a mock file with JSON content
    mock_file_data = json.dumps({"key": "value"})
    # Set up the mock to return a readable stream
    m = mock_open(read_data=mock_file_data)
    with patch("builtins.open", m):
        with patch("os.path.exists", return_value=True):
            data = load_data("path/to/mock/file.json")
            assert data == {
                "key": "value"
            }, f"Data was {data} instead of {{'key': 'value'}}"


def test_load_data_non_existing_file():
    # Simulate file not existing
    with patch("os.path.exists", return_value=False):
        data = load_data("path/to/nonexistent/file.json")
        assert data == {}


def test_load_data_invalid_json():
    # Create a mock file with invalid JSON content
    mock_file_data = '{"key": "value"'
    with patch("builtins.open", mock_open(read_data=mock_file_data)), patch(
        "json.load", side_effect=json.JSONDecodeError("Expecting ',' delimiter", "", 0)
    ):
        data = load_data("path/to/invalid.json")
        assert data == {}  # Modify based on your desired behavior


def test_save_data_to_file():
    # Mock the open function and simulate writing
    mock_file = mock_open()
    with patch("builtins.open", mock_file):
        data = {"key": "value"}
        save_data("path/to/mock/file.json", data)
        # Ensure the mock was called correctly to open the file for writing
        mock_file.assert_called_once_with("path/to/mock/file.json", "w")

        # Now check what was written to the file
        written_data = "".join(
            call.args[0] for call in mock_file().write.call_args_list
        )
        expected_data = json.dumps(data, sort_keys=True, indent=4)
        assert (
            written_data == expected_data
        ), "Data written to file does not match expected JSON data"


def test_save_data_io_error():
    # Simulate an IOError
    with patch("builtins.open", mock_open()) as mocked_file:
        mocked_file.side_effect = IOError("Failed to write to file")
        with pytest.raises(IOError):
            save_data("path/to/mock/file.json", {"key": "value"})


def test_contains_date_with_valid_dates():
    assert contains_date("2023-05-10")
    assert contains_date("10th of December, 2021")
    assert contains_date("March 15, 2020")
    assert contains_date("01/31/2020")


def test_contains_date_with_invalid_dates():
    assert not contains_date("not a date")
    assert not contains_date("12345")
    assert not contains_date("May 35, 2020")  # Invalid day
    assert not contains_date("2020-02-30")  # Invalid date


def test_contains_date_with_fuzzy_true():
    assert contains_date("Today is 13th of April, 2024", fuzzy=True)
    assert contains_date("They met on June 20th last year", fuzzy=True)


def test_contains_date_with_fuzzy_false():
    assert not contains_date("Today is 13th of April, 2024", fuzzy=False)
    assert not contains_date("They met on June 20th last year", fuzzy=False)


def test_contains_date_with_mixed_content():
    assert contains_date("Event starts on 2023-05-10 at 10:00 AM", fuzzy=True)
    assert not contains_date("Event starts on 2023-05-10 at 10:00 AM", fuzzy=False)


def test_create_webdriver_local():
    result = create_webdriver(
        None, headless=True, user_agent="FireFox", session_name="test-session"
    )
    assert result.name in ["chrome", "chrome-headless-shell"]


def test_create_webdriver_remote_failure():
    # Test the scenario where the remote server is not available
    with pytest.raises(MaxRetryError) as exc_info:
        create_webdriver("http://invalid-url:4444", False)


def test_create_webdriver_remote_with_session_name():
    # Test creating a remote WebDriver with a session name
    session_name = "test-session"
    web_driver_url = (
        "http://localhost:4444/wd/hub"  # Use a valid remote WebDriver URL for testing
    )

    # Mock the Remote WebDriver
    with mock.patch("uk_bin_collection.common.webdriver.Remote") as mock_remote:
        mock_instance = mock.MagicMock()
        mock_instance.name = "chrome"
        mock_remote.return_value = mock_instance

        # Call the function with the test parameters
        result = create_webdriver(web_driver=web_driver_url, session_name=session_name)

        # Check if the session name was set in capabilities
        args, kwargs = mock_remote.call_args
        options = kwargs["options"]
        assert options._caps.get("se:name") == session_name
        assert result.name == "chrome"


def test_string_with_numbers():
    assert has_numbers("abc123") is True
    assert has_numbers("1a2b3c") is True
    assert has_numbers("123") is True


def test_string_without_numbers():
    assert has_numbers("abcdef") is False
    assert has_numbers("ABC") is False
    assert has_numbers("!@#") is False


def test_empty_string():
    assert has_numbers("") is False


def test_string_with_only_numbers():
    assert has_numbers("1234567890") is True


def test_string_with_special_characters_and_numbers():
    assert has_numbers("!@#123$%^") is True
    assert has_numbers("abc!@#123") is True


def test_string_with_whitespace_and_numbers():
    assert has_numbers(" 123 ") is True
    assert has_numbers("abc 123") is True


@pytest.mark.parametrize(
    "today_str, day_name, expected",
    [
        (
            "2024-09-02",
            "Monday",
            "09/09/2024",
        ),  # Today is Monday, so next Monday is in 7 days
        (
            "2024-09-02",
            "Tuesday",
            "09/03/2024",
        ),  # Today is Monday, next Tuesday is tomorrow
        (
            "2024-09-02",
            "Sunday",
            "09/08/2024",
        ),  # Today is Monday, next Sunday is in 6 days
        (
            "2024-09-03",
            "Wednesday",
            "09/04/2024",
        ),  # Today is Tuesday, next Wednesday is tomorrow
        (
            "2024-09-03",
            "Monday",
            "09/09/2024",
        ),  # Today is Tuesday, next Monday is in 6 days
    ],
)
def test_get_next_day_of_week(today_str, day_name, expected):
    mock_today = datetime.strptime(today_str, "%Y-%m-%d")
    with patch(
        "uk_bin_collection.common.datetime"
    ) as mock_datetime:  # replace 'your_module' with the actual module name
        mock_datetime.now.return_value = mock_today
        mock_datetime.side_effect = lambda *args, **kw: datetime(*args, **kw)
        result = get_next_day_of_week(day_name, date_format="%m/%d/%Y")
        assert result == expected


def test_build_retry_session_defaults():
    session = build_retry_session()
    adapter = session.get_adapter("https://example.com")
    retry = adapter.max_retries
    assert retry.total == 5
    assert retry.backoff_factor == 1.5
    assert retry.status_forcelist == (429, 500, 502, 503, 504)
    assert retry.allowed_methods == ("GET",)


def test_build_retry_session_custom_headers_and_methods():
    session = build_retry_session(
        headers={"User-Agent": "test-agent"}, retry_methods=("POST",)
    )
    assert session.headers["User-Agent"] == "test-agent"
    adapter = session.get_adapter("https://example.com")
    assert adapter.max_retries.allowed_methods == ("POST",)


def test_get_scraper_user_agent_uses_installed_version():
    with patch("uk_bin_collection.common._pkg_version", return_value="1.2.3"):
        result = get_scraper_user_agent()
    assert result == (
        "uk-bin-collection/1.2.3 (+https://github.com/robbrad/UKBinCollectionData)"
    )


def test_get_scraper_user_agent_falls_back_when_not_installed():
    with patch(
        "uk_bin_collection.common._pkg_version", side_effect=PackageNotFoundError
    ):
        result = get_scraper_user_agent()
    assert result == (
        "uk-bin-collection/1.0 (+https://github.com/robbrad/UKBinCollectionData)"
    )


def test_get_scraper_user_agent_custom_fallback():
    with patch(
        "uk_bin_collection.common._pkg_version", side_effect=PackageNotFoundError
    ):
        result = get_scraper_user_agent(fallback_version="dev")
    assert result == (
        "uk-bin-collection/dev (+https://github.com/robbrad/UKBinCollectionData)"
    )


def test_align_user_agent_to_browser_rewrites_a_stale_chrome_version():
    stale = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    )
    assert align_user_agent_to_browser(stale, "154") == (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36"
    )


def test_align_user_agent_to_browser_leaves_a_matching_version_alone():
    current = "Mozilla/5.0 Chrome/154.0.0.0 Safari/537.36"
    assert align_user_agent_to_browser(current, "154") == current


def test_align_user_agent_to_browser_rewrites_edge_too():
    agent = "Mozilla/5.0 Chrome/138.0.0.0 Safari/537.36 Edg/138.0.0.0"
    assert align_user_agent_to_browser(agent, "154") == (
        "Mozilla/5.0 Chrome/154.0.0.0 Safari/537.36 Edg/154.0.0.0"
    )


def test_align_user_agent_to_browser_does_not_touch_other_version_numbers():
    agent = "Mozilla/5.0 AppleWebKit/537.36 Chrome/138.0.0.0 Safari/537.36"
    aligned = align_user_agent_to_browser(agent, "154")
    assert "AppleWebKit/537.36" in aligned
    assert "Safari/537.36" in aligned


@pytest.mark.parametrize("missing", [None, ""])
def test_align_user_agent_to_browser_is_a_no_op_without_both_inputs(missing):
    agent = "Mozilla/5.0 Chrome/138.0.0.0"
    assert align_user_agent_to_browser(agent, missing) == agent
    assert align_user_agent_to_browser(missing, "154") == missing


def test_get_local_chrome_major_version_is_empty_when_undetectable():
    import uk_bin_collection.common as common_module

    original = common_module._local_chrome_major
    try:
        common_module._local_chrome_major = ""
        with mock.patch(
            "webdriver_manager.core.os_manager.OperationSystemManager."
            "get_browser_version_from_os",
            side_effect=OSError("no chrome here"),
        ):
            assert common_module.get_local_chrome_major_version() == ""
    finally:
        common_module._local_chrome_major = original


def test_align_user_agent_to_browser_rewrites_a_wrong_platform_token():
    linux_ua = (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"
    )
    assert align_user_agent_to_browser(
        linux_ua, "154", "Windows NT 10.0; Win64; x64"
    ) == (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36"
    )


def test_align_user_agent_to_browser_leaves_the_platform_alone_by_default():
    linux_ua = "Mozilla/5.0 (X11; Linux x86_64) Chrome/138.0.0.0"
    assert align_user_agent_to_browser(linux_ua, "154") == (
        "Mozilla/5.0 (X11; Linux x86_64) Chrome/154.0.0.0"
    )


def test_align_user_agent_to_browser_rewrites_the_platform_without_a_version():
    linux_ua = "Mozilla/5.0 (X11; Linux x86_64) Chrome/138.0.0.0"
    assert align_user_agent_to_browser(linux_ua, "", "Windows NT 10.0; Win64; x64") == (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/138.0.0.0"
    )


@pytest.mark.parametrize(
    "platform,expected",
    [
        ("win32", "Windows NT 10.0; Win64; x64"),
        ("darwin", "Macintosh; Intel Mac OS X 10_15_7"),
        ("linux", "X11; Linux x86_64"),
        ("aix7", ""),
    ],
)
def test_get_local_ua_platform_token(platform, expected):
    with mock.patch("uk_bin_collection.common.sys.platform", platform):
        assert get_local_ua_platform_token() == expected


def test_create_webdriver_local_aligns_the_user_agent_to_the_real_browser():
    stale = "Mozilla/5.0 (X11; Linux x86_64) Chrome/138.0.0.0 Safari/537.36"
    with mock.patch(
        "uk_bin_collection.common.webdriver.Chrome"
    ) as mock_chrome, mock.patch(
        "uk_bin_collection.common.ChromeDriverManager"
    ), mock.patch(
        "uk_bin_collection.common.get_local_chrome_major_version", return_value="154"
    ), mock.patch(
        "uk_bin_collection.common.get_local_ua_platform_token",
        return_value="Windows NT 10.0; Win64; x64",
    ):
        mock_chrome.return_value = mock.MagicMock()
        create_webdriver(None, headless=True, user_agent=stale)

        options = mock_chrome.call_args.kwargs["options"]
    assert (
        "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "Chrome/154.0.0.0 Safari/537.36" in options.arguments
    )


def test_create_webdriver_remote_keeps_the_callers_user_agent():
    # A remote grid's Chrome version isn't knowable from here, so don't guess.
    stale = "Mozilla/5.0 Chrome/138.0.0.0 Safari/537.36"
    with mock.patch(
        "uk_bin_collection.common.webdriver.Remote"
    ) as mock_remote, mock.patch(
        "uk_bin_collection.common.get_local_chrome_major_version",
        return_value="154",
    ), mock.patch(
        "uk_bin_collection.common.get_local_ua_platform_token",
        return_value="Windows NT 10.0; Win64; x64",
    ):
        mock_remote.return_value = mock.MagicMock()
        create_webdriver("http://selenium:4444", headless=True, user_agent=stale)

        options = mock_remote.call_args.kwargs["options"]
    assert f"--user-agent={stale}" in options.arguments


@pytest.mark.parametrize(
    "platform,env,expected",
    [
        ("win32", {}, True),
        ("darwin", {}, True),
        ("linux", {}, False),
        ("linux", {"DISPLAY": ":99"}, True),
        ("linux", {"WAYLAND_DISPLAY": "wayland-0"}, True),
    ],
)
def test_has_local_display(platform, env, expected):
    with mock.patch("uk_bin_collection.common.sys.platform", platform), mock.patch.dict(
        "uk_bin_collection.common.os.environ", env, clear=True
    ):
        assert has_local_display() is expected


def test_create_stealth_webdriver_returns_none_without_a_display():
    with mock.patch("uk_bin_collection.common.has_local_display", return_value=False):
        assert create_stealth_webdriver() is None


def test_create_stealth_webdriver_does_not_pin_the_chrome_version():
    # Pinning version_main is what broke MidlothianCouncil once Chrome moved
    # past the hardcoded 146, so undetected-chromedriver must detect it.
    fake_uc = mock.MagicMock()
    fake_uc.Chrome.return_value = mock.MagicMock()
    with mock.patch(
        "uk_bin_collection.common.has_local_display", return_value=True
    ), mock.patch.dict("sys.modules", {"undetected_chromedriver": fake_uc}):
        assert create_stealth_webdriver() is fake_uc.Chrome.return_value

    assert "version_main" not in fake_uc.Chrome.call_args.kwargs


def test_create_stealth_webdriver_returns_none_when_the_browser_wont_start():
    fake_uc = mock.MagicMock()
    fake_uc.Chrome.side_effect = RuntimeError("no chrome")
    with mock.patch(
        "uk_bin_collection.common.has_local_display", return_value=True
    ), mock.patch.dict("sys.modules", {"undetected_chromedriver": fake_uc}):
        assert create_stealth_webdriver() is None


def test_create_webdriver_prefers_the_stealth_driver_when_asked():
    sentinel = mock.MagicMock()
    with mock.patch(
        "uk_bin_collection.common.create_stealth_webdriver", return_value=sentinel
    ) as stealth:
        assert create_webdriver(None, stealth=True) is sentinel
    stealth.assert_called_once()


def test_create_webdriver_ignores_stealth_for_a_remote_grid():
    # A remote grid can't open a real window, so don't waste a uc start on it.
    with mock.patch(
        "uk_bin_collection.common.create_stealth_webdriver"
    ) as stealth, mock.patch(
        "uk_bin_collection.common.webdriver.Remote"
    ) as mock_remote:
        mock_remote.return_value = mock.MagicMock()
        create_webdriver("http://selenium:4444", stealth=True)
    stealth.assert_not_called()


def test_create_webdriver_falls_back_when_stealth_is_unavailable():
    with mock.patch(
        "uk_bin_collection.common.create_stealth_webdriver", return_value=None
    ), mock.patch(
        "uk_bin_collection.common.webdriver.Chrome"
    ) as mock_chrome, mock.patch(
        "uk_bin_collection.common.ChromeDriverManager"
    ):
        mock_chrome.return_value = mock.MagicMock()
        create_webdriver(None, stealth=True)
    mock_chrome.assert_called_once()
