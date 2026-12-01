"""Shared row normalisation for CAS and MF Central."""

import json
from dataclasses import FrozenInstanceError, replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.models.enums import TransactionType
from app.models.folio import normalise_folio_key
from app.services.import_.source_rows import SourceRow, normalise_row
from app.services.import_.parser import NormalizedTransaction, source_cas_type_from_file_type


def row(**changes) -> SourceRow:
    return replace(SourceRow(
        folio="1001/1", amc="Alpha Mutual Fund", scheme_name="Alpha Flexi Cap Fund - Direct Plan - Growth",
        isin="INF900A01010", amfi="900001", scheme_type="EQUITY", txn_date=date(2026, 5, 1),
        txn_type=TransactionType.PURCHASE, description="Purchase", amount=Decimal("5000.00"),
        units=Decimal("10.000"), nav=Decimal("500"), person_key="p1",
    ), **changes)


def test_units_four_places_round_half_up_to_three():
    assert normalise_row(row(units=Decimal("10.0005"))).units == Decimal("10.001")


def test_outflow_signs_become_positive_and_type_keeps_direction():
    result = normalise_row(row(txn_type=TransactionType.REDEMPTION, units=Decimal("-4.000"), amount=Decimal("-2000.00")))
    assert (result.units, result.amount, result.txn_type) == (Decimal("4.000"), Decimal("2000.00"), TransactionType.REDEMPTION)


def test_amount_is_net_of_stamp_duty_when_the_source_sends_gross():
    result = normalise_row(row(amount=Decimal("5000.25"), stamp_duty=Decimal("0.25"), amount_includes_stamp_duty=True))
    assert result.amount == Decimal("5000.00") and result.stamp_duty == Decimal("0.25")


def test_amount_unchanged_when_already_net():
    assert normalise_row(row(amount=Decimal("5000.00"), stamp_duty=Decimal("0.25"))).amount == Decimal("5000.00")


def test_mfcentral_row_has_no_balance_and_keeps_its_ref():
    result = normalise_row(row(route="mfcentral", external_ref="ALPHA|1001/1|U1", balance=None))
    assert (result.balance, result.external_ref, result.route) == (None, "ALPHA|1001/1|U1", "mfcentral")


def test_cas_and_mfcentral_of_the_same_purchase_get_the_same_key():
    cas = normalise_row(row(balance=Decimal("10.000")))
    mfc = normalise_row(row(route="mfcentral", units=Decimal("10.0004"), amount=Decimal("5000.001")))
    assert (cas.txn_date, cas.amount, cas.units, cas.txn_type) == (mfc.txn_date, mfc.amount, mfc.units, mfc.txn_type)


def test_folio_numbers_with_spaces_are_one_key():
    assert normalise_folio_key("12345678 / 90") == normalise_folio_key("12345678/90")
    assert normalise_row(row(folio="12345678 / 90")).folio == "12345678/90"


def test_source_cas_type_maps_mfcentral():
    assert source_cas_type_from_file_type("MFCENTRAL") == "mfcentral"


def test_normaliser_preserves_nav_balance_taxes_and_reversal_metadata():
    original = row(nav=Decimal("50.123456"), balance=Decimal("10.0004"), stt=Decimal("1.23"),
                   tds=Decimal("4.56"), txn_type=TransactionType.REVERSAL,
                   is_reversal=True, reverses_ref="original-id")
    result = normalise_row(original)
    assert (result.nav, result.balance, result.stt, result.tds, result.txn_type,
            result.is_reversal, result.reverses_ref) == (
        Decimal("50.123456"), Decimal("10.0004"), Decimal("1.23"), Decimal("4.56"),
        TransactionType.REVERSAL, True, "original-id",
    )
    with pytest.raises(FrozenInstanceError):
        original.amount = Decimal("0")


def test_amount_rounds_half_up_and_missing_numbers_stay_missing():
    assert normalise_row(row(amount=Decimal("5000.005"))).amount == Decimal("5000.01")
    result = normalise_row(row(amount=None, units=None, nav=None))
    assert (result.amount, result.units, result.nav) == (None, None, None)


def test_existing_transaction_callers_keep_cas_defaults():
    original = row()
    result = NormalizedTransaction(**{name: getattr(original, name) for name in (
        "folio", "amc", "scheme_name", "isin", "amfi", "scheme_type", "txn_date", "txn_type",
        "description", "amount", "units", "nav",
    )})
    assert (result.external_ref, result.route, result.stt, result.tds,
            result.is_reversal, result.reverses_ref) == (None, "cas", None, None, False, None)


def test_mfc_mock_result_has_no_balance_and_from_date_as_statement_start():
    from tests.services.import_.source_layer.mfc_mock import mfc_result

    path = Path(__file__).resolve().parents[3] / "fixtures" / "mfcentral" / "detailed_alpha_oct.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    result = mfc_result(payload)
    assert all(t.balance is None and t.route == "mfcentral" for t in result.transactions)
    assert result.statement_from == date(2026, 4, 1) and result.statement_to == date(2026, 10, 31)
    assert result.file_type == "MFCENTRAL" and result.schemes[0].close_units == Decimal("10.0004")
    txn = result.transactions[0]
    assert (txn.external_ref, txn.amount, txn.units, txn.stamp_duty, txn.stt, txn.tds) == (
        "ALPHA|1001/1|U1", Decimal("500.00"), Decimal("10.000"), Decimal("0.025"),
        Decimal("0"), Decimal("0"),
    )
    raw_scheme = json.loads(result.raw_json)["folios"][0]["schemes"][0]
    assert raw_scheme["close"] == "10.0004" and raw_scheme["transactions"][0]["balance"] is None
    assert result.people[0].folio_keys == [("Alpha Mutual Fund", "1001/1")]
