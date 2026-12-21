from datetime import timedelta
from decimal import Decimal as D
from uuid import uuid4

import pytest
from sqlalchemy import event

from app.models.reference import SchemeFacts
from app.services.tax.whatif_exit_load import (
    ExitLoadRule, ExitLoadSlabs, exit_load_from_facts, exit_load_for,
    lot_exit_load, exit_load_ends_in,
)
from app.services.tax.whatif import run_whatif
from app.services.tax.whatif_schemas import WhatIfRequest
from tests.services.tax.test_whatif_lots import whatif_book, ON

SINGLE = [{'days_max': 365, 'pct': '1.00'}, {'days_max': None, 'pct': '0.00'}]


def row(slabs=SINGLE, **kwargs):
    return SchemeFacts(exit_load=slabs, extraction_status='extracted', **kwargs)


def test_single_slab_with_nil_marker_is_an_exit_load_rule():
    assert exit_load_from_facts(row(), ON) == ExitLoadRule(D('1.00'), 365)


def test_nil_only_is_none_string():
    assert exit_load_from_facts(row([SINGLE[1]]), ON) == 'none'


def test_zero_pct_bounded_slab_is_none_string():
    assert exit_load_from_facts(row([{'days_max': 30, 'pct': '0'}]), ON) == 'none'


def test_two_slabs_pick_by_holding_days():
    rule = exit_load_from_facts(row([{'days_max': 30, 'pct': '0.50'}, SINGLE[0]]), ON)
    assert isinstance(rule, ExitLoadSlabs)
    for days, expected in [(10, D(650)), (30, D(1300)), (100, D(1300)), (365, D(0))]:
        assert lot_exit_load(rule, ON - timedelta(days=days), ON, D(130000)) == expected


def test_ends_in_uses_last_paying_slab():
    rule = exit_load_from_facts(row([SINGLE[0], {'days_max': 400, 'pct': '0'}]), ON)
    assert exit_load_ends_in(rule, ON - timedelta(days=100), ON) == 265
    assert exit_load_ends_in(rule, ON - timedelta(days=365), ON) is None


def test_unsorted_slabs_are_sorted():
    rule = exit_load_from_facts(row([SINGLE[0], {'days_max': 30, 'pct': '.50'}]), ON)
    assert rule.slabs == (ExitLoadRule(D('.50'), 30), ExitLoadRule(D(1), 365))


INVALID = [[{'days_max': 365, 'pct': pct}] for pct in ['NaN', 'Infinity', '-1', '101', 1.0, 1, True]] + [
    [{'days_max': days, 'pct': '1'}] for days in [0, -5, True, '365']
] + [SINGLE + [SINGLE[0]], [{'days_max': None, 'pct': '1.00'}], ['bad'],
     [{'days_max': 365, 'pct': '1', 'effective': 'bad'}],
     [{'days_max': 365, 'pct': '1', 'effective': None}], {}, [], None]


@pytest.mark.parametrize('slabs', INVALID)
def test_invalid_slabs_return_none_and_setting_still_wins(whatif_book, slabs):
    assert exit_load_from_facts(row(slabs), ON) is None
    b = whatif_book
    b.db.add(row(slabs, scheme_id=b.beacon.id))
    b.db.flush()
    assert exit_load_for(b.db, b.beacon.id, ON) == ExitLoadRule(D(1), 365)


def test_setting_wins_over_facts_when_both_present(whatif_book):
    b = whatif_book
    b.db.add(row([{'days_max': 30, 'pct': '2'}], scheme_id=b.beacon.id))
    b.db.flush()
    assert exit_load_for(b.db, b.beacon.id, ON) == ExitLoadRule(D(1), 365)


def test_facts_used_when_no_setting(whatif_book):
    b = whatif_book
    scheme, _ = b.fund('Example facts fund')
    b.db.add(row(scheme_id=scheme.id))
    b.db.flush()
    assert exit_load_for(b.db, scheme.id, ON) == ExitLoadRule(D(1), 365)


test_exit_load_for_reads_facts_row_alone = test_facts_used_when_no_setting


@pytest.mark.parametrize('kind', ['missing', 'no_source', 'null', 'future'])
def test_unavailable_facts_fall_back_to_setting(whatif_book, kind):
    b = whatif_book
    fact = row(scheme_id=b.beacon.id)
    if kind == 'no_source':
        fact.extraction_status = 'no_source'
    elif kind == 'null':
        fact.exit_load = None
    elif kind == 'future':
        fact.exit_load = [dict(SINGLE[0], effective='2027-01-01')]
    if kind != 'missing':
        b.db.add(fact)
        b.db.flush()
    assert exit_load_from_facts(None if kind == 'missing' else fact, ON) is None
    assert exit_load_for(b.db, b.beacon.id, ON) == ExitLoadRule(D(1), 365)


def test_everything_missing_is_still_none_never_zero(db_session):
    assert exit_load_for(db_session, uuid4(), ON) is None


def held(b, facts=True):
    scheme, folio = b.fund('Example recent holding')
    b.add(folio, '2026-11-10', '1300', '100000')
    if facts:
        b.db.add(row(scheme_id=scheme.id))
        b.db.flush()
    return scheme


def calculate(b, scheme, **kwargs):
    return run_whatif(b.db, WhatIfRequest(member_id=b.member.id, sale_date=ON,
        sells=[dict(scheme_id=scheme.id, by='pct', value='100')], **kwargs))


def test_whatif_reads_scheme_facts_exit_load(whatif_book):
    b = whatif_book
    result = calculate(b, held(b))
    assert result.needs_input == []
    lot = result.lots[0].lots[0]
    assert (lot.load, lot.load_ends_in) == ('1300', 355)
    assert result.costs.rules['exit_load'].startswith('Lot 1: 1%')


def test_unknown_exit_load_still_asks_when_facts_missing(whatif_book):
    b = whatif_book
    scheme = held(b, facts=False)
    result = calculate(b, scheme)
    assert result.needs_input[0].scheme_id == scheme.id
    assert result.withheld.reason == 'exit_load_unknown'


@pytest.mark.parametrize('no_load', [False, True])
def test_request_override_beats_facts(whatif_book, no_load):
    b = whatif_book
    scheme = held(b)
    overrides = {'no_exit_load': [scheme.id]} if no_load else {
        'exit_loads': [dict(scheme_id=scheme.id, pct='2', days=30)]}
    result = calculate(b, scheme, overrides=overrides)
    assert result.lots[0].lots[0].load == ('0' if no_load else '2600')
    assert result.needs_input == []


def test_exit_load_for_does_not_write(whatif_book):
    b = whatif_book
    scheme = held(b)
    calls = []
    def flushed(*args):
        calls.append(True)
    event.listen(b.db, 'before_flush', flushed)
    try:
        exit_load_for(b.db, scheme.id, ON)
        b.db.flush()
        assert not calls and not b.db.new and not b.db.dirty and not b.db.deleted
    finally:
        event.remove(b.db, 'before_flush', flushed)


def test_two_unbounded_markers_are_a_duplicate():
    # Rule 5: a repeated days_max is invalid, and that includes two nil (unbounded) markers.
    fact = row(scheme_id=None)
    fact.exit_load = [dict(SINGLE[0]), {'pct': '0', 'days_max': None}, {'pct': '0', 'days_max': None}]
    assert exit_load_from_facts(fact, ON) is None
