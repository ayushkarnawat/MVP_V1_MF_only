from datetime import datetime, timedelta, timezone
from decimal import Decimal
from importlib import import_module
from uuid import UUID, uuid4

import pytest
from sqlalchemy import func, select

from app.db.base import Base
from app.models.assets import Asset, AssetCashFlow, AssetOwner
from app.models.enums import Relationship
from app.models.mira import MiraJob, MiraJobStep
from app.models.user import HouseholdMember, User
from app.services.mira.errors import MiraError


@pytest.fixture
def setup(db_session, monkeypatch):
    # A missing engine must fail the tests, rather than hide them at collection.
    engine = import_module('app.services.mira.jobs.engine')
    recipe = import_module('app.services.mira.jobs.recipe')
    db = db_session
    user = User(phone_number='9000000101', created_at=datetime.now(timezone.utc))
    db.add(user)
    db.flush()
    member = HouseholdMember(user_id=user.id, name='Invented Owner', relationship=Relationship.SELF,
                             created_at=datetime.now(timezone.utc))
    db.add(member)
    db.commit()

    class Example:
        kind = 'gold'

        def read(self, ctx, source):
            return {'member_id': str(member.id)}

        def preview(self, ctx, draft):
            count = ctx.db.scalar(select(func.count()).select_from(Asset).where(Asset.user_id == ctx.user.id))
            return recipe.Preview(draft=draft, fingerprint=str(count), person=member.name)

        def do(self, ctx, preview):
            row = Asset(user_id=ctx.user.id, asset_class='gold', subtype='physical', name='Invented Coin',
                        status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                        entry_precision='exact', source='manual')
            ctx.db.add(row)
            ctx.db.flush()
            ctx.db.add(AssetOwner(asset_id=row.id, household_member_id=member.id, share_pct=Decimal('100')))
            ctx.db.flush()
            if preview.draft.get('crash'):
                raise RuntimeError('invented crash')
            return [recipe.StepDone('gold', str(row.id), None)]

        def undo(self, ctx, step):
            from app.services.gold.remove import remove_holding
            remove_holding(ctx.db, user_id=ctx.user.id, holding_id=step.target_id)

    example = Example()
    monkeypatch.setattr(recipe, 'all_recipes', lambda: (example,))
    return db, user, member, engine, recipe, example


def counts(db):
    return {t.name: db.scalar(select(func.count()).select_from(t)) for t in Base.metadata.sorted_tables
            if t.name not in ('mira_jobs', 'mira_job_steps')}


def start(setup):
    db, user, _, engine, recipe, _ = setup
    return engine.start(db, user, recipe.Source(kind='gold'))


def test_nothing_is_saved_before_yes(setup):
    db, _, _, _, _, _ = setup
    before = counts(db)
    job = start(setup)
    assert job.status == 'ready'
    assert counts(db) == before


def test_yes_twice_does_it_once(setup):
    db, user, _, engine, _, _ = setup
    job = start(setup)
    first = engine.confirm(db, user, job.id)
    second = engine.confirm(db, user, job.id)
    assert first == second
    assert first.status == 'done'
    assert db.scalar(select(func.count()).select_from(Asset)) == 1
    assert db.scalar(select(func.count()).select_from(MiraJobStep)) == 1


def test_data_changed_since_preview_gives_a_new_preview(setup):
    db, user, _, engine, _, example = setup
    job = start(setup)
    example.do(engine.context(db, user), example.preview(engine.context(db, user), {}))
    db.commit()
    with pytest.raises(MiraError, match='changed'):
        engine.confirm(db, user, job.id)
    assert engine.get(db, user, job.id).status == 'ready'
    assert db.get(MiraJob, uuid4()) is None
    assert db.scalar(select(func.count()).select_from(Asset)) == 1
    assert engine.confirm(db, user, job.id).status == 'done'


def test_crash_half_way_leaves_nothing(setup, monkeypatch):
    db, user, _, engine, _, example = setup
    original = example.read
    monkeypatch.setattr(example, 'read', lambda ctx, source: {**original(ctx, source), 'crash': True})
    job = start(setup)
    before = counts(db)
    with pytest.raises(RuntimeError, match='invented crash'):
        engine.confirm(db, user, job.id)
    assert counts(db) == before
    assert engine.get(db, user, job.id).status == 'ready'
    assert db.scalar(select(func.count()).select_from(MiraJobStep)) == 0


def test_undo_leaves_the_data_exactly_as_before(setup):
    db, user, _, engine, _, _ = setup
    def dump():
        return {table.name: list(db.execute(select(table)).mappings()) for table in Base.metadata.sorted_tables
                if table.name not in ('mira_jobs', 'mira_job_steps')}
    before = dump()
    job = engine.confirm(db, user, start(setup).id)
    assert engine.undo_job(db, user, job.id).status == 'undone'
    assert dump() == before
    assert engine.undo_job(db, user, job.id).status == 'undone'


def test_undo_blocked_when_a_later_thing_uses_it_names_it(setup):
    db, user, _, engine, _, _ = setup
    job = engine.confirm(db, user, start(setup).id)
    asset = db.scalar(select(Asset))
    db.add(AssetCashFlow(asset_id=asset.id, flow_date=datetime.now().date(), kind='income',
                         item_label='Invented rent', amount=Decimal('10'), source='manual'))
    db.commit()
    result = engine.undo_job(db, user, job.id)
    assert result.status == 'done'
    assert 'Invented rent' in result.toast
    assert db.get(Asset, asset.id) is not None


def test_expired_after_24_hours_and_file_deleted(setup):
    db, user, _, engine, recipe, _ = setup
    job = engine.start(db, user, recipe.Source(kind='gold', files=[recipe.Upload('coin.pdf', b'%PDF-invented')]))
    row = db.get(MiraJob, UUID(job.id))
    assert '%PDF-invented' not in row.preview_encrypted
    row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    with pytest.raises(MiraError, match='expired'):
        engine.confirm(db, user, job.id)
    assert db.get(MiraJob, UUID(job.id)).preview_encrypted is None
    assert engine.get(db, user, job.id).status == 'expired'


def test_job_of_another_user_and_member_not_visible(setup):
    db, user, member, engine, _, _ = setup
    job = start(setup)
    other = User(phone_number='9000000102', created_at=datetime.now(timezone.utc))
    db.add(other)
    db.commit()
    for operation in (engine.get, engine.confirm, engine.undo_job, engine.cancel):
        with pytest.raises(MiraError, match='not_found'):
            operation(db, other, job.id)
    with pytest.raises(MiraError, match='not_found'):
        engine.change(db, user, job.id, {'person': str(uuid4())})
    assert db.get(HouseholdMember, member.id).user_id == user.id


def test_every_recipe_declares_undo():
    recipes = import_module('app.services.mira.jobs.recipe').all_recipes()
    assert all(callable(getattr(r, 'undo', None)) for r in recipes)


def test_no_recipe_named_buy_sell_pay_or_send():
    recipes = import_module('app.services.mira.jobs.recipe').all_recipes()
    assert not {'buy', 'sell', 'pay', 'send'} & {r.kind for r in recipes}


def test_crashed_running_job_recovers_without_saved_steps(setup, monkeypatch):
    db, user, _, engine, _, _ = setup
    job = start(setup)
    row = db.get(MiraJob, UUID(job.id))
    row.status = 'running'
    row.confirmed_at = datetime.now(timezone.utc) - timedelta(minutes=6)
    db.commit()
    seen = []
    monkeypatch.setattr(engine, 'record_degraded', lambda *args: seen.append(args))
    with pytest.raises(MiraError, match='busy'):
        engine.confirm(db, user, job.id)
    assert len(seen) == 0
    assert user.phone_number not in str(seen)


def test_expired_crashed_job_drops_waiting_file(setup, monkeypatch):
    db, user, _, engine, _, _ = setup
    job = start(setup)
    row = db.get(MiraJob, UUID(job.id))
    row.status = 'running'
    row.confirmed_at = datetime.now(timezone.utc) - timedelta(hours=25)
    row.expires_at = datetime.now(timezone.utc) - timedelta(hours=1)
    db.commit()
    monkeypatch.setattr(engine, 'record_degraded', lambda *args: None)
    with pytest.raises(MiraError, match='busy'):
        engine.confirm(db, user, job.id)
    assert db.get(MiraJob, UUID(job.id)).preview_encrypted is not None


def test_waiting_files_are_reaped_without_opening_the_job(setup):
    db, user, _, engine, _, _ = setup
    job = start(setup)
    row = db.get(MiraJob, UUID(job.id))
    row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
    db.commit()
    assert engine.expire_waiting(db) == 1
    db.refresh(row)
    assert row.status == 'expired'
    assert row.preview_encrypted is None and row.source is None


def test_deleted_member_job_does_not_hide_other_jobs(setup):
    db, user, member, engine, _, example = setup
    hidden = start(setup)
    from app.services.mira.jobs import store
    row = db.get(MiraJob, UUID(hidden.id))
    row.member_id = None
    db.commit()
    member.relationship = Relationship.SPOUSE
    db.flush()
    db.delete(member)
    db.commit()
    example.read = lambda ctx, source: {}
    visible = start(setup)
    assert [job.id for job in engine.list_jobs(db, user)] == [visible.id]
    with pytest.raises(MiraError, match='not_found'):
        engine.get(db, user, hidden.id)


def test_expiry_preserves_an_aware_timezone(setup):
    db, user, _, engine, _, _ = setup
    job = start(setup)
    row = db.get(MiraJob, UUID(job.id))
    row.expires_at = datetime.now(timezone.utc).astimezone(timezone(timedelta(hours=-8))) + timedelta(hours=1)
    engine._expire(engine.context(db, user), row)
    assert row.status == 'ready'


def test_undo_already_deleted_asset_is_successful(setup):
    db, user, _, engine, _, _ = setup
    job = engine.confirm(db, user, start(setup).id)
    from app.services.gold.remove import remove_holding
    asset = db.scalar(select(Asset))
    remove_holding(db, user_id=user.id, holding_id=asset.id)
    db.commit()
    assert engine.undo_job(db, user, job.id).status == 'undone'


def test_changed_during_do_saves_a_new_preview(setup, monkeypatch):
    from app.services.mira.schemas import Need
    db, user, _, engine, recipe, example = setup
    job = start(setup)
    def refused(ctx, preview):
        monkeypatch.setattr(example, 'preview', lambda ctx, draft: recipe.Preview(
            draft=draft, fingerprint='new', needs=Need(kind='field', text='Invented missing choice')))
        raise MiraError('changed')
    monkeypatch.setattr(example, 'do', refused)
    with pytest.raises(MiraError, match='changed'):
        engine.confirm(db, user, job.id)
    assert engine.get(db, user, job.id).status == 'needs'


def test_system_asset_rows_do_not_block_undo(setup):
    from app.models.notifications import Notification, NotificationKind
    db, user, _, engine, _, _ = setup
    job = engine.confirm(db, user, start(setup).id)
    asset = db.scalar(select(Asset))
    db.add(NotificationKind(key='asset_value_stale', label='Invented', channels=['in_app'], default_on={},
                            can_turn_off=True, email_mode='never', template_key='invented', sort_order=1))
    db.flush()
    db.add(Notification(account_id=user.id, kind='asset_value_stale', title='Invented', body='Invented',
                        facts={'asset_id': str(asset.id)}, dedupe_key='invented'))
    db.commit()
    assert engine.undo_job(db, user, job.id).status == 'undone'


def test_system_generated_cash_flow_does_not_block_undo(setup):
    db, user, _, engine, _, _ = setup
    job = engine.confirm(db, user, start(setup).id)
    asset = db.scalar(select(Asset))
    db.add(AssetCashFlow(asset_id=asset.id, flow_date=datetime.now().date(), kind='income',
                         amount=Decimal('10'), source='schedule'))
    db.commit()
    assert engine.undo_job(db, user, job.id).status == 'undone'


def test_unlabelled_change_is_named_in_words_not_by_its_table(setup):
    from app.models.assets import AssetValuation
    db, user, _, engine, _, _ = setup
    job = engine.confirm(db, user, start(setup).id)
    asset = db.scalar(select(Asset))
    db.add(AssetValuation(asset_id=asset.id, as_of=datetime.now().date(), value=Decimal('200'), source='self'))
    db.commit()
    result = engine.undo_job(db, user, job.id)
    assert result.status == 'done'
    assert 'a new value' in result.toast and 'asset_valuations' not in result.toast


def test_expire_waiting_honors_an_aware_now(setup):
    db, _, _, engine, _, _ = setup
    job = start(setup)
    row = db.get(MiraJob, UUID(job.id))
    now = datetime.now(timezone.utc)
    row.expires_at = now - timedelta(minutes=1)
    db.commit()
    assert engine.expire_waiting(db, now=now.astimezone(timezone(timedelta(hours=-8)))) == 1
