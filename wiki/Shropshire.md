# Getting Shropshire bin collections working

*For UK Bin Collection Data 0.174.2 and later.*

Shropshire's bin website changed in December 2026. The old `bins.shropshire.gov.uk/property/<UPRN>` links no longer exist, so existing setups stopped working. From **0.174.2** the integration works again with just your **postcode and house number or name**. **No Selenium add-on is needed.** (The 0.174.0 notes said it was; that was wrong, sorry.)

## 1. Update the integration

Update **UK Bin Collection Data** to **0.174.2 or later** in HACS, then **restart Home Assistant**. The restart matters, because setup reads the council's fields from the installed version.

## 2. Find how the council writes your address

Go to [bins.shropshire.gov.uk](https://bins.shropshire.gov.uk/), search for your postcode, and look at how your property is listed. For example:

- `17A MARDOL, SHREWSBURY, SY1 1PU`: your house number is **17A**
- `BRIDGE COTTAGE, HENLEY LANE, ...`: your house name is **BRIDGE COTTAGE**

What you enter must match the **start** of that listing. Capitals don't matter, but the words do: if the council lists `THE ORCHARD`, enter `The Orchard`, not `Orchard`.

## 3. Set it up

**If you already have a Shropshire entry:** go to *Settings > Devices & services > UK Bin Collection Data*, open its menu, choose **Reconfigure**, and fill in:

- **Postcode**, for example `SY1 1PU`
- **House number**, meaning your number or house name from step 2, for example `17A` or `BRIDGE COTTAGE`

**If Reconfigure shows no Postcode or House number boxes** (your entry was set up with just a link), either:

- remove the entry and add it again as below, or
- replace the URL with your property's page from the council site: search for your address at [bins.shropshire.gov.uk](https://bins.shropshire.gov.uk/), open it, and copy the link ending `/your-collection-days`.

**If you're setting up from scratch:** choose **Add integration > UK Bin Collection Data**, pick **Shropshire**, and enter the same two fields.

You don't need a Selenium URL or a link. If you entered a Selenium URL earlier, it's ignored.

## 4. Check it

Your bins appear as **Recycling Collection** and **General Waste Collection**. If they show *unavailable*, restart Home Assistant once, then check the log as below.

## If it doesn't work

Look in *Settings > System > Logs* and filter on `uk_bin_collection`:

| Message | What to do |
|---|---|
| *Shropshire's old .../property/<UPRN> links no longer work* | Your entry still has the old setup. Follow step 3. |
| *No address starting with '...' was found. Addresses found: ...* | The council writes your address differently. Copy the start of your address exactly as it appears in that list. |
| *'...' matches 2 addresses, so give more of the address* | Several properties start the same way, for example a house and its flats. Enter more of it, such as `FLAT 1, 17 HIGH STREET`. |
| *Shropshire's property search found no properties for postcode ...* | The council's own search doesn't cover that postcode. Check it on bins.shropshire.gov.uk; if it finds nothing there either, the council's records are missing it. |

Still stuck? Comment on [#2366](https://github.com/robbrad/UKBinCollectionData/issues/2366) with the log message, but **first remove your postcode, house number, UPRN and every address the message lists**. The issue is public, and those messages can include your neighbours' addresses.

## Command line (not Home Assistant)

```
uk_bin_collection ShropshireCouncil https://bins.shropshire.gov.uk/ -s -p "SY1 1PU" -n "17A"
```

Add `-u <UPRN>` if your house number matches several properties. Or pass the full `.../property-search/<id>/your-collection-days` link from the council site as the URL, with no postcode.
