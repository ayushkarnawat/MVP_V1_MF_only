from datetime import date
from decimal import Decimal

import pytest

from app.models.tax import TaxRuleRow
from app.models.user import User
from app.services.reports import tax_doc
from app.services.reports.document import TableBlock
from app.services.tax.report import tax_report
from tests.services.tax.conftest import tax_book
from tests.services.tax.test_lots import book

TODAY = date(2026, 11, 25)
NOTE = ('These figures use tax rules version v2026.1. A few inputs are still being confirmed, '
        'so treat them as estimates and check with your tax adviser.')


@pytest.fixture
def document_book(tax_book, monkeypatch):
    monkeypatch.setattr(tax_doc, 'today_ist', lambda: TODAY)
    b = tax_book
    b.position(b.rahul, 'Long Held', date(2024, 1, 1), nav='150.1234')
    b.position(b.rahul, 'Short Held', date(2026, 10, 1), nav='120.5678')
    for rule in b.db.query(TaxRuleRow).all():
        rule.approval_note = 'approved by the CA; PLACEHOLDERS stt_rate stamp_duty_rate elss_lock_in_years surcharge_bands slab_choices surcharge_cap'
    b.db.flush()
    return b


def build(b, sections):
    return tax_doc.build_tax_document(b.db, b.db.get(User, b.rahul.user_id),
        {'tax_year': '2026-27', 'for': str(b.rahul.id), 'sections': sections}, lambda *args: None)


def test_notes_have_no_internal_field_names(document_book):
    text = build(document_book, ['unrealised']).model_dump_json()
    for word in ('stt_rate', 'stamp_duty_rate', 'elss_lock_in_years', 'surcharge_bands',
                 'slab_choices', 'surcharge_cap', 'PLACEHOLDERS', 'approved by the CA'):
        assert word not in text


def test_notes_use_the_approved_sentence_with_version(document_book):
    document = build(document_book, ['unrealised'])
    assert NOTE in [getattr(block, 'text', '') for block in document.parts[-1].blocks]


def test_unrealised_total_row_equals_screen_total(document_book):
    b = document_book
    screen = tax_report(b.db, member_ids=[b.rahul.id], tax_year='2026-27', today=TODAY)
    assert (screen.unrealised_lt, screen.unrealised_st, screen.unrealised) == (
        Decimal('5012.34'), Decimal('2056.78'), Decimal('7069.12'))
    blocks = build(b, ['unrealised']).parts[0].blocks
    index = next(i for i, block in enumerate(blocks) if getattr(block, 'text', '') == 'Unrealised total')
    table = blocks[index + 1]
    assert isinstance(table, TableBlock)
    assert table.rows == [['Long-term', '5012.34'], ['Short-term', '2056.78'], ['Total', '7069.12']]
    assert Decimal(table.rows[-1][1]) == screen.unrealised_lt + screen.unrealised_st


def test_no_total_table_when_unrealised_section_not_selected(document_book):
    assert 'Unrealised total' not in build(document_book, ['summary']).model_dump_json()
