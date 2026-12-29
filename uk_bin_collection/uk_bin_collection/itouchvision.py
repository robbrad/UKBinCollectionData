"""Plain-HTTP client for iTouchVision collection-day portals.

A number of UK councils use iTouchVision's collection-day web app. Its React
front end does not expose a documented API, but it calls a small set of JSON
endpoints with an AES-256-CBC encrypted query in the ``P_PARAMETER`` header and
returns an AES-256-CBC encrypted hex body. The key and IV are static values in
the public JavaScript bundle (iTouchVision rotated them in December 2026).

Each council deployment is normally identified by a UUID (the ``uuid`` query
parameter on its collection-day URL). The UUID is exchanged for a client id and
council id, after which the address lookup and collection-day endpoints can be
called directly. A couple of older deployments (Newport) hardcode the client
and council ids instead, so those can be supplied directly.

That makes a council parser a UUID (or id pair) plus a base URL instead of a
Selenium browser session.
"""

from __future__ import annotations

import json
import re
from datetime import datetime
from typing import Any

import requests
from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from uk_bin_collection.uk_bin_collection.common import (
    check_postcode,
    check_uprn,
    date_format,
    matching_addresses,
    select_unique_address,
)

# iTouchVision has two front ends using the same endpoints. Some councils are
# on the iPortal deployment, others on iApp.
PORTAL_API_URL = "https://iweb.itouchvision.com/portal/itouchvision/"
APP_API_URL = "https://itouchvision.app/portal/itouchvision/"

# Static AES-256-CBC key/IV from the public front-end bundle. Rotated by
# iTouchVision in December 2026; the previous pair no longer decrypts replies.
KEY_HEX = "4D40685668637B6E4D48472D44705223392F6F7C6D29407D4774577C435E5456"
IV_HEX = "2C4E287B6E2B7571223B4D385D797E44"

REQUEST_TIMEOUT = 30

_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/140.0.0.0 Safari/537.36"
)


def encrypt_payload(payload: dict) -> str:
    """Encrypt a JSON payload into the hex string expected in ``P_PARAMETER``."""
    padder = padding.PKCS7(128).padder()
    padded = padder.update(json.dumps(payload).encode("utf-8")) + padder.finalize()
    encryptor = Cipher(
        algorithms.AES(bytes.fromhex(KEY_HEX)), modes.CBC(bytes.fromhex(IV_HEX))
    ).encryptor()
    return (encryptor.update(padded) + encryptor.finalize()).hex()


def decrypt_response(hex_text: str) -> Any:
    """Decrypt an iTouchVision hex response into its decoded JSON value."""
    decryptor = Cipher(
        algorithms.AES(bytes.fromhex(KEY_HEX)), modes.CBC(bytes.fromhex(IV_HEX))
    ).decryptor()
    padded = decryptor.update(bytes.fromhex(hex_text.strip())) + decryptor.finalize()
    unpadder = padding.PKCS7(128).unpadder()
    plaintext = unpadder.update(padded) + unpadder.finalize()
    return json.loads(plaintext.decode("utf-8"))


def select_address(addresses: list[dict], paon: str) -> dict:
    """
    Pick the one address that starts with ``paon``, or raise.

    If none does, look behind the names in front of the number, so that "6" finds
    "Beggars Roost, 6 Weyhill Road".
    """

    def full_address(address: dict) -> str:
        return address["FULL_ADDRESS"]

    def without_name(address: dict) -> str:
        numbered = re.search(r",\s*(\d.*)", full_address(address))
        return numbered[1] if numbered else full_address(address)

    matches = matching_addresses(addresses, paon, full_address) or matching_addresses(
        addresses, paon, without_name
    )
    if len(matches) == 1:
        return matches[0]
    # Raises, listing the full addresses to choose from
    return select_unique_address(matches or addresses, paon, label=full_address)


class ITouchVisionClient:
    """Minimal client for the iTouchVision kmbd collection-day endpoints."""

    def __init__(
        self,
        council_uuid: str | None = None,
        base_url: str = PORTAL_API_URL,
        session: requests.Session | None = None,
        timeout: int = REQUEST_TIMEOUT,
        client_id: int | None = None,
        council_id: int | None = None,
    ) -> None:
        if (client_id is None) != (council_id is None):
            raise ValueError("client_id and council_id must be provided together")
        if not council_uuid and client_id is None:
            raise ValueError(
                "An iTouchVision council UUID or explicit client/council ids are required"
            )
        self.council_uuid = council_uuid
        self.base_url = base_url.rstrip("/") + "/"
        self.timeout = timeout
        self.session = session or requests.Session()
        self.session.headers.update({"User-Agent": _USER_AGENT})
        self._client_details: dict | None = None
        if client_id is not None and council_id is not None:
            self._client_details = {
                "P_CLIENT_ID": client_id,
                "P_COUNCIL_ID": council_id,
            }

    def _call(self, path: str, payload: dict) -> Any:
        response = self.session.get(
            self.base_url + path,
            headers={
                "P_PARAMETER": encrypt_payload(payload),
                "Accept": "application/json",
                "Content-type": "application/json; charset=UTF-8",
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        text = response.text.strip()
        if text.startswith("<"):
            raise ValueError(
                f"iTouchVision {path} returned HTML instead of encrypted data "
                f"(status {response.status_code})"
            )
        if not re.fullmatch(r"[0-9A-Fa-f]+", text):
            raise ValueError(f"Unexpected response from iTouchVision {path}")
        return decrypt_response(text)

    def client_details(self) -> dict:
        """Return the client/council ids, looking them up from the UUID if needed."""
        if self._client_details is None:
            details = self._call(
                "gdsv5/util/igetclientdetails", {"P_UID": self.council_uuid}
            )
            if details.get("P_IS_VALID") != 1:
                raise ValueError("iTouchVision rejected the council UUID")
            self._client_details = details
        return self._client_details

    def addresses(self, postcode: str) -> list[dict]:
        """Return the iTouchVision address records for a postcode."""
        check_postcode(postcode)
        details = self.client_details()
        result = self._call(
            "kmbd/address",
            {
                "P_POSTCODE": postcode.strip().upper(),
                "P_LANG_CODE": "EN",
                "P_CLIENT_ID": details["P_CLIENT_ID"],
                "P_COUNCIL_ID": details["P_COUNCIL_ID"],
            },
        )
        return result.get("ADDRESS", []) or []

    def resolve_uprn(
        self,
        postcode: str | None = None,
        paon: str | None = None,
        uprn: str | None = None,
    ) -> str:
        """Resolve a UPRN from an explicit UPRN or from postcode + house number."""
        if uprn:
            check_uprn(str(uprn))
            return str(uprn)

        if not postcode:
            raise ValueError("A UPRN or postcode must be provided")

        addresses = self.addresses(postcode)
        if not addresses:
            raise ValueError(f"No addresses found for postcode {postcode}")

        if paon:
            return str(select_address(addresses, str(paon))["UPRN"])

        if len(addresses) == 1:
            return str(addresses[0]["UPRN"])

        raise ValueError(
            "Multiple addresses found for this postcode, so a house number is needed: "
            + "; ".join(address["FULL_ADDRESS"] for address in addresses[:10])
        )

    def collection_day(self, uprn: str) -> list[dict]:
        """Return the raw collectionDay records for a UPRN."""
        check_uprn(uprn)
        details = self.client_details()
        result = self._call(
            "kmbd/collectionDay",
            {
                "P_UPRN": str(uprn),
                "P_CLIENT_ID": details["P_CLIENT_ID"],
                "P_COUNCIL_ID": details["P_COUNCIL_ID"],
                "P_LANG_CODE": "EN",
            },
        )
        return result.get("collectionDay", []) or []


def bins_from_collections(collections: list[dict]) -> list[dict]:
    """Convert iTouchVision collectionDay records to the common bins format."""
    bins: list[dict] = []
    seen: set[tuple[str, str]] = set()

    for item in collections:
        bin_type = (item.get("binType") or "").strip()
        if not bin_type:
            continue
        for field in ("collectionDay", "followingDay"):
            raw = item.get(field)
            if not raw:
                continue
            try:
                date = datetime.strptime(raw, "%d-%m-%Y").strftime(date_format)
            except (TypeError, ValueError):
                continue
            key = (bin_type, date)
            if key in seen:
                continue
            seen.add(key)
            bins.append({"type": bin_type, "collectionDate": date})

    if not bins:
        raise ValueError("No collection data found")

    bins.sort(key=lambda item: datetime.strptime(item["collectionDate"], date_format))
    return bins


def fetch_collections(
    council_uuid: str | None = None,
    *,
    base_url: str = PORTAL_API_URL,
    postcode: str | None = None,
    paon: str | None = None,
    uprn: str | None = None,
    client_id: int | None = None,
    council_id: int | None = None,
    session: requests.Session | None = None,
) -> dict:
    """Fetch and normalise collection data for an iTouchVision council."""
    client = ITouchVisionClient(
        council_uuid,
        base_url=base_url,
        session=session,
        client_id=client_id,
        council_id=council_id,
    )
    resolved_uprn = client.resolve_uprn(postcode=postcode, paon=paon, uprn=uprn)
    collections = client.collection_day(resolved_uprn)
    return {"bins": bins_from_collections(collections)}
