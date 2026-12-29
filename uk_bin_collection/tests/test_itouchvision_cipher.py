"""Offline tests for the iTouchVision AES key/IV shared by iTouchVision parsers.

iTouchVision rotated the key and IV in Dec 2026; with the old pair every reply
failed with "Invalid padding bytes". The fixture below is the real reply the
kmbd endpoint gives for a UPRN it has no data for, captured on 13 Dec 2026.
"""

from uk_bin_collection.uk_bin_collection.councils.BuckinghamshireCouncil import (
    CouncilClass as BuckinghamshireClass,
)
from uk_bin_collection.uk_bin_collection.itouchvision import (
    decrypt_response,
    encrypt_payload,
)

LIVE_REPLY = "A18F875CCABA8811D74A781C40ADE0863BB4ABEC4DB3C3A2AA61A02A8A187F36"


def test_decodes_live_reply_with_rotated_key():
    assert decrypt_response(LIVE_REPLY) == {"collectionDay": None}
    assert BuckinghamshireClass().decode_response(LIVE_REPLY) == {"collectionDay": None}


def test_shared_cipher_encode_decode_round_trip():
    payload = {"P_CLIENT_ID": 152, "LANG_CODE": "EN"}
    assert decrypt_response(encrypt_payload(payload)) == payload


def test_buckinghamshire_encode_decode_round_trip():
    council = BuckinghamshireClass()
    payload = {"P_CLIENT_ID": 152, "LANG_CODE": "EN"}
    assert council.decode_response(council.encode_body(payload)) == payload
