import asyncio
from datetime import date, datetime, timezone
from unittest.mock import AsyncMock, patch

import pytest

from app.models.contacts import IntermediaryRegister
from app.models.enums import ArnStatus
from app.models.reference import ArnDirectory
from app.services.contacts.lookup import lookup_name, lookup_reg
from app.services.source_watch.registry import entry_for

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def test_lookup_ria_found_valid_with_as_of(db_session):
    db_session.add(IntermediaryRegister(
        reg_no="INA000012345", kind="ria", name="Example Adviser", email="info@ria.example", phone="9000000001",
        address="Office 4", contact_person="Example Person", valid_from=date(2020, 1, 1), valid_to=date(2099, 1, 1), synced_at=NOW,
    ))
    db_session.commit()
    result = asyncio.run(lookup_reg(db_session, " ina000012345 "))
    assert result.status == "found" and result.check.ok and result.check.kind == "ria"
    assert result.valid is True and result.register_as_of == date(2026, 12, 1)
    assert result.fields["name"] == result.fields["firm"] == "Example Adviser"
    assert result.fields["email"] == "info@ria.example" and result.fields["office_address"] == "Office 4"
    assert set(result.field_sources.values()) == {"sebi"}


@pytest.mark.parametrize("reg", ["INA12", "INA000099999"])
def test_lookup_unknown_number_soft_warning(db_session, reg):
    result = asyncio.run(lookup_reg(db_session, reg))
    assert result.status == "not_found" and result.fields == {} and result.valid is None
    assert result.check.ok is (len(reg) == 12)


@pytest.mark.parametrize("status", ["found", "not_found", "unavailable"])
def test_lookup_arn_uses_details_and_keeps_outcomes(db_session, status):
    row = ArnDirectory(arn_code="ARN-112233", distributor_name="Example Distributor", status=ArnStatus.ACTIVE,
                       email="info@amfi.example", phone="9000000001", details_checked_at=NOW)
    result_row = row if status == "found" else None
    with patch("app.services.contacts.lookup.resolve_arn_details", new=AsyncMock(return_value=(result_row, status))) as resolve:
        result = asyncio.run(lookup_reg(db_session, "112233"))
        resolve.assert_awaited_once_with(db_session, "ARN-112233")
    assert result.status == status and result.check.kind == "arn"
    if status == "found":
        assert result.fields["email"] == "info@amfi.example"
        assert set(result.field_sources.values()) == {"amfi"}
    else:
        assert result.fields == {}


def test_lookup_name_searches_both_caches_without_network(db_session):
    db_session.add_all([
        IntermediaryRegister(reg_no="INA000012345", kind="ria", name="Alpha Adviser", synced_at=NOW),
        ArnDirectory(arn_code="ARN-112233", distributor_name="Alpha Distributor", status=ArnStatus.ACTIVE),
        ArnDirectory(arn_code="ARN-445566", distributor_name="Alpha Invalid", status=ArnStatus.INVALID),
    ])
    db_session.commit()
    assert [row.fields["name"] for row in lookup_name(db_session, "ALPHA")] == ["Alpha Adviser", "Alpha Distributor"]
    assert len(lookup_name(db_session, "alpha", limit=1)) == 1
    assert lookup_name(db_session, "%") == []
    assert lookup_name(db_session, "", limit=0) == []


def test_registry_lists_the_sebi_host():
    first = entry_for("sebi_intermediary_register")
    pages = entry_for("sebi_intermediary_register_pages")
    assert first.expected_host == pages.expected_host == "www.sebi.gov.in"
    assert first.cadence == pages.cadence == "weekly"
    assert first.url == "https://www.sebi.gov.in/sebiweb/other/OtherAction.do?doRecognisedFpi=yes&intmId=13"
    assert pages.url == "https://www.sebi.gov.in/sebiweb/ajax/other/getintmfpiinfo.jsp"
