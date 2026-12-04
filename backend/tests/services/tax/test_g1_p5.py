from dataclasses import asdict
from datetime import date, datetime, timezone
from decimal import Decimal as D

import pytest

from app.models.enums import AssetType, DisclosureBatchStatus, ImportStatus, TransactionType as T
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import DisclosureBatch, NavHistory, Scheme, SchemeHolding
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.dashboard.schemas import SegregationBlock
from app.services.fund_classification import look_through_mix
from app.services.segregation import segregation_info
from app.services.tax.classes import TaxClass, tax_class_for
from app.services.tax.lots import build_lots, realised_sales
from app.services.tax.report import tax_report
from tests.services.test_segregation import pocket_book  # noqa: F401


ON = date(2026, 12, 1)
NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


@pytest.mark.parametrize('unmatched', [False, True])
def test_unknown_segregation_split_serializes(pocket_book, unmatched):
    db, _, _, pocket, folios, event, _, _, _ = pocket_book
    if unmatched:
        folios[0].folio_key = 'unmatched-synthetic-folio'
    else:
        db.delete(db.get(NavHistory, (pocket.id, event.date)))
    db.flush()
    info = segregation_info(db, folios[1].id)
    data = {key: value if key in {'date', 'approximate'} or value is None else str(value)
            for key, value in asdict(info).items()}
    result = SegregationBlock(**data).model_dump(mode='json')
    assert result['approximate'] is True
    assert result['main_share_pct'] is None
    assert result['parent_scheme_id'] == (None if unmatched else str(info.parent_scheme_id))
    assert D(result['pocket_cost']) == 0


def disclosure(db, scheme, on, *shares):
    batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=on, amc_name='Invented AMC',
                            status=DisclosureBatchStatus.WRITTEN)
    db.add(batch)
    db.flush()
    db.add_all([SchemeHolding(batch_id=batch.id, instrument_name='Invented Instrument',
                             asset_type=kind, market_value=D('100'), pct_to_nav=D(pct))
                for kind, pct in shares])
    db.flush()


@pytest.mark.parametrize('domestic, international, expected', [
    ('0', '70', TaxClass.HYBRID), ('60', '10', TaxClass.HYBRID),
    ('65', '5', TaxClass.EQUITY_ORIENTED),
])
def test_equity_tax_threshold_uses_domestic_only(db_session, domestic, international, expected):
    db = db_session
    scheme = Scheme(name='Alpha Retirement Fund', amc_name='Invented AMC',
                    sebi_category='Solution Oriented Scheme - Retirement Fund')
    db.add(scheme)
    db.flush()
    disclosure(db, scheme, date(2026, 10, 31),
               (AssetType.EQUITY_DOMESTIC, domestic), (AssetType.EQUITY_INTERNATIONAL, international))
    assert tax_class_for(scheme, ON) is expected
    mix = look_through_mix(db, scheme.id)
    assert mix.equity_pct == D(domestic) + D(international)
    assert mix.equity_domestic_pct == D(domestic)


def test_future_disclosure_does_not_change_historical_class(db_session):
    db = db_session
    scheme = Scheme(name='Alpha FoF', amc_name='Invented AMC', sebi_category='Other Scheme - FoF Domestic')
    db.add(scheme)
    db.flush()
    historical = date(2026, 1, 1)
    assert tax_class_for(scheme, historical) is TaxClass.FOF
    disclosure(db, scheme, date(2026, 10, 31), (AssetType.DEBT, '70'))
    assert tax_class_for(scheme, historical) is TaxClass.FOF
    assert tax_class_for(scheme, date(2026, 10, 31)) is TaxClass.SPECIFIED
    disclosure(db, scheme, historical, (AssetType.EQUITY_DOMESTIC, '65'))
    assert tax_class_for(scheme, historical) is TaxClass.EQUITY_ORIENTED
    assert tax_class_for(scheme, date(2025, 12, 31)) is TaxClass.FOF


@pytest.fixture
def dated_book(db_session):
    db = db_session
    user = User(phone_number='+919000000691', created_at=NOW)
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Invented Investor', created_at=NOW)
    db.add(member)
    db.flush()
    imported = Import(household_member_id=member.id, status=ImportStatus.CONFIRMED, uploaded_at=NOW)
    db.add(imported)
    # Keep the released rule storage: both debt purchase windows use specified.
    for cls, bought_from, bought_before, months, rate in [
        ('specified', None, date(2023, 4, 1), 24, D('.125')),
        ('specified', date(2023, 4, 1), None, None, None),
        ('equity_oriented', None, None, 12, D('.125')),
    ]:
        db.add(TaxRuleRow(tax_class=cls, tax_year='2026-27', version_no=1,
            version_label='g1-test', effective_from=date(2026, 4, 1),
            bought_from=bought_from, bought_before=bought_before,
            long_term_after_months=months, ltcg_rate=rate,
            status=TaxRuleStatus.ACTIVE, created_at=NOW))
    db.flush()

    def position(category, *purchases):
        scheme = Scheme(name='Alpha Fund', amc_name='Invented AMC', sebi_category=category)
        db.add(scheme)
        db.flush()
        folio = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number='G1-SYNTHETIC')
        db.add(folio)
        db.flush()
        for day in purchases:
            db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=T.PURCHASE,
                date=day, units=D('100'), nav=D('10'), amount=D('1000')))
        db.flush()
        return folio, imported

    return db, member, position


@pytest.mark.parametrize('category, bought, expected, term', [
    ('Debt Scheme - Liquid Fund', date(2023, 3, 31), TaxClass.OTHER_DEBT, 'long'),
    ('Debt Scheme - Liquid Fund', date(2023, 4, 1), TaxClass.SPECIFIED, 'short'),
    ('Equity Scheme - Flexi Cap Fund', date(2023, 3, 31), TaxClass.EQUITY_ORIENTED, 'long'),
])
def test_build_lots_applies_purchase_date_class(dated_book, category, bought, expected, term):
    db, member, position = dated_book
    position(category, bought)
    [lot] = build_lots(db, member_id=member.id, as_of=ON)
    assert lot.tax_class is expected
    assert lot.term == term and lot.rule_available
    assert lot.rule_version == 'g1-test' and lot.cost == D('1000')


@pytest.mark.parametrize('category, expected', [
    ('Debt Scheme - Liquid Fund', [TaxClass.OTHER_DEBT, TaxClass.SPECIFIED]),
    ('Equity Scheme - Flexi Cap Fund', [TaxClass.EQUITY_ORIENTED, TaxClass.EQUITY_ORIENTED]),
])
def test_realised_parts_apply_purchase_date_class(dated_book, category, expected):
    db, member, position = dated_book
    folio, imported = position(category, date(2023, 3, 31), date(2023, 4, 1))
    db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=T.REDEMPTION,
        date=ON, units=D('200'), nav=D('15'), amount=D('3000')))
    db.flush()
    [sale] = realised_sales(db, member_ids=[member.id], from_date=ON, to_date=ON)
    assert [part.tax_class for part in sale.parts] == expected
    assert [part.rule_available for part in sale.parts] == [True, True]
    assert [part.gain for part in sale.parts] == [D('500'), D('500')]
    assert [part.term for part in sale.parts] == (['long', 'short']
        if expected[0] is TaxClass.OTHER_DEBT else ['long', 'long'])


def test_tax_report_preserves_realised_purchase_date_classes(dated_book):
    db, member, position = dated_book
    folio, imported = position('Debt Scheme - Liquid Fund', date(2023, 3, 31), date(2023, 4, 1))
    db.add(Transaction(folio_id=folio.id, import_id=imported.id, type=T.REDEMPTION,
        date=ON, units=D('200'), nav=D('15'), amount=D('3000')))
    db.flush()
    result = tax_report(db, member_ids=[member.id], tax_year='2026-27', today=ON)
    assert [line.tax_class for line in result.parts[0].realised] == [TaxClass.OTHER_DEBT, TaxClass.SPECIFIED]
    assert result.realised_lt == D('500') and result.realised_st == D('500')
