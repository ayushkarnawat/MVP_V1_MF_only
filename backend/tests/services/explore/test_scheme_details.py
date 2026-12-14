import importlib.util
import json
from datetime import date, datetime, timezone
from decimal import Decimal as D
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from fastapi import HTTPException
from sqlalchemy import event

from app.models.reference import Scheme, SchemeFacts
from app.models.enums import SchemePlanType
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.services.explore.scheme_details import scheme_details
from app.services.tax.whatif_exit_load import exit_load_from_facts

NOW = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
ID = UUID('00000000-0000-0000-0000-0000000004a1')
GOLDEN = Path(__file__).resolve().parents[2] / 'golden/explore/scheme_details.json'
SLABS = [{'days_max': 365, 'pct': '1.00', 'effective': '2026-04-01'},
         {'days_max': None, 'pct': '0.00', 'effective': '2026-04-01'}]


@pytest.fixture
def tax_seed(db_session):
    db = db_session
    path = Path(__file__).resolve().parents[3] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('details_seed', path)
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db.connection()))
    seed.upgrade()


@pytest.fixture
def sample(db_session, tax_seed):
    scheme = Scheme(id=ID, name='Example Equity Growth Fund - Direct Plan - Growth',
        amc_name='Example Mutual Fund', sebi_category='Equity Scheme - Large Cap',
        plan_type=SchemePlanType.DIRECT, option_kind='growth', isin='INE0EX000101')
    db_session.add(scheme)
    db_session.flush()
    facts = SchemeFacts(scheme_id=ID, launch_date=date(2013, 1, 2),
        objective='Long-term capital growth from a diversified large-cap portfolio.',
        min_lumpsum=D(5000), min_sip=D(500), exit_load=SLABS, redemption_days=3,
        riskometer='Very High', benchmark_name='Example Large Cap TRI',
        source_url='s3://example-bucket/scheme-docs/example-mutual-fund/sid/2026-11/example-sid.pdf',
        as_of=date(2026, 11, 30), extraction_status='extracted')
    db_session.add(facts)
    db_session.flush()
    db_session.expire_all()
    return scheme, facts


def payload(db):
    return scheme_details(db, ID, on=NOW.date()).model_dump(mode='json')


def test_facts_with_source_and_date(db_session, sample):
    facts = payload(db_session)['facts']
    assert facts['latest_source'] == {'kind': 'sid', 'month': '2026-11'}
    assert facts['facts_as_of'] == '2026-11-30'
    assert facts['exit_load']['value'] == {'slabs': [
        {'days_max': 365, 'pct': '1.00'}, {'days_max': None, 'pct': '0.00'}], 'effective': '2026-04-01'}


def test_tax_text_from_rule_table(db_session, sample):
    tax = payload(db_session)['tax']
    assert (tax['stcg_rate_pct'], tax['ltcg_rate_pct'], tax['rule_version']) == ('20', '12.5', 'v2026.1')
    assert scheme_details(db_session, ID, on=date(2026, 3, 31)).tax.model_dump() == {
        'status': 'unavailable', 'reason': 'no_tax_rule'}
    db_session.add(TaxRuleRow(tax_class='equity_oriented', tax_year='2027-28', version_no=2,
        version_label='example-v2', effective_from=date(2027, 4, 1), long_term_after_months=15,
        stcg_rate=D('.21'), ltcg_rate=D('.13'), status=TaxRuleStatus.ACTIVE))
    db_session.flush()
    later = scheme_details(db_session, ID, on=date(2027, 5, 1)).tax
    assert (later.rule_version, later.stcg_rate_pct, later.long_term_after_months) == ('example-v2', D(21), 15)


def test_slab_taxed_class_has_null_rates(db_session, sample):
    sample[0].sebi_category = 'Debt Scheme - Liquid Fund'
    db_session.flush()
    tax = payload(db_session)['tax']
    assert tax['slab_based'] is True
    assert tax['stcg_rate_pct'] is None and tax['ltcg_rate_pct'] is None


@pytest.mark.parametrize('kind,reason', [('missing', 'no_source'), ('no_source', 'no_source'), ('empty', 'nothing_extracted')])
def test_missing_facts_reason(db_session, sample, kind, reason):
    db_session.delete(sample[1])
    db_session.flush()
    if kind != 'missing':
        db_session.add(SchemeFacts(scheme_id=ID, extraction_status='extracted' if kind == 'empty' else 'no_source'))
        db_session.flush()
    assert payload(db_session)['facts'] == {'status': 'unavailable', 'reason': reason}
    assert payload(db_session)['tax']['status'] == 'ready'


def test_unknown_fact_is_unknown_not_zero(db_session, sample):
    assert payload(db_session)['facts']['lock_in_months'] == {'state': 'unknown', 'value': None}
    sample[1].lock_in_months = 0
    sample[1].objective = ''
    db_session.flush()
    assert payload(db_session)['facts']['lock_in_months'] == {'state': 'known', 'value': 0}
    assert payload(db_session)['facts']['objective'] == {'state': 'unknown', 'value': None}


def test_source_url_never_in_payload(db_session, sample):
    text = scheme_details(db_session, ID, on=NOW.date()).model_dump_json()
    assert 's3://' not in text and 'example-bucket' not in text and 'example-sid.pdf' not in text


def test_unparseable_source_url_gives_null_latest_source(db_session, sample):
    sample[1].source_url = 'https://example.invalid/file.pdf'
    db_session.flush()
    assert payload(db_session)['facts']['latest_source'] is None


@pytest.mark.parametrize('slabs', [SLABS, [{'days_max': 365, 'pct': 'NaN'}],
    [{'days_max': 365, 'pct': '1', 'effective': '2027-01-01'}], [{'days_max': None, 'pct': '0.00'}],
    [{'days_max': 365, 'pct': '1'}, {'days_max': 30, 'pct': '.5'}]])
def test_exit_load_on_page_matches_what_if_reader(db_session, sample, slabs):
    sample[1].exit_load = slabs
    db_session.flush()
    expected = exit_load_from_facts(sample[1], NOW.date()) is not None
    assert (payload(db_session)['facts']['exit_load']['state'] == 'known') == expected


def test_invalid_exit_load_facts_are_unknown(db_session, sample):
    sample[1].exit_load = [{'days_max': True, 'pct': '1'}]
    db_session.flush()
    assert payload(db_session)['facts']['exit_load'] == {'state': 'unknown', 'value': None}


def test_unknown_scheme_404(db_session):
    with pytest.raises(HTTPException) as exc:
        scheme_details(db_session, uuid4(), on=NOW.date())
    assert exc.value.status_code == 404 and exc.value.detail == 'Scheme not found.'


def test_reads_only_no_writes(db_session, sample):
    calls = []
    def flushed(*args):
        calls.append(True)
    event.listen(db_session, 'before_flush', flushed)
    try:
        payload(db_session)
        db_session.flush()
        assert not calls and not db_session.new and not db_session.dirty and not db_session.deleted
    finally:
        event.remove(db_session, 'before_flush', flushed)


def test_golden_payload(db_session, sample):
    assert payload(db_session) == json.loads(GOLDEN.read_text())
