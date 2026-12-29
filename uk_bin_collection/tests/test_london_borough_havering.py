"""Offline tests for Havering, whose API server omits its intermediate certificate."""

from unittest.mock import Mock, patch

import pytest

from uk_bin_collection.uk_bin_collection.councils import LondonBoroughHavering as module
from uk_bin_collection.uk_bin_collection.councils.LondonBoroughHavering import (
    SECTIGO_DV_R36_INTERMEDIATE,
    CouncilClass,
    havering_session,
)
from uk_bin_collection.uk_bin_collection.intermediate_certificate import (
    IntermediateCertificateAdapter,
)


def test_the_embedded_intermediate_is_trusted_alongside_the_normal_roots():
    adapter = IntermediateCertificateAdapter(SECTIGO_DV_R36_INTERMEDIATE)
    adapter.init_poolmanager(1, 1)
    context = adapter.poolmanager.connection_pool_kw["ssl_context"]

    subjects = {
        dict(rdn[0] for rdn in cert["subject"]).get("commonName")
        for cert in context.get_ca_certs()
    }
    assert "Sectigo Public Server Authentication CA DV R36" in subjects
    assert len(subjects) > 50, "the normal certifi roots must still be trusted"
    assert context.verify_mode.name == "CERT_REQUIRED"


def test_only_havering_gets_the_extra_trust():
    session = havering_session()

    assert isinstance(
        session.get_adapter("https://api-prd.havering.gov.uk/x"),
        IntermediateCertificateAdapter,
    )
    assert not isinstance(
        session.get_adapter("https://example.com/"), IntermediateCertificateAdapter
    )


def call(payload: dict):
    response = Mock()
    response.json.return_value = payload
    session = Mock()
    session.post.return_value = response
    with patch.object(module, "havering_session", return_value=session):
        result = CouncilClass().parse_data("", uprn="100000000001")
    return result, session.post.call_args.kwargs


def test_collections_are_parsed_sorted_and_the_call_has_a_timeout():
    payload = {
        "getCollectionByUprnAndDateResponse": {
            "getCollectionByUprnAndDateResult": {
                "Collections": [
                    {"service": "Recycling", "date": "22/12/2026 00:00:00"},
                    {"service": "Refuse", "date": "15/12/2026 00:00:00"},
                ]
            }
        }
    }

    result, kwargs = call(payload)

    assert [b["type"] for b in result["bins"]] == ["Refuse", "Recycling"]
    assert kwargs["timeout"] == 30


def test_no_collections_is_an_error_not_an_empty_result():
    with pytest.raises(ValueError, match="no collections"):
        call({"getCollectionByUprnAndDateResponse": {}})
