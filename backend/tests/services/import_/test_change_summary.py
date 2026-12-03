from datetime import date, datetime, timezone
from decimal import Decimal
import uuid

import pytest

from app.models.enums import SourceCasType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import NavHistory, Scheme
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.services.import_.change_summary import build_change_summary, portfolio_value
from tests.services.import_.source_layer.builders import make_member, SCHEME_NAME

NOW = datetime(2026, 12, 2, tzinfo=timezone.utc)


@pytest.fixture
def state(db_session):
    member = make_member(db_session)
    scheme = Scheme(name=SCHEME_NAME, amfi_code='900001', amc_name='Alpha Mutual Fund', sebi_category='Equity')
    db_session.add(scheme)
    db_session.flush()
    folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number='12345678')
    db_session.add(folio)
    db_session.flush()
    return member, scheme, folio


def imported(db, state, end=date(2026, 10, 31), kinds=(TransactionType.PURCHASE,), source=SourceCasType.CAMS, folio=None):
    member, scheme, first = state
    folio = folio or first
    rec = Import(household_member_id=member.id, status='confirmed', source_cas_type=source,
        uploaded_at=NOW, confirmed_at=NOW, statement_to_date=end,
        raw_parser_output={'folios': [{'folio': folio.folio_number, 'schemes': [{'amfi': scheme.amfi_code}]}]})
    db.add(rec)
    db.flush()
    for i, kind in enumerate(kinds):
        row = Transaction(folio_id=folio.id, import_id=rec.id, type=kind, date=date(end.year, end.month, i+1),
            amount=Decimal('500'), units=Decimal('10'), nav=Decimal('50'))
        db.add(row)
        db.flush()
        db.add(TransactionImport(transaction_id=row.id, transaction_date=row.date, import_id=rec.id))
    folio.last_seen_as_of, folio.last_seen_source, folio.last_seen_import_id = end, source.value, rec.id
    db.flush()
    return rec


def summary(db, state, rec, before=None):
    return build_change_summary(db, import_id=rec.id, member_id=state[0].id, before_value=before)


@pytest.mark.parametrize('kinds,expected', [
    ([TransactionType.PURCHASE_SIP, TransactionType.PURCHASE], (1, 1, 0, 0, 0)),
    ([TransactionType.PURCHASE_SIP]*3 + [TransactionType.REDEMPTION], (3, 0, 1, 0, 0)),
    ([TransactionType.SWITCH_IN, TransactionType.SWITCH_OUT, TransactionType.MISC], (0, 0, 0, 2, 1)),
])
def test_counts_and_breakdown(db_session, state, kinds, expected):
    result = summary(db_session, state, imported(db_session, state, kinds=kinds))
    assert result.new_transactions == len(kinds)
    assert tuple(result.breakdown.model_dump().values()) == expected
    assert result.new_folios == 1


def test_new_fund_names_and_new_folio_count(db_session, state):
    rec = imported(db_session, state)
    result = summary(db_session, state, rec)
    assert result.new_funds == [SCHEME_NAME] and result.new_folios == 1
    rec = imported(db_session, state, date(2026, 11, 30))
    result = summary(db_session, state, rec)
    assert result.new_funds == [] and result.new_folios == 0


def test_replaces_to_is_previous_coverage_end(db_session, state):
    imported(db_session, state)
    imported(db_session, state, date(2026, 11, 29), kinds=(), source=SourceCasType.MFCENTRAL)
    rec = imported(db_session, state, date(2026, 11, 30))
    assert summary(db_session, state, rec).replaces_to == date(2026, 10, 31)


def test_missing_folio_listed_with_masked_number(db_session, state):
    imported(db_session, state)
    folio = Folio(household_member_id=state[0].id, scheme_id=state[1].id, folio_number='87654321')
    db_session.add(folio)
    db_session.flush()
    rec = imported(db_session, state, date(2026, 11, 30), folio=folio)
    result = summary(db_session, state, rec)
    missing, = result.missing_folios
    assert missing.folio_masked == '••••5678' and missing.fund_name == SCHEME_NAME
    assert missing.last_seen_as_of == date(2026, 10, 31)
    assert '12345678' not in result.model_dump_json()


def test_value_change_none_without_prior_holdings(db_session, state):
    assert portfolio_value(db_session, state[0].id) is None
    rec = imported(db_session, state)
    assert summary(db_session, state, rec).value_change is None


def test_value_change_uses_stored_nav_and_decimal(db_session, state):
    imported(db_session, state)
    db_session.add(NavHistory(scheme_id=state[1].id, date=date(2026, 12, 1), nav=Decimal('55.1234')))
    db_session.flush()
    before = portfolio_value(db_session, state[0].id)
    assert before == Decimal('551.2340')
    rec = imported(db_session, state, date(2026, 11, 30))
    result = summary(db_session, state, rec, before)
    assert result.value_change == Decimal('551.2340')
    assert isinstance(result.model_dump(mode='json')['value_change'], str)


def test_nothing_new_statement_still_has_summary(db_session, state):
    imported(db_session, state)
    rec = imported(db_session, state, date(2026, 11, 30), kinds=())
    result = summary(db_session, state, rec)
    assert result.new_transactions == result.new_folios == 0
    assert result.new_funds == [] and result.statement_to == date(2026, 11, 30)
    assert result.replaces_to == date(2026, 10, 31)


def test_full_redemption_values_remaining_portfolio_at_zero(db_session, state):
    imported(db_session, state)
    db_session.add(NavHistory(scheme_id=state[1].id, date=date(2026, 12, 1), nav=Decimal('50')))
    db_session.flush()
    before = portfolio_value(db_session, state[0].id)
    rec = imported(db_session, state, date(2026, 11, 30), kinds=[TransactionType.REDEMPTION])
    assert summary(db_session, state, rec, before).value_change == Decimal('-500')


def test_summary_carries_no_pan_or_amount_beyond_value_change(db_session, state):
    result = summary(db_session, state, imported(db_session, state))
    assert set(result.model_dump()) == {'member_id', 'member_name', 'statement_to', 'replaces_to',
        'new_transactions', 'breakdown', 'new_funds', 'new_folios', 'value_change', 'missing_folios'}
    assert not any(word in result.model_dump_json() for word in ['pan', 'amount', 'units', 'nav'])


def test_builder_rejects_another_members_import(db_session, state):
    rec = imported(db_session, state)
    with pytest.raises(ValueError):
        build_change_summary(db_session, import_id=rec.id, member_id=uuid.uuid4(), before_value=None)
