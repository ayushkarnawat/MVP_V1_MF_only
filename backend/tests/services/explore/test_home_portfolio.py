import json
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest
from fastapi import HTTPException

from app.models.analytics import AnalyticsSection, AnalyticsRecomputeStatus
from app.models.enums import ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User

NOW = datetime(2026, 12, 7, 6, tzinfo=timezone.utc)
VALUES = [('Flexi Cap Fund', '30'), ('Large Cap Fund', '20'), ('ELSS', '15'),
          ('Index Fund', '12'), ('Hybrid', '10'), ('Gold', '8'), ('Small Cap Fund', '5')]


def golden():
    return json.loads((Path(__file__).parents[2] / 'golden/explore/home_portfolio.json').read_text())


@pytest.fixture
def portfolio_data(db_session):
    db = db_session
    user = User(phone_number='synthetic-home-portfolio', created_at=NOW)
    db.add(user)
    db.flush()
    members = [HouseholdMember(user_id=user.id, name=name, created_at=NOW)
               for name in ['Example Asha', 'Example Bela']]
    db.add_all(members)
    db.flush()
    imp = Import(household_member_id=members[0].id, status=ImportStatus.CONFIRMED, uploaded_at=NOW)
    db.add(imp)
    db.flush()
    for i, (label, _) in enumerate(VALUES):
        scheme = Scheme(id=UUID(int=i+1), name=f'Example {label}', amc_name='Example AMC', sebi_category=label)
        db.add(scheme)
        db.flush()
        folio = Folio(household_member_id=members[i % 2].id, scheme_id=scheme.id, folio_number=f'SYN-{i}')
        db.add(folio)
        db.flush()
        db.add(Transaction(folio_id=folio.id, import_id=imp.id, date=NOW.date(), type=TransactionType.PURCHASE,
                           units=Decimal('1'), amount=Decimal('10'), nav=Decimal('10')))
    for i, category in enumerate(['Mid Cap Fund', 'Mid Cap Fund', 'Multi Cap Fund', 'Corporate Bond Fund',
                                  'Liquid Fund', 'Overnight Fund', '', '   ']):
        db.add(Scheme(name=f'Example Missing {i}', amc_name='Example AMC', sebi_category=category))
    for name, active in [('Example Institutional', True), ('Example Closed', False)]:
        db.add(Scheme(name=name, amc_name='Example AMC', sebi_category='Excluded', is_active=active))
    for key, member_id, values, ids in [('combined', None, VALUES, range(1, 8)),
                                      (str(members[0].id), members[0].id, [VALUES[0]], [1])]:
        body = {'by_category': [{'label': label, 'current_value': value, 'percentage': '0'} for label, value in values],
                'by_amc': [], 'total_value': str(sum(Decimal(v) for _, v in values))}
        ter = {'funds': [{'scheme_id': str(UUID(int=i))} for i in ids]}
        for section, payload in [('allocation', body), ('ter', ter)]:
            db.add(AnalyticsSection(user_id=user.id, scope_key=key, section=section, household_member_id=member_id,
                                    payload={section: payload} if key == 'combined' else payload, computed_at=NOW))
    db.flush()
    return db, user, members


def result(data, scope='family'):
    from app.services.explore.home_portfolio import home_portfolio
    db, user, _ = data
    return home_portfolio(db, user.id, scope, now=NOW).model_dump(mode='json')


def test_home_portfolio_ready_golden(portfolio_data):
    assert result(portfolio_data) == golden()['ready']


def test_home_portfolio_no_portfolio(portfolio_data):
    db = portfolio_data[0]
    db.query(Transaction).delete()
    db.flush()
    assert result(portfolio_data) == golden()['no_portfolio']


def test_home_portfolio_not_ready_when_section_missing(portfolio_data):
    db = portfolio_data[0]
    db.query(AnalyticsSection).filter_by(section='allocation').delete()
    db.flush()
    assert result(portfolio_data) == golden()['not_ready']


def test_home_portfolio_member_scope_vs_family(portfolio_data):
    member = portfolio_data[2][0]
    scoped = result(portfolio_data, str(member.id).upper())
    assert scoped['scope_label'] == member.name
    assert scoped['funds_held'] == 1 and scoped['categories'] == 1
    assert scoped['allocation'] == [{'label': 'Flexi Cap Fund', 'share_pct': '100.00'}]
    assert result(portfolio_data)['funds_held'] == 7
    assert result(portfolio_data, 'combined') == result(portfolio_data)


def test_home_portfolio_never_recomputes(portfolio_data, monkeypatch):
    from app.services.analytics import allocation, recompute
    from app.services.dashboard import holdings
    def forbidden(*args, **kwargs):
        pytest.fail('GET recomputed or wrote')
    monkeypatch.setattr(allocation, 'compute_category_allocation', forbidden)
    monkeypatch.setattr(holdings, 'compute_holdings', forbidden)
    monkeypatch.setattr(recompute, 'recompute_household_analytics', forbidden)
    monkeypatch.setattr(recompute, 'try_claim_recompute', forbidden)
    db = portfolio_data[0]
    monkeypatch.setattr(db, 'commit', forbidden)
    monkeypatch.setattr(db, 'flush', forbidden)
    assert result(portfolio_data) == golden()['ready']
    assert not db.new and not db.dirty and not db.deleted


def test_home_portfolio_shares_sum_to_100(portfolio_data):
    db, user, _ = portfolio_data
    row = db.get(AnalyticsSection, (user.id, 'combined', 'allocation'))
    for values in [['1'] * 7, ['0.00001'] + ['100000'] * 6, ['1', '1', '1']]:
        row.payload = {'allocation': {'by_category': [
            {'label': label, 'current_value': value, 'percentage': '0'}
            for (label, _), value in zip(VALUES, values)], 'by_amc': [], 'total_value': '0'}}
        db.flush()
        shares = [Decimal(item['share_pct']) for item in result(portfolio_data)['allocation']]
        assert sum(shares) == Decimal('100.00') and min(shares) >= 0


def test_home_portfolio_other_user_not_visible(portfolio_data):
    db, _, members = portfolio_data
    other = User(phone_number='synthetic-other-home', created_at=NOW)
    db.add(other)
    db.flush()
    from app.services.explore.home_portfolio import home_portfolio
    with pytest.raises(HTTPException) as error:
        home_portfolio(db, other.id, str(members[0].id), now=NOW)
    assert error.value.status_code == 404
    assert home_portfolio(db, other.id, 'family', now=NOW).status == 'no_portfolio'
    assert result(portfolio_data)['funds_held'] == 7


@pytest.mark.parametrize('section', ['allocation', 'ter'])
def test_home_portfolio_missing_or_failed_stored_inputs(portfolio_data, section):
    db, user, _ = portfolio_data
    row = db.get(AnalyticsSection, (user.id, 'combined', section))
    row.failed_at = NOW
    db.flush()
    assert result(portfolio_data) == golden()['not_ready']
    db.delete(row)
    db.flush()
    assert result(portfolio_data) == golden()['not_ready']


def test_home_portfolio_building(portfolio_data):
    db, user, _ = portfolio_data
    db.add(AnalyticsRecomputeStatus(user_id=user.id, started_at=NOW))
    db.flush()
    assert result(portfolio_data) == golden()['not_ready']


def test_home_portfolio_largest_other_is_not_the_folded_other(portfolio_data):
    db, user, _ = portfolio_data
    row = db.get(AnalyticsSection, (user.id, 'combined', 'allocation'))
    body = row.payload['allocation']
    row.payload = {'allocation': {**body, 'by_category': [
        {**bucket, 'label': 'Other' if i == 0 else bucket['label']}
        for i, bucket in enumerate(body['by_category'])]}}
    db.flush()
    ready = result(portfolio_data)
    assert ready['largest_category'] == {'label': 'Other', 'share_pct': '30.00'}
    assert next(row for row in ready['allocation'] if row['label'] == 'Other')['share_pct'] == '43.00'


def test_home_portfolio_waits_for_sections_after_latest_import(portfolio_data):
    from datetime import timedelta
    db = portfolio_data[0]
    imp = db.query(Import).one()
    imp.confirmed_at = NOW + timedelta(seconds=1)
    db.flush()
    assert result(portfolio_data) == golden()['not_ready']


def test_home_portfolio_invalid_stored_values_are_not_ready(portfolio_data):
    db, user, _ = portfolio_data
    row = db.get(AnalyticsSection, (user.id, 'combined', 'allocation'))
    for value in ['NaN', 'Infinity', '-1', 'missing', '0']:
        row.payload = {'allocation': {'by_category': [{'label': 'Example', 'current_value': value, 'percentage': '0'}],
                                      'by_amc': [], 'total_value': '0'}}
        db.flush()
        assert result(portfolio_data) == golden()['not_ready']
