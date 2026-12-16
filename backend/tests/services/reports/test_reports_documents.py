from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.models.enums import Relationship, TransactionType
from app.models.user import User
from app.services.journal.notes import NoteChanges, create_note, update_note
from app.services.reports import journal_doc, tax_doc
from app.services.reports.document import TableBlock
from app.services.reports.registry import report_kind
from tests.services.tax.conftest import tax_book, rahul_x1
from tests.services.tax.test_lots import book

TODAY = date(2026, 11, 25)


@pytest.fixture(autouse=True)
def today(monkeypatch):
    monkeypatch.setattr(tax_doc, 'today_ist', lambda: TODAY)
    monkeypatch.setattr(journal_doc, 'today_ist', lambda: TODAY)


def tax_document(b, scope='family', **options):
    user = b.db.get(User, b.rahul.user_id)
    params = tax_doc.tax_params(b.db, user, {'tax_year': '2026-27', 'for': scope, **options})
    return tax_doc.build_tax_document(b.db, user, params, lambda *args: None)


def test_tax_doc_family_parts(tax_book, rahul_x1):
    b = tax_book
    b.rahul.name, b.rahul.relationship = 'Rahul Sharma', Relationship.SELF
    priya = b.member('Priya')
    asha = b.member('Asha')
    asha.created_at = priya.created_at+timedelta(seconds=1)
    b.position(asha, 'Delta Short Duration', date(2025, 1, 1), date(2026, 10, 2),
               units='310.220', opening=True, category='Debt Scheme - Short Duration')
    document = tax_document(b)
    assert [p.heading for p in document.parts] == ['Rahul Sharma', 'Priya', 'Asha', 'Rule table and disclaimer']
    assert document.title == 'Capital Gains & Tax Report'
    assert document.file_name == 'Capital-Gains-Tax_Sharma-family_FY2026-27.pdf'
    assert document.rule_version == 'v2026.1' and '3 members' in document.chips
    assert 'v2026.1' in document.parts[-1].model_dump_json()


def test_tax_doc_unknown_chip(tax_book):
    b = tax_book
    asha = b.member('Asha')
    b.position(asha, 'Delta Short Duration', date(2025, 1, 1), date(2026, 10, 2),
               units='310.220', opening=True, category='Debt Scheme - Short Duration')
    document = tax_document(b, str(asha.id))
    assert '1 lot with unknown date, listed separately' in document.chips
    assert document.file_name == 'Capital-Gains-Tax_Asha_FY2026-27.pdf'
    assert 'Delta Short Duration' in document.model_dump_json()


def test_tax_document_keeps_approved_incomplete_tax_explanations(tax_book):
    b = tax_book
    b.position(b.rahul, 'Supported', date(2026, 1, 1), date(2026, 9, 1))
    assert 'Surcharge is not included.' in tax_document(b).model_dump_json()
    b.position(b.rahul, 'Pending CA', date(2024, 1, 1), date(2026, 9, 1),
               category='Other Scheme - Index Funds')
    assert "We can't work out tax for this fund yet." in tax_document(b).model_dump_json()


def test_tax_document_withholds_incomplete_summary(tax_book):
    from app.services.reports.document import KvBlock
    b = tax_book
    b.position(b.rahul, 'Supported', date(2026, 1, 1), date(2026, 9, 1))
    b.position(b.rahul, 'Pending CA', date(2024, 1, 1), date(2026, 9, 1),
               category='Other Scheme - Index Funds')
    doc = tax_document(b)
    summary = next(block for block in doc.parts[0].blocks if isinstance(block, KvBlock))
    # Tax D4: the supported sale still totals; the summary is marked partial and the
    # fund without a rule is listed under "Not included".
    assert dict(summary.items)['Realised short-term'] == '3000.00'
    assert dict(summary.items)['Realised long-term'] == '0.00'
    text = doc.model_dump_json()
    assert "Partial totals: the sales and holdings listed under 'Not included'" in text
    left_out = next(block for block in doc.parts[0].blocks
                    if isinstance(block, TableBlock) and block.columns[:3] == ['Fund', 'Sold or held', 'Why'])
    assert left_out.rows == [['Pending CA', 'Sold', "We can't work out tax for this fund yet.", '100.000', '13000.00']]
    assert 'Partial totals' in doc.chips


def test_tax_doc_missing_slab_has_reason_and_no_complete_tax_figure(tax_book):
    from app.services.reports.document import KvBlock
    b = tax_book
    b.position(b.rahul, 'Debt', date(2024, 1, 1), date(2026, 6, 1), category='Debt Scheme - Gilt Fund')
    doc = tax_document(b)
    summary = next(block for block in doc.parts[0].blocks if isinstance(block, KvBlock))
    assert dict(summary.items)['Estimated tax'] == ''
    assert 'Debt fund gains are taxed at your income-tax slab.' in doc.model_dump_json()
    assert 'Add your tax regime and slab' in doc.model_dump_json()


def test_tax_doc_withheld_amc_totals_and_unrated_not_unknown_date(tax_book):
    b = tax_book
    b.position(b.rahul, 'Supported', date(2026, 1, 1), date(2026, 6, 1))
    b.position(b.rahul, 'Unrated', date(2024, 1, 1), date(2026, 6, 1), category='Other Scheme - Index Funds')
    doc = tax_document(b)
    amc = next(block for block in doc.parts[0].blocks if isinstance(block, TableBlock) and block.columns[0] == 'Fund house')
    # Tax D4: fund-house totals cover the supported fund only; the unrated one is listed apart.
    assert amc.rows == [['Supported', '0.00', '3000.00']]
    assert 'Unknown purchase dates' not in doc.model_dump_json()
    assert not any('unknown date' in chip for chip in doc.chips)
    assert "We can't work out tax for this fund yet." in doc.model_dump_json()


def test_tax_doc_missing_2018_nav_is_not_unknown_date(tax_book):
    from app.models.reference import NavHistory
    b = tax_book
    p = b.position(b.rahul, 'Old Equity', date(2017, 1, 1), date(2026, 6, 1))
    b.db.query(NavHistory).filter_by(scheme_id=p.scheme.id, date=date(2018, 1, 31)).delete()
    doc = tax_document(b)
    assert '31 Jan 2018 NAV missing' in doc.model_dump_json()
    assert 'Unknown purchase dates' not in doc.model_dump_json()
    assert not any('unknown date' in chip for chip in doc.chips)


@pytest.mark.parametrize('apart', [True, False])
def test_tax_doc_unknown_lots_never_disappear_and_open_lots_have_value_headers(tax_book, apart):
    b = tax_book
    b.position(b.rahul, 'Sold Unknown', date(2025, 1, 1), date(2026, 6, 1), opening=True)
    b.position(b.rahul, 'Held Unknown', date(2025, 1, 1), opening=True)
    doc = tax_document(b, unknown_apart=apart)
    tables = [block for block in doc.parts[0].blocks if isinstance(block, TableBlock)]
    sold = next((table for table in tables if any(row[0] == 'Sold Unknown' for row in table.rows)), None)
    held = next((table for table in tables if any(row[0] == 'Held Unknown' for row in table.rows)), None)
    assert sold is not None and held is not None
    assert 'Sale value' in sold.columns and 'Sold' in sold.columns
    assert 'Value' in held.columns and 'Long-term on' in held.columns
    assert '1 lot sold' in doc.chips


def test_schedule_order(tax_book, rahul_x1):
    document = tax_document(tax_book, str(rahul_x1.id), sections=['schedule'])
    tables = [b for b in document.parts[0].blocks if isinstance(b, TableBlock)]
    rows = [r for table in tables for r in table.rows]
    assert [r[0] for r in rows] == ['Beacon Large Cap', 'Alpha Flexi Cap', 'Crest Mid Cap']
    assert tables[0].columns == ['Fund', 'ISIN', 'Units', 'Sale value', 'Cost', '31 Jan 2018 value', 'Cost used', 'Gain']
    assert rows[0][2:] == ['1210.400', '247540.00', '121040.00', '60520.00', '121040.00', '126500.00']
    assert 's. 198' in document.parts[0].model_dump_json() and 's. 196' in document.parts[0].model_dump_json()


def test_schedule_is_per_sale_not_fifo_part(tax_book):
    b = tax_book
    position = b.position(b.rahul, 'Beacon Lots', date(2020, 1, 1), None, units='10', cost='1000')
    second = position.txn(TransactionType.PURCHASE, date(2021, 1, 1), '2000', '10')
    second.nav = Decimal('200')
    b.db.flush()
    position.txn(TransactionType.REDEMPTION, date(2026, 6, 1), '6000', '20')
    document = tax_document(b, str(b.rahul.id), sections=['schedule'])
    tables = [block for block in document.parts[0].blocks if isinstance(block, TableBlock)]
    rows = [r for t in tables for r in t.rows]
    assert len(rows) == 1 and rows[0][3:5] == ['6000.00', '3000.00']


def test_tax_params_refusals(tax_book):
    b = tax_book
    user = b.db.get(User, b.rahul.user_id)
    for params, code in [({'tax_year': '2026-27', 'for': str(uuid4())}, 404),
                         ({'tax_year': '2025-26', 'for': 'family'}, 422),
                         ({'tax_year': '2026-27', 'for': 'family', 'sections': ['unknown']}, 422)]:
        with pytest.raises(HTTPException) as exc:
            tax_doc.tax_params(b.db, user, params)
        assert exc.value.status_code == code
    params = tax_doc.tax_params(b.db, user, {'tax_year': '2026-27', 'for': 'family'})
    assert params['show_folios'] is False and params['unknown_apart'] is True


def test_tax_sections_folios_and_income(tax_book):
    b = tax_book
    position = b.position(b.rahul, 'Beacon Income', date(2020, 1, 1), date(2026, 6, 1))
    position.txn(TransactionType.DIVIDEND_PAYOUT, date(2026, 7, 1), '800', '0')
    position.txn(TransactionType.TDS, date(2026, 7, 1), '80', '0')
    document = tax_document(b, str(b.rahul.id), sections=['idcw'])
    text = document.model_dump_json()
    assert '800.00' in text and '80.00' in text and 'TDS' in text
    assert position.folio.folio_number not in text
    assert document.parts[-1].heading == 'Rule table and disclaimer'
    schedule = tax_document(b, str(b.rahul.id), sections=['schedule'], show_folios=True)
    assert position.folio.folio_number in schedule.model_dump_json()
    rules_only = tax_document(b, str(b.rahul.id), sections=[])
    assert rules_only.parts[0].blocks == [] and rules_only.rule_version == 'v2026.1'


@pytest.fixture
def rahul_42_notes(tax_book):
    b = tax_book
    notes = []
    for i in range(42):
        text = f'Invented note {i}'
        body = {'type': 'doc', 'content': [{'type': 'paragraph', 'content': [{'type': 'text', 'text': text}]}]}
        if i == 0:
            body['content'].append({'type': 'fundBlock', 'attrs': {'scheme_id': str(uuid4()),
                'captured_on': '2026-01-01', 'nav': '123.45', 'units': '10.000', 'value': '1234.50'}})
        notes.append(create_note(b.db, user_id=b.rahul.user_id, member_id=b.rahul.id,
            type_key='fund_note', title=text, body_doc=body, links=[], tags=['tax'] if i < 18 else [],
            note_date=TODAY-timedelta(days=i), now=datetime(2026, 11, 25, tzinfo=timezone.utc)))
    return notes


def journal_document(b, **params):
    user = b.db.get(User, b.rahul.user_id)
    validated = journal_doc.journal_params(b.db, user, params)
    return journal_doc.build_journal_document(b.db, user, validated, lambda *args: None)


def test_journal_doc_view(tax_book, rahul_42_notes):
    document = journal_document(tax_book, which='view', filter={'type_key': 'fund_note', 'tag': 'tax'})
    assert document.chips[0] == '18 notes'
    assert 'pan' not in document.model_dump_json().lower()
    assert document.parts[0].heading == 'Journal chapter'
    assert document.parts[-1].heading == 'Tag index'
    rows = document.parts[-1].blocks[0].rows
    assert rows[0][0] == 'tax' and 'Invented note 0' in rows[0][1]
    assert document.file_name.endswith('_2026-11-25.pdf')
    text = document.parts[0].model_dump_json()
    assert text.index('Invented note 17') < text.index('Invented note 0')
    assert '123.45' in text and '2026-01-01' in text


def test_journal_selected_options_and_versions(tax_book, rahul_42_notes):
    note = rahul_42_notes[0]
    update_note(tax_book.db, user_id=tax_book.rahul.user_id, note_id=note.id, expected_version=1,
                changes=NoteChanges(title='Edited note'), now=note.updated_at+timedelta(seconds=121))
    document = journal_document(tax_book, which='selected', note_ids=[str(note.id)],
                                chapter=False, tag_index=False, fund_snapshots=False, versions=True)
    text = document.model_dump_json()
    assert document.chips[0] == '1 note' and len(document.parts) == 1
    assert document.parts[0].heading == 'Edited note'
    assert 'Earlier versions of edited notes' in text and 'Invented note 0' in text
    assert '123.45' not in text and 'Tag index' not in text
    with pytest.raises(HTTPException) as exc:
        journal_document(tax_book, which='selected', note_ids=[str(uuid4())])
    assert exc.value.status_code == 404


def test_journal_all_ignores_view_and_excludes_foreign_notes(tax_book, rahul_42_notes):
    b = tax_book
    other = User(phone_number='+919000009191', created_at=datetime(2026, 11, 25, tzinfo=timezone.utc))
    b.db.add(other)
    b.db.flush()
    foreign = create_note(b.db, user_id=other.id, member_id=None, type_key='fund_note',
        title='Private foreign note', body_doc={'type': 'doc', 'content': [{'type': 'paragraph',
        'content': [{'type': 'text', 'text': 'Private foreign content'}]}]}, links=[])
    document = journal_document(b, which='all', filter={'tag': 'tax'})
    assert document.chips[0] == '42 notes' and 'Private foreign' not in document.model_dump_json()
    with pytest.raises(HTTPException) as exc:
        journal_document(b, which='selected', note_ids=[str(foreign.id)])
    assert exc.value.status_code == 404


def test_report_builders_registered(monkeypatch):
    from app.services.reports import registry
    monkeypatch.setattr(registry, '_KINDS', {})
    assert report_kind('tax').build is tax_doc.build_tax_document
    assert report_kind('journal').build is journal_doc.build_journal_document
    with pytest.raises(HTTPException) as exc:
        report_kind('what_if')
    assert exc.value.status_code == 503


def test_tax_doc_pre_apr_2023_debt_lot_does_not_raise(tax_book):
    # A debt lot bought before 1 Apr 2023 carries the per-lot class 'other_debt', which has no
    # seeded rule rows; the rule is looked up under 'specified' by the purchase window.
    b = tax_book
    b.position(b.rahul, 'Corp Bond Fund', date(2021, 5, 10), date(2026, 6, 1),
               units='100', cost='10000', value='13000', category='Debt Scheme - Corporate Bond Fund')
    document = tax_document(b)
    assert document.title == 'Capital Gains & Tax Report'
    assert 'Corp Bond Fund' in document.model_dump_json()
