import json
import importlib.util
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from uuid import uuid4
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy import select
from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.models.tax import MemberTaxProfile, TaxRuleRow
from app.models.user import HouseholdMember, User
from app.services.auth.account_deletion import hard_delete_expired_accounts
from app.services.tax.profiles import delete_for_user, export_for_user, list_profiles, member_tax_profile, save_profile


@pytest.fixture
def seeded(db_session):
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('profile_tax_seed', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.op = Operations(MigrationContext.configure(db_session.connection()))
    module.upgrade()
    db_session.commit()
    return db_session


@pytest.fixture
def family(seeded):
    now = datetime.now(timezone.utc)
    user = User(phone_number='+919000000001', created_at=now)
    other = User(phone_number='+919000000002', created_at=now)
    seeded.add_all([user, other])
    seeded.flush()
    members = [HouseholdMember(user_id=user.id, name=name, is_head=i == 0,
                               created_at=now + timedelta(seconds=i))
               for i, name in enumerate(('Rahul Sharma', 'Priya Sharma', 'Asha Sharma'))]
    outsider = HouseholdMember(user_id=other.id, name='Invented Other', created_at=now)
    seeded.add_all([*members, outsider])
    seeded.commit()
    return user, members, other, outsider


def test_family_list_and_save(seeded, family):
    user, members, _, _ = family
    rows = list_profiles(seeded, user.id)
    assert [(m['name'], m['initial'], m['regime']) for m in rows] == [
        ('Rahul Sharma', 'R', None), ('Priya Sharma', 'P', None), ('Asha Sharma', 'A', None)]
    view = save_profile(seeded, user.id, members[0].id,
                        {'regime': 'new', 'slab_rate': '0.30', 'income_band': 'above_5cr', 'residency': 'nri'})
    assert (view.slab_rate, view.surcharge_rate, view.residency) == (D('.30'), D('.25'), 'nri')
    seeded.expire_all()
    assert member_tax_profile(seeded, members[0].id).slab_rate == D('.30')


def test_slab_fits_regime(seeded, family):
    user, members, _, _ = family
    with pytest.raises(HTTPException) as exc:
        save_profile(seeded, user.id, members[0].id, {'regime': 'old', 'slab_rate': '0.10'})
    assert (exc.value.status_code, exc.value.detail) == (422, 'slab_not_in_regime')
    assert seeded.query(MemberTaxProfile).count() == 0


def test_nullable_partial_updates_and_incompatible_regime(seeded, family):
    user, members, _, _ = family
    mid = members[0].id
    save_profile(seeded, user.id, mid, {'regime': 'new', 'slab_rate': '0.10'})
    with pytest.raises(HTTPException, match='slab_not_in_regime'):
        save_profile(seeded, user.id, mid, {'regime': 'old'})
    view = save_profile(seeded, user.id, mid, {'regime': 'old', 'slab_rate': None})
    assert view.regime == 'old' and view.slab_rate is None
    view = save_profile(seeded, user.id, mid, {'regime': None, 'income_band': None, 'residency': None})
    assert view.model_dump(exclude={'member_id', 'updated_at'}) == {
        'regime': None, 'slab_rate': None, 'income_band': None, 'surcharge_rate': None, 'residency': None}


@pytest.mark.parametrize('data', [{'regime': 'invalid'}, {'income_band': 'unknown'}, {'residency': 'unknown'},
    {'slab_rate': 'NaN'}, {'slab_rate': 'Infinity'}, {'slab_rate': '-0.1'}, {'slab_rate': 0.3},
    {'unexpected': 'value'}])
def test_invalid_inputs_do_not_write(seeded, family, data):
    with pytest.raises(HTTPException) as exc:
        save_profile(seeded, family[0].id, family[1][0].id, data)
    assert exc.value.status_code == 422
    assert seeded.query(MemberTaxProfile).count() == 0


@pytest.mark.parametrize('missing', [False, True])
def test_other_household_or_missing_member_is_404(seeded, family, missing):
    with pytest.raises(HTTPException) as exc:
        save_profile(seeded, family[0].id, uuid4() if missing else family[3].id,
                     {'regime': 'old', 'slab_rate': '0.10'})
    assert exc.value.status_code == 404


def test_choices_and_surcharge_read_dated_rules(seeded, family):
    # Change the stored choices, proving the service does not hard-code them.
    income = seeded.scalar(select(TaxRuleRow).where(TaxRuleRow.tax_class == 'income'))
    income.slab_choices = {'new': ['0.07'], 'old': ['0.05']}
    income.surcharge_bands = {'above_5cr': ['0.21', '0.33']}
    seeded.commit()
    view = save_profile(seeded, family[0].id, family[1][0].id,
                        {'regime': 'new', 'slab_rate': '0.07', 'income_band': 'above_5cr'})
    assert view.surcharge_rate == D('.21')
    assert member_tax_profile(seeded, family[1][0].id, on=date(2026, 12, 1)).slab_rate == D('.07')


def test_delete_and_export(seeded, family):
    user, members, other, outsider = family
    save_profile(seeded, user.id, members[0].id, {'regime': 'old', 'slab_rate': '0.30'})
    save_profile(seeded, other.id, outsider.id, {'regime': 'new', 'slab_rate': '0.20'})
    exported = export_for_user(seeded, user.id)
    assert len(exported) == 1 and exported[0]['member_id'] == str(members[0].id)
    assert 'pan' not in json.dumps(exported).lower()
    delete_for_user(seeded, user.id)
    seeded.commit()
    assert [p.member_id for p in seeded.scalars(select(MemberTaxProfile))] == [outsider.id]


def test_hard_delete_cleans_profiles(seeded, family):
    user, members, _, _ = family
    save_profile(seeded, user.id, members[0].id, {'regime': 'new'})
    user.pending_deletion = True
    user.deletion_scheduled_at = datetime.now(timezone.utc) - timedelta(days=1)
    seeded.commit()
    assert hard_delete_expired_accounts(seeded) == 1
    assert seeded.query(MemberTaxProfile).count() == 0


def test_route_payload_and_decimal_strings_without_transport(seeded, family):
    from app.api.tax_profiles import profiles, put_profile
    from app.services.tax.profiles import TaxProfileInput

    user, members, _, _ = family
    result = put_profile(members[0].id, TaxProfileInput(regime='new', slab_rate='0.30'), user, seeded)
    assert result.model_dump(mode='json')['slab_rate'] == '0.30'
    body = profiles(user, seeded).model_dump(mode='json')
    assert body['members'][0]['slab_rate'] == '0.30'
    assert body['choices']['slabs']['old'] == ['0', '0.05', '0.20', '0.30']
    assert body['choices']['bands'][-1] == ['above_5cr', '0.25', '0.37']
    assert body['rules_version'] == 'v2026.1'


def test_profile_reads_writes_and_route_use_ist_at_year_boundary(seeded, family, monkeypatch):
    from app.services.tax import profiles as service
    from app.api import tax_profiles as routes

    class BoundaryDate(date):
        @classmethod
        def today(cls):
            return date(2027, 3, 31)

    class BoundaryTime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 3, 31, 20, tzinfo=timezone.utc).astimezone(tz)

    monkeypatch.setattr(service, 'date', BoundaryDate)
    monkeypatch.setattr(service, 'datetime', BoundaryTime)
    monkeypatch.setattr(routes, 'date', BoundaryDate, raising=False)
    # Service and API must use the same IST clock, even when the host is in UTC.
    monkeypatch.setattr(routes, 'datetime', BoundaryTime, raising=False)
    seen = []
    original = service._choices

    def choices(db, on):
        seen.append(on)
        return original(db, date(2026, 12, 1))

    monkeypatch.setattr(service, '_choices', choices)
    monkeypatch.setattr(routes, '_choices', choices)
    monkeypatch.setattr(routes, '_row_for', lambda db, cls, on: (seen.append(on) or type('Rule', (), {'version_label': 'test'})()))
    user, members, _, _ = family
    service.save_profile(seeded, user.id, members[0].id, {'regime': 'new', 'income_band': 'above_5cr'})
    service.member_tax_profile(seeded, members[0].id)
    routes.profiles(user, seeded)
    assert seen and set(seen) == {date(2027, 4, 1)}
