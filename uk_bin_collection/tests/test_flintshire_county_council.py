"""Offline tests for Flintshire, whose server omits its intermediate certificate."""

from unittest.mock import Mock, patch

from uk_bin_collection.uk_bin_collection.councils import (
    FlintshireCountyCouncil as module,
)
from uk_bin_collection.uk_bin_collection.intermediate_certificate import (
    IntermediateCertificateAdapter,
)

ROW = """<div class="col-md-12 col-lg-12 col-sm-12 col-xs-12">
<div class="col-lg-2 col-md-2 col-sm-2">{date}</div>
<div class="col-lg-3 col-md-3 col-sm-3">{bins}</div></div>"""


def test_the_missing_intermediate_is_trusted_alongside_the_normal_roots():
    adapter = IntermediateCertificateAdapter(module.SECTIGO_OV_R36_INTERMEDIATE)
    context = adapter.poolmanager.connection_pool_kw["ssl_context"]

    subjects = {
        dict(rdn[0] for rdn in cert["subject"]).get("commonName")
        for cert in context.get_ca_certs()
    }
    assert "Sectigo Public Server Authentication CA OV R36" in subjects
    assert len(subjects) > 50, "the normal certifi roots must still be trusted"
    assert context.verify_mode.name == "CERT_REQUIRED"
    assert context.check_hostname


def test_only_flintshire_gets_the_extra_trust():
    session = module.flintshire_session()

    assert isinstance(
        session.get_adapter("https://digital.flintshire.gov.uk/x"),
        IntermediateCertificateAdapter,
    )
    assert not isinstance(
        session.get_adapter("https://example.com/"), IntermediateCertificateAdapter
    )


def test_collections_are_read_and_the_call_has_a_timeout():
    html = (
        ROW.format(date="Date of Collection", bins="Bin")
        + ROW.format(date="05/01/2027", bins="Recycling / Food Waste")
        + ROW.format(date="29/12/2026", bins="Black Bin / *New Round* - Tuesday")
    )
    session = Mock()
    session.get.return_value = Mock(content=html.encode())
    # Outside the season the council takes its page of Christmas changes down
    no_changes = Mock(status_code=404)
    with patch.object(
        module, "flintshire_session", return_value=session
    ), patch.object(module.requests, "get", return_value=no_changes) as christmas:
        result = module.CouncilClass().parse_data("", uprn="100100213710")

    assert result["bins"] == [
        {"type": "Black Bin", "collectionDate": "29/12/2026"},
        {"type": "Recycling", "collectionDate": "05/01/2027"},
        {"type": "Food Waste", "collectionDate": "05/01/2027"},
    ]
    assert session.get.call_args.kwargs["timeout"] == 30
    christmas.assert_called_once_with(module.CHRISTMAS_URL, timeout=30)
