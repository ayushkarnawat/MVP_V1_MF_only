import importlib
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import event

from app.config import settings
from app.models.admin import AdminUser
from app.models.degraded import DegradedPart
from app.models.enums import DisclosureBatchStatus
from app.models.pipelines import PipelineIntake
from app.models.reference import DisclosureBatch, Scheme, SchemeFundManager
from app.schemas.pipelines import DueList
from app.services.analytics import fund_manager_resolvers as fr
from app.services.analytics import portfolio_disclosure_resolvers as hr
from tests.services.explore.test_held import households

PERIOD = date(2026, 12, 31)
PREVIOUS = date(2026, 11, 30)
TODAY = date(2027, 1, 10)
STAMP = datetime(2027, 1, 10, 8, tzinfo=timezone.utc)
HSBC, BANDHAN, ITI, SBI = [f'{name} Mutual Fund' for name in ('HSBC', 'Bandhan', 'ITI', 'SBI')]
REAL_BANDHAN = hr.AMC_DISCLOSURE_RESOLVERS[BANDHAN]


def service():
    return importlib.import_module('app.services.intake.due')


@pytest.fixture
def ctx(db_session, monkeypatch):
    # Load the hints' real registries before replacing this test's source registries.
    importlib.import_module('app.services.intake.hints')
    monkeypatch.setattr(hr, 'AMC_DISCLOSURE_RESOLVERS', {
        name: hr.DisclosureResolverEntry(hr.DisclosureResolverKind.MANUAL if name != SBI
                                        else hr.DisclosureResolverKind.STATIC_REGEX)
        for name in (HSBC, BANDHAN, ITI, SBI)
    })
    monkeypatch.setattr(fr, 'AMC_RESOLVERS', {})
    admin = AdminUser(id=uuid4(), name='Data operator', email='operator@example.test', role='ops')
    db_session.add(admin)
    db_session.flush()
    return db_session, admin


def scheme(ctx, house=HSBC, active=True):
    row = Scheme(name='Synthetic Fund', amc_name=house, sebi_category='Equity', is_active=active)
    ctx[0].add(row)
    ctx[0].flush()
    return row


def intake(ctx, house=HSBC, period=PERIOD, status='open', **kwargs):
    row = PipelineIntake(kind='holdings', amc_name=house, period=period, source='admin_drop',
                         created_by=ctx[1].id, status=status, **kwargs)
    ctx[0].add(row)
    ctx[0].flush()
    return row


def batch(ctx, fund, period=PERIOD, status=DisclosureBatchStatus.WRITTEN, **kwargs):
    row = DisclosureBatch(scheme_id=fund.id, amc_name=fund.amc_name, as_of_date=period,
                          status=status, **kwargs)
    ctx[0].add(row)
    ctx[0].flush()
    return row


def alert(ctx, house=SBI, age=0, kind='refused', feature='AMC holdings'):
    ctx[0].add(DegradedPart(feature=feature, kind=kind, scope_key=house,
                            last_seen=STAMP - timedelta(days=age)))
    ctx[0].flush()


def file(label, result='ok'):
    return dict(name=label + '.xlsx', sha256='a' * 64, size=1, page_url=None,
                received_at=STAMP.isoformat(), device_id=None, label=label, date_found=None,
                date_from=None, result=result, reason=None, other_house=None, key='private')


def listing(ctx, today=TODAY, period=PERIOD):
    return service().due_list(ctx[0], period, today)


def test_by_hand_houses_are_always_listed(ctx, monkeypatch):
    scheme(ctx)
    scheme(ctx, BANDHAN, active=False)
    monkeypatch.setattr(fr, 'AMC_RESOLVERS', {
        HSBC: fr.ResolverEntry(fr.ResolverKind.MANUAL, 'HSBC', layout='hsbc'),
        ITI: fr.ResolverEntry(fr.ResolverKind.MANUAL, 'ITI'),
    })
    scheme(ctx, ITI)
    assert [(i.amc_name, i.kind) for i in listing(ctx).items] == [
        (HSBC, 'holdings'), (HSBC, 'factsheet'), (ITI, 'holdings')]


def test_due_status_is_unchanged_when_stopped_check_is_opened(ctx):
    scheme(ctx)
    row = intake(ctx, status='checking')
    before = listing(ctx).items[0]
    opened = service().to_contract(ctx[0], row)
    assert (opened.status, opened.error) == ('open', 'check_stopped')
    after = listing(ctx).items[0]
    assert (before.status, before.intake_id) == (after.status, after.intake_id) == ('late', row.id)


def test_automatic_house_appears_only_when_late_or_failed(ctx):
    scheme(ctx, SBI)
    assert listing(ctx).items == []
    alert(ctx)
    item = listing(ctx).items[0]
    assert (item.status, item.failure, item.by_hand) == ('auto_failed', 'refused', False)


def test_order_open_first_then_most_held_then_name(ctx, households):
    _, funds = households
    funds[0].amc_name, funds[1].amc_name = HSBC, BANDHAN
    batch(ctx, scheme(ctx, ITI))
    items = listing(ctx).items
    assert [i.short_name for i in items] == ['HSBC', 'Bandhan', 'ITI']
    assert [i.held_by_users for i in items] == [6, 0, 0]


@pytest.mark.parametrize('state,day,want,problems', [
    ('empty', 9, 'due', 0), ('empty', 10, 'late', 0),
    ('alert', 10, 'auto_failed', 0), ('needs_look', 10, 'needs_look', 3),
    ('weights', 10, 'needs_look', 1), ('written', 10, 'saved', 0),
    ('partial', 10, 'needs_look', 2), ('open', 10, 'late', 0),
    ('checking', 9, 'due', 0), ('ready', 10, 'late', 0),
    ('adding', 10, 'saved', 0), ('adding_bad', 10, 'needs_look', 1),
])
def test_status_table(ctx, state, day, want, problems):
    house = SBI if state == 'alert' else HSBC
    fund = scheme(ctx, house)
    active = None
    if state == 'alert':
        alert(ctx)
    if state in {'needs_look', 'weights', 'open', 'checking', 'ready', 'adding', 'adding_bad'}:
        status = 'needs_look' if state in {'needs_look', 'weights', 'adding_bad'} else state
        active = intake(ctx, status='open' if status == 'adding' else status,
                        files=[file('Bad', 'wrong_month'), file('Other', 'unreadable')]
                        if state == 'needs_look' else [])
        active.result = {'weight_failures': [{}]} if status == 'needs_look' else None
    if state in {'written', 'partial', 'adding', 'adding_bad'}:
        batch(ctx, fund, written_at=STAMP)
    if state == 'partial':
        for _ in range(2):
            batch(ctx, scheme(ctx), status=DisclosureBatchStatus.FAILED)
    item = listing(ctx, today=date(2027, 1, day)).items[0]
    assert (item.status, item.problem_count) == (want, problems)
    assert item.intake_id == (active.id if active else None)


def test_factsheet_for_december_is_found_under_1_january(ctx, monkeypatch):
    fund = scheme(ctx)
    monkeypatch.setattr(fr, 'AMC_RESOLVERS', {
        HSBC: fr.ResolverEntry(fr.ResolverKind.MANUAL, 'HSBC', layout='hsbc')})
    ctx[0].add(SchemeFundManager(scheme_id=fund.id, manager_name='Synthetic manager',
                               reference_period=date(2027, 1, 1), match_method='MANUAL'))
    ctx[0].flush()
    item = next(i for i in listing(ctx).items if i.kind == 'factsheet')
    assert item.newest_period.isoformat() == '2026-12-31'
    assert (item.status, item.saved_at, item.last_month_files) == ('saved', None, [])


def test_last_month_files_come_from_intakes_then_from_batches(ctx):
    fund = scheme(ctx)
    batch(ctx, fund, period=PREVIOUS,
          source_url='https://example.test/Fund%20November%202026.xlsx?download=1', written_at=STAMP)
    item = listing(ctx).items[0]
    assert (item.last_month_files, item.saved_at, item.newest_period) == (['Fund'], STAMP, PREVIOUS)
    intake(ctx, period=PREVIOUS, status='saved', saved_at=STAMP - timedelta(hours=1),
           files=[file('Old')])
    intake(ctx, period=PREVIOUS, status='saved', saved_at=STAMP,
           files=[file('Second'), file('First'), file('Second')])
    assert listing(ctx).items[0].last_month_files == ['Second', 'First']


def test_batch_labels_sorted_after_url_decoding(ctx):
    batch(ctx, scheme(ctx), period=PREVIOUS,
          source_url='https://example.test/%5A%20November%202026.xlsx?download=1')
    batch(ctx, scheme(ctx), period=PREVIOUS,
          source_url='https://example.test/A%20November%202026.xlsx')
    assert listing(ctx).items[0].last_month_files == ['A', 'Z']


def test_by_hand_file_names_keep_special_characters(ctx):
    batch(ctx, scheme(ctx), period=PREVIOUS, source_url='manual:Fund #2 50% November 2026.xlsx')
    batch(ctx, scheme(ctx), period=PREVIOUS, source_url='manual:Fund #2 50% November 2026.xlsx')
    assert listing(ctx).items[0].last_month_files == ['Fund #2 50%']


def test_counts_match_the_items(ctx):
    batch(ctx, scheme(ctx))
    scheme(ctx, BANDHAN)
    scheme(ctx, ITI)
    intake(ctx, ITI, status='needs_look')
    d = listing(ctx)
    assert (d.done, d.needs_look, d.to_do, d.total) == (1, 1, 1, 3)
    assert d.done + d.needs_look + d.to_do == d.total


def test_alert_older_than_three_days_lists_nothing(ctx):
    scheme(ctx, SBI)
    alert(ctx, age=4)
    assert listing(ctx).items == []


def test_older_period_ignores_alerts(ctx):
    scheme(ctx, SBI)
    alert(ctx)
    assert listing(ctx, period=PREVIOUS).items == []


def test_due_list_json_validates(ctx, monkeypatch):
    scheme(ctx)
    d = listing(ctx)
    assert DueList.model_validate_json(d.model_dump_json()) == d
    assert (d.environment, d.auto_save) == ('staging', False)
    monkeypatch.setattr(settings, 'environment', 'production')
    monkeypatch.setattr(settings, 'intake_auto_save', True)
    assert (listing(ctx).environment, listing(ctx).auto_save) == ('production', True)


def test_automatic_intakes_and_manual_alerts(ctx):
    scheme(ctx, SBI)
    row = intake(ctx, SBI, status='cancelled')
    assert listing(ctx).items == []
    row.status = 'removed'
    assert listing(ctx).items[0].intake_id is None
    scheme(ctx)
    alert(ctx, HSBC, kind='due_by_hand')
    assert next(i for i in listing(ctx).items if i.amc_name == HSBC).failure is None


def test_history_and_to_contract(ctx):
    scheme(ctx)
    intake(ctx, period=PREVIOUS, status='saved', saved_at=STAMP,
           files=[file('One'), file('Two')])
    older = intake(ctx, status='removed', saved_at=STAMP - timedelta(hours=1),
                   saved_by=ctx[1].id, removed_at=STAMP, removed_reason='wrong month')
    newer = intake(ctx, status='saved', saved_at=STAMP, saved_by=ctx[1].id,
                   files=[file('one')], result={
                       'checked_at': STAMP.isoformat(), 'matched': 5, 'last_month_matched': None,
                       'date_found': None, 'date_from': None, 'weight_failures': [], 'sheets': [],
                       'unmatched': [], 'can_auto_save': False, 'blockers': [],
                   })
    intake(ctx)
    rows = service().history(ctx[0], PERIOD)
    assert [r.id for r in rows] == [newer.id, older.id]
    assert rows[0].expected_labels == ['One', 'Two']
    assert rows[0].missing_labels == ['Two']
    assert (rows[0].created_by_name, rows[0].saved_by_name) == ('Data operator', 'Data operator')
    assert (rows[0].waiting, rows[0].error, rows[0].saved_count) == (False, None, 5)
    assert rows[0].files[0].name == 'one.xlsx'
    assert rows[1].removed_reason == 'wrong month'
    assert service().to_contract(ctx[0], newer, due_labels=['one', 'Three']).missing_labels == ['Three']
    ctx[1].name = ''
    assert service().to_contract(ctx[0], newer).saved_by_name == 'operator@example.test'


def test_default_period():
    assert service().default_period(date(2027, 1, 1)) == PERIOD
    assert service().default_period(date(2024, 3, 20)) == date(2024, 2, 29)


def test_statement_count(ctx, monkeypatch):
    engine = ctx[0].get_bind()
    statements = []
    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    event.listen(engine, 'before_cursor_execute', record)
    try:
        counts = []
        for size in (2, 20):
            names = [f'Synthetic {n} Mutual Fund' for n in range(size)]
            monkeypatch.setattr(hr, 'AMC_DISCLOSURE_RESOLVERS', {
                name: hr.DisclosureResolverEntry(hr.DisclosureResolverKind.MANUAL) for name in names})
            for name in names[0 if size == 2 else 2:]:
                scheme(ctx, name)
                intake(ctx, name, period=PREVIOUS, status='saved', files=[file('Fund')], saved_at=STAMP)
                intake(ctx, name, status='saved', saved_at=STAMP)
            ctx[0].flush()
            statements.clear()
            assert len(listing(ctx).items) == size
            due_count = len(statements)
            statements.clear()
            assert len(service().history(ctx[0], PERIOD)) == size
            counts.append((due_count, len(statements)))
        assert counts[0] == counts[1]
        assert counts[1][0] <= 7 and counts[1][1] <= 4
    finally:
        event.remove(engine, 'before_cursor_execute', record)


@pytest.mark.parametrize('files_now,want', [(1, 'late'), (4, 'saved')])
def test_bandhan_is_not_done_with_only_its_automatic_debt_file(ctx, files_now, want):
    house = 'Bandhan Mutual Fund'
    hr.AMC_DISCLOSURE_RESOLVERS[house] = REAL_BANDHAN  # the fixture's own copy of the list
    funds = [scheme(ctx, house) for _ in range(5)]
    for number, fund in enumerate(funds):
        batch(ctx, fund, period=date(2026, 11, 30), source_url=f'manual:nov-{number}.xlsx')
    for number, fund in enumerate(funds[:files_now]):
        batch(ctx, fund, source_url=f'manual:dec-{number}.xlsx')
    item = next(i for i in listing(ctx).items if i.amc_name == house and i.kind == 'holdings')
    assert item.status == want
