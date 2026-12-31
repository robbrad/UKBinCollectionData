=======
## 0.178.0 (2026-12-31)

### Feat

- add Guernsey

### Fix

- check every address on an Inverclyde street before trusting its dates
- read South Oxfordshire and Vale of White Horse from their new service
- read Inverclyde's dates from the council's map
- pass on North Yorkshire's message when it finds no bin days
- use the new Plymouth and Lincoln forms and name Anglesey's form page
- let Welwyn Hatfield setups from before May 2024 fetch the page
- **ha**: pass --skip_get_url to scraper and fix East Herts URL

## 0.177.0 (2026-12-29)

### Feat

- consolidate iTouchVision councils on a shared HTTP client

### Fix

- find a house number behind a name in iTouchVision addresses
- keep Rushmoor collections that a holiday has delayed
- keep Bristol's retries inside Home Assistant's minute
- replace the dead link to the council list in the issue form
- trust the certificate Flintshire's server forgets to send
- read Broadland without Selenium
- read Bristol's new collection day finder
- read South Norfolk dates moved for Christmas, and add food waste
- **TonbridgeAndMallingBC**: determine collection year independently per row

### Refactor

- share the missing-intermediate-certificate adapter

## 0.176.0 (2026-12-28)

### Feat

- **ha**: choose a bin's colour from a list
- **ha**: explain every field and translate all the text
- **ha**: check a council's details before saving them
- **ha**: let users merge renamed bins and see when action is needed

### Fix

- **ha**: handle edge cases found in review

### Refactor

- **ha**: move the coordinator into its own module

## 0.175.0 (2026-12-28)

### BREAKING CHANGE

- Clackmannanshire and Stirling now need a house number or name. Mid Ulster
takes a house number or name in place of the full address. Stratford-on-Avon needs a UPRN.
East Herts bin names come from a new source, and Great Yarmouth no longer lists bulky
collection slots.

### Feat

- add Trafford Council
- **lewisham**: apply revised holiday collection days
- add pendle borough council

### Fix

- late December pass (22 contributor PRs, issue fixes, Trafford) (#2413)
- **cheshire-east**: read the whole year, not the next few jobs
- address review findings in Edinburgh, Trafford and Stirling
- **achieveforms**: read the closed-forms notice with the HTML parser
- note the councils that now ask for more, or name bins differently
- **edinburgh**: keep the street rounds when the live calendar only has a tree
- report failed lookups instead of returning partial or wrong results
- **hertsmere**: read alternating weeks from the council's calendars
- **achieveforms**: get a lookup token for East Cambridgeshire and Torridge
- **tower-hamlets**: stop the local form class shadowing the shared session
- **ha**: offer newly needed inputs on the reconfigure form
- **oxford**: skip the blank date the council sometimes lists first
- **blackburn**: keep the checked calendar parser and add the postcode lookup
- **lewisham**: keep the schedule when the holiday lookup can't help
- **stirling**: keep the street when matching flats and named houses
- **stirling**: match the address exactly and drop the unused Selenium input
- **stirling**: request collections for the property, not the whole council area
- add a timeout to the shared postcode check
- close both copies of barking and dagenham's popup
- brighton and hove sometimes returned no dates
- st helens sometimes returned no dates
- **southgloucestershirecouncil**: return AHP (nappy) collections and other dated services
- read Edinburgh collections from the council's live calendar
- keep good Greenwich holiday dates when one row is unreadable
- skip "No change" rows in Royal Borough of Greenwich holiday dates
- clackmannanshire must match the exact address
- midlothian collections without a webdriver, with festive dates
- stratford-on-avon needs only a uprn
- read waltham forest collections without a webdriver
- leave out bookable bulky slots for great yarmouth
- great yarmouth returned dates for no address
- **moray**: read next year's calendar as well as this year's
- read blackburn collections from the new schedule page
- read mid ulster collections from the council's bin calendar api
- pick the nearest year for undated collection dates in four councils
- **east-herts**: guard non-dict JSON root and whitespace descriptions
- **east-herts**: use Cloud9 CitizenMobile API for bin collections
- point north warwickshire and sandwell at their form pages
- send the lookup token achieveforms councils now require
- handle bank holiday notes in North Lincolnshire dates

## 0.174.3 (2026-12-22)

### Fix

- address CodeRabbit review comments
- address review findings in the combined changes
- show nearest and following North Kesteven collections
- **Buckinghamshire**: mint the form-engine token per run instead of hardcoding it

## 0.174.2 (2026-12-14)

### Fix

- **shropshire**: call the council's API over plain HTTP instead of driving a browser
- **shropshire**: call the council's API over plain HTTP instead of driving a browser
- **shropshire**: say when the council's search finds no properties for a postcode

## 0.174.1 (2026-12-13)

### Fix

- **nottingham**: ask for the street name when only a house number is given
- **nottingham**: ask for the street name when only a house number is given

## 0.174.0 (2026-12-13)

### BREAKING CHANGE

- Gosport now needs a house number or name with your postcode, and a browser
(Selenium). Existing postcode-only setups must be reconfigured.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
- Shropshire's old /property/<UPRN> links no longer work. Reconfigure with your
postcode and house number, or the new your-collection-days link. A browser (Selenium) is needed.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
- Nottingham no longer accepts a UPRN. Reconfigure with your postcode and your house
number with street name (for example "10 Example Street").
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
- the weekly food collection is no longer reported for Blackburn with Darwen, because
the council's new page does not list it.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>
- South Lanarkshire no longer takes the first address when your postcode has several.
Add your house number or name, which must match the start of your address.
Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>

### Feat

- rewrite hyndburn as a plain http scraper

### Fix

- December pass (council fixes, 11 contributor PRs consolidated, breaking changes noted)
- **nottingham**: set the test entry for the new postcode and house number lookup
- **shropshire**: set the Shropshire and Gosport test entries for their new lookups
- **havering**: trust the intermediate certificate the council's API server forgets to send
- **hyndburn**: use the rotated iTouchVision key and the shared address matcher
- **common**: let select_unique_address take options that are dicts
- **lambeth**: match the house number with the shared matcher and add tests
- **armagh-banbridge**: match the house number with the shared matcher and add tests
- **ards-north-down**: match the house number with the shared matcher and add tests
- **antrim-newtownabbey**: match the house number with the shared matcher and add tests
- **redditch**: match the house number with the shared matcher and add tests
- **gosport**: drive the council's own form because api.supatrak.com is gone
- **cardiff**: read the new webforms proxy instead of the retired auth service
- **itouchvision**: use the rotated AES key for Newport and Buckinghamshire
- **hammersmith-fulham**: raise the council's no-results message and add a timeout
- **hinckley-bosworth**: say when the council has no online street information
- **north-lanarkshire**: raise when the council redirects to no-information-found
- **belfast**: raise the council's own message when it has no bin data
- **walsall**: fetch with curl_cffi because the WAF challenges python-requests
- **shropshire**: look up the property id through the council's new site
- **cannock-chase**: add explicit request timeouts for Cannock Chase and Burnley
- **east-renfrewshire**: say when the council's address lookup returns nothing
- **nottingham**: use the council's new ReCollect lookup
- **blackburn**: read the council's new waste collection schedule page
- **south-lanarkshire**: choose the address with the shared matcher and never take the first
- tighten south lanarkshire address matching
- look up lambeth uprn from postcode and house number
- look up armagh banbridge craigavon uprn from postcode
- look up ards and north down uprn from postcode and house number
- look up antrim and newtownabbey property id from postcode
- look up redditch uprn from postcode and house number
- **harrogate**: add a request timeout, offline tests and a current UPRN lookup note
- **wyre-forest**: read the literal date the council page now shows for one bin
- **south-hams**: stop sending the retired fcc_session_cookie
- reuse initial collection data when setting up calendars
- scrape North Yorkshire bin calendar for Harrogate

### Refactor

- **common**: add select_unique_address, an address matcher that never guesses

## 0.173.9 (2026-11-28)

### Fix

- November local pass (16 councils fixed live, 5 contributor PRs consolidated)
- **salesforce**: drive shadow-DOM flows in page JavaScript for four councils
- **torbay**: find the bin dates link by its text, not an absolute XPath
- **midlothian**: honour headless so Chrome starts without a display
- **stockton**: use curl_cffi and skip past garden-waste dates
- **great-yarmouth**: use curl_cffi and infer the year of dates that have none
- **east-renfrewshire**: use curl_cffi because headless Chrome meets a Turnstile page
- **east-lindsey**: use curl_cffi because headless Chrome meets a Turnstile page
- **chichester**: use curl_cffi because headless Chrome meets a Turnstile page
- **cherwell**: read results from forms.cherwell.gov.uk and raise when none are found
- **boston**: post the form with curl_cffi instead of Selenium
- **ashfield**: read the council's address API instead of the retired Selenium portal
- **arun**: wait for the address page and match the house number whole-word
- **chelmsford**: raise on silent errors found in review
- **chelmsford**: update test data and input.json for the new lookup
- **chelmsford**: read the PDF calendar instead of the retired ICS file
- exclude ended garden services before validating dates
- use current Epping Forest AchieveService collections
- **carmarthenshire**: read collections for homes on the new separated recycling service
- updated new fn so that new dates work achor=today and inclusive on last date (today+400 incl.)
- **councils**: build Edinburgh, Thurrock and Greenwich schedules from today so they never run out

## 0.173.8 (2026-11-14)

### Fix

- **common**: import holidays lazily so a broken install cannot stop every council

## 0.173.7 (2026-11-14)

### Fix

- restore the legacy stored-URL fallback that check_uprn broke in 8 councils

## 0.173.6 (2026-11-14)

### Fix

- November council fixes from contributor PRs (Gedling, Canterbury, Newcastle, Charnwood, Lancaster, East Herts, East Suffolk, Torfaen, East Hampshire, Wolverhampton, Nuneaton, Sevenoaks)
- November council fixes from 9 contributor PRs (Gedling, Canterbury, Newcastle, Charnwood, Lancaster, East Herts, East Suffolk, Torfaen, East Hampshire)
- **gedling**: use the council offices as test data instead of a home address
- **sevenoaks**: match the address that starts with the house number, not one containing it
- **nuneaton-bedworth**: raise when the street can't be resolved instead of returning nothing
- **wolverhampton**: never guess an address, read only the innermost columns
- handle wolverhampton's updated bin collection page layout
- treat calendar get_events end_date as exclusive
- **gedling**: refuse an ambiguous house number and an empty result
- **east-suffolk**: keep the old "standard bin" wording alongside brackets
- **canterbury**: keep a clear message for a 403 and add offline tests
- **gedling**: report a portal page without its action URL as changed
- **gedling**: read the council's new bin collections portal, without a browser
- **EastSuffolkCouncil**: strip bin descriptors in brackets
- switch canterbury to the council's new bin dates endpoint
- **east-herts**: follow the council's new collection-days lookup
- separate Lancaster red and yellow recycling streams
- upgrade Charnwood legacy URLs to HTTPS
- validate Charnwood legacy property URLs
- restore Charnwood legacy property URL support
- improve newcastle address matching against recollect
- send a desktop user agent for torfaen and add its lad code
- add missing lad code for east hampshire

## 0.173.5 (2026-10-17)

### Fix

- **common**: raise instead of exiting when a PAON, UPRN or USRN is missing (#2291)

## 0.173.4 (2026-10-17)

### Fix

- **swansea**: follow the council's move to the new GOSS collection search

## 0.173.3 (2026-10-16)

### Fix

- **rhondda-cynon-taff**: follow the council page move

## 0.173.2 (2026-10-16)

### Fix

- **east-hampshire**: read the calendar's four month columns correctly

## 0.173.1 (2026-10-15)

### Fix

- **common**: add an opt-in stealth driver for Cloudflare Turnstile councils
- **gloucester**: wait for the address option, not a fixed two seconds
- **ceredigion**: match the postcode link by href, not by text()

## 0.173.0 (2026-10-15)

### BREAKING CHANGE

- the inputs change from uprn to postcode + house_number. The
app's only entry point requires a postcode, and its address links carry a
per-session Liberty Create record id rather than a UPRN, so a UPRN cannot be
used to reach a property. Existing Home Assistant users must reconfigure the
integration after the release that carries this.
- a week-long range says which bins go out that week but
not on which day, so the scraper now needs the user's area and their
normal collection weekday rather than a uprn and postcode. Both are
passed in the existing house_number field, e.g. "North, Monday" or
"Clay Cross, Friday", following the OrkneyIslandsCouncil precedent for a
non-address value in that field; nothing in collect_data.py or the Home
Assistant config flow needs new plumbing. Existing users must
reconfigure. input.json drops uprn, postcode and web_driver in the same
commit.

### Fix

- **doncaster**: rewrite onto the council's OnCreate waste app
- **isle-of-wight**: read the calendar PDF URL out of the Blazor circuit
- **north-east-derbyshire**: parse the published area calendars
- retire FyldeCouncil, now behind a login-only waste portal
- **input.json**: replace unusable Southend and Tamworth test data
- **broxbourne**: name a council-side empty address lookup in the error
- **common**: align Selenium User-Agent with the browser actually running
- **teignbridge**: follow the bin lookup to its new endpoint, drop Selenium
- **herefordshire**: send a real User-Agent past the Azure gateway

## 0.172.7 (2026-10-15)

### Fix

- repair 8 councils (Armagh, Knowsley, Portsmouth, Hillingdon, Torbay, Orkney, High Peak, Staffs Moorlands)

## 0.172.6 (2026-10-15)

### Fix

- **ci**: skip version bump when no commits are releasable; add maintainer playbook

## 0.172.5 (2026-09-24)

### Fix

- **south-lanarkshire**: parse the new XFP form's bin collection table
- **ci**: wait for PyPI to index before the release Docker build

## 0.172.4 (2026-09-24)

### Fix

- **exeter**: send realistic browser headers on the address-finder request
- **sunderland**: send a full realistic header set alongside TLS impersonation
- **canterbury**: use the API's prod stage instead of the retired Beta stage
- **solihull**: handle bin cards with no collection history
- **ha**: redact household and endpoint values from config-flow diagnostics
- **bolsover**: use a continuous fortnight index for bin parity, not a relative week number
- **sunderland**: use curl_cffi to pass Cloudflare's TLS fingerprint challenge
- **vale-of-white-horse**: don't infer a collection date into a bank holiday or Christmas week

## 0.172.3 (2026-09-05)

### Fix

- **buckinghamshire**: move to the council's current form-engine endpoints

## 0.172.2 (2026-09-03)

### Fix

- **councils**: fix 4 real bugs found triaging PR #2222's full CI run

## 0.172.1 (2026-09-03)

### Fix

- **deps**: bump pytest-asyncio to unblock pytest 9, closing the rest of Dependabot's open alerts
- **ci**: make Poetry actually target the setup-python interpreter
- **deps**: keep HA back-compat to 2023.10.0, scope homeassistant fixtures out of root conftest
- **deps**: bump homeassistant dev dependency to clear cryptography CVEs (#2221)

## 0.172.0 (2026-09-03)

### Feat

- Improve SocietyWorks backend councils.

### Fix

- **gravesham**: support postcode + house number, not just UPRN (#2182)
- **hinckley-bosworth**: rewrite for the site's new HTML-based dates page (#2191)
- **south-oxfordshire**: split combined bin sentence into separate entries (#2197)
- **newark-sherwood**: PID alone is sufficient, fix stale table selector (#2202)
- **midlothian**: settle before typing into the postcode field (#2212)
- **vale-of-white-horse**: roll stale dates forward by the fortnight (#2213)
- **canterbury**: detect API 403 as an outage, raise a clear error (#2215)
- **woking**: collect every collection row, not just the first (#2216)
- **ci**: exclude shared base modules from the council/JSON parity check
- **gateshead**: rewrite as pure HTTP, no browser (#2217)
- **highpeak**: switch to Agenda view to avoid Month-view cutoff (#2218)
- **testvalley**: stop stripping ordinal suffixes, none remain in dates
- **societyworks**: guard missing Location header, anchor address match
- [Dumfries] do not download iCal file twice.

## 0.171.3 (2026-08-03)

### Fix

- #2204 recompute bin countdown at local midnight

## 0.171.2 (2026-08-02)

### Fix

- #2193 add migration to restore auto-refresh for existing entries
- remove dead migration that forced manual_refresh_only=True
- preserve update_interval, label options checkbox, add flow tests
- invert refresh checkbox to positive auto_refresh_enabled

### Refactor

- extract shared auto_refresh_enabled default resolver

## 0.171.1 (2026-07-26)

### Fix

- **broxtowe**: rewrite scraper for the council's rebuilt self-service form
- **broxtowe**: match form fields by role suffix, not exact generated id

## 0.171.0 (2026-07-25)

### Feat

- **midsuffolk**: surface the Following Collection Date column

### Fix

- **lichfield,midsuffolk**: address CodeRabbit review findings
- **ha**: correct inverted manual_refresh_only logic, expose Fenland postcode
- **lichfield**: pair bin cards with their own date, not by position
- **bedfordshire**: rewrite parser for council site redesign
- correct wrong source URLs for Cardiff and Blackburn with Darwen

## 0.170.6 (2026-07-16)

### Fix

- **councils**: rewrite PowysCouncil as pure HTTP, no browser (#2175)

## 0.170.5 (2026-07-15)

### Fix

- **councils**: anchor Babergh address regex; clear error on backend fault (#2173)

## 0.170.4 (2026-07-15)

### Fix

- **councils**: dedupe EalingCouncil into LondonBoroughEaling (#1884)

## 0.170.3 (2026-07-14)

### Fix

- **councils**: rewrite Slough and Sunderland as pure HTTP, no browser
- **councils**: rewrite HaringeyCouncil for the new JSON API (#2113)

## 0.170.2 (2026-07-14)

### Fix

- #2168 NorthWestLeicestershire - sync HA config metadata with scraper

## 0.170.1 (2026-07-14)

### Fix

- FlintshireCountyCouncil - skip schedule-note rows, not a bin type
- #2153 LincolnCouncil - roll forward a stale anchor date

## 0.170.0 (2026-07-13)

### BREAKING CHANGE

- the scraper now takes a real postcode and house
number/name as separate parameters, matching every other council's
convention, instead of the whole address crammed into the postcode
field (a quirk of the old iframe's free-text search box that no longer
applies now the platform has changed entirely). Updated the wiki_note
and test fixture accordingly.

### Fix

- DartfordBoroughCouncil - send a User-Agent, fail loudly if no table
- SwaleBoroughCouncil - update form field ids, not a Cloudflare block
- MidAndEastAntrimBoroughCouncil - rewrite for WhiteSpace WRP platform
- BarkingDagenham - dismiss overlays blocking the postcode field
- AngusCouncil - update selectors for redesigned AchieveForms flow
- EastLindseyDistrictCouncil - match form fields by stable suffix

## 0.169.1 (2026-07-13)

### Fix

- EastDevonDC - identify scraper with a User-Agent header
- #2158 AberdeenshireCouncil - stop fetching the unused root URL

## 0.169.0 (2026-07-13)

### BREAKING CHANGE

- automations checking for sensor.<name>_<bin_type> state
== "unavailable" to mean "no data for this bin type" will stop firing;
check for state == "No collections scheduled" instead.

### Fix

- #2127 detect EnvironmentFirst DB outage, raise a clear error
- #1672 BREAKING CHANGE - bin sensor no longer goes Unavailable for "no scheduled date"
- #1672 show "No collections scheduled" instead of Unavailable
- #1462 RochfordCouncil - use end of collection week, not the start
- #2073 retry transient connection failures in the shared HTTP fetch
- #2098 WiltshireCouncil - capture all same-day collection events
- #2109 MidSuffolkDistrictCouncil - fix selectors and parsing for redesigned results page

## 0.168.0 (2026-07-13)

### Feat

- LondonBoroughLewisham - replace Selenium scraper with requests-based API client

### Fix

- SomersetCouncil - scope date lookups per-bin, handle missing 'followed by' date
- #2111 BedfordBoroughCouncil - drop stale /35 path segment, filter past dates
- WaverleyBoroughCouncil - fix 'u1' tag-name typo, should be 'ul'
- DarlingtonBoroughCouncil - update selectors for redesigned results page
- #2139 StaffordshireMoorlandsDistrictCouncil - rewrite for new Syncfusion Public Dashboard
- EdenDistrictCouncil - delegate to WestMorlandAndFurness backend
- #2140 SunderlandCityCouncil - bypass Cloudflare with undetected-chromedriver
- #2141 CeredigionCountyCouncil - capture all schedule panels, not just 'Weekly'
- #2150 TorridgeDistrictCouncil - reach getRoundCalendarForUPRN via AchieveForms broker
- #2146 NewcastleCityCouncil - rewrite for ReCollect API
- #1945 BolsoverCouncil - correctly handle Round B (WeekBlack/WeekBandG=2)
- #2120 PowysCouncil - dismiss cookie consent prompt before Find address click
- #2149 HighPeakCouncil - rewrite for new Syncfusion Public Dashboard
- #2126 FenlandDistrictCouncil - accept PremiseID directly via uprn param
- BirminghamCityCouncil - import missing date_format from common
- #2125 StratfordUponAvonCouncil - skip postcode lookup when UPRN already known
- #2125 StratfordUponAvonCouncil - guard check_postcode for UPRN-only configs
- guard milton keynes scraper against api error responses
- update South Kesteven binday scraper
- #2116 fix SSL errors and session cookies for Vale of White Horse
- support Babergh's new collection-day table format
- East Cambs: Use new API backend
- birmingham city council
- handle Rugby Council API errors
- update Rugby Borough Council scraper

## 0.167.1 (2026-06-02)

### Fix

- #2010 #2019 Edinburgh/Thurrock - update wiki_note to reflect new postcode-based config
- #2006 BradfordMDC - add new garden waste element ID (CTID-JFhRyRPU)
- #1999 MidlothianCouncil - add web_driver to input.json for HA config flow
- #1969 LincolnCouncil - fix NoneType error when UPRN not provided

## 0.167.0 (2026-06-02)

### Feat

- add west devon borough council scraper
- add postcode lookup for wolverhampton city council
- add postcode lookup for lincoln council
- add postcode lookup for vale of glamorgan council
- add postcode lookup for south derbyshire district council
- add postcode + house number lookup for westmorland and furness
- add postcode + house number lookup for dumfries and galloway
- add postcode + house number lookup for east devon
- add postcode + house number lookup for calderdale, remove selenium
- add postcode + house number lookup for sheffield council
- add postcode + house number lookup for camden council
- **BassetlawDistrictCouncil**: add new scraper using ReCollect API
- add ClackmannanshireCouncil scraper
- update Royal Borough of Greenwich collection dates automatically for bank holidays
- **GedlingBoroughCouncil**: rewrite to use address lookup API
- add comhairle nan eilean siar (western isles) scraper
- add orkney islands council scraper
- add southend-on-sea city council scraper
- add inverclyde council scraper
- add caerphilly county borough council scraper
- add merthyr tydfil county borough council scraper
- add bridgend county borough council scraper
- add tower hamlets council scraper
- add shetland islands council scraper
- add tamworth borough council scraper
- add scottish borders council scraper
- add postcode auto-resolve for westminster (usrn lookup)
- add westminster city council scraper
- add torfaen council scraper via itouchvision portal
- add isle of wight council scraper
- rewrite north west leicestershire as pure http scraper
- add postcode lookup for malvern hills district council

### Fix

- update test data - MerthyrTydfil working postcode, notes for Southend/Tamworth
- correct test params for 6 councils in input.json (house_number, postcode, uprn)
- add 15 missing council entries to input.json for parity check
- address CodeRabbit review feedback
- harden forest of dean address search and data extraction
- address CodeRabbit review feedback
- harden cotswold address search and data extraction
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- stratford upon avon - add postcode lookup via council api
- address CodeRabbit review feedback
- wirral council - rewrite for new localgov drupal site
- address CodeRabbit review feedback
- **WolverhamptonCityCouncil**: fix CSS class match and skip non-bin divs
- address CodeRabbit review feedback
- **MorayCouncil**: add postcode-based property lookup
- **LincolnCouncil**: zero-pad UPRN to 12 digits
- **EastDevonDC**: zero-pad UPRN to 12 digits
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- dover district council - rewrite for new portal api
- address CodeRabbit review feedback
- vale of glamorgan - add user-agent header to api request
- address CodeRabbit review feedback
- south derbyshire - add ssl bypass and user-agent header
- address CodeRabbit review feedback
- london borough of richmond - support uprn directly as pid
- address CodeRabbit review feedback
- mole valley - fix html parsing broken by nested strong tags
- **BroxtoweBoroughCouncil**: update test address to residential
- address CodeRabbit review feedback
- **CeredigionCountyCouncil**: fuzzy address matching in dropdown
- **HorshamDistrictCouncil**: rewrite as pure requests, no Selenium
- **BlackpoolCouncil**: add Premises lookup for address-based UPRN resolution
- **MertonCouncil**: add postcode search for property ID resolution
- **LondonBoroughSutton**: add postcode search and fix HTML parsing
- **WyreForestDistrictCouncil**: rewrite to scrape actual council site
- add timeout to requests in RoyalBoroughofGreenwich.py
- **MiddlesbroughCouncil**: initialise place_id before address loop
- **BlackpoolCouncil**: handle null jobsField from Bartec API
- **DumfriesandGallowayCouncil**: detect HTML error before iCal parse
- **FolkestoneandHytheDistrictCouncil**: strip leading zeros from UPRN
- **CarmarthenshireCountyCouncil**: guard against empty date strings
- exeter city council - remove unnecessary skip_get_url
- swale borough council - handle relative date strings
- bexley council - adapt to async page loading
- remove debug code from Wokingham scraper, increase page load wait
- add all new council entries to input.json after merge conflicts
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- address CodeRabbit review feedback
- log malformed South Lanarkshire schedule rows
- make South Lanarkshire schedule parsing defensive
- add playwright path for warrington cloudflare bypass
- add session priming for east cambridgeshire
- add EastHampshireDC to input.json for parity check
- update east hampshire to new ishare endpoint
- rewrite fenland to use imactivate bins api
- update wokingham form selectors and add playwright path
- search by postcode only in newark and sherwood scraper
- rewrite blackburn as pure http (remove selenium dependency)
- handle missing followed-by div in test valley scraper
- rewrite east ayrshire council scraper for recollect api
- BaberghDistrictCouncil - fail loud on unparseable collection lines
- BaberghDistrictCouncil - handle "Today - " / "Tomorrow - " date prefix

### Refactor

- rewrite Wokingham as pure HTTP (no Selenium/Playwright needed)
- remove Playwright dependency from Warrington, Wokingham, and Isle of Wight scrapers
- tighten DurhamCouncil scraper

## 0.166.1 (2026-05-02)

### Fix

- StirlingCouncil - resolve street from postcode when only house number provided
- UttlesfordDistrictCouncil - fall back to house number prefix match in dropdown
- BroxtoweBoroughCouncil - fall back to house number text match in dropdown

## 0.166.0 (2026-05-01)

### Feat

- include food waste collections for Southampton City Council

### Fix

- ThanetDistrictCouncil, StaffordshireMoorlandsDistrictCouncil - indentation errors from PR #1947 merge
- server.py indentation bug from PR #1935 merge
- ThurrockCouncil - accept real postcode + house number
- EdinburghCityCouncil - accept real postcode + house number
- EastRidingCouncil - replace Selenium with direct JSON API
- FarehamBoroughCouncil - switch to calendar page after JSON API broke
- NorthKestevenDistrictCouncil - make own HTTP request instead of using page param
- MidSuffolkDistrictCouncil - replace sleep with WebDriverWait, fix date parsing, improve address matching
- ChelmsfordCityCouncil - replace Selenium with requests to avoid emarsys popup timeout
- SouthOxfordshireCouncil - establish session before UPRN cookie, strip supplementary notes from bin type
- RotherhamCouncil - rewrite for Imactivate API (postcode + paon)
- MidSussexDistrictCouncil - migrate to council-branded Whitespace portal
- EnvironmentFirst/Eastbourne/Lewes - handle restructured page
- WestSuffolkCouncil — UA header + h4 title rename
- NorthHertfordshireDistrictCouncil - migrate to Netcall Liberty Create portal
- ArmaghBanbridgeCraigavonCouncil - send full browser User-Agent to pass WAF
- ChelmsfordCityCouncil - dismiss email-signup modal blocking form
- BostonBoroughCouncil - drive chosen.js widget for renamed address select
- TewkesburyBoroughCouncil - handle new API response format
- ConwyCountyBorough - try yearly-rotating result URL candidates
- ConwyCountyBorough - add retry for flaky council server
- ConwyCountyBorough - drop -xmas2025 seasonal endpoint
- HastingsBoroughCouncil - update subdomain el -> el2
- reliability sweep — Chorley skip_get_url, Islington+Medway timeouts
- GreatYarmouthBoroughCouncil - use current year instead of hardcoded 2025
- NorthYorkshire - find HTML data dynamically in AJAX response
- LondonBoroughOfRichmondUponThames - rewrite for My Richmond page migration
- add realistic user_agent to all Selenium scrapers missing one
- NorthNorfolkDistrictCouncil - rewrite for X-Forms (old OFML form 404)
- BarnetCouncil - rewrite for Jadu migration (Liferay/Granicus gone)
- EastLothianCouncil - rewrite for Drupal migration (ASP site gone)
- MorayCouncil - rewrite for annual calendar (7-day view removed)
- EppingForestDistrictCouncil - replace Selenium with ArcGIS REST API
- WindsorAndMaidenheadCouncil - replace Selenium with requests
- StirlingCouncil - replace Selenium with Recollect API
- validate UPRN, fail on retry exhaustion, raise on empty result
- BexleyCouncil - replace Selenium with requests (WasteWorks HTML)
- NeathPortTalbotCouncil - user_agent and JS click for overlay bypass
- HorshamDistrictCouncil - user_agent, postcode ID selector, JS click on submit
- PeterboroughCityCouncil - pass user_agent and update container selector
- NewhamCouncil - updated card selectors, nbsp stripping, date format fallback
- guard rows_data against null before dereferencing
- CrawleyBoroughCouncil - add XML response parsing fallback
- RushmoorCouncil - handle raw JSON instead of HTML-wrapped response
- SalfordCityCouncil - use lxml parser for malformed HTML
- ShropshireCouncil - use full link text for bin type
- ReigateAndBansteadBoroughCouncil - select populated span instead of first
- OxfordCityCouncil - handle multiple editor divs
- SouthHamsDistrictCouncil - init fcc_session_token before try block
- SwaleBoroughCouncil - use parse_collection_date for "is due today" handling
- SwaleBoroughCouncil - add user_agent to webdriver
- BrentCouncil - add User-Agent header
- add timeout and raise_for_status to request
- BlabyDistrictCouncil - add User-Agent header to prevent 403
- **EastSuffolkCouncil**: support changes made to page
- BaberghDistrictCouncil, MidSuffolkDistrictCouncil, RotherDistrictCouncil, WirralCouncil - date parsing, null handling, input.json config

## 0.165.0 (2026-03-28)

### Feat

- Lancaster City - support food waste collection (#1895)
- support lancaster city food waste collection
- North Northamptonshire - add food caddy bin type support (#1894)
- add support for food caddy bin type in North Northamptonshire Council scraper

### Fix

- expose errors in lancaster city date parsing
- correct casing for food caddy bin type in North Northamptonshire Council scraper
- Herefordshire Council - incorrectly picking up non-date string (#1888)
- Herefordshire Council incorrectly picking up non-date string
- EalingCouncil/LondonBoroughEaling - use collectionDate not collectionDateString (#1886)
- EalingCouncil/LondonBoroughEaling: Use collectionDate not collectionDateString

### Refactor

- ChorleyCouncil - use requests instead of Selenium (#1891)

## 0.164.0 (2026-03-14)

### Feat

- NewhamCouncil - add food waste collection scraping

### Fix

- update address selection XPath for BroxbourneCouncil
- nuneaton and bedworth
- nuneaton and bedworth
- NewhamCouncil - correct datetime parsing from DD/MM/YYYY to MM/DD/YYYY
- NewhamCouncil - disable SSL verification to resolve certificate verification errors
- updated ID's for multiple elements that had changed
- Broxtowe Borough Council
- #1872 - Broxtowe Borough Council
- Adding North Warwickshire Borough Council
- #1869 - Adding North Warwickshire Borough Council
- Bath and North East Somerset
- #1876 -  Bath and North East Somerset
- Hinckley & Bosworth Council
- #1879 - Hinckley & Bosworth Council
- Midlothian Council
- #1880 Midlothian Council
- Merton Council
- #1868 - Merton Council
- Eastleigh Borough Council
- #1867 - Eastleigh Borough Council
- London Borough Havering
- #1863 - London Borough Havering
- Leeds City Council
- #1864 - Leeds City Council
- North East Derbyshire District Council
- #1861 - North East Derbyshire District Council
- Cumberland Council
- #1858 - Cumberland Council
- Barking & Dagenham
- #1855 - Barking & Dagenham
- Redcar and Cleveland Council
- #1848 - Redcar and Cleveland Council
- Wakefield City Council
- #1853 - Wakefield City Council
- Bromley Borough Council
- #1851 Bromley Borough Council
- Mid Suffolk District Council
- #1845 - Mid Suffolk District Council
- Powys Council
- #1846 - Powys Council
- LondonBoroughHammersmithandFulham
- LondonBoroughHammersmithandFulham
- HarboroughDistrictCouncil
- HarboroughDistrictCouncil
- Adding Hammersmith & Fulham
- #1504 - Adding Hammersmith & Fulham
- Harborough District Council
- #1831 - Harborough District Council
- London Borough Redbridge
- #1836 - fix: London Borough Redbridge

## 0.163.0 (2026-02-02)

### Feat

- #1686 GosportBoroughCouncil - Add new council using Supatrak API
- #1593 #1618 #1794 - Add Causeway Coast and Glens, Rossendale Borough, North Warwickshire to GooglePublicCalendarCouncil

### Fix

- #1831 HarboroughDistrictCouncil - use data instead of json, suppress SSL warnings, improve parsing
- #1831 HarboroughDistrictCouncil - add SSL bypass and better error handling for 502 errors
- #1836 LondonBoroughRedbridge - updated selectors for redesigned website

## 0.162.7 (2026-02-02)

### Fix

- resolve issues #1776, #1780, #1782 - Camden, NE Derbyshire, Newport
- Broken councils
- remove URLs from translation strings for HACS compliance
- **CumberlandCouncil**: remove obsolete duplicate entries
- **AmberValleyBoroughCouncil**: filter invalid date 01/01/0001
- Kingston parser for HTML format change with explicit error handling
- Kingston-upon-Thames website HTML format change
- UttlesfordDistrictCouncil use color names for bin types
- EastHertsCouncil handle empty NextDate values
- UttlesfordDistrictCouncil incorrect bin types due to wrong alt text
- compare dates without time component in UttlesfordDistrictCouncil
- UttlesfordDistrictCouncil hardcoded year 2024
- Wyre Forest District Council
- #1835 - Wyre Forest District Council
- Babergh District Council
- #1783 - Babergh District Council
- Mid Suffolk District Council
- #1746 - Mid Suffolk District Council
- Waverley Borough Council
- #1834 - Waverley Borough Council
- London Borough Sutton
- #1830 - London Borough Sutton
- Bolton Council
- #1792 - Bolton Council
- Coventry City Council
- #1808 - Coventry City Council
- Slough Borough Council
- #1822 - Slough Borough Council
- Bromley Borough Council
- #1829 - Bromley Borough Council
- Burnley Borough Council
- #1820 - Burnley Borough Council

### Refactor

- add explicit datetime import in UttlesfordDistrictCouncil

## 0.162.6 (2026-01-14)

### Fix

- FolkestoneandHytheDistrictCouncil.py
- CastlepointDistrictCouncil
- Folkestone and Hythe District Council
- Castlepoint District Council
- #1803 #1793 Castlepoint District Council
- Folkstone and Hythe District Council
- #1760 - Folkstone and Hythe District Council
- Newark and Sherwood District Council
- #1777 - fix: Newark and Sherwood District Council
- South Lanarkshire Council
- #1771 -  South Lanarkshire Council
- Renfrewshire Council
- #1500 - Renfrewshire Council

## 0.162.5 (2025-12-08)

### Fix

- West Oxfordshire
- West Oxfordshire
- Adur & Worthing (#1454), Hillingdon (#1680)

## 0.162.4 (2025-12-08)

### Fix

- Cumberland Council

## 0.162.3 (2025-12-08)

### Fix

- Islington, Worcester

## 0.162.2 (2025-12-07)

### Fix

- Broken councils

## 0.162.1 (2025-12-07)

## 0.162.0 (2025-12-07)

### Feat

- Add support for Isle of Anglesey County Council
- replace Selenium with Cloud9 mobile API for NHDC bin collection data
- Adding Harlow Council
- #1639 Adding Harlow Council
- Adding Blackpool Council
- #1640 Adding Blackpool Council

### Fix

- add User-Agent header to KingsLynnandWestNorfolkBC scraper
- **southgloucestershirecouncil**: check none instead of empty string
- Treat missing response data as an error to prevent silent failure
- address latest CodeRabbit feedback
- address CodeRabbit feedback
- Fix input.json data
- fix UPRN param encoding for SouthamptonCityCouncil
- Replace loop variable for clarity in North Hertfordshire parsing logic
- Let requests handle query param encoding
- Address edge case in address splitting
- Handle edge case for date parsing validation
- Don't bail on invalid date format
- Add comment explaining where auth header came from
- Improve error handling for mobile API requests and JSON parsing
- Use constant for mobile API container count
- Improve error handling for mobile API JSON response
- Use named imports from common
- Add sorting key for bin collections using parsed datetime
- Improve error handling for collection date parsing
- Use `line.strip()` in list comp
- Update comment to match behaviour
- Amend list comprehension variable name to avoid shadowing
- Remove unused variable assignment
- Perform postcode/paon string manipulation after checking truthiness
- WiltshireCouncil.py
- Rushmoor Council
- #1724 - Rushmoor Council
- Wiltshire Council
- #1689 - Wiltshire Council
- Halton Borough Council
- #1209 Halton Borough Council
- Northumberland Council
- #1711 - Northumberland Council - Requires 12 digit UPRN
- South Lanarkshire Council
- #1712 - South Lanarkshire Council
- Argyll and Bute Council
- #1718 - Argyll and Bute Council
- Thurrock Council
- #1720 - Thurrock Council
- Mid Sussex
- #1721 Mid Sussex
- Chelmsford City Council
- #1707
- #1706 -  London Borough of Lambeth
- #1706 -  London Borough of Lambeth
- Fife Council
- Armagh Banbridge Craigavon Council
- #1622

### Refactor

- Adjust return payload aggregation logic

## 0.161.0 (2025-11-08)

### Feat

- Dumfries and Galloway Council

### Fix

- Herefordshire Council
- Herefordshire Council
- Southampton City Council
- #1698
- Newport City Council
- #1229
- Middlesborough Council
- #1382 - Removed the need for Selenium
- Boston Borough Council
- #1690
- Chelmsford City Council
- #1688 - BREAKING CHANGE
- Derby City Council
- #1676
- London Borough of Hounslow
- #1683
- Brighton & Hove
- #1685 - New URL
- Brighton & Hove
- #1685 - New URL
- Hart District Council
- #1625
- London Borough of Harrow
- #1621
- Wokingham Borough Council
- #1641
- Norwich City Council
- #1653
- Rochdale Council
- #1675
fix: #1259
- **tendring**: ignore stale 'Next collection' dates older than today
- **tendring**: restore headless=True default and silence unused lambda arg for lint
- **tendring**: use 'Next collection' column; fix imports/strings/waits; robust iframe/cookie handling
- **tendring**: read 'Next collection' column; harden cookie/iframe handling; normalise dd/MM/YYYY

## 0.160.1 (2025-10-21)

### Fix

- test valley wrong dates
- Remove merge conflict
- remove merge conflict
- remove merge conflict message

## 0.160.0 (2025-10-21)

### Feat

- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant
- adding tests to ensure releases work with Home assistant

## 0.159.3 (2025-10-20)

### Fix

- Broken dependancies

## 0.159.2 (2025-10-19)

### Fix

- allow pillow 11.x to fix home assistant compatibility

## 0.159.1 (2025-10-18)

### Fix

- Add null checks to prevent AttributeError when collection date text is not found. Introduces extract_collection_date() helper that safely extracts dates and returns None if parsing fails, allowing the scraper to gracefully skip missing collection types.

## 0.159.0 (2025-10-18)

### Feat

- Modernize South Kesteven scraper with requests-based approach and OCR

### Fix

- **feedbank**: address improvements suggested in PR review
- Update NorthTynesideCouncil to reflect changes to website and extract schedule from the UPRN linked page

## 0.158.1 (2025-10-18)

### Fix

- remove merge conflict annotations and delete old code
- click on the submit button instead of sending ENTER

## 0.158.0 (2025-10-11)

### Feat

- workflow overhaul
- workflow overhaul

## 0.157.0 (2025-10-11)

### Feat

- Create tag-on-merge.yml
- Update bump.yml
- fix bump.yml
- Update TorbayCouncil.py
- Update bump.yml
- fix release pipeline bump.yml
- fix Torbay

### Fix

- Update AberdeenCityCouncil.py
- Update TorbayCouncil.py
- Update TorbayCouncil.py
- Update TorbayCouncil.py
- Update URL for NewForestCouncil
- New URL and page for wheelie bins
- improve Mid Suffolk District Council holiday handling with dynamic bank holiday detection
- Oxford now rejects the "Requests" default user agent
- #1557 - Adding East Dunbartonshire
- #1557 - Adding East Dunbartonshire
- #1569 - Somerset Council
- #1569 - Somerset Council
- #1559 - Newport City Council
- #1559 - Newport City Council
- #1574 - Test Valley Borough Council
- #1574 - Test Valley Borough Council
- #1566 South Gloucestershire Council

## 0.154.0 (2025-09-21)

### Feat

- handle changes to northumberland council website
- modify input for NorthumberlandCouncil to accept uprn instead of house number, and use new page structure

### Fix

- the cookie banner is not optional
- #1570 - Slough Borough Council
- #1570 - Slough Borough Council
- #1520 - Erewash Borough Council
- #1520 - Erewash Borough Council
- #1554 - Folkestone and Hythe District Council
- #1554 - Folkestone and Hythe District Council
- #1604 - West Berkshire Council
- #1604 - West Berkshire Council
- #1606 - Brighton and Hove City Council
- #1606 - Brighton and Hove City Council
- #1565 - BCP Council
- #1565 - BCP Council
- #1571 - Castle Point District Council
- #1571 - Castle Point District Council
- #1584 - NorthHertfordshireDistrictCouncil
- #1584 - NorthHertfordshireDistrictCouncil
- #1599
- #1599 - Basingstoke Council
- #1587
- #1587 - Hartlepool Borough Council
- #1588
- #1588 Glasgow City Council
- #1591
- #1591 Rushmoor Council

## 0.153.0 (2025-09-02)

### Feat

- Change buckinghamshire council to get data from endpoint

### Fix

- 1573 Update Bolton council URL
- East Herts Council
- #1575
- Runnymede Borough Council
- #1513
- Wiltshire Council
- #1533
- Staffordshire Moorlands District Council
- #1535
- Ipswich Borough Council
- #1548
- North East Lincs
- Hinckley and Bosworth Borough Council
- Nuneaton Bedworth Borough Council
- #1514
- Lichfield District Council
- 1549

## 0.152.11 (2025-08-25)

### Feat

- fix releases process

### Fix

- date extraction in RochfordCouncil data parsing
- parsing error in BH selenium
- **hacs**: respect the headless option

### Refactor

- **hacs**: improve build_ukbcd_args with formatter functions

## 0.152.10 (2025-08-04)

### Fix

- Gateshead and East Lothian
- Enfield and Broxbourne
- East Herts
- FermanaghOmaghDistrictCouncil
- Enfield and Broxbourne
- East Herts

## 0.152.9 (2025-08-03)

### Fix

- Cotswald and coventry
- Fixing multiple broken councils
- multiple broken councils

## 0.152.8 (2025-07-26)

### Fix

- Add headers to request for Swindon Borough Council
- Add headers to requests for Royal Borough of Greenwich Fixes #1496 by ensuring that the requests are not rejected due to lack of headers.
- **MidlothianCouncil**: add request headers to resolve 403 Forbidden

## 0.152.7 (2025-07-01)

### Fix

- maidstone selenium fix

## 0.152.6 (2025-06-18)

### Fix

- removed In Progress from date
- removed a degub print statement
- **RugbyBoroughCouncil**: Amended parsed date from full to abbreviated month date, may worked but jun and jul did not
- **RugbyBoroughCouncil**: Amended parsed date
- Reworked Cumberland Council to cater for postcode addition
- **OxfordCityCouncil**: Fixed Oxford City Council parsing dues to changes in output from the website

## 0.152.5 (2025-06-07)

### Fix

- South Ribble and version pinning issues for input.json

## 0.152.4 (2025-06-07)

### Fix

- **SouthRibble**: Corrected Date formatting issue
- **SouthRibble**: Resolved South Ribble without selenium

## 0.152.3 (2025-06-04)

### Fix

- NorthHertfordshire selenium script
- Adur council
- Eastleigh date fix
- removed duplicates in BradfordMDC

## 0.152.2 (2025-06-04)

### Fix

- Update Makefile
- Update CheshireEastCouncil.py
- Github action to handle branch name with parentheses

## 0.152.1 (2025-05-15)

### Fix

- Update to fix North Somerset
- Glasgow SSL bypass
- more robust Northumberland
- updated Eastleigh input.json
- Eastleigh cloudflare fix
- converted collection datetimes into dates for BH parsing.
- Eastleigh cloudflare fix
- Eastleigh cloudflare fix
- added check_uprn to simplified councils
- simplified Swindon
- simplified East Devon
- simplified Dover
- Simplified Dartford
- simplified Cheshire East
- simplified Charnwood input.json
- improved Charnwood
- Adur Worthing fix
- Chorley simplification
- Bexley simplification
- added URL to Torbay script
- Guildford fixes
- reworked Maidstone
- maidstone input.json
- Croydon selenium version
- Stoke date-time fix

## 0.152.0 (2025-05-02)

### Feat

- Added Fermanagh Omagh
- Added Twekesbury
- added Slough council
- Added Argus Council
- added Angus to input.json

### Fix

- Chichester now only requires postcode and house number
- Broadland now only requires postcode and house number
- Barking now only requires postcode and house number
- Brighton now only requires postcode and house number
- ensured all bins for this council
- added skip_get_url to hyndburn

## 0.151.0 (2025-04-27)

### Feat

- version bump

### Fix

- more robust brent date handling
- input.json requires web_driver
- Rugby fix

## 0.150.0 (2025-04-27)

### Feat

- added melton
- added pembrokeshire

### Fix

- added melton
- processed all bins for Moray

## 0.148.6 (2025-04-27)

## 0.148.5 (2025-04-27)

### Fix

- output check
- parsed bin info
- selenium navigation
- input.json changes

## 0.148.4 (2025-04-27)

### Fix

- used canonical 'nice name'

## 0.148.3 (2025-04-25)

### Fix

- working hyndburn
- hyndburn input.json

## 0.148.2 (2025-04-24)

### Fix

- Update docker-compose.yml
- updated input.json
- cloudflare fix - switch to selenium method
- simplified blackburn

## 0.148.1 (2025-04-22)

### Fix

- added bank holiday offsets.
- added bank holiday offsets.

## 0.148.0 (2025-04-19)

### Feat

- adding Wrexham and #1046 Horsham councils

### Fix

- Argyll and Bute council #1053

## 0.147.2 (2025-04-18)

### Fix

- wait for element to be clickable

## 0.147.1 (2025-04-18)

### Fix

- #1351 - moved geopandas to petry dev

## 0.147.0 (2025-04-18)

### Feat

- add council tests results map

## 0.146.2 (2025-04-18)

### Fix

- adding map checking and matching

## 0.146.1 (2025-04-18)

### Fix

- more robust bank holiday handling

## 0.146.0 (2025-04-18)

### Feat

- #1342 Adding Includes Trafford, Clackmannanshire, Havant, North Warwickshire, Newry Mourne and Down, East Dunbartonshire, Pendle, Torfaen, East Hampshire, Ribble Valley, Brentwood, Isle of Wight, Westmorland and Furness, Derry and Strabane, and Norwich. Google Cal support for PDF councils via ICS file

### Fix

- Black reformatting

## 0.145.0 (2025-04-18)

### Feat

- Adding PDF councils

## 0.144.4 (2025-04-18)

### Fix

- Bristol #1275

## 0.144.3 (2025-04-17)

### Fix

- better address for input.json
- bank holiday overrides
- more robust address searching
- simple parsing done
- Selenium navigation

## 0.144.2 (2025-04-17)

### Fix

- knowsley
- knowsley
- knowsley
- knowsley
- KnowsleyMBCouncil.py
- #1220 adding Mid Ulster District Council

## 0.144.1 (2025-04-17)

### Fix

- fix Sandwell garden waste collection date

## 0.144.0 (2025-04-17)

### Feat

- added great yarmouth

## 0.143.6 (2025-04-17)

### Fix

- Renfrewshire Council

## 0.143.5 (2025-04-17)

### Fix

- Google Cal

## 0.143.4 (2025-04-17)

### Fix

- Google Cal

## 0.143.3 (2025-04-15)

### Fix

- #1301 Fix Leeds Council

## 0.143.2 (2025-04-15)

### Fix

- #1301 Fix Leeds Council

## 0.143.1 (2025-04-15)

### Fix

- Set the bin_type when different day

## 0.143.0 (2025-04-13)

### Fix

- corrected url in input.json
- fixed input.json
- parsed Barking Dagenham collection information
- selenium navigation Barking

## 0.142.0 (2025-04-13)

### Feat

- Added Stirling Council

### Fix

- typo in input.json

## 0.141.4 (2025-04-13)

### Fix

- #1304 - sesnors goes to unknown if the data is blank from councils who are less reliable

## 0.141.3 (2025-04-13)

### Fix

- Newham council

## 0.141.2 (2025-04-13)

### Fix

- Newham council
- Newham council

## 0.141.1 (2025-04-12)

### Fix

- missing finally block on selenium tests

## 0.141.0 (2025-04-12)

### Feat

- #1185 Adding PeterboroughCity Council

## 0.140.0 (2025-04-11)

### Feat

- Added Broadland District Council

### Fix

- cleanup of council file
- added Broadland to input.json

## 0.139.0 (2025-04-07)

### Feat

- adding #1037
- adding #1032 North Devon Count Council

### Fix

- #1296 Forest of dean
- 939 adding South Holland District Council - Lincolnshire UK

## 0.138.1 (2025-04-05)

### Fix

- Walhtam forest council - revert previous changes

## 0.138.0 (2025-04-05)

### Feat

- Adding Hastings Borough Council
- Adding Fylde Council

### Fix

- #1249
- #1039
fix: #1181
fix: #1266
fix: #1274
- Gloucester City Council
- #1282
- Mid Devon Council
- #1277
fix: #1287
- West Oxfordshire Council
- #1290

## 0.137.0 (2025-04-05)

### Feat

- #816 adding trafford council

## 0.136.0 (2025-03-24)

### Feat

- Adding Southampton City Council
- Adding Cambridge City Council
- Adding Spelthorne Borough Council

### Fix

- #1057
- #1264
- #1270
- Bexley Council
- #1256
- HinckleyandBosworthBoroughCouncil
- #1207
- Hackney Council
- #1230
- Castlepoint District Council
- #1252
- Canterbury City Council
- #1254

## 0.135.4 (2025-03-24)

### Fix

- parse scheduleCodeWorkflowIDs instead of scheduleCodeWorkflowID for Hackney Council

## 0.135.3 (2025-02-23)

## 0.135.2 (2025-02-19)

### Fix

- North Yorkshire - multiple bins on a day

## 0.135.1 (2025-02-18)

### Fix

- devcontainer

## 0.135.0 (2025-02-17)

### Fix

- #833 adding Middlesbrough and check script for Selenium
- Cotswold District Council
- #1238
- Leeds City Council
- #1222

## 0.134.3 (2025-02-15)

### Fix

- Update input.json
- 1235 Councils missing Selenium in input.json

## 0.134.2 (2025-02-15)

### Fix

- 1232 East herts missing Selenium url in input.json
- Derbyshire Dales District Council
- Conwy County Borough
- Sunderland City Council
- #1219
- Tendring District Council
- #1221

## 0.134.1 (2025-02-11)

### Fix

- Cheltenham Borough Council
- #1061

## 0.134.0 (2025-02-07)

### Feat

- Ipswich Borough Council - trying different address
- Ipswich Borough Council - correcting param name in input.json
- Ipswich Borough Council - added input.json values and refactored code
- Ipswich Borough Council - initial implementation
- Adding Runnymede Borough Council
- Adding Cherwell District Council
- Adding Epsom and Ewell Borough Council
- Adding Redcar and Cleveland Council
- Adding Amber Valley Borough Council
- Adding Bolsover Council

### Fix

- #1214
- #923
- #895
- #841
- #903
- #990
- Torridge District Council
- #1204
- Neath Port Talbot
- #1213

## 0.133.0 (2025-02-02)

### Feat

- adding manual refresh

## 0.132.0 (2025-02-02)

### Feat

- adding manual refresh

## 0.131.0 (2025-02-02)

### Feat

- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding unit tests for the new manual refresh
- adding manual refresh control

## 0.130.1 (2025-01-30)

### Fix

- slow councils

## 0.130.0 (2025-01-29)

### Feat

- Add Herefordshire Council (closes: #1011)

### Fix

- Fix spacing in wiki name

## 0.129.0 (2025-01-29)

### Fix

- input.json
- input.json

## 0.128.6 (2025-01-29)

### Fix

- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting

## 0.128.5 (2025-01-29)

### Feat

- Adding East Staffordshire Borough Council

### Fix

- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update CheshireEastCouncil.py
- Adding East Lothian Council
- #1171
- #1052
fix: #1083

## 0.128.4 (2025-01-28)

### Feat

- Adding Boston Borough Council

### Fix

- Update CheshireEastCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update CheshireEastCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Leicester City Council
- #1178
- Cardiff Council
- #1175
- Newcastle City Council
- #1179
- #1180
- Midlothian Council
- #1192 - Adding Next Page support

## 0.128.3 (2025-01-28)

### Fix

- Update CheshireEastCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml

## 0.128.2 (2025-01-28)

### Fix

- Add communal recycling and communal rubbish
- Add garden waste to Merton Council

## 0.128.1 (2025-01-28)

### Fix

- Update AberdeenshireCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml

## 0.128.0 (2025-01-28)

### Feat

- implement Medway Council (#1021)

### Fix

- Forgot to include skip_get_url

## 0.127.4 (2025-01-25)

### Fix

- NewForestCouncil

## 0.127.3 (2025-01-16)

### Fix

- Swale Borough Council
- #1139
- Vale of White Horse
- #1156
- South Oxfordshire Council
- #1158
- Surrey Heath Borough Council
- #1164
- Carmarthenshire County Council
- #1167
- Glasgow City Council
- #1166

## 0.127.2 (2025-01-13)

### Fix

- Update bin type to be the full string

## 0.127.1 (2025-01-10)

### Fix

- Use visibility of list rather than existence
- Update Rushcliffe Borough Council input elements and flow
- Merton Council
- NewarkAndSherwoodDC
- Rushcliffe Borough Council
- Powys Council
- Staffordshire Moorlands District Council
- Stroud District Council
- Vale of Glamorgan Council
- West Oxfordshire District Council

## 0.127.0 (2025-01-07)

### Feat

- Adding Oadby And Wigston Borough Council
- Add Gwynedd Council
- Adding Denbighshire Council
- Adding Dundee City Council
- Adding Brent Council
- Adding West Dunbartonshire Council
- Adding Cumberland Council

### Fix

- #929
- Cornwall Council
- #1137
- #1125
- #1106
- #1108
- #1109
- #1134
- Northumberland Council
- #1082
- #1110
- Waltham Forest
- #1126
- London Borough Sutton
- #1131
- Kirklees Council
- #1129 - Breaking Change. UPRN required

## 0.126.2 (2025-01-07)

### Fix

- **tests**: updates test case url for coventry city council
- **tests**: removes duplicate key for coventry city council
- updates coventry city council button text

## 0.126.1 (2025-01-06)

### Fix

- behave_testing
- behave_testing

## 0.126.0 (2025-01-04)

### Fix

- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml

## 0.125.2 (2025-01-04)

### Fix

- Update ArdsAndNorthDownCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update README.md to have links to Full and Partial Integration Test Reports
- Update behave_pull_request.yml
- Update README.md to have links to Full and Partial Integration Test Reports
- Swale Borough Council
- #1080
(cherry picked from commit 6f580b39fb68b8079990221e050ae8dd6d2b7285)
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update ArdsAndNorthDownCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update README.md to have links to Full and Partial Integration Test Reports
- Update WestLindseyDistrictCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml

## 0.125.1 (2025-01-04)

### Fix

- correctly handle year increment for January dates

## 0.125.0 (2025-01-04)

### Feat

- Adding Redditch Borough Council
- Adding Blaenau Gwent County Borough Council
- Adding Wandsworth Council

### Fix

- #1068
- #1098
- Wiltshire Council
- #1094
- Salford City Council
- #1097
- #1078
- Merton Council
- Swale Borough Council
- #1080
- London Borough Sutton
- #1076
- Update behave_schedule.yml
- Update bump.yml

## 0.124.4 (2025-01-04)

### Fix

- Update behave_schedule.yml

## 0.124.3 (2025-01-04)

### Fix

- allure reporting
- allure reporting
- allure reporting

## 0.124.2 (2025-01-03)

### Fix

- Update behave.yml

## 0.124.1 (2025-01-03)

### Fix

- avoid crashing on unexpected string value

## 0.124.0 (2025-01-02)

### Feat

- Hart District Council

## 0.123.2 (2024-12-19)

### Fix

- Update behave.yml

## 0.123.1 (2024-12-18)

### Feat

- #1063 - rewrite Kirklees Council parser for new website
- #1067 - Add garden bin collections where available for Norwich City Council
- Adding Wandsworth Council

### Fix

- Update AberdeenCityCouncil.py
- Update behave.yml
- #1101 - Fix table parsing for Walsall Council
- Remove invalid escape sequence warnings from West Lindsey District Council
- #1073 - change method of generating bin types to avoid manual mapping for Rugby Borough Council
- add missing backticks to separate colour config and standard usage instructions
- #1078
(cherry picked from commit 89d93666bb659010d1c130b98c1d81c6ff80cf7c)
- change date format to project default for Merton Council
- correct date logic for Swale Borough Council
- Merton Council
- London Borough Sutton
- #1076
(cherry picked from commit 1eab20c9a57c9c4438ea343f374202bb2e9b98ca)
- Swale Borough Council
- #1080
(cherry picked from commit 6f580b39fb68b8079990221e050ae8dd6d2b7285)
- correct date/year logic for West Lindsey District Council
- replace West Lindsey's input with working address
- #1089 - Correct shifted dates in Bromley Borough Council
- remove WDM import
- #1087 - Food waste date incorrect for West Berkshire Council

## 0.123.0 (2024-12-17)

## 0.122.0 (2024-12-04)

### Feat

- Adding Monmouthshire County Council
- Adding Hinckley and Bosworth Borough Council

### Fix

- Glasgow City Council
- Merton Council
- Blaby District Council
- Warwick District Council
- Blackburn Council
- Carmarthenshire County Council
- High Peak Council
- CarmarthenshireCountyCouncil

## 0.121.1 (2024-12-03)

### Fix

- London Borough of Lewisham to have more reliable parsing of dates

## 0.121.0 (2024-11-24)

### Feat

- Royal Borough of Greenwich
- Adding London Borough of Lewisham
- Adding Hackney Council
- Adding Sandwell Borough Council
- Adding Moray Council
- Adding Kings Lynn and West Norfolk Borough Council
- Adding Wyre Forest District Council
- Adding Folkstone and Hythe District Council
- Adding Cheltenham Borough Council
- Adding Thurrock Council

### Fix

- West Northamptonshire Council
- East Ayrshire Council
- Cotswold District Council

## 0.120.0 (2024-11-20)

### Feat

- Adding Hartlepool Borough Council
- Adding Newcastle Under Lyme Council
- Adding London Borough of Havering
- Add Garden collection to EnvironmentFirst
- Adding Cumberland Council (Allerdale District)
- Adding North Hertfordshire District Council

### Fix

- #844
- #778
- #769
- #1025
- Mid Siffolk and Babergh Garden Collection Day
- #1026
This will require the use of a DAY to be added to the UPRN field
- #1029
- #1028

## 0.119.0 (2024-11-20)

### Feat

- Adding Braintree District Council
- Adding Burnley Borough Council
- Adding Exeter City Council
- Adding Edinburgh City Council

### Fix

- #699
- #1015
- #1017
- #894

## 0.118.0 (2024-11-15)

### Feat

- Adding Aberdeen City Council
- Adding Wolverhampton City Council
- Adding Stevenage Borough Council
- Adding Thanet District Council
- Adding Copeland Borough Council
- Adding South Hams District Council

### Fix

- #1019
- #966
- #989
- #1004
- #1006
- #1008
- Rother District Council

## 0.117.0 (2024-11-13)

### Feat

- Adding South Staffordshire District Council fix: #885
- Adding Rother District Council

### Fix

- #1009

## 0.116.0 (2024-11-12)

### Feat

- Adding Ashfield District Council
- Adding Gravesham Borough Council
- Adding Argyll and Bute Council

### Fix

- CrawleyBoroughCouncil
- #1005
- Adding Garden collection to Babergh and MidSuffolk Council
- #995
- #579
- #991
- #692
- CheshireWestAndChesterCouncil
- #993
- Milton Keynes
- #702
- Adding Babergh and Mid Suffolk District Councils
- #868
fix: #919
- Adding Derby City Council
- #987

## 0.115.0 (2024-11-11)

### Feat

- Adding Warrington Borough Council
- Adding Antrim And Newtonabbey Council
- Adding Hertsmere Borough Council
- Adding West Lancashire Borough Council
- Broxbourne Council

### Fix

- #695
- #969
- #776
- #980
- #982
- Bradford MDC
- #984

## 0.114.6 (2024-11-09)

### Fix

- NBBC Date Fix

## 0.114.5 (2024-11-08)

### Fix

- migration logging and debugging

## 0.114.4 (2024-11-08)

### Fix

- migration not working
- migration not working

## 0.114.3 (2024-11-08)

## 0.114.2 (2024-11-08)

## 0.114.1 (2024-11-08)

### Fix

- Update manifest.json

## 0.114.0 (2024-11-07)

### Feat

- Nuneaton and Bedworth Borough Council

## 0.113.0 (2024-11-07)

## 0.112.1 (2024-11-07)

## 0.112.0 (2024-11-06)

### Feat

- adding calendar for Bins in Custom Component

### Fix

- fix manifest in custom component
- #975 adding routine to handle migration error
- #975 adding routine to handle migration error
- #767 BREAKING CHANGE - READD your sensors / config

## 0.111.0 (2024-11-06)

### Fix

- Add London Borough of Sutton
- #944
- Add Mid Devon Council
- #945
- Adding Oxford City Council
- #962
- Tunbridge Wells / Lincoln
- #963
- Glasgow City Council

## 0.110.0 (2024-11-04)

### Fix

- Adding Blaby District Council
- #904
- Adding Sefton Council
- #770
- Adding Bromsgrove District Council
- #893
- East Lindsey District Council
- #957
- Adding Carmarthenshire County Council
- #892
fix: #710
- Adding East Ayrshire Council
- #955

## 0.109.2 (2024-11-03)

### Fix

- CC testing and add Chesterfield

## 0.109.1 (2024-11-03)

### Fix

- CC testing and add Chesterfield
- CC testing and add Chesterfield

## 0.109.0 (2024-11-02)

### Feat

- Adding Cotswold District Council
- Adding Breckland Council

### Fix

- St Helens Borough Council
- #753
- NewarkAndSherwoodDC
- #941
- #658
- #656

## 0.108.2 (2024-11-01)

### Fix

- pytest-homeassistant-custom-component

## 0.108.1 (2024-11-01)

### Fix

- Pydandic version
- Pydandic version

## 0.108.0 (2024-11-01)

### Feat

- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes

## 0.107.0 (2024-10-31)

### Feat

- Adding Powys Council
- Adding Worcester City Council
- Adding Ards and North Down Council
- Adding East Herts Council
- Adding Ashford Borough Council

### Fix

- WestOxfordshireDistrictCouncil
- South Norfolk Council
- ForestOfDeanDistrictCouncil
- Croydon Council
- South Kesteven District Council
- #647
- #630
- #623
- #586
- #578
- #389

## 0.106.0 (2024-10-28)

### Feat

- Adding Stockton On Tees Council
- Adding Fife Council
- Adding Flintshire County Council

### Fix

- #930
- #933
- #750

## 0.105.1 (2024-10-24)

### Fix

- Refactor Midlothian Council scraper to use house number and postcode
- West Berkshire Council
- Southwark Council

## 0.105.0 (2024-10-21)

### Feat

- Adding Teignbridge Council
- Adding Harborough District Council
- Adding Watford Borough Council
- Adding Coventry City Council
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- Adding Powys Council
- Adding Worcester City Council
- Adding Ards and North Down Council
- Adding East Herts Council
- Adding Ashford Borough Council
- Adding Stockton On Tees Council
- Adding Fife Council
- Adding Flintshire County Council
- Adding Teignbridge Council
- Adding Harborough District Council
- Adding Watford Borough Council
- Adding Coventry City Council
- Python 3.12 only and CustomComp. Unit testing

### Fix

- #580
- #888
- #902
- #607
- CC testing and add Chesterfield
- CC testing and add Chesterfield
- CC testing and add Chesterfield
- pytest-homeassistant-custom-component
- Pydandic version
- Pydandic version
- WestOxfordshireDistrictCouncil
- South Norfolk Council
- ForestOfDeanDistrictCouncil
- Croydon Council
- South Kesteven District Council
- #647
- #630
- #623
- #586
- #578
- #389
- #930
- #933
- #750
- Refactor Midlothian Council scraper to use house number and postcode
- West Berkshire Council
- Southwark Council
- #580
- #888
- #902
- #607

## 0.104.0 (2024-10-20)

### Feat

- Adding Luton Borough Council
- Adding West Oxfordshire District Council
- Adding Aberdeenshire Council
- Adding Canterbury City Council
- Adding Swindon Borough Council

### Fix

- #697
- #694
- #659
- #590
- #900

## 0.103.0 (2024-10-20)

### Feat

- Adding RAW JSON Sensor

### Fix

- Black formatting
- Black formatting

## 0.102.0 (2024-10-20)

### Feat

- Moving from Attributes to Sensors
- Moving from Attributes to Sensors

## 0.101.0 (2024-10-20)

### Feat

- Add Midlothgian Council

## 0.100.0 (2024-10-18)

### Feat

- Adding Dudley Council
- Adding South Ribble Council
- Plymouth Council
- Adding Norwich City Council

### Fix

- #744
- #671
- #566
- #749

## 0.99.1 (2024-10-16)

### Fix

- #792 adding web_driver option to Wokingham Council

## 0.99.0 (2024-10-16)

### Feat

- Adding Lincoln Council
- Adding Tunbridge Wells Council
- Adding Perth and Kinross Council

### Fix

- Update wiki
- #748
- #598
- #572

## 0.98.5 (2024-10-15)

### Fix

- Swale Borough Council
- HaltonBoroughCouncil
- Barnet Council
- WestBerkshireCouncil

## 0.98.4 (2024-10-14)

### Fix

- West Suffolk Council
- Vale of White Horse Council
- Uttlesford District Council
- Neath Port Talbot Council
- Merton Council
- Manchester City Council
- Glasgow City Council
- BradfordMDC

## 0.98.3 (2024-10-13)

### Fix

- EastRiding

## 0.98.2 (2024-10-13)

### Fix

- MoleValley

## 0.98.1 (2024-10-13)

### Fix

- Barnet and Bexley

## 0.98.0 (2024-10-13)

### Feat

- Adding Wirral Council
- Adding Lichfield District Council
- Adding West Morland And Furness
- Adding Walsall Council
- Adding Armagh, Banbridge and Craigavon Council

### Fix

- #602
- #830
- #870
- #873
- #877

## 0.97.1 (2024-10-10)

### Fix

- NottinghamCityCouncil
- #875

## 0.97.0 (2024-10-10)

### Feat

- Adding Falkirk Council

### Fix

- #761

## 0.96.0 (2024-10-10)

### Feat

- Adding London Borough Harrow
- Adding North Ayrshire Council
- Adding Highland Council
- Add Elmbridge Borough Council
- Adding Southwark Council
- South Derbyshire District Council

### Fix

- #871
- #869
- #780
- #845
fix: #754
- #835
- #842

## 0.95.0 (2024-10-09)

### Feat

- Adding London Borough of Ealing

## 0.94.0 (2024-10-09)

### Feat

- Adding London Borough of Lambeth
- Adding Dacorum Borough Council

### Fix

- Dacorum Borough Council
- East Devon DC

## 0.93.0 (2024-10-08)

### Feat

- Update CheshireEastCouncil.py

## 0.92.0 (2024-10-08)

### Feat

- Update CheshireEastCouncil.py
- Update README.md
- Adding Wokingham Borough Council
- Adding Winchester City Council
- Adding Basildon Council
- Adding Colchester City Council

### Fix

- RochfordCouncil
- Neath Port Talbot Council
- Buckinghamshire Council
- #639
fix: #812

## 0.91.2 (2024-10-05)

### Fix

- Windsor and Maidenhead Council

## 0.91.1 (2024-10-04)

## 0.91.0 (2024-10-03)

## 0.90.0 (2024-10-03)

### Feat

- Adding East Renfrewshire Council

### Fix

- Update DorsetCouncil.py
- #829
- Update GatesheadCouncil.py
- #822

## 0.89.1 (2024-10-02)

### Fix

- High Peak have changed their cookie dialog Seems to be safe to ignore it now.

## 0.89.0 (2024-09-27)

### Feat

- Update CheshireEastCouncil.py
- Update README.md

### Fix

- release to be non pre release

## 0.88.0 (2024-09-16)

### Feat

- Add Ealing Council

### Fix

- Update README.md

## 0.87.0 (2024-09-10)

### Feat

- Add IslingtonCouncil

### Fix

- #565 Gloucester city council driver

## 0.86.1 (2024-09-09)

### Fix

- #773 Wakefield

## 0.86.0 (2024-09-06)

### Feat

- added Rotherham Council

## 0.85.7 (2024-09-05)

### Fix

- more unit tests
- more unit tests
- Chorley

## 0.85.6 (2024-09-03)

### Fix

- #795 and add reconfigure to custom comp.

## 0.85.5 (2024-09-03)

## 0.85.4 (2024-09-03)

### Fix

- #795 and add reconfigure to custom comp.
- #795 Unit Test Coverage

## 0.85.3 (2024-09-02)

### Fix

- #795 unit test coverage

## 0.85.2 (2024-09-02)

### Fix

- 791 Glasgow URL change

## 0.85.1 (2024-09-02)

### Fix

- 779 Add correct async wait to Home Assistant

## 0.85.0 (2024-08-27)

### Feat

- support for enfield council

## 0.84.2 (2024-08-27)

### Fix

- Re-work North Tyneside Council module for 2024 - some addresses do not have a garden collection
- Re-work North Tyneside Council module for 2024

## 0.84.1 (2024-08-08)

### Fix

- #771 Bolton bullet points on dates is now fixed

## 0.84.0 (2024-07-31)

## 0.83.0 (2024-07-07)

### Feat

- add has_numbers() function

### Fix

- update Gedling Borough Council parser to use alternative name key
- change Gedling to use new JSON data
- update instructions for Gedling
- update input.json to use UPRN parameter
- change DorsetCouncil.py to use API links provided in #756
- explicit import of logging.config to stop error in Python 3.11

## 0.82.0 (2024-06-13)

### Feat

- adding dev container updates
- adding dev container updates
- refactoring main files
- adding ability to set local mode in HA custom comp. if users dont have a Selenium Server

### Fix

- MidSussex

## 0.81.0 (2024-06-05)

### Feat

- Adding Wychavon District Council

### Fix

- IntTestWarnings
- IntTestWarnings

## 0.80.0 (2024-06-02)

### Feat

- Adding Uttlesford District Council
- Adding Stafford Boro Council
- Adding Swansea Council
- Adding New Forest
- Adding Three Rivers
- Adding Three Rivers

### Fix

- ThreeRivers
- #425 Entities are not updated
- sessions to avoid deprecation
- Update docker-image.yml
- Update docker-image.yml

## 0.79.1 (2024-05-29)

### Fix

- Change CSS class in search for collection types

## 0.79.0 (2024-05-28)

### Feat

- Adding Dartford
- Adding South Kesteven District Council
- Adding ChichesterCouncil
- adding HounslowCouncil
- adding HounslowCouncil
- adding HounslowCouncil
- Epping Fix
- Adding Epping Forest District Council
- Update input.json
- Epping Forest District Council
- Adding Stroud District Council
- Add support for Tendring District Council
- #269 Adding Waltham Forest
- #269 Adding Waltham Forest
- Adding council creation script

### Fix

- Update Mole Valley URL

## 0.78.0 (2024-05-26)

### Feat

- Add support for Fareham Borough Council

## 0.77.0 (2024-05-26)

### Feat

- Add support for Bracknell Forest Council

## 0.76.1 (2024-05-24)

### Fix

- Handle Barnet council cookies message

## 0.76.0 (2024-05-24)

### Feat

- add bin colour support WestSuffolkCouncil style: black format WestSuffolkCouncil
- add bin colour support WestSuffolkCouncil style: black format WestSuffolkCouncil

## 0.75.0 (2024-05-19)

### Feat

- #725 Add names to selenium test videos using "se:name" option in create webdriver function

## 0.74.1 (2024-05-18)

### Fix

- #693 Cheshire West & Chester Council Sensor Bug
- #693 Cheshire West & Chester Council Sensor Bug

## 0.74.0 (2024-05-17)

### Feat

- #722 Support Python 3.12
- #722 Support Python 3.12
- #722 Support Python 3.12

## 0.73.0 (2024-05-17)

### Feat

- #708 Adding HA to the dev container for debugging

## 0.72.0 (2024-05-17)

### Feat

- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging

## 0.71.0 (2024-05-17)

### Feat

- Update for West Suffolk Councils new website

## 0.70.0 (2024-05-17)

### Feat

- #708 Dev Container
- Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 simplifying Selenium integration tests
- #708 simplifying Selenium integration tests
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Dev Container testing
- #708 - dev container changes
- #706 Adding Dev Container
- #706 Adding initial Dev Container

## 0.69.7 (2024-05-17)

### Fix

-  #713 BarnsleyMBCouncil.py

## 0.69.6 (2024-05-16)

### Fix

- #709 Update DoverDistrictCouncil.py

## 0.69.5 (2024-05-14)

### Fix

- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 test coverage back to 100%

## 0.69.4 (2024-05-09)

### Fix

- pass in required parameter into `create_webdriver`
- test runners for `MiltonKeynesCityCouncil` and `NorthEastLincs`.

## 0.69.3 (2024-05-09)

### Fix

- fix AttributeError when no garden waste collection is available for properties using Huntingdon District Council
- add support for parsing "Today" / "Tomorrow" as date text for `BarnsleyMBCouncil`
- add support for parsing "Tomorrow" as date text for `LiverpoolCityCouncil`

## 0.69.1 (2024-05-01)

### Fix

- Handling the "Website cookies enhance your user experience." button
- Handling the "Website cookies enhance your user experience." button

## 0.69.0 (2024-04-28)

### Feat

- Adding Renfrewshire Council
- Adding Renfrewshire Council

## 0.68.2 (2024-04-28)

### Fix

- Remove 'import Dumper'

## 0.68.1 (2024-04-27)

### Fix

- input.json Bradford missing comma

## 0.68.0 (2024-04-27)

### Feat

- Add support for West Berkshire Council
- add support for Knowsley Metropolitan Borough Council
- add support for Cheshire West and Chester Council
- add support for Cheshire West and Chester Council

## 0.66.2 (2024-04-18)

### Fix

- Update HaringeyCouncil.py issue #670

## 0.66.1 (2024-04-15)

### Fix

- parse datetimes correctly and round to midnight

## 0.66.0 (2024-04-15)

## 0.65.2 (2024-04-15)

### Fix

- change address selection to fix errors selecting the user's PAON

## 0.65.1 (2024-04-15)

### Fix

- add check for parsed string length to stop datetime parsing error

## 0.65.0 (2024-04-13)

### Feat

- add Arun council
- add support for Sunderland City Council
- add support for Sunderland City Council

## 0.64.3 (2024-03-25)

### Fix

- sort data and correct dictionary name (#609)

## 0.64.2 (2024-03-24)

## 0.64.1 (2024-03-24)

### Fix

- fix Kirklees address search (switch to house & postcode)
- fixes json

## 0.64.0 (2024-03-23)

### Feat

- add Kirklees council

### Fix

- fixes json

## 0.63.0 (2024-03-23)

### Feat

- Add Solihull Council (#513)
- Add Adur and Worthing Councils (#544)
- Add Dover District Council (#614)
- Add Rochford Council (#620)
- Add Tandridge District Council (#621)
- Add West Northamptonshire Council (#567)
- Add Hull City Council (#622)
- Add Wyre Council (#625)
- Add Telford and Wrekin Co-operative Council (#632)
- Add Mansfield District Council (#560)
- Add Bedford Borough Council (#552)

### Fix

- spacing on input.json
- realign input.json
- capitalize bin type text
- formatting on input.json
- incorrect collections
- update testing URL for Merton
- attempt to resolve invisible banner hiding postcode box
- resolve JSON schema exception for date formatting
- resolve JSON schema exception for date formatting
- accept cookies banner

## 0.62.0 (2024-03-03)

### Fix

- Added missing .feature file entry to the test config for NewhamCouncil

## 0.61.1 (2024-02-16)

### Fix

- code optimisations
- Fix date parsing in WestLindseyDistrictCouncil.py

## 0.61.0 (2024-02-11)

### Feat

- Add Mole Valley District Council

## 0.60.1 (2024-02-03)

### Fix

- Update input.json Closes #599

## 0.60.0 (2024-01-28)

### Feat

- Add Scraper for St Albans City and District Council

## 0.59.1 (2024-01-25)

### Fix

- add wiki note for castlepoint
- update test data for castlepoint
- remove single line causing issues

## 0.59.0 (2024-01-20)

### Feat

- Add NorthYorkshire to test feature file
- Add north yorkshire to test input
- Add Support for north yorkshire council

### Fix

- remove unused code

## 0.58.8 (2024-01-19)

### Fix

- barnet no overrides

## 0.58.7 (2024-01-18)

### Fix

- accidentally returned strings when needed date objects, refactor to handle this
- checking for future/past dates

## 0.58.6 (2024-01-18)

### Fix

- correct date handling for North West Leicestershire

## 0.58.5 (2024-01-15)

### Fix

- Don't call driver.quit where already handled by finally block

## 0.58.4 (2024-01-15)

### Fix

- remove extra driver.quit to prevent errors

## 0.58.3 (2024-01-15)

### Feat

- Added support for Newham Council's bin collections

### Fix

- Add a default value for user_agent to fix all councils using selenium and not specifying agent

## 0.58.2 (2024-01-11)

### Fix

- use static values for bin types

## 0.58.1 (2024-01-10)

### Fix

- Eastleigh Borough Council doesnt cope with "You haven't yet signed up for ..."
- Eastleigh Borough Council doesnt cope when Garden Waste service hasn't been signed up for, which gets the value "You haven't yet signed up for our garden waste collections. Find out more about our\xa0garden waste collection service" which results in  ValueError: time data

## 0.58.0 (2024-01-10)

### Feat

- Add Test Valley Borough Council

## 0.57.0 (2024-01-09)

### Feat

- Add support for Chorley Council

## 0.56.13 (2024-01-09)

### Fix

- update logic to account for council website change

## 0.56.12 (2024-01-09)

### Fix

- duplicate driver.quit() calls causes error

## 0.56.11 (2024-01-08)

### Fix

- Headless now working on custom comp Update sensor.py

## 0.56.10 (2024-01-08)

### Fix

- headless mode in custom component

## 0.56.9 (2024-01-08)

### Fix

- headless mode

## 0.56.8 (2024-01-08)

### Fix

- headless in custom comp

## 0.56.7 (2024-01-08)

### Fix

- headless options

## 0.56.6 (2024-01-07)

### Fix

- modified Kingston-upon-Thames driver for greater reliability.

## 0.56.5 (2024-01-07)

### Fix

- Update KingstonUponThamesCouncil.py

## 0.56.4 (2024-01-07)

### Fix

- Update KingstonUponThamesCouncil.py

## 0.56.3 (2024-01-07)

### Fix

- headless options
- #542 - Selenium Grid Sessions must be terminated cleanly
- #542 - Selenium Grid Sessions must be terminated cleanly

## 0.56.2 (2024-01-07)

### Fix

- Update strings.json
- Update en.json
- Update config_flow.py

## 0.56.1 (2024-01-07)

### Fix

- Update common.py

## 0.156.0 (2025-10-11)

### Feat

- Create tag-on-merge.yml
- Update bump.yml
- fix bump.yml
- Update TorbayCouncil.py
- Update bump.yml
- fix release pipeline bump.yml
- fix Torbay

### Fix

- Update AberdeenCityCouncil.py
- Update TorbayCouncil.py
- Update TorbayCouncil.py
- Update TorbayCouncil.py
- Update URL for NewForestCouncil
- New URL and page for wheelie bins
- improve Mid Suffolk District Council holiday handling with dynamic bank holiday detection
- Oxford now rejects the "Requests" default user agent
- #1557 - Adding East Dunbartonshire
- #1557 - Adding East Dunbartonshire
- #1569 - Somerset Council
- #1569 - Somerset Council
- #1559 - Newport City Council
- #1559 - Newport City Council
- #1574 - Test Valley Borough Council
- #1574 - Test Valley Borough Council
- #1566 South Gloucestershire Council

## 0.154.0 (2025-09-21)

### Feat

- handle changes to northumberland council website
- modify input for NorthumberlandCouncil to accept uprn instead of house number, and use new page structure

### Fix

- the cookie banner is not optional
- #1570 - Slough Borough Council
- #1570 - Slough Borough Council
- #1520 - Erewash Borough Council
- #1520 - Erewash Borough Council
- #1554 - Folkestone and Hythe District Council
- #1554 - Folkestone and Hythe District Council
- #1604 - West Berkshire Council
- #1604 - West Berkshire Council
- #1606 - Brighton and Hove City Council
- #1606 - Brighton and Hove City Council
- #1565 - BCP Council
- #1565 - BCP Council
- #1571 - Castle Point District Council
- #1571 - Castle Point District Council
- #1584 - NorthHertfordshireDistrictCouncil
- #1584 - NorthHertfordshireDistrictCouncil
- #1599
- #1599 - Basingstoke Council
- #1587
- #1587 - Hartlepool Borough Council
- #1588
- #1588 Glasgow City Council
- #1591
- #1591 Rushmoor Council

## 0.153.0 (2025-09-02)

### Feat

- Change buckinghamshire council to get data from endpoint

### Fix

- 1573 Update Bolton council URL
- East Herts Council
- #1575
- Runnymede Borough Council
- #1513
- Wiltshire Council
- #1533
- Staffordshire Moorlands District Council
- #1535
- Ipswich Borough Council
- #1548
- North East Lincs
- Hinckley and Bosworth Borough Council
- Nuneaton Bedworth Borough Council
- #1514
- Lichfield District Council
- 1549

## 0.152.11 (2025-08-25)

### Feat

- fix releases process

### Fix

- date extraction in RochfordCouncil data parsing
- parsing error in BH selenium
- **hacs**: respect the headless option

### Refactor

- **hacs**: improve build_ukbcd_args with formatter functions

## 0.152.10 (2025-08-04)

### Fix

- Gateshead and East Lothian
- Enfield and Broxbourne
- East Herts
- FermanaghOmaghDistrictCouncil
- Enfield and Broxbourne
- East Herts

## 0.152.9 (2025-08-03)

### Fix

- Cotswald and coventry
- Fixing multiple broken councils
- multiple broken councils

## 0.152.8 (2025-07-26)

### Fix

- Add headers to request for Swindon Borough Council
- Add headers to requests for Royal Borough of Greenwich Fixes #1496 by ensuring that the requests are not rejected due to lack of headers.
- **MidlothianCouncil**: add request headers to resolve 403 Forbidden

## 0.152.7 (2025-07-01)

### Fix

- maidstone selenium fix

## 0.152.6 (2025-06-18)

### Fix

- removed In Progress from date
- removed a degub print statement
- **RugbyBoroughCouncil**: Amended parsed date from full to abbreviated month date, may worked but jun and jul did not
- **RugbyBoroughCouncil**: Amended parsed date
- Reworked Cumberland Council to cater for postcode addition
- **OxfordCityCouncil**: Fixed Oxford City Council parsing dues to changes in output from the website

## 0.152.5 (2025-06-07)

### Fix

- South Ribble and version pinning issues for input.json

## 0.152.4 (2025-06-07)

### Fix

- **SouthRibble**: Corrected Date formatting issue
- **SouthRibble**: Resolved South Ribble without selenium

## 0.152.3 (2025-06-04)

### Fix

- NorthHertfordshire selenium script
- Adur council
- Eastleigh date fix
- removed duplicates in BradfordMDC

## 0.152.2 (2025-06-04)

### Fix

- Update Makefile
- Update CheshireEastCouncil.py
- Github action to handle branch name with parentheses

## 0.152.1 (2025-05-15)

### Fix

- Update to fix North Somerset
- Glasgow SSL bypass
- more robust Northumberland
- updated Eastleigh input.json
- Eastleigh cloudflare fix
- converted collection datetimes into dates for BH parsing.
- Eastleigh cloudflare fix
- Eastleigh cloudflare fix
- added check_uprn to simplified councils
- simplified Swindon
- simplified East Devon
- simplified Dover
- Simplified Dartford
- simplified Cheshire East
- simplified Charnwood input.json
- improved Charnwood
- Adur Worthing fix
- Chorley simplification
- Bexley simplification
- added URL to Torbay script
- Guildford fixes
- reworked Maidstone
- maidstone input.json
- Croydon selenium version
- Stoke date-time fix

## 0.152.0 (2025-05-02)

### Feat

- Added Fermanagh Omagh
- Added Twekesbury
- added Slough council
- Added Argus Council
- added Angus to input.json

### Fix

- Chichester now only requires postcode and house number
- Broadland now only requires postcode and house number
- Barking now only requires postcode and house number
- Brighton now only requires postcode and house number
- ensured all bins for this council
- added skip_get_url to hyndburn

## 0.151.0 (2025-04-27)

### Feat

- version bump

### Fix

- more robust brent date handling
- input.json requires web_driver
- Rugby fix

## 0.150.0 (2025-04-27)

### Feat

- added melton
- added pembrokeshire

### Fix

- added melton
- processed all bins for Moray

## 0.148.6 (2025-04-27)

## 0.148.5 (2025-04-27)

### Fix

- output check
- parsed bin info
- selenium navigation
- input.json changes

## 0.148.4 (2025-04-27)

### Fix

- used canonical 'nice name'

## 0.148.3 (2025-04-25)

### Fix

- working hyndburn
- hyndburn input.json

## 0.148.2 (2025-04-24)

### Fix

- Update docker-compose.yml
- updated input.json
- cloudflare fix - switch to selenium method
- simplified blackburn

## 0.148.1 (2025-04-22)

### Fix

- added bank holiday offsets.
- added bank holiday offsets.

## 0.148.0 (2025-04-19)

### Feat

- adding Wrexham and #1046 Horsham councils

### Fix

- Argyll and Bute council #1053

## 0.147.2 (2025-04-18)

### Fix

- wait for element to be clickable

## 0.147.1 (2025-04-18)

### Fix

- #1351 - moved geopandas to petry dev

## 0.147.0 (2025-04-18)

### Feat

- add council tests results map

## 0.146.2 (2025-04-18)

### Fix

- adding map checking and matching

## 0.146.1 (2025-04-18)

### Fix

- more robust bank holiday handling

## 0.146.0 (2025-04-18)

### Feat

- #1342 Adding Includes Trafford, Clackmannanshire, Havant, North Warwickshire, Newry Mourne and Down, East Dunbartonshire, Pendle, Torfaen, East Hampshire, Ribble Valley, Brentwood, Isle of Wight, Westmorland and Furness, Derry and Strabane, and Norwich. Google Cal support for PDF councils via ICS file

### Fix

- Black reformatting

## 0.145.0 (2025-04-18)

### Feat

- Adding PDF councils

## 0.144.4 (2025-04-18)

### Fix

- Bristol #1275

## 0.144.3 (2025-04-17)

### Fix

- better address for input.json
- bank holiday overrides
- more robust address searching
- simple parsing done
- Selenium navigation

## 0.144.2 (2025-04-17)

### Fix

- knowsley
- knowsley
- knowsley
- knowsley
- KnowsleyMBCouncil.py
- #1220 adding Mid Ulster District Council

## 0.144.1 (2025-04-17)

### Fix

- fix Sandwell garden waste collection date

## 0.144.0 (2025-04-17)

### Feat

- added great yarmouth

## 0.143.6 (2025-04-17)

### Fix

- Renfrewshire Council

## 0.143.5 (2025-04-17)

### Fix

- Google Cal

## 0.143.4 (2025-04-17)

### Fix

- Google Cal

## 0.143.3 (2025-04-15)

### Fix

- #1301 Fix Leeds Council

## 0.143.2 (2025-04-15)

### Fix

- #1301 Fix Leeds Council

## 0.143.1 (2025-04-15)

### Fix

- Set the bin_type when different day

## 0.143.0 (2025-04-13)

### Fix

- corrected url in input.json
- fixed input.json
- parsed Barking Dagenham collection information
- selenium navigation Barking

## 0.142.0 (2025-04-13)

### Feat

- Added Stirling Council

### Fix

- typo in input.json

## 0.141.4 (2025-04-13)

### Fix

- #1304 - sesnors goes to unknown if the data is blank from councils who are less reliable

## 0.141.3 (2025-04-13)

### Fix

- Newham council

## 0.141.2 (2025-04-13)

### Fix

- Newham council
- Newham council

## 0.141.1 (2025-04-12)

### Fix

- missing finally block on selenium tests

## 0.141.0 (2025-04-12)

### Feat

- #1185 Adding PeterboroughCity Council

## 0.140.0 (2025-04-11)

### Feat

- Added Broadland District Council

### Fix

- cleanup of council file
- added Broadland to input.json

## 0.139.0 (2025-04-07)

### Feat

- adding #1037
- adding #1032 North Devon Count Council

### Fix

- #1296 Forest of dean
- 939 adding South Holland District Council - Lincolnshire UK

## 0.138.1 (2025-04-05)

### Fix

- Walhtam forest council - revert previous changes

## 0.138.0 (2025-04-05)

### Feat

- Adding Hastings Borough Council
- Adding Fylde Council

### Fix

- #1249
- #1039
fix: #1181
fix: #1266
fix: #1274
- Gloucester City Council
- #1282
- Mid Devon Council
- #1277
fix: #1287
- West Oxfordshire Council
- #1290

## 0.137.0 (2025-04-05)

### Feat

- #816 adding trafford council

## 0.136.0 (2025-03-24)

### Feat

- Adding Southampton City Council
- Adding Cambridge City Council
- Adding Spelthorne Borough Council

### Fix

- #1057
- #1264
- #1270
- Bexley Council
- #1256
- HinckleyandBosworthBoroughCouncil
- #1207
- Hackney Council
- #1230
- Castlepoint District Council
- #1252
- Canterbury City Council
- #1254

## 0.135.4 (2025-03-24)

### Fix

- parse scheduleCodeWorkflowIDs instead of scheduleCodeWorkflowID for Hackney Council

## 0.135.3 (2025-02-23)

## 0.135.2 (2025-02-19)

### Fix

- North Yorkshire - multiple bins on a day

## 0.135.1 (2025-02-18)

### Fix

- devcontainer

## 0.135.0 (2025-02-17)

### Fix

- #833 adding Middlesbrough and check script for Selenium
- Cotswold District Council
- #1238
- Leeds City Council
- #1222

## 0.134.3 (2025-02-15)

### Fix

- Update input.json
- 1235 Councils missing Selenium in input.json

## 0.134.2 (2025-02-15)

### Fix

- 1232 East herts missing Selenium url in input.json
- Derbyshire Dales District Council
- Conwy County Borough
- Sunderland City Council
- #1219
- Tendring District Council
- #1221

## 0.134.1 (2025-02-11)

### Fix

- Cheltenham Borough Council
- #1061

## 0.134.0 (2025-02-07)

### Feat

- Ipswich Borough Council - trying different address
- Ipswich Borough Council - correcting param name in input.json
- Ipswich Borough Council - added input.json values and refactored code
- Ipswich Borough Council - initial implementation
- Adding Runnymede Borough Council
- Adding Cherwell District Council
- Adding Epsom and Ewell Borough Council
- Adding Redcar and Cleveland Council
- Adding Amber Valley Borough Council
- Adding Bolsover Council

### Fix

- #1214
- #923
- #895
- #841
- #903
- #990
- Torridge District Council
- #1204
- Neath Port Talbot
- #1213

## 0.133.0 (2025-02-02)

### Feat

- adding manual refresh

## 0.132.0 (2025-02-02)

### Feat

- adding manual refresh

## 0.131.0 (2025-02-02)

### Feat

- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding unit tests for the new manual refresh
- adding manual refresh control

## 0.130.1 (2025-01-30)

### Fix

- slow councils

## 0.130.0 (2025-01-29)

### Feat

- Add Herefordshire Council (closes: #1011)

### Fix

- Fix spacing in wiki name

## 0.129.0 (2025-01-29)

### Fix

- input.json
- input.json

## 0.128.6 (2025-01-29)

### Fix

- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting

## 0.128.5 (2025-01-29)

### Feat

- Adding East Staffordshire Borough Council

### Fix

- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update CheshireEastCouncil.py
- Adding East Lothian Council
- #1171
- #1052
fix: #1083

## 0.128.4 (2025-01-28)

### Feat

- Adding Boston Borough Council

### Fix

- Update CheshireEastCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update CheshireEastCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Leicester City Council
- #1178
- Cardiff Council
- #1175
- Newcastle City Council
- #1179
- #1180
- Midlothian Council
- #1192 - Adding Next Page support

## 0.128.3 (2025-01-28)

### Fix

- Update CheshireEastCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml

## 0.128.2 (2025-01-28)

### Fix

- Add communal recycling and communal rubbish
- Add garden waste to Merton Council

## 0.128.1 (2025-01-28)

### Fix

- Update AberdeenshireCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml

## 0.128.0 (2025-01-28)

### Feat

- implement Medway Council (#1021)

### Fix

- Forgot to include skip_get_url

## 0.127.4 (2025-01-25)

### Fix

- NewForestCouncil

## 0.127.3 (2025-01-16)

### Fix

- Swale Borough Council
- #1139
- Vale of White Horse
- #1156
- South Oxfordshire Council
- #1158
- Surrey Heath Borough Council
- #1164
- Carmarthenshire County Council
- #1167
- Glasgow City Council
- #1166

## 0.127.2 (2025-01-13)

### Fix

- Update bin type to be the full string

## 0.127.1 (2025-01-10)

### Fix

- Use visibility of list rather than existence
- Update Rushcliffe Borough Council input elements and flow
- Merton Council
- NewarkAndSherwoodDC
- Rushcliffe Borough Council
- Powys Council
- Staffordshire Moorlands District Council
- Stroud District Council
- Vale of Glamorgan Council
- West Oxfordshire District Council

## 0.127.0 (2025-01-07)

### Feat

- Adding Oadby And Wigston Borough Council
- Add Gwynedd Council
- Adding Denbighshire Council
- Adding Dundee City Council
- Adding Brent Council
- Adding West Dunbartonshire Council
- Adding Cumberland Council

### Fix

- #929
- Cornwall Council
- #1137
- #1125
- #1106
- #1108
- #1109
- #1134
- Northumberland Council
- #1082
- #1110
- Waltham Forest
- #1126
- London Borough Sutton
- #1131
- Kirklees Council
- #1129 - Breaking Change. UPRN required

## 0.126.2 (2025-01-07)

### Fix

- **tests**: updates test case url for coventry city council
- **tests**: removes duplicate key for coventry city council
- updates coventry city council button text

## 0.126.1 (2025-01-06)

### Fix

- behave_testing
- behave_testing

## 0.126.0 (2025-01-04)

### Fix

- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml

## 0.125.2 (2025-01-04)

### Fix

- Update ArdsAndNorthDownCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update README.md to have links to Full and Partial Integration Test Reports
- Update behave_pull_request.yml
- Update README.md to have links to Full and Partial Integration Test Reports
- Swale Borough Council
- #1080
(cherry picked from commit 6f580b39fb68b8079990221e050ae8dd6d2b7285)
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update ArdsAndNorthDownCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update README.md to have links to Full and Partial Integration Test Reports
- Update WestLindseyDistrictCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml

## 0.125.1 (2025-01-04)

### Fix

- correctly handle year increment for January dates

## 0.125.0 (2025-01-04)

### Feat

- Adding Redditch Borough Council
- Adding Blaenau Gwent County Borough Council
- Adding Wandsworth Council

### Fix

- #1068
- #1098
- Wiltshire Council
- #1094
- Salford City Council
- #1097
- #1078
- Merton Council
- Swale Borough Council
- #1080
- London Borough Sutton
- #1076
- Update behave_schedule.yml
- Update bump.yml

## 0.124.4 (2025-01-04)

### Fix

- Update behave_schedule.yml

## 0.124.3 (2025-01-04)

### Fix

- allure reporting
- allure reporting
- allure reporting

## 0.124.2 (2025-01-03)

### Fix

- Update behave.yml

## 0.124.1 (2025-01-03)

### Fix

- avoid crashing on unexpected string value

## 0.124.0 (2025-01-02)

### Feat

- Hart District Council

## 0.123.2 (2024-12-19)

### Fix

- Update behave.yml

## 0.123.1 (2024-12-18)

### Feat

- #1063 - rewrite Kirklees Council parser for new website
- #1067 - Add garden bin collections where available for Norwich City Council
- Adding Wandsworth Council

### Fix

- Update AberdeenCityCouncil.py
- Update behave.yml
- #1101 - Fix table parsing for Walsall Council
- Remove invalid escape sequence warnings from West Lindsey District Council
- #1073 - change method of generating bin types to avoid manual mapping for Rugby Borough Council
- add missing backticks to separate colour config and standard usage instructions
- #1078
(cherry picked from commit 89d93666bb659010d1c130b98c1d81c6ff80cf7c)
- change date format to project default for Merton Council
- correct date logic for Swale Borough Council
- Merton Council
- London Borough Sutton
- #1076
(cherry picked from commit 1eab20c9a57c9c4438ea343f374202bb2e9b98ca)
- Swale Borough Council
- #1080
(cherry picked from commit 6f580b39fb68b8079990221e050ae8dd6d2b7285)
- correct date/year logic for West Lindsey District Council
- replace West Lindsey's input with working address
- #1089 - Correct shifted dates in Bromley Borough Council
- remove WDM import
- #1087 - Food waste date incorrect for West Berkshire Council

## 0.123.0 (2024-12-17)

## 0.122.0 (2024-12-04)

### Feat

- Adding Monmouthshire County Council
- Adding Hinckley and Bosworth Borough Council

### Fix

- Glasgow City Council
- Merton Council
- Blaby District Council
- Warwick District Council
- Blackburn Council
- Carmarthenshire County Council
- High Peak Council
- CarmarthenshireCountyCouncil

## 0.121.1 (2024-12-03)

### Fix

- London Borough of Lewisham to have more reliable parsing of dates

## 0.121.0 (2024-11-24)

### Feat

- Royal Borough of Greenwich
- Adding London Borough of Lewisham
- Adding Hackney Council
- Adding Sandwell Borough Council
- Adding Moray Council
- Adding Kings Lynn and West Norfolk Borough Council
- Adding Wyre Forest District Council
- Adding Folkstone and Hythe District Council
- Adding Cheltenham Borough Council
- Adding Thurrock Council

### Fix

- West Northamptonshire Council
- East Ayrshire Council
- Cotswold District Council

## 0.120.0 (2024-11-20)

### Feat

- Adding Hartlepool Borough Council
- Adding Newcastle Under Lyme Council
- Adding London Borough of Havering
- Add Garden collection to EnvironmentFirst
- Adding Cumberland Council (Allerdale District)
- Adding North Hertfordshire District Council

### Fix

- #844
- #778
- #769
- #1025
- Mid Siffolk and Babergh Garden Collection Day
- #1026
This will require the use of a DAY to be added to the UPRN field
- #1029
- #1028

## 0.119.0 (2024-11-20)

### Feat

- Adding Braintree District Council
- Adding Burnley Borough Council
- Adding Exeter City Council
- Adding Edinburgh City Council

### Fix

- #699
- #1015
- #1017
- #894

## 0.118.0 (2024-11-15)

### Feat

- Adding Aberdeen City Council
- Adding Wolverhampton City Council
- Adding Stevenage Borough Council
- Adding Thanet District Council
- Adding Copeland Borough Council
- Adding South Hams District Council

### Fix

- #1019
- #966
- #989
- #1004
- #1006
- #1008
- Rother District Council

## 0.117.0 (2024-11-13)

### Feat

- Adding South Staffordshire District Council fix: #885
- Adding Rother District Council

### Fix

- #1009

## 0.116.0 (2024-11-12)

### Feat

- Adding Ashfield District Council
- Adding Gravesham Borough Council
- Adding Argyll and Bute Council

### Fix

- CrawleyBoroughCouncil
- #1005
- Adding Garden collection to Babergh and MidSuffolk Council
- #995
- #579
- #991
- #692
- CheshireWestAndChesterCouncil
- #993
- Milton Keynes
- #702
- Adding Babergh and Mid Suffolk District Councils
- #868
fix: #919
- Adding Derby City Council
- #987

## 0.115.0 (2024-11-11)

### Feat

- Adding Warrington Borough Council
- Adding Antrim And Newtonabbey Council
- Adding Hertsmere Borough Council
- Adding West Lancashire Borough Council
- Broxbourne Council

### Fix

- #695
- #969
- #776
- #980
- #982
- Bradford MDC
- #984

## 0.114.6 (2024-11-09)

### Fix

- NBBC Date Fix

## 0.114.5 (2024-11-08)

### Fix

- migration logging and debugging

## 0.114.4 (2024-11-08)

### Fix

- migration not working
- migration not working

## 0.114.3 (2024-11-08)

## 0.114.2 (2024-11-08)

## 0.114.1 (2024-11-08)

### Fix

- Update manifest.json

## 0.114.0 (2024-11-07)

### Feat

- Nuneaton and Bedworth Borough Council

## 0.113.0 (2024-11-07)

## 0.112.1 (2024-11-07)

## 0.112.0 (2024-11-06)

### Feat

- adding calendar for Bins in Custom Component

### Fix

- fix manifest in custom component
- #975 adding routine to handle migration error
- #975 adding routine to handle migration error
- #767 BREAKING CHANGE - READD your sensors / config

## 0.111.0 (2024-11-06)

### Fix

- Add London Borough of Sutton
- #944
- Add Mid Devon Council
- #945
- Adding Oxford City Council
- #962
- Tunbridge Wells / Lincoln
- #963
- Glasgow City Council

## 0.110.0 (2024-11-04)

### Fix

- Adding Blaby District Council
- #904
- Adding Sefton Council
- #770
- Adding Bromsgrove District Council
- #893
- East Lindsey District Council
- #957
- Adding Carmarthenshire County Council
- #892
fix: #710
- Adding East Ayrshire Council
- #955

## 0.109.2 (2024-11-03)

### Fix

- CC testing and add Chesterfield

## 0.109.1 (2024-11-03)

### Fix

- CC testing and add Chesterfield
- CC testing and add Chesterfield

## 0.109.0 (2024-11-02)

### Feat

- Adding Cotswold District Council
- Adding Breckland Council

### Fix

- St Helens Borough Council
- #753
- NewarkAndSherwoodDC
- #941
- #658
- #656

## 0.108.2 (2024-11-01)

### Fix

- pytest-homeassistant-custom-component

## 0.108.1 (2024-11-01)

### Fix

- Pydandic version
- Pydandic version

## 0.108.0 (2024-11-01)

### Feat

- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes

## 0.107.0 (2024-10-31)

### Feat

- Adding Powys Council
- Adding Worcester City Council
- Adding Ards and North Down Council
- Adding East Herts Council
- Adding Ashford Borough Council

### Fix

- WestOxfordshireDistrictCouncil
- South Norfolk Council
- ForestOfDeanDistrictCouncil
- Croydon Council
- South Kesteven District Council
- #647
- #630
- #623
- #586
- #578
- #389

## 0.106.0 (2024-10-28)

### Feat

- Adding Stockton On Tees Council
- Adding Fife Council
- Adding Flintshire County Council

### Fix

- #930
- #933
- #750

## 0.105.1 (2024-10-24)

### Fix

- Refactor Midlothian Council scraper to use house number and postcode
- West Berkshire Council
- Southwark Council

## 0.105.0 (2024-10-21)

### Feat

- Adding Teignbridge Council
- Adding Harborough District Council
- Adding Watford Borough Council
- Adding Coventry City Council
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- Adding Powys Council
- Adding Worcester City Council
- Adding Ards and North Down Council
- Adding East Herts Council
- Adding Ashford Borough Council
- Adding Stockton On Tees Council
- Adding Fife Council
- Adding Flintshire County Council
- Adding Teignbridge Council
- Adding Harborough District Council
- Adding Watford Borough Council
- Adding Coventry City Council
- Python 3.12 only and CustomComp. Unit testing

### Fix

- #580
- #888
- #902
- #607
- CC testing and add Chesterfield
- CC testing and add Chesterfield
- CC testing and add Chesterfield
- pytest-homeassistant-custom-component
- Pydandic version
- Pydandic version
- WestOxfordshireDistrictCouncil
- South Norfolk Council
- ForestOfDeanDistrictCouncil
- Croydon Council
- South Kesteven District Council
- #647
- #630
- #623
- #586
- #578
- #389
- #930
- #933
- #750
- Refactor Midlothian Council scraper to use house number and postcode
- West Berkshire Council
- Southwark Council
- #580
- #888
- #902
- #607

## 0.104.0 (2024-10-20)

### Feat

- Adding Luton Borough Council
- Adding West Oxfordshire District Council
- Adding Aberdeenshire Council
- Adding Canterbury City Council
- Adding Swindon Borough Council

### Fix

- #697
- #694
- #659
- #590
- #900

## 0.103.0 (2024-10-20)

### Feat

- Adding RAW JSON Sensor

### Fix

- Black formatting
- Black formatting

## 0.102.0 (2024-10-20)

### Feat

- Moving from Attributes to Sensors
- Moving from Attributes to Sensors

## 0.101.0 (2024-10-20)

### Feat

- Add Midlothgian Council

## 0.100.0 (2024-10-18)

### Feat

- Adding Dudley Council
- Adding South Ribble Council
- Plymouth Council
- Adding Norwich City Council

### Fix

- #744
- #671
- #566
- #749

## 0.99.1 (2024-10-16)

### Fix

- #792 adding web_driver option to Wokingham Council

## 0.99.0 (2024-10-16)

### Feat

- Adding Lincoln Council
- Adding Tunbridge Wells Council
- Adding Perth and Kinross Council

### Fix

- Update wiki
- #748
- #598
- #572

## 0.98.5 (2024-10-15)

### Fix

- Swale Borough Council
- HaltonBoroughCouncil
- Barnet Council
- WestBerkshireCouncil

## 0.98.4 (2024-10-14)

### Fix

- West Suffolk Council
- Vale of White Horse Council
- Uttlesford District Council
- Neath Port Talbot Council
- Merton Council
- Manchester City Council
- Glasgow City Council
- BradfordMDC

## 0.98.3 (2024-10-13)

### Fix

- EastRiding

## 0.98.2 (2024-10-13)

### Fix

- MoleValley

## 0.98.1 (2024-10-13)

### Fix

- Barnet and Bexley

## 0.98.0 (2024-10-13)

### Feat

- Adding Wirral Council
- Adding Lichfield District Council
- Adding West Morland And Furness
- Adding Walsall Council
- Adding Armagh, Banbridge and Craigavon Council

### Fix

- #602
- #830
- #870
- #873
- #877

## 0.97.1 (2024-10-10)

### Fix

- NottinghamCityCouncil
- #875

## 0.97.0 (2024-10-10)

### Feat

- Adding Falkirk Council

### Fix

- #761

## 0.96.0 (2024-10-10)

### Feat

- Adding London Borough Harrow
- Adding North Ayrshire Council
- Adding Highland Council
- Add Elmbridge Borough Council
- Adding Southwark Council
- South Derbyshire District Council

### Fix

- #871
- #869
- #780
- #845
fix: #754
- #835
- #842

## 0.95.0 (2024-10-09)

### Feat

- Adding London Borough of Ealing

## 0.94.0 (2024-10-09)

### Feat

- Adding London Borough of Lambeth
- Adding Dacorum Borough Council

### Fix

- Dacorum Borough Council
- East Devon DC

## 0.93.0 (2024-10-08)

### Feat

- Update CheshireEastCouncil.py

## 0.92.0 (2024-10-08)

### Feat

- Update CheshireEastCouncil.py
- Update README.md
- Adding Wokingham Borough Council
- Adding Winchester City Council
- Adding Basildon Council
- Adding Colchester City Council

### Fix

- RochfordCouncil
- Neath Port Talbot Council
- Buckinghamshire Council
- #639
fix: #812

## 0.91.2 (2024-10-05)

### Fix

- Windsor and Maidenhead Council

## 0.91.1 (2024-10-04)

## 0.91.0 (2024-10-03)

## 0.90.0 (2024-10-03)

### Feat

- Adding East Renfrewshire Council

### Fix

- Update DorsetCouncil.py
- #829
- Update GatesheadCouncil.py
- #822

## 0.89.1 (2024-10-02)

### Fix

- High Peak have changed their cookie dialog Seems to be safe to ignore it now.

## 0.89.0 (2024-09-27)

### Feat

- Update CheshireEastCouncil.py
- Update README.md

### Fix

- release to be non pre release

## 0.88.0 (2024-09-16)

### Feat

- Add Ealing Council

### Fix

- Update README.md

## 0.87.0 (2024-09-10)

### Feat

- Add IslingtonCouncil

### Fix

- #565 Gloucester city council driver

## 0.86.1 (2024-09-09)

### Fix

- #773 Wakefield

## 0.86.0 (2024-09-06)

### Feat

- added Rotherham Council

## 0.85.7 (2024-09-05)

### Fix

- more unit tests
- more unit tests
- Chorley

## 0.85.6 (2024-09-03)

### Fix

- #795 and add reconfigure to custom comp.

## 0.85.5 (2024-09-03)

## 0.85.4 (2024-09-03)

### Fix

- #795 and add reconfigure to custom comp.
- #795 Unit Test Coverage

## 0.85.3 (2024-09-02)

### Fix

- #795 unit test coverage

## 0.85.2 (2024-09-02)

### Fix

- 791 Glasgow URL change

## 0.85.1 (2024-09-02)

### Fix

- 779 Add correct async wait to Home Assistant

## 0.85.0 (2024-08-27)

### Feat

- support for enfield council

## 0.84.2 (2024-08-27)

### Fix

- Re-work North Tyneside Council module for 2024 - some addresses do not have a garden collection
- Re-work North Tyneside Council module for 2024

## 0.84.1 (2024-08-08)

### Fix

- #771 Bolton bullet points on dates is now fixed

## 0.84.0 (2024-07-31)

## 0.83.0 (2024-07-07)

### Feat

- add has_numbers() function

### Fix

- update Gedling Borough Council parser to use alternative name key
- change Gedling to use new JSON data
- update instructions for Gedling
- update input.json to use UPRN parameter
- change DorsetCouncil.py to use API links provided in #756
- explicit import of logging.config to stop error in Python 3.11

## 0.82.0 (2024-06-13)

### Feat

- adding dev container updates
- adding dev container updates
- refactoring main files
- adding ability to set local mode in HA custom comp. if users dont have a Selenium Server

### Fix

- MidSussex

## 0.81.0 (2024-06-05)

### Feat

- Adding Wychavon District Council

### Fix

- IntTestWarnings
- IntTestWarnings

## 0.80.0 (2024-06-02)

### Feat

- Adding Uttlesford District Council
- Adding Stafford Boro Council
- Adding Swansea Council
- Adding New Forest
- Adding Three Rivers
- Adding Three Rivers

### Fix

- ThreeRivers
- #425 Entities are not updated
- sessions to avoid deprecation
- Update docker-image.yml
- Update docker-image.yml

## 0.79.1 (2024-05-29)

### Fix

- Change CSS class in search for collection types

## 0.79.0 (2024-05-28)

### Feat

- Adding Dartford
- Adding South Kesteven District Council
- Adding ChichesterCouncil
- adding HounslowCouncil
- adding HounslowCouncil
- adding HounslowCouncil
- Epping Fix
- Adding Epping Forest District Council
- Update input.json
- Epping Forest District Council
- Adding Stroud District Council
- Add support for Tendring District Council
- #269 Adding Waltham Forest
- #269 Adding Waltham Forest
- Adding council creation script

### Fix

- Update Mole Valley URL

## 0.78.0 (2024-05-26)

### Feat

- Add support for Fareham Borough Council

## 0.77.0 (2024-05-26)

### Feat

- Add support for Bracknell Forest Council

## 0.76.1 (2024-05-24)

### Fix

- Handle Barnet council cookies message

## 0.76.0 (2024-05-24)

### Feat

- add bin colour support WestSuffolkCouncil style: black format WestSuffolkCouncil
- add bin colour support WestSuffolkCouncil style: black format WestSuffolkCouncil

## 0.75.0 (2024-05-19)

### Feat

- #725 Add names to selenium test videos using "se:name" option in create webdriver function

## 0.74.1 (2024-05-18)

### Fix

- #693 Cheshire West & Chester Council Sensor Bug
- #693 Cheshire West & Chester Council Sensor Bug

## 0.74.0 (2024-05-17)

### Feat

- #722 Support Python 3.12
- #722 Support Python 3.12
- #722 Support Python 3.12

## 0.73.0 (2024-05-17)

### Feat

- #708 Adding HA to the dev container for debugging

## 0.72.0 (2024-05-17)

### Feat

- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging

## 0.71.0 (2024-05-17)

### Feat

- Update for West Suffolk Councils new website

## 0.70.0 (2024-05-17)

### Feat

- #708 Dev Container
- Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 simplifying Selenium integration tests
- #708 simplifying Selenium integration tests
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Dev Container testing
- #708 - dev container changes
- #706 Adding Dev Container
- #706 Adding initial Dev Container

## 0.69.7 (2024-05-17)

### Fix

-  #713 BarnsleyMBCouncil.py

## 0.69.6 (2024-05-16)

### Fix

- #709 Update DoverDistrictCouncil.py

## 0.69.5 (2024-05-14)

### Fix

- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 test coverage back to 100%

## 0.69.4 (2024-05-09)

### Fix

- pass in required parameter into `create_webdriver`
- test runners for `MiltonKeynesCityCouncil` and `NorthEastLincs`.

## 0.69.3 (2024-05-09)

### Fix

- fix AttributeError when no garden waste collection is available for properties using Huntingdon District Council
- add support for parsing "Today" / "Tomorrow" as date text for `BarnsleyMBCouncil`
- add support for parsing "Tomorrow" as date text for `LiverpoolCityCouncil`

## 0.69.1 (2024-05-01)

### Fix

- Handling the "Website cookies enhance your user experience." button
- Handling the "Website cookies enhance your user experience." button

## 0.69.0 (2024-04-28)

### Feat

- Adding Renfrewshire Council
- Adding Renfrewshire Council

## 0.68.2 (2024-04-28)

### Fix

- Remove 'import Dumper'

## 0.68.1 (2024-04-27)

### Fix

- input.json Bradford missing comma

## 0.68.0 (2024-04-27)

### Feat

- Add support for West Berkshire Council
- add support for Knowsley Metropolitan Borough Council
- add support for Cheshire West and Chester Council
- add support for Cheshire West and Chester Council

## 0.66.2 (2024-04-18)

### Fix

- Update HaringeyCouncil.py issue #670

## 0.66.1 (2024-04-15)

### Fix

- parse datetimes correctly and round to midnight

## 0.66.0 (2024-04-15)

## 0.65.2 (2024-04-15)

### Fix

- change address selection to fix errors selecting the user's PAON

## 0.65.1 (2024-04-15)

### Fix

- add check for parsed string length to stop datetime parsing error

## 0.65.0 (2024-04-13)

### Feat

- add Arun council
- add support for Sunderland City Council
- add support for Sunderland City Council

## 0.64.3 (2024-03-25)

### Fix

- sort data and correct dictionary name (#609)

## 0.64.2 (2024-03-24)

## 0.64.1 (2024-03-24)

### Fix

- fix Kirklees address search (switch to house & postcode)
- fixes json

## 0.64.0 (2024-03-23)

### Feat

- add Kirklees council

### Fix

- fixes json

## 0.63.0 (2024-03-23)

### Feat

- Add Solihull Council (#513)
- Add Adur and Worthing Councils (#544)
- Add Dover District Council (#614)
- Add Rochford Council (#620)
- Add Tandridge District Council (#621)
- Add West Northamptonshire Council (#567)
- Add Hull City Council (#622)
- Add Wyre Council (#625)
- Add Telford and Wrekin Co-operative Council (#632)
- Add Mansfield District Council (#560)
- Add Bedford Borough Council (#552)

### Fix

- spacing on input.json
- realign input.json
- capitalize bin type text
- formatting on input.json
- incorrect collections
- update testing URL for Merton
- attempt to resolve invisible banner hiding postcode box
- resolve JSON schema exception for date formatting
- resolve JSON schema exception for date formatting
- accept cookies banner

## 0.62.0 (2024-03-03)

### Fix

- Added missing .feature file entry to the test config for NewhamCouncil

## 0.61.1 (2024-02-16)

### Fix

- code optimisations
- Fix date parsing in WestLindseyDistrictCouncil.py

## 0.61.0 (2024-02-11)

### Feat

- Add Mole Valley District Council

## 0.60.1 (2024-02-03)

### Fix

- Update input.json Closes #599

## 0.60.0 (2024-01-28)

### Feat

- Add Scraper for St Albans City and District Council

## 0.59.1 (2024-01-25)

### Fix

- add wiki note for castlepoint
- update test data for castlepoint
- remove single line causing issues

## 0.59.0 (2024-01-20)

### Feat

- Add NorthYorkshire to test feature file
- Add north yorkshire to test input
- Add Support for north yorkshire council

### Fix

- remove unused code

## 0.58.8 (2024-01-19)

### Fix

- barnet no overrides

## 0.58.7 (2024-01-18)

### Fix

- accidentally returned strings when needed date objects, refactor to handle this
- checking for future/past dates

## 0.58.6 (2024-01-18)

### Fix

- correct date handling for North West Leicestershire

## 0.58.5 (2024-01-15)

### Fix

- Don't call driver.quit where already handled by finally block

## 0.58.4 (2024-01-15)

### Fix

- remove extra driver.quit to prevent errors

## 0.58.3 (2024-01-15)

### Feat

- Added support for Newham Council's bin collections

### Fix

- Add a default value for user_agent to fix all councils using selenium and not specifying agent

## 0.58.2 (2024-01-11)

### Fix

- use static values for bin types

## 0.58.1 (2024-01-10)

### Fix

- Eastleigh Borough Council doesnt cope with "You haven't yet signed up for ..."
- Eastleigh Borough Council doesnt cope when Garden Waste service hasn't been signed up for, which gets the value "You haven't yet signed up for our garden waste collections. Find out more about our\xa0garden waste collection service" which results in  ValueError: time data

## 0.58.0 (2024-01-10)

### Feat

- Add Test Valley Borough Council

## 0.57.0 (2024-01-09)

### Feat

- Add support for Chorley Council

## 0.56.13 (2024-01-09)

### Fix

- update logic to account for council website change

## 0.56.12 (2024-01-09)

### Fix

- duplicate driver.quit() calls causes error

## 0.56.11 (2024-01-08)

### Fix

- Headless now working on custom comp Update sensor.py

## 0.56.10 (2024-01-08)

### Fix

- headless mode in custom component

## 0.56.9 (2024-01-08)

### Fix

- headless mode

## 0.56.8 (2024-01-08)

### Fix

- headless in custom comp

## 0.56.7 (2024-01-08)

### Fix

- headless options

## 0.56.6 (2024-01-07)

### Fix

- modified Kingston-upon-Thames driver for greater reliability.

## 0.56.5 (2024-01-07)

### Fix

- Update KingstonUponThamesCouncil.py

## 0.56.4 (2024-01-07)

### Fix

- Update KingstonUponThamesCouncil.py

## 0.56.3 (2024-01-07)

### Fix

- headless options
- #542 - Selenium Grid Sessions must be terminated cleanly
- #542 - Selenium Grid Sessions must be terminated cleanly

## 0.56.2 (2024-01-07)

### Fix

- Update strings.json
- Update en.json
- Update config_flow.py

## 0.56.1 (2024-01-07)

### Fix

- Update common.py

## 0.56.0 (2024-01-07)

### Feat

- Update strings.json
- Update en.json
- Update config_flow.py
- adding headless control
- adding headless control
- adding headless control

## 0.55.3 (2024-01-05)

### Fix

- Update lint.yml

## 0.55.2 (2024-01-05)

### Fix

- Chelmsford

## 0.55.1 (2024-01-05)

### Fix

- Update ChelmsfordCityCouncil.py
- Update ChelmsfordCityCouncil.py
- Update ChelmsfordCityCouncil.py

## 0.155.0 (2025-10-11)

### Feat

- Create tag-on-merge.yml
- Update bump.yml
- fix bump.yml
- Update TorbayCouncil.py
- Update bump.yml
- fix release pipeline bump.yml
- fix Torbay
- fix releases process

### Fix

- Update AberdeenCityCouncil.py
- Update TorbayCouncil.py
- Update TorbayCouncil.py
- Update TorbayCouncil.py
- Update URL for NewForestCouncil
- New URL and page for wheelie bins
- improve Mid Suffolk District Council holiday handling with dynamic bank holiday detection
- Oxford now rejects the "Requests" default user agent
- #1557 - Adding East Dunbartonshire
- #1557 - Adding East Dunbartonshire
- #1569 - Somerset Council
- #1569 - Somerset Council
- #1559 - Newport City Council
- #1559 - Newport City Council
- #1574 - Test Valley Borough Council
- #1574 - Test Valley Borough Council
- #1566 South Gloucestershire Council

## 0.154.0 (2025-09-21)

### Feat

- handle changes to northumberland council website
- modify input for NorthumberlandCouncil to accept uprn instead of house number, and use new page structure

### Fix

- the cookie banner is not optional
- #1570 - Slough Borough Council
- #1570 - Slough Borough Council
- #1520 - Erewash Borough Council
- #1520 - Erewash Borough Council
- #1554 - Folkestone and Hythe District Council
- #1554 - Folkestone and Hythe District Council
- #1604 - West Berkshire Council
- #1604 - West Berkshire Council
- #1606 - Brighton and Hove City Council
- #1606 - Brighton and Hove City Council
- #1565 - BCP Council
- #1565 - BCP Council
- #1571 - Castle Point District Council
- #1571 - Castle Point District Council
- #1584 - NorthHertfordshireDistrictCouncil
- #1584 - NorthHertfordshireDistrictCouncil
- #1599
- #1599 - Basingstoke Council
- #1587
- #1587 - Hartlepool Borough Council
- #1588
- #1588 Glasgow City Council
- #1591
- #1591 Rushmoor Council

## 0.153.0 (2025-09-02)

### Feat

- Change buckinghamshire council to get data from endpoint

### Fix

- 1573 Update Bolton council URL
- East Herts Council
- #1575
- Runnymede Borough Council
- #1513
- Wiltshire Council
- #1533
- Staffordshire Moorlands District Council
- #1535
- Ipswich Borough Council
- #1548
- North East Lincs
- Hinckley and Bosworth Borough Council
- Nuneaton Bedworth Borough Council
- #1514
- Lichfield District Council
- 1549

## 0.152.11 (2025-08-25)

### Fix

- date extraction in RochfordCouncil data parsing
- parsing error in BH selenium
- **hacs**: respect the headless option

### Refactor

- **hacs**: improve build_ukbcd_args with formatter functions

## 0.152.10 (2025-08-04)

### Fix

- Gateshead and East Lothian
- Enfield and Broxbourne
- East Herts
- FermanaghOmaghDistrictCouncil
- Enfield and Broxbourne
- East Herts

## 0.152.9 (2025-08-03)

### Fix

- Cotswald and coventry
- Fixing multiple broken councils
- multiple broken councils

## 0.152.8 (2025-07-26)

### Fix

- Add headers to request for Swindon Borough Council
- Add headers to requests for Royal Borough of Greenwich Fixes #1496 by ensuring that the requests are not rejected due to lack of headers.
- **MidlothianCouncil**: add request headers to resolve 403 Forbidden

## 0.152.7 (2025-07-01)

### Fix

- maidstone selenium fix

## 0.152.6 (2025-06-18)

### Fix

- removed In Progress from date
- removed a degub print statement
- **RugbyBoroughCouncil**: Amended parsed date from full to abbreviated month date, may worked but jun and jul did not
- **RugbyBoroughCouncil**: Amended parsed date
- Reworked Cumberland Council to cater for postcode addition
- **OxfordCityCouncil**: Fixed Oxford City Council parsing dues to changes in output from the website

## 0.152.5 (2025-06-07)

### Fix

- South Ribble and version pinning issues for input.json

## 0.152.4 (2025-06-07)

### Fix

- **SouthRibble**: Corrected Date formatting issue
- **SouthRibble**: Resolved South Ribble without selenium

## 0.152.3 (2025-06-04)

### Fix

- NorthHertfordshire selenium script
- Adur council
- Eastleigh date fix
- removed duplicates in BradfordMDC

## 0.152.2 (2025-06-04)

### Fix

- Update Makefile
- Update CheshireEastCouncil.py
- Github action to handle branch name with parentheses

## 0.152.1 (2025-05-15)

### Fix

- Update to fix North Somerset
- Glasgow SSL bypass
- more robust Northumberland
- updated Eastleigh input.json
- Eastleigh cloudflare fix
- converted collection datetimes into dates for BH parsing.
- Eastleigh cloudflare fix
- Eastleigh cloudflare fix
- added check_uprn to simplified councils
- simplified Swindon
- simplified East Devon
- simplified Dover
- Simplified Dartford
- simplified Cheshire East
- simplified Charnwood input.json
- improved Charnwood
- Adur Worthing fix
- Chorley simplification
- Bexley simplification
- added URL to Torbay script
- Guildford fixes
- reworked Maidstone
- maidstone input.json
- Croydon selenium version
- Stoke date-time fix

## 0.152.0 (2025-05-02)

### Feat

- Added Fermanagh Omagh
- Added Twekesbury
- added Slough council
- Added Argus Council
- added Angus to input.json

### Fix

- Chichester now only requires postcode and house number
- Broadland now only requires postcode and house number
- Barking now only requires postcode and house number
- Brighton now only requires postcode and house number
- ensured all bins for this council
- added skip_get_url to hyndburn

## 0.151.0 (2025-04-27)

### Feat

- version bump

### Fix

- more robust brent date handling
- input.json requires web_driver
- Rugby fix
- simplified blackburn

## 0.150.0 (2025-04-27)

### Feat

- added melton

### Fix

- added melton
- processed all bins for Moray

## 0.149.0 (2025-04-27)

### Feat

- added pembrokeshire

## 0.148.6 (2025-04-27)

### Fix

- updated input.json
- cloudflare fix - switch to selenium method

## 0.148.5 (2025-04-27)

### Fix

- output check
- parsed bin info
- selenium navigation
- input.json changes

## 0.148.4 (2025-04-27)

### Fix

- used canonical 'nice name'

## 0.148.3 (2025-04-25)

### Fix

- working hyndburn
- hyndburn input.json

## 0.148.2 (2025-04-24)

### Fix

- Update docker-compose.yml

## 0.148.1 (2025-04-22)

### Fix

- added bank holiday offsets.
- added bank holiday offsets.

## 0.148.0 (2025-04-19)

### Feat

- adding Wrexham and #1046 Horsham councils

### Fix

- Argyll and Bute council #1053

## 0.147.2 (2025-04-18)

### Fix

- wait for element to be clickable

## 0.147.1 (2025-04-18)

### Fix

- #1351 - moved geopandas to petry dev

## 0.147.0 (2025-04-18)

### Feat

- add council tests results map

## 0.146.2 (2025-04-18)

### Fix

- adding map checking and matching

## 0.146.1 (2025-04-18)

### Fix

- more robust bank holiday handling

## 0.146.0 (2025-04-18)

### Feat

- #1342 Adding Includes Trafford, Clackmannanshire, Havant, North Warwickshire, Newry Mourne and Down, East Dunbartonshire, Pendle, Torfaen, East Hampshire, Ribble Valley, Brentwood, Isle of Wight, Westmorland and Furness, Derry and Strabane, and Norwich. Google Cal support for PDF councils via ICS file

### Fix

- Black reformatting

## 0.145.0 (2025-04-18)

### Feat

- Adding PDF councils

## 0.144.4 (2025-04-18)

### Fix

- Bristol #1275

## 0.144.3 (2025-04-17)

### Fix

- better address for input.json
- bank holiday overrides
- more robust address searching
- simple parsing done
- Selenium navigation

## 0.144.2 (2025-04-17)

### Fix

- knowsley
- knowsley
- knowsley
- knowsley
- KnowsleyMBCouncil.py
- #1220 adding Mid Ulster District Council

## 0.144.1 (2025-04-17)

### Fix

- fix Sandwell garden waste collection date

## 0.144.0 (2025-04-17)

### Feat

- added great yarmouth

## 0.143.6 (2025-04-17)

### Fix

- Renfrewshire Council

## 0.143.5 (2025-04-17)

### Fix

- Google Cal

## 0.143.4 (2025-04-17)

### Fix

- Google Cal

## 0.143.3 (2025-04-15)

### Fix

- #1301 Fix Leeds Council

## 0.143.2 (2025-04-15)

### Fix

- #1301 Fix Leeds Council

## 0.143.1 (2025-04-15)

### Fix

- Set the bin_type when different day

## 0.143.0 (2025-04-13)

### Fix

- corrected url in input.json
- fixed input.json
- parsed Barking Dagenham collection information
- selenium navigation Barking

## 0.142.0 (2025-04-13)

### Feat

- Added Stirling Council

### Fix

- typo in input.json

## 0.141.4 (2025-04-13)

### Fix

- #1304 - sesnors goes to unknown if the data is blank from councils who are less reliable

## 0.141.3 (2025-04-13)

### Fix

- Newham council

## 0.141.2 (2025-04-13)

### Fix

- Newham council
- Newham council

## 0.141.1 (2025-04-12)

### Fix

- missing finally block on selenium tests

## 0.141.0 (2025-04-12)

### Feat

- #1185 Adding PeterboroughCity Council

## 0.140.0 (2025-04-11)

### Feat

- Added Broadland District Council

### Fix

- cleanup of council file
- added Broadland to input.json

## 0.139.0 (2025-04-07)

### Feat

- adding #1037
- adding #1032 North Devon Count Council

### Fix

- #1296 Forest of dean
- 939 adding South Holland District Council - Lincolnshire UK

## 0.138.1 (2025-04-05)

### Fix

- Walhtam forest council - revert previous changes

## 0.138.0 (2025-04-05)

### Feat

- Adding Hastings Borough Council
- Adding Fylde Council

### Fix

- #1249
- #1039
fix: #1181
fix: #1266
fix: #1274
- Gloucester City Council
- #1282
- Mid Devon Council
- #1277
fix: #1287
- West Oxfordshire Council
- #1290

## 0.137.0 (2025-04-05)

### Feat

- #816 adding trafford council

## 0.136.0 (2025-03-24)

### Feat

- Adding Southampton City Council
- Adding Cambridge City Council
- Adding Spelthorne Borough Council

### Fix

- #1057
- #1264
- #1270
- Bexley Council
- #1256
- HinckleyandBosworthBoroughCouncil
- #1207
- Hackney Council
- #1230
- Castlepoint District Council
- #1252
- Canterbury City Council
- #1254

## 0.135.4 (2025-03-24)

### Fix

- parse scheduleCodeWorkflowIDs instead of scheduleCodeWorkflowID for Hackney Council

## 0.135.3 (2025-02-23)

## 0.135.2 (2025-02-19)

### Fix

- North Yorkshire - multiple bins on a day

## 0.135.1 (2025-02-18)

### Fix

- devcontainer

## 0.135.0 (2025-02-17)

### Feat

- Adding Runnymede Borough Council
- Adding Cherwell District Council
- Adding Epsom and Ewell Borough Council
- Adding Redcar and Cleveland Council
- Adding Amber Valley Borough Council
- Adding Bolsover Council

### Fix

- #833 adding Middlesbrough and check script for Selenium
- Cotswold District Council
- #1238
- Leeds City Council
- #1222
- Derbyshire Dales District Council
- Conwy County Borough
- Sunderland City Council
- #1219
- Tendring District Council
- #1221
- #1214
- #923
- #895
- #841
- #903
- #990
- Torridge District Council
- #1204
- Neath Port Talbot
- #1213

## 0.134.3 (2025-02-15)

### Fix

- Update input.json
- 1235 Councils missing Selenium in input.json

## 0.134.2 (2025-02-15)

### Fix

- 1232 East herts missing Selenium url in input.json

## 0.134.1 (2025-02-11)

### Fix

- Cheltenham Borough Council
- #1061

## 0.134.0 (2025-02-07)

### Feat

- Ipswich Borough Council - trying different address
- Ipswich Borough Council - correcting param name in input.json
- Ipswich Borough Council - added input.json values and refactored code
- Ipswich Borough Council - initial implementation

## 0.133.0 (2025-02-02)

### Feat

- adding manual refresh

## 0.132.0 (2025-02-02)

### Feat

- adding manual refresh

## 0.131.0 (2025-02-02)

### Feat

- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding manual refresh
- adding unit tests for the new manual refresh
- adding manual refresh control

## 0.130.1 (2025-01-30)

### Fix

- slow councils

## 0.130.0 (2025-01-29)

### Feat

- Add Herefordshire Council (closes: #1011)

### Fix

- Fix spacing in wiki name

## 0.129.0 (2025-01-29)

### Feat

- Adding East Staffordshire Borough Council
- Adding Boston Borough Council

### Fix

- input.json
- input.json
- Adding East Lothian Council
- #1171
- #1052
fix: #1083
- Leicester City Council
- #1178
- Cardiff Council
- #1175
- Newcastle City Council
- #1179
- #1180
- Midlothian Council
- #1192 - Adding Next Page support
- Swale Borough Council
- #1139

## 0.128.6 (2025-01-29)

### Fix

- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting
- moving away from broken Allure reporting

## 0.128.5 (2025-01-29)

### Fix

- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update CheshireEastCouncil.py

## 0.128.4 (2025-01-28)

### Fix

- Update CheshireEastCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update CheshireEastCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml

## 0.128.3 (2025-01-28)

### Fix

- Update CheshireEastCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml

## 0.128.2 (2025-01-28)

### Fix

- Add communal recycling and communal rubbish
- Add garden waste to Merton Council

## 0.128.1 (2025-01-28)

### Fix

- Update AberdeenshireCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml

## 0.128.0 (2025-01-28)

### Feat

- implement Medway Council (#1021)

### Fix

- Forgot to include skip_get_url

## 0.127.4 (2025-01-25)

### Fix

- NewForestCouncil

## 0.127.3 (2025-01-16)

### Fix

- Vale of White Horse
- #1156
- South Oxfordshire Council
- #1158
- Surrey Heath Borough Council
- #1164
- Carmarthenshire County Council
- #1167
- Glasgow City Council
- #1166
- Merton Council
- NewarkAndSherwoodDC
- Rushcliffe Borough Council
- Powys Council
- Staffordshire Moorlands District Council
- Stroud District Council
- Vale of Glamorgan Council
- West Oxfordshire District Council

## 0.127.2 (2025-01-13)

### Fix

- Update bin type to be the full string

## 0.127.1 (2025-01-10)

### Fix

- Use visibility of list rather than existence
- Update Rushcliffe Borough Council input elements and flow

## 0.127.0 (2025-01-07)

### Feat

- Adding Oadby And Wigston Borough Council
- Add Gwynedd Council
- Adding Denbighshire Council
- Adding Dundee City Council
- Adding Brent Council
- Adding West Dunbartonshire Council
- Adding Cumberland Council

### Fix

- #929
- Cornwall Council
- #1137
- #1125
- #1106
- #1108
- #1109
- #1134
- Northumberland Council
- #1082
- #1110
- Waltham Forest
- #1126
- London Borough Sutton
- #1131
- Kirklees Council
- #1129 - Breaking Change. UPRN required

## 0.126.2 (2025-01-07)

### Fix

- **tests**: updates test case url for coventry city council
- **tests**: removes duplicate key for coventry city council
- updates coventry city council button text

## 0.126.1 (2025-01-06)

### Fix

- behave_testing
- behave_testing

## 0.126.0 (2025-01-04)

### Feat

- #1063 - rewrite Kirklees Council parser for new website
- #1067 - Add garden bin collections where available for Norwich City Council
- Adding Wandsworth Council

### Fix

- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update README.md to have links to Full and Partial Integration Test Reports
- Swale Borough Council
- #1080
(cherry picked from commit 6f580b39fb68b8079990221e050ae8dd6d2b7285)
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update ArdsAndNorthDownCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update README.md to have links to Full and Partial Integration Test Reports
- Update WestLindseyDistrictCouncil.py
- #1101 - Fix table parsing for Walsall Council
- Remove invalid escape sequence warnings from West Lindsey District Council
- #1073 - change method of generating bin types to avoid manual mapping for Rugby Borough Council
- add missing backticks to separate colour config and standard usage instructions
- #1078
(cherry picked from commit 89d93666bb659010d1c130b98c1d81c6ff80cf7c)
- change date format to project default for Merton Council
- correct date logic for Swale Borough Council
- Merton Council
- London Borough Sutton
- #1076
(cherry picked from commit 1eab20c9a57c9c4438ea343f374202bb2e9b98ca)
- Swale Borough Council
- #1080
(cherry picked from commit 6f580b39fb68b8079990221e050ae8dd6d2b7285)
- correct date/year logic for West Lindsey District Council
- replace West Lindsey's input with working address
- #1089 - Correct shifted dates in Bromley Borough Council
- remove WDM import
- #1087 - Food waste date incorrect for West Berkshire Council

## 0.125.2 (2025-01-04)

### Fix

- Update ArdsAndNorthDownCouncil.py
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update README.md to have links to Full and Partial Integration Test Reports
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml
- Update behave_pull_request.yml
- Update behave_pull_request.yml
- Update behave_schedule.yml
- Update behave_schedule.yml

## 0.125.1 (2025-01-04)

### Fix

- correctly handle year increment for January dates

## 0.125.0 (2025-01-04)

### Feat

- Adding Redditch Borough Council
- Adding Blaenau Gwent County Borough Council
- Adding Wandsworth Council

### Fix

- #1068
- #1098
- Wiltshire Council
- #1094
- Salford City Council
- #1097
- #1078
- Merton Council
- Swale Borough Council
- #1080
- London Borough Sutton
- #1076
- Update behave_schedule.yml
- Update bump.yml

## 0.124.4 (2025-01-04)

### Fix

- Update behave_schedule.yml

## 0.124.3 (2025-01-04)

### Fix

- allure reporting
- allure reporting
- allure reporting

## 0.124.2 (2025-01-03)

### Fix

- Update behave.yml

## 0.124.1 (2025-01-03)

### Fix

- avoid crashing on unexpected string value

## 0.124.0 (2025-01-02)

### Feat

- Hart District Council

## 0.123.2 (2024-12-19)

### Fix

- Update behave.yml

## 0.123.1 (2024-12-18)

### Fix

- Update AberdeenCityCouncil.py
- Update behave.yml

## 0.123.0 (2024-12-17)

## 0.122.0 (2024-12-04)

### Feat

- Adding Monmouthshire County Council
- Adding Hinckley and Bosworth Borough Council

### Fix

- Glasgow City Council
- Merton Council
- Blaby District Council
- Warwick District Council
- Blackburn Council
- Carmarthenshire County Council
- High Peak Council
- CarmarthenshireCountyCouncil

## 0.121.1 (2024-12-03)

### Fix

- London Borough of Lewisham to have more reliable parsing of dates

## 0.121.0 (2024-11-24)

### Feat

- Royal Borough of Greenwich
- Adding London Borough of Lewisham
- Adding Hackney Council
- Adding Sandwell Borough Council
- Adding Moray Council
- Adding Kings Lynn and West Norfolk Borough Council
- Adding Wyre Forest District Council
- Adding Folkstone and Hythe District Council
- Adding Cheltenham Borough Council
- Adding Thurrock Council

### Fix

- West Northamptonshire Council
- East Ayrshire Council
- Cotswold District Council

## 0.120.0 (2024-11-20)

### Feat

- Adding Hartlepool Borough Council
- Adding Newcastle Under Lyme Council
- Adding London Borough of Havering
- Add Garden collection to EnvironmentFirst
- Adding Cumberland Council (Allerdale District)
- Adding North Hertfordshire District Council

### Fix

- #844
- #778
- #769
- #1025
- Mid Siffolk and Babergh Garden Collection Day
- #1026
This will require the use of a DAY to be added to the UPRN field
- #1029
- #1028

## 0.119.0 (2024-11-20)

### Feat

- Adding Braintree District Council
- Adding Burnley Borough Council
- Adding Exeter City Council
- Adding Edinburgh City Council
- Adding Aberdeen City Council

### Fix

- #699
- #1015
- #1017
- #894
- #1019

## 0.118.0 (2024-11-15)

### Feat

- Adding Wolverhampton City Council
- Adding Stevenage Borough Council
- Adding Thanet District Council
- Adding Copeland Borough Council
- Adding South Hams District Council
- Adding Rother District Council

### Fix

- #966
- #989
- #1004
- #1006
- #1008
- Rother District Council
- #1009
- CrawleyBoroughCouncil
- #1005
- Adding Garden collection to Babergh and MidSuffolk Council
- #995

## 0.117.0 (2024-11-13)

### Feat

- Adding South Staffordshire District Council fix: #885

## 0.116.0 (2024-11-12)

### Feat

- Adding Ashfield District Council
- Adding Gravesham Borough Council
- Adding Argyll and Bute Council

### Fix

- #579
- #991
- #692
- CheshireWestAndChesterCouncil
- #993
- Milton Keynes
- #702
- Adding Babergh and Mid Suffolk District Councils
- #868
fix: #919
- Adding Derby City Council
- #987

## 0.115.0 (2024-11-11)

### Feat

- Adding Warrington Borough Council
- Adding Antrim And Newtonabbey Council
- Adding Hertsmere Borough Council
- Adding West Lancashire Borough Council
- Broxbourne Council

### Fix

- #695
- #969
- #776
- #980
- #982
- Bradford MDC
- #984

## 0.114.6 (2024-11-09)

### Fix

- NBBC Date Fix

## 0.114.5 (2024-11-08)

### Fix

- migration logging and debugging

## 0.114.4 (2024-11-08)

### Fix

- migration not working
- migration not working

## 0.114.3 (2024-11-08)

### Fix

- fix manifest in custom component

## 0.114.2 (2024-11-08)

### Fix

- #975 adding routine to handle migration error
- #975 adding routine to handle migration error

## 0.114.1 (2024-11-08)

### Fix

- Update manifest.json

## 0.114.0 (2024-11-07)

### Feat

- Nuneaton and Bedworth Borough Council

## 0.113.0 (2024-11-07)

### Feat

- adding calendar for Bins in Custom Component

## 0.112.1 (2024-11-07)

### Fix

- #767 BREAKING CHANGE - READD your sensors / config

## 0.112.0 (2024-11-06)

### Feat

- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- Adding Powys Council
- Adding Worcester City Council
- Adding Ards and North Down Council
- Adding East Herts Council
- Adding Ashford Borough Council
- Adding Stockton On Tees Council
- Adding Fife Council
- Adding Flintshire County Council
- Adding Teignbridge Council
- Adding Harborough District Council
- Adding Watford Borough Council
- Adding Coventry City Council

### Fix

- CC testing and add Chesterfield
- CC testing and add Chesterfield
- CC testing and add Chesterfield
- pytest-homeassistant-custom-component
- Pydandic version
- Pydandic version
- WestOxfordshireDistrictCouncil
- South Norfolk Council
- ForestOfDeanDistrictCouncil
- Croydon Council
- South Kesteven District Council
- #647
- #630
- #623
- #586
- #578
- #389
- #930
- #933
- #750
- Refactor Midlothian Council scraper to use house number and postcode
- West Berkshire Council
- Southwark Council
- #580
- #888
- #902
- #607

## 0.111.0 (2024-11-06)

### Fix

- Add London Borough of Sutton
- #944
- Add Mid Devon Council
- #945
- Adding Oxford City Council
- #962
- Tunbridge Wells / Lincoln
- #963
- Glasgow City Council

## 0.110.0 (2024-11-04)

### Fix

- Adding Blaby District Council
- #904
- Adding Sefton Council
- #770
- Adding Bromsgrove District Council
- #893
- East Lindsey District Council
- #957
- Adding Carmarthenshire County Council
- #892
fix: #710
- Adding East Ayrshire Council
- #955

## 0.109.2 (2024-11-03)

### Fix

- CC testing and add Chesterfield

## 0.109.1 (2024-11-03)

### Fix

- CC testing and add Chesterfield
- CC testing and add Chesterfield

## 0.109.0 (2024-11-02)

### Feat

- Adding Cotswold District Council
- Adding Breckland Council

### Fix

- St Helens Borough Council
- #753
- NewarkAndSherwoodDC
- #941
- #658
- #656

## 0.108.2 (2024-11-01)

### Fix

- pytest-homeassistant-custom-component

## 0.108.1 (2024-11-01)

### Fix

- Pydandic version
- Pydandic version

## 0.108.0 (2024-11-01)

### Feat

- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- pytest fixes
- Python 3.12 only and CustomComp. Unit testing

## 0.107.0 (2024-10-31)

### Feat

- Adding Powys Council
- Adding Worcester City Council
- Adding Ards and North Down Council
- Adding East Herts Council
- Adding Ashford Borough Council

### Fix

- WestOxfordshireDistrictCouncil
- South Norfolk Council
- ForestOfDeanDistrictCouncil
- Croydon Council
- South Kesteven District Council
- #647
- #630
- #623
- #586
- #578
- #389

## 0.106.0 (2024-10-28)

### Feat

- Adding Stockton On Tees Council
- Adding Fife Council
- Adding Flintshire County Council

### Fix

- #930
- #933
- #750
- West Berkshire Council
- Southwark Council

## 0.105.1 (2024-10-24)

### Fix

- Refactor Midlothian Council scraper to use house number and postcode

## 0.105.0 (2024-10-21)

### Feat

- Adding Teignbridge Council
- Adding Harborough District Council
- Adding Watford Borough Council
- Adding Coventry City Council

### Fix

- #580
- #888
- #902
- #607

## 0.104.0 (2024-10-20)

### Feat

- Adding Luton Borough Council
- Adding West Oxfordshire District Council
- Adding Aberdeenshire Council
- Adding Canterbury City Council
- Adding Swindon Borough Council

### Fix

- #697
- #694
- #659
- #590
- #900

## 0.103.0 (2024-10-20)

### Feat

- Adding RAW JSON Sensor

### Fix

- Black formatting
- Black formatting

## 0.102.0 (2024-10-20)

### Feat

- Moving from Attributes to Sensors
- Moving from Attributes to Sensors

## 0.101.0 (2024-10-20)

### Feat

- Add Midlothgian Council

## 0.100.0 (2024-10-18)

### Feat

- Adding Dudley Council
- Adding South Ribble Council
- Plymouth Council
- Adding Norwich City Council

### Fix

- #744
- #671
- #566
- #749

## 0.99.1 (2024-10-16)

### Fix

- #792 adding web_driver option to Wokingham Council

## 0.99.0 (2024-10-16)

### Feat

- Adding Lincoln Council
- Adding Tunbridge Wells Council
- Adding Perth and Kinross Council

### Fix

- Update wiki
- #748
- #598
- #572

## 0.98.5 (2024-10-15)

### Fix

- Swale Borough Council
- HaltonBoroughCouncil
- Barnet Council
- WestBerkshireCouncil

## 0.98.4 (2024-10-14)

### Fix

- West Suffolk Council
- Vale of White Horse Council
- Uttlesford District Council
- Neath Port Talbot Council
- Merton Council
- Manchester City Council
- Glasgow City Council
- BradfordMDC

## 0.98.3 (2024-10-13)

### Fix

- EastRiding

## 0.98.2 (2024-10-13)

### Fix

- MoleValley

## 0.98.1 (2024-10-13)

### Fix

- Barnet and Bexley

## 0.98.0 (2024-10-13)

### Feat

- Adding Wirral Council
- Adding Lichfield District Council
- Adding West Morland And Furness
- Adding Walsall Council
- Adding Armagh, Banbridge and Craigavon Council

### Fix

- #602
- #830
- #870
- #873
- #877

## 0.97.1 (2024-10-10)

### Fix

- NottinghamCityCouncil
- #875

## 0.97.0 (2024-10-10)

### Feat

- Adding Falkirk Council
- Adding London Borough Harrow
- Adding North Ayrshire Council

### Fix

- #761
- #871
- #869

## 0.96.0 (2024-10-10)

### Feat

- Adding Highland Council
- Add Elmbridge Borough Council
- Adding Southwark Council
- South Derbyshire District Council

### Fix

- #780
- #845
fix: #754
- #835
- #842

## 0.95.0 (2024-10-09)

### Feat

- Adding London Borough of Ealing

## 0.94.0 (2024-10-09)

### Feat

- Adding London Borough of Lambeth
- Adding Dacorum Borough Council

### Fix

- Dacorum Borough Council
- East Devon DC

## 0.93.0 (2024-10-08)

### Feat

- Update CheshireEastCouncil.py

## 0.92.0 (2024-10-08)

### Feat

- Update CheshireEastCouncil.py
- Update README.md
- Adding Wokingham Borough Council
- Adding Winchester City Council
- Adding Basildon Council
- Adding Colchester City Council

### Fix

- RochfordCouncil
- Neath Port Talbot Council
- Buckinghamshire Council
- #639
fix: #812

## 0.91.2 (2024-10-05)

### Fix

- Windsor and Maidenhead Council

## 0.91.1 (2024-10-04)

### Fix

- Update DorsetCouncil.py
- #829
- Update GatesheadCouncil.py
- #822

## 0.91.0 (2024-10-03)

### Feat

- Adding East Renfrewshire Council

## 0.90.0 (2024-10-03)

## 0.89.1 (2024-10-02)

### Fix

- High Peak have changed their cookie dialog Seems to be safe to ignore it now.

## 0.89.0 (2024-09-27)

### Feat

- Update CheshireEastCouncil.py
- Update README.md

### Fix

- release to be non pre release

## 0.88.0 (2024-09-16)

### Feat

- Add Ealing Council

### Fix

- Update README.md

## 0.87.0 (2024-09-10)

### Feat

- Add IslingtonCouncil

## 0.86.2 (2024-09-09)

### Fix

- #565 Gloucester city council driver

## 0.86.1 (2024-09-09)

### Fix

- #773 Wakefield

## 0.86.0 (2024-09-06)

### Feat

- added Rotherham Council

## 0.85.7 (2024-09-05)

### Fix

- more unit tests
- more unit tests
- Chorley

## 0.85.6 (2024-09-03)

### Fix

- #795 and add reconfigure to custom comp.

## 0.85.5 (2024-09-03)

### Fix

- #795 and add reconfigure to custom comp.

## 0.85.4 (2024-09-03)

### Fix

- #795 Unit Test Coverage

## 0.85.3 (2024-09-02)

### Fix

- #795 unit test coverage

## 0.85.2 (2024-09-02)

### Fix

- 791 Glasgow URL change

## 0.85.1 (2024-09-02)

### Fix

- 779 Add correct async wait to Home Assistant

## 0.85.0 (2024-08-27)

### Feat

- support for enfield council

## 0.84.2 (2024-08-27)

### Fix

- Re-work North Tyneside Council module for 2024 - some addresses do not have a garden collection
- Re-work North Tyneside Council module for 2024

## 0.84.1 (2024-08-08)

### Fix

- #771 Bolton bullet points on dates is now fixed

## 0.84.0 (2024-07-31)

## 0.83.0 (2024-07-07)

### Feat

- add has_numbers() function

### Fix

- update Gedling Borough Council parser to use alternative name key
- change Gedling to use new JSON data
- update instructions for Gedling

## 0.82.1 (2024-06-28)

### Fix

- update input.json to use UPRN parameter
- change DorsetCouncil.py to use API links provided in #756
- explicit import of logging.config to stop error in Python 3.11

## 0.82.0 (2024-06-13)

### Feat

- adding dev container updates
- adding dev container updates
- refactoring main files
- adding ability to set local mode in HA custom comp. if users dont have a Selenium Server

### Fix

- MidSussex

## 0.81.0 (2024-06-05)

### Feat

- Adding Wychavon District Council

### Fix

- IntTestWarnings
- IntTestWarnings

## 0.80.0 (2024-06-02)

### Feat

- Adding Uttlesford District Council
- Adding Stafford Boro Council
- Adding Swansea Council
- Adding New Forest
- Adding Three Rivers
- Adding Three Rivers

### Fix

- ThreeRivers
- #425 Entities are not updated
- sessions to avoid deprecation
- Update docker-image.yml
- Update docker-image.yml

## 0.79.1 (2024-05-29)

### Fix

- Change CSS class in search for collection types

## 0.79.0 (2024-05-28)

### Feat

- Adding Dartford
- Adding South Kesteven District Council
- Adding ChichesterCouncil
- adding HounslowCouncil
- adding HounslowCouncil
- adding HounslowCouncil
- Epping Fix
- Adding Epping Forest District Council
- Update input.json
- Epping Forest District Council
- Adding Stroud District Council
- Add support for Tendring District Council
- #269 Adding Waltham Forest
- #269 Adding Waltham Forest
- Adding council creation script

### Fix

- Update Mole Valley URL

## 0.78.0 (2024-05-26)

### Feat

- Add support for Fareham Borough Council

## 0.77.0 (2024-05-26)

### Feat

- Add support for Bracknell Forest Council

## 0.76.1 (2024-05-24)

### Fix

- Handle Barnet council cookies message

## 0.76.0 (2024-05-24)

### Feat

- add bin colour support WestSuffolkCouncil style: black format WestSuffolkCouncil
- add bin colour support WestSuffolkCouncil style: black format WestSuffolkCouncil

## 0.75.0 (2024-05-19)

### Feat

- #725 Add names to selenium test videos using "se:name" option in create webdriver function

## 0.74.1 (2024-05-18)

### Fix

- #693 Cheshire West & Chester Council Sensor Bug
- #693 Cheshire West & Chester Council Sensor Bug

## 0.74.0 (2024-05-17)

### Feat

- #722 Support Python 3.12
- #722 Support Python 3.12
- #722 Support Python 3.12

## 0.73.0 (2024-05-17)

### Feat

- #708 Adding HA to the dev container for debugging

## 0.72.0 (2024-05-17)

### Feat

- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging
- #708 Adding HA to the dev container for debugging

## 0.71.0 (2024-05-17)

### Feat

- Update for West Suffolk Councils new website

## 0.70.0 (2024-05-17)

### Feat

- #708 Dev Container
- Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 Dev Container
- #708 simplifying Selenium integration tests
- #708 simplifying Selenium integration tests
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Test GH action seenium
- #708 Dev Container testing
- #708 - dev container changes
- #706 Adding Dev Container
- #706 Adding initial Dev Container

## 0.69.7 (2024-05-17)

### Fix

-  #713 BarnsleyMBCouncil.py

## 0.69.6 (2024-05-16)

### Fix

- #709 Update DoverDistrictCouncil.py

## 0.69.5 (2024-05-14)

### Fix

- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 Small issue and Black formatting
- #696 test coverage back to 100%

## 0.69.4 (2024-05-09)

### Fix

- pass in required parameter into `create_webdriver`
- test runners for `MiltonKeynesCityCouncil` and `NorthEastLincs`.

## 0.69.3 (2024-05-09)

### Fix

- fix AttributeError when no garden waste collection is available for properties using Huntingdon District Council
- add support for parsing "Today" / "Tomorrow" as date text for `BarnsleyMBCouncil`
- add support for parsing "Tomorrow" as date text for `LiverpoolCityCouncil`

## 0.69.1 (2024-05-01)

### Fix

- Handling the "Website cookies enhance your user experience." button
- Handling the "Website cookies enhance your user experience." button

## 0.69.0 (2024-04-28)

### Feat

- Adding Renfrewshire Council
- Adding Renfrewshire Council

## 0.68.2 (2024-04-28)

### Fix

- Remove 'import Dumper'

## 0.68.1 (2024-04-27)

### Fix

- input.json Bradford missing comma

## 0.68.0 (2024-04-27)

### Feat

- Add support for West Berkshire Council
- add support for Knowsley Metropolitan Borough Council
- add support for Cheshire West and Chester Council
- add support for Cheshire West and Chester Council

## 0.66.2 (2024-04-18)

### Fix

- Update HaringeyCouncil.py issue #670

## 0.66.1 (2024-04-15)

### Fix

- parse datetimes correctly and round to midnight

## 0.66.0 (2024-04-15)

## 0.65.2 (2024-04-15)

### Fix

- change address selection to fix errors selecting the user's PAON

## 0.65.1 (2024-04-15)

### Fix

- add check for parsed string length to stop datetime parsing error

## 0.65.0 (2024-04-13)

### Feat

- add Arun council
- add support for Sunderland City Council
- add support for Sunderland City Council

## 0.64.3 (2024-03-25)

### Fix

- sort data and correct dictionary name (#609)

## 0.64.2 (2024-03-24)

## 0.64.1 (2024-03-24)

### Fix

- fix Kirklees address search (switch to house & postcode)
- fixes json

## 0.64.0 (2024-03-23)

### Feat

- add Kirklees council

### Fix

- fixes json

## 0.63.0 (2024-03-23)

### Feat

- Add Solihull Council (#513)
- Add Adur and Worthing Councils (#544)
- Add Dover District Council (#614)
- Add Rochford Council (#620)
- Add Tandridge District Council (#621)
- Add West Northamptonshire Council (#567)
- Add Hull City Council (#622)
- Add Wyre Council (#625)
- Add Telford and Wrekin Co-operative Council (#632)
- Add Mansfield District Council (#560)
- Add Bedford Borough Council (#552)

### Fix

- spacing on input.json
- realign input.json
- capitalize bin type text
- formatting on input.json
- incorrect collections
- update testing URL for Merton
- attempt to resolve invisible banner hiding postcode box
- resolve JSON schema exception for date formatting
- resolve JSON schema exception for date formatting
- accept cookies banner

## 0.62.0 (2024-03-03)

### Fix

- Added missing .feature file entry to the test config for NewhamCouncil

## 0.61.1 (2024-02-16)

### Fix

- code optimisations
- Fix date parsing in WestLindseyDistrictCouncil.py

## 0.61.0 (2024-02-11)

### Feat

- Add Mole Valley District Council

## 0.60.1 (2024-02-03)

### Fix

- Update input.json Closes #599

## 0.60.0 (2024-01-28)

### Feat

- Add Scraper for St Albans City and District Council

## 0.59.1 (2024-01-25)

### Fix

- add wiki note for castlepoint
- update test data for castlepoint
- remove single line causing issues

## 0.59.0 (2024-01-20)

### Feat

- Add NorthYorkshire to test feature file
- Add north yorkshire to test input
- Add Support for north yorkshire council

### Fix

- remove unused code

## 0.58.8 (2024-01-19)

### Fix

- barnet no overrides

## 0.58.7 (2024-01-18)

### Fix

- accidentally returned strings when needed date objects, refactor to handle this
- checking for future/past dates

## 0.58.6 (2024-01-18)

### Fix

- correct date handling for North West Leicestershire

## 0.58.5 (2024-01-15)

### Fix

- Don't call driver.quit where already handled by finally block

## 0.58.4 (2024-01-15)

### Fix

- remove extra driver.quit to prevent errors

## 0.58.3 (2024-01-15)

### Feat

- Added support for Newham Council's bin collections

### Fix

- Add a default value for user_agent to fix all councils using selenium and not specifying agent

## 0.58.2 (2024-01-11)

### Fix

- use static values for bin types

## 0.58.1 (2024-01-10)

### Fix

- Eastleigh Borough Council doesnt cope with "You haven't yet signed up for ..."
- Eastleigh Borough Council doesnt cope when Garden Waste service hasn't been signed up for, which gets the value "You haven't yet signed up for our garden waste collections. Find out more about our\xa0garden waste collection service" which results in  ValueError: time data

## 0.58.0 (2024-01-10)

### Feat

- Add Test Valley Borough Council

## 0.57.0 (2024-01-09)

### Feat

- Add support for Chorley Council

## 0.56.13 (2024-01-09)

### Fix

- update logic to account for council website change

## 0.56.12 (2024-01-09)

### Fix

- duplicate driver.quit() calls causes error

## 0.56.11 (2024-01-08)

### Fix

- Headless now working on custom comp Update sensor.py

## 0.56.10 (2024-01-08)

### Fix

- headless mode in custom component

## 0.56.9 (2024-01-08)

### Fix

- headless mode

## 0.56.8 (2024-01-08)

### Fix

- headless in custom comp

## 0.56.7 (2024-01-08)

### Fix

- headless options

## 0.56.6 (2024-01-07)

### Fix

- modified Kingston-upon-Thames driver for greater reliability.

## 0.56.5 (2024-01-07)

### Fix

- Update KingstonUponThamesCouncil.py

## 0.56.4 (2024-01-07)

### Fix

- Update KingstonUponThamesCouncil.py

## 0.56.3 (2024-01-07)

### Fix

- headless options
- #542 - Selenium Grid Sessions must be terminated cleanly
- #542 - Selenium Grid Sessions must be terminated cleanly

## 0.56.2 (2024-01-07)

### Fix

- Update strings.json
- Update en.json
- Update config_flow.py

## 0.56.1 (2024-01-07)

### Fix

- Update common.py

## 0.56.0 (2024-01-07)

### Feat

- Update strings.json
- Update en.json
- Update config_flow.py
- adding headless control
- adding headless control
- adding headless control

## 0.55.3 (2024-01-05)

### Fix

- Update lint.yml

## 0.55.2 (2024-01-05)

### Fix

- Chelmsford

## 0.55.1 (2024-01-05)

### Fix

- Update ChelmsfordCityCouncil.py
- Update ChelmsfordCityCouncil.py
- Update ChelmsfordCityCouncil.py

## 0.55.0 (2024-01-05)

### Feat

- Update codeql-analysis.yml
- Update behave.yml
- Update CONTRIBUTING.md
- Update behave.yml
- Update behave.yml
- Update ConwyCountyBorough.py
- Update behave.yml
- Update CheshireEastCouncil.py
- Update behave.yml
- Update behave.yml
- Update behave.yml
- Update Makefile
- Update Makefile
- Update behave.yml
- Update Makefile
- Update validate_council_outputs.feature

## 0.54.0 (2024-01-04)

### Feat

- Barnet seasonal overrides

## 0.53.2 (2024-01-04)

### Fix

- barnet (again)

## 0.53.1 (2024-01-04)

### Fix

- barnet

## 0.53.0 (2024-01-04)

### Feat

- barnet council

## 0.52.0 (2024-01-04)

### Feat

- #525 Adding API Server and Docker build
- #525 Adding API Server and Docker build

## 0.51.0 (2024-01-04)

### Feat

- #522 Adding Nottingham City Council

## 0.50.1 (2024-01-03)

### Fix

- don't ask for URL for Vale of White Horse Council

## 0.50.0 (2024-01-03)

### Feat

- add Vale of White Horse District Council

### Fix

- account for additional string on exceptional schedule

## 0.49.1 (2024-01-01)

### Fix

- Torbay

## 0.49.0 (2024-01-01)

### Feat

- add South Gloucestershire Council

## 0.48.3 (2024-01-01)

### Fix

- manifest.json

## 0.48.2 (2024-01-01)

### Fix

- manifest.json to remove depricated attribute

## 0.48.1 (2024-01-01)

### Fix

- Hacs Validation Pipeline

## 0.48.0 (2024-01-01)

### Feat

- Adding HACS Validation

## 0.47.0 (2024-01-01)

### Feat

- Add hassfest validation.yml

## 0.46.1 (2023-12-31)

### Fix

- Black formatting
- Fix GuildfordCouncil

## 0.46.0 (2023-12-31)

### Feat

- Adding Brighton and Hove City Council
- Adding Brighton and Hove City Council
- Adding Brighton and Hove City Council
- Adding Brighton and Hove City Council
- Adding London Borough Redbridge
- London Borough Redbridge
- Adding LondonBoroughRedbridge 431

### Fix

- chelmsford #407

## 0.45.0 (2023-12-29)

### Feat

- Add Haringey Council.

## 0.44.2 (2023-12-29)

### Fix

- #509 Wiltshire Update input.json

## 0.44.1 (2023-12-28)

### Fix

- Bexley
- CharnwoodBoroughCouncil

## 0.44.0 (2023-12-27)

### Feat

- Adding support for Gedling Borough Council

## 0.43.0 (2023-12-25)

### Feat

- add Newport City Council

## 0.42.1 (2023-12-24)

### Feat

- Initial Test Commit for Gedling Borough Council

### Fix

- CastlepointDistrictCouncil
- 191_fixingbroken_councils
- 191_fixingbroken_councils
- 191_fixingbroken_councils

## 0.42.0 (2023-12-19)

### Feat

- Adding West Lindsey District Council
- Adding West Lindsey District Council

## 0.41.5 (2023-12-18)

### Fix

- #191 Preston City Council

## 0.41.4 (2023-12-17)

### Fix

- #493 Update input.json

## 0.41.3 (2023-12-17)

### Fix

- #27 East Riding

## 0.41.2 (2023-12-17)

### Fix

- #493 Leeds issues

## 0.41.1 (2023-12-17)

### Fix

- Add in URL override for wiki
- Update RushmoorCouncil.py to use new URL

## 0.41.0 (2023-12-16)

### Feat

- #264 Adding Oldham
- #250 Adding Halton Borough Council
- #244 Adding Portsmouth City Council

### Fix

- #141 Leeds speed up
- #174 / #244 / #204

## 0.40.1 (2023-12-16)

### Fix

- 488_blackburnfixes

## 0.40.0 (2023-12-15)

### Feat

- adding #204 Forest_of_Dean_District
- adding #204 Forest_of_Dean_District

## 0.39.0 (2023-12-13)

### Feat

- Adding support for Reading Borough Council

## 0.38.0 (2023-12-12)

### Feat

- Add Shropshire Council

## 0.37.2 (2023-12-08)

### Fix

- Issue 394 - change coordinator data from numerical indexed list to dictionary

## 0.37.1 (2023-12-08)

### Fix

- add postcode and uprn for Bedfordshire Council

## 0.37.0 (2023-12-07)

### Feat

- Add BefordshireCouncil scraper

## 0.36.0 (2023-12-07)

### Feat

- adding NorthEastDerbyshireDistrictCouncil

## 0.35.1 (2023-12-06)

### Fix

- move logging config to collect_data script

## 0.35.0 (2023-12-06)

### Feat

- Adding North_West_Leicestershire
- Adding North_West_Leicestershire

## 0.34.0 (2023-12-05)

### Feat

- Add Sevenoaks District Council
- Add Barnsley Metropolitan Borough Council to the feature file
- Add Barnsley Metropolitan Borough Council to input.json
- Add support for Barnsley Council (#444)
- Add Dorset Council to feature file
- Add Dorset Council to input.json
- Add support for Dorset Council
- Add Rugby Borough Council to feature file
- Add Rugby Borough Council to input.json
- Add parser for Rugby Borough Council (#456)

## 0.32.1 (2023-12-04)

### Fix

- Move LiverpoolCityCouncil.py to correct folder

## 0.32.0 (2023-12-01)

### Feat

- Add extra files for Stoke-on-Trent support
- Add support for Stoke-on-Trent (re: #440)

## 0.31.1 (2023-12-01)

### Fix

- change logic to add correct years and support 'Tomorrow' results

## 0.31.0 (2023-12-01)

### Feat

- Add support for Environment First collections (re: #433)
- Add support for Environment First collections (re: #433)
- change parameter name of 'x' to 'step' in get_dates_every_x_days()

## 0.30.1 (2023-12-01)

### Fix

- Increase data update timeout for slower selenium based tests

## 0.30.0 (2023-11-30)

### Feat

- Added WestSuffolkCouncil

## 0.29.1 (2023-11-29)

### Fix

- Fix scraper for Bolton

## 0.29.0 (2023-11-26)

### Feat

- Add Mid and East Antrim
- Add Mid and East Antrim
- Add Mid and East Antrim

## 0.28.1 (2023-11-22)

### Fix

- basingstoke adapt to basingstoke site changes

## 0.28.0 (2023-11-08)

### Feat

- Add support files for Liverpool City Council
- Add additional comments
- Add Liverpool City Council parser

### Fix

- change dateutil name

## 0.27.2 (2023-11-08)

### Fix

- Custom component web driver field label

## 0.27.1 (2023-11-05)

### Fix

- 419-fix-selenium-behave-tests

## 0.27.0 (2023-11-04)

### Feat

- Update EastSuffolkCouncil.py
- Change bin_type's to be title() so it reads better
- Driver quit needs to be after last use of driver

## 0.26.0 (2023-11-03)

### Feat

- Add remote Selenium web driver support

## 0.25.0 (2023-11-03)

### Feat

- Update dev mode & remove JSON outputs
- Update dev mode & remove JSON outputs
- Update dev mode & remove JSON outputs

## 0.24.3 (2023-11-01)

### Feat

- Add remote Selenium web driver support
- Add remote Selenium web driver support
- Add remote Selenium web driver support
- Add remote Selenium web driver support

### Fix

- Holidays subdivision error

## 0.24.2 (2023-11-01)

### Fix

- #378 update East Northamptionshire to North Northamptonshire

## 0.24.1 (2023-11-01)

### Fix

- 410 Adding more behave logging and hamcrest assertations

## 0.24.0 (2023-10-31)

### Feat

- Replace individual council schema's with a single common one

## 0.23.2 (2023-10-30)

### Fix

- #399 - DeprecationWarning: Python Package holidays

## 0.23.1 (2023-10-30)

### Fix

- unit test coverage

## 0.23.0 (2023-10-30)

### Feat

- Add support for Conwy council

## 0.22.0 (2023-10-30)

## 0.21.3 (2023-10-29)

### Feat

- Add support for Calderdale Council

### Fix

- Home Assistant custom component fix for Selenium based councils
- Home Assistant custom component fix for Selenium based councils
- Fix Chelmsford City Council
- Fix input.json order

## 0.21.1 (2023-10-24)

### Fix

- Fix the incorrect key collectionTime in json output of Salford Council

## 0.21.0 (2023-10-23)

### Feat

- Add support for West Lothian Council
- Add support for East Lindsey District Council
- Add support for Gateshead Council
- Add support for Staffordshire Moorlands District Council

## 0.20.0 (2023-10-20)

### Feat

- Add support for Cannock Chase District Council

## 0.19.0 (2023-10-19)

### Feat

- fix missing comma in test input for eastsuffolkcouncil

## 0.18.0 (2023-10-19)

### Feat

- Add EastSuffolkCouncil support

## 0.17.0 (2023-10-19)

### Feat

- Add support for Bury Council (#265)
- Add support for Bury Council (#265)

### Fix

- correctly align input.json

## 0.16.0 (2023-10-18)

### Feat

- Add support for Neath Port Talbot Council

## 0.15.0 (2023-10-18)

### Feat

- StratfordUponAvonCouncil Addition

## 0.14.0 (2023-10-18)

### Feat

- Rename Chilterns to Buckinghamshire Council

## 0.13.4 (2023-10-16)

### Fix

- Update poetry.lock to allow any urllib3 version

## 0.13.3 (2023-10-15)

### Fix

- Remove options flow from home assistant custom component

## 0.13.2 (2023-10-15)

### Fix

- Update poetry.lock

## 0.13.1 (2023-10-15)

### Fix

- Remove first BS4 call to stop page read
- fix ValueError and add in correct year data
- swap Crawley's USRN for house number
- fix date parsing and change BS4 logic

## 0.13.0 (2023-10-11)

### Feat

- Add supporting files for Rhondda Cynon Taff Council

## 0.12.1 (2023-09-28)

### Feat

- Add support for Reigate and Banstead Borough Council

### Fix

- Fix for Wakefield City Council custom component support
- Fix for Wakefield City Council custom component support

## 0.11.0 (2023-09-27)

### Feat

- Add support for Bath and North East Somerset Council
- Add support for multiple instances of the custom component

### Fix

- Fix Python Semantic Release version
- Fix Wakefield City Council

## 0.10.1 (2023-09-16)

## 0.10.0 (2023-09-16)

## 0.9.0 (2023-07-28)

## 0.8.0 (2023-07-23)

## 0.7.0 (2023-07-23)

## 0.6.0 (2023-07-22)

## 0.5.0 (2023-07-21)

## 0.4.0 (2023-07-20)

## 0.3.0 (2023-07-18)

## 0.2.0 (2023-07-16)

## 0.1.0 (2023-07-16)
