import re
from collections import defaultdict
from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from sqlalchemy import select

from app.models.enums import Relationship
from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.models.user import HouseholdMember
from app.services.dashboard.member_details import require_member
from app.services.reports.document import KvBlock, NoteBlock, PrintDocument, PrintPart, TableBlock, TextBlock
from app.services.tax.classes import TaxClass
from app.services.tax.report import available_tax_years, tax_report
from app.services.tax.rules import rule_for
from app.services.tax.availability import NOT_INCLUDED_TITLE, PARTIAL_TOTALS_TEXT, TAX_UNAVAILABLE
from app.services.tax.whatif_copy import BLOCKED_TEXT

SECTIONS = ['summary', 'realised', 'unrealised', 'idcw', 'schedule']
STANDARD_LINE = 'Estimates are not guaranteed. Tax figures are indicative. Mutual fund investments are subject to market risks.'
RULES_NOTE = 'These figures use tax rules version {version}. A few inputs are still being confirmed, so treat them as estimates and check with your tax adviser.'


class TaxParams(BaseModel):
    model_config = ConfigDict(extra='forbid')
    tax_year: str
    scope: str = Field(alias='for')
    sections: list[Literal['summary', 'realised', 'unrealised', 'idcw', 'schedule']] = Field(default_factory=lambda: SECTIONS.copy())
    show_folios: bool = False
    unknown_apart: bool = True


def today_ist() -> date:
    return datetime.now(ZoneInfo('Asia/Kolkata')).date()


def clean_text(value: str) -> str:
    return re.sub(r'\b[A-Z]{5}[0-9]{4}[A-Z]\b', '[removed]', value, flags=re.I)


def file_label(value: str) -> str:
    return re.sub(r'[^\w-]+', '-', clean_text(value)).strip('-_') or 'Family'


def amount(value: Decimal | None) -> str:
    return format(value.quantize(Decimal('.01'), rounding=ROUND_HALF_UP), 'f') if value is not None else ''


def _rate(value: Decimal | None) -> str:
    return format((value*100).normalize(), 'f')+'%' if value is not None else ''


def tax_params(db, user, params: dict) -> dict:
    try:
        values = TaxParams.model_validate({k: v for k, v in params.items() if k != '_member_ids'})
    except ValidationError:
        raise HTTPException(422, 'invalid_report_params') from None
    if values.tax_year not in available_tax_years(db, today=today_ist()):
        raise HTTPException(422, 'no_rules_for_year')
    if values.scope == 'family':
        members = list(db.scalars(select(HouseholdMember).where(HouseholdMember.user_id == user.id)
                                 .order_by(HouseholdMember.created_at, HouseholdMember.id)))
        members.sort(key=lambda m: not (m.is_head or m.relationship == Relationship.SELF))
        ids = [str(m.id) for m in members]
    else:
        try:
            member_id = UUID(values.scope)
        except ValueError:
            raise HTTPException(404, 'Not found.') from None
        require_member(db, user.id, member_id)
        ids = [str(member_id)]
        values.scope = str(member_id)
    result = values.model_dump(mode='json', by_alias=True)
    result['sections'] = [s for s in SECTIONS if s in values.sections]
    result['_member_ids'] = ids
    return result


def report_member_ids(params: dict) -> list[UUID]:
    return [UUID(value) for value in params['_member_ids']]


def _lot_table(db, lines, *, unrealised=False, show_folios=False) -> TableBlock:
    columns = ['Fund', 'Bought', 'Units', 'Cost', 'Value' if unrealised else 'Sale value', 'Gain',
               'Long-term on' if unrealised else 'Sold']
    rows = [[clean_text(l.fund), l.bought.isoformat() if l.bought else '', format(l.units, 'f'),
             amount(l.cost), amount(l.value), amount(l.gain),
             (l.long_term_on if unrealised else l.sold).isoformat() if (l.long_term_on if unrealised else l.sold) else ''] for l in lines]
    if show_folios:
        columns.append('Folio')
        for row, line in zip(rows, lines):
            row.append(clean_text(db.get(Folio, line.folio_id).folio_number))
    return TableBlock(columns=columns, rows=rows, numeric=[2, 3, 4, 5])


def _schedule(db, lines, show_folios):
    buckets = {key: [] for key in ('equity_lt', 'equity_st', 'slab', 'other_lt')}
    for line in sorted(lines, key=lambda l: (l.sold, l.fund, str(l.sale_txn_id), l.bought)):
        rule = rule_for(db, line.tax_class, line.sold, bought_on=line.bought)
        if line.tax_class == TaxClass.EQUITY_ORIENTED:
            key = 'equity_lt' if line.term == 'long' else 'equity_st'
        else:
            key = 'slab' if rule.slab_based or line.term != 'long' else 'other_lt'
        buckets[key].append((line, rule))
    blocks = []
    for key, entries in buckets.items():
        if not entries:
            continue
        label = {'equity_lt': 'Equity long-term', 'equity_st': 'Equity short-term',
                 'slab': 'Slab-rate gains', 'other_lt': 'Other long-term'}[key]
        sections = sorted({(r.ltcg_section if key in ('equity_lt', 'other_lt') else r.stcg_section)
                           for _, r in entries} - {None, ''})
        blocks.append(TextBlock(text=label + (' · '+', '.join('s. '+s for s in sections) if sections else '')))
        grouped = defaultdict(list)
        for line, _ in entries:
            grouped[(line.sale_txn_id, line.folio_id, line.rule_version)].append(line)
        rows = []
        for lots in grouped.values():
            first = lots[0]
            def total(field):
                values = [getattr(l, field) for l in lots]
                return sum(values, Decimal(0)) if all(v is not None for v in values) else None
            row = [clean_text(first.fund), first.isin or '', format(total('units'), 'f'), amount(total('value')),
                   amount(total('cost')), amount(total('grandfathered_value')), amount(total('cost_for_tax')), amount(total('gain'))]
            if show_folios:
                row.append(clean_text(db.get(Folio, first.folio_id).folio_number))
            rows.append(row)
        blocks.append(TableBlock(columns=['Fund', 'ISIN', 'Units', 'Sale value', 'Cost', '31 Jan 2018 value',
            'Cost used', 'Gain']+(['Folio'] if show_folios else []), rows=rows, numeric=list(range(2, 8))))
    return blocks


def _rules_part(db, report) -> PrintPart:
    rules = list(db.scalars(select(TaxRuleRow).where(
        TaxRuleRow.version_label.in_(report.rule_version.split(', ')),
        TaxRuleRow.status.in_((TaxRuleStatus.ACTIVE, TaxRuleStatus.RETIRED)))
        .order_by(TaxRuleRow.tax_class, TaxRuleRow.effective_from, TaxRuleRow.bought_from)))
    blocks = [TextBlock(text='Rules '+report.rule_version)]
    for row in rules:
        blocks.append(KvBlock(items=[('Tax class', row.tax_class), ('Version', row.version_label),
            ('Effective from', row.effective_from.isoformat()), ('Effective to', row.effective_to.isoformat() if row.effective_to else ''),
            ('Bought from', row.bought_from.isoformat() if row.bought_from else ''),
            ('Bought before', row.bought_before.isoformat() if row.bought_before else ''),
            ('Long-term after (months)', str(row.long_term_after_months) if row.long_term_after_months is not None else ''),
            ('STCG rate', _rate(row.stcg_rate)), ('LTCG rate', _rate(row.ltcg_rate)),
            ('Exemption', amount(row.exemption_amount)), ('Surcharge cap', _rate(row.surcharge_cap)),
            ('Cess', _rate(row.cess)), ('STT', _rate(row.stt_rate)), ('Stamp duty', _rate(row.stamp_duty_rate)),
            ('STCG section', row.stcg_section or ''), ('LTCG section', row.ltcg_section or '')]))
    blocks.append(TextBlock(text=RULES_NOTE.format(version=clean_text(report.rule_version).lstrip('vV'))))
    blocks.append(NoteBlock(text=STANDARD_LINE))
    return PrintPart(heading='Rule table and disclaimer', blocks=blocks)


def build_tax_document(db, user, params: dict, progress) -> PrintDocument:
    params = tax_params(db, user, params)
    report = tax_report(db, member_ids=report_member_ids(params), tax_year=params['tax_year'], today=today_ist())
    parts = []
    for i, part in enumerate(report.parts):
        progress(clean_text(part.name), i, len(report.parts))
        blocks = []
        incomplete = part.unknown + part.unavailable_lots
        blocks.extend(NoteBlock(text=clean_text(f.scheme_name) + ': ' + f.text)
                      for f in report.unavailable_funds if f.member_id == part.member_id)
        blocks.extend(NoteBlock(text=clean_text(warning)) for warning in part.warnings)
        missing_nav_funds = {line.fund for line in incomplete if line.reason == 'nav_2018_missing'}
        for fund in sorted(missing_nav_funds):
            text = clean_text(fund) + ': ' + BLOCKED_TEXT['nav_2018_missing']
            if not any(isinstance(block, NoteBlock) and block.text == text for block in blocks):
                blocks.append(NoteBlock(text=text))
        if part.estimate.slab_missing:
            blocks.append(NoteBlock(text='Debt fund gains are taxed at your income-tax slab. '
                'Add your tax regime and slab to include them in the estimate.'))
        if part.estimate.surcharge_notice:
            blocks.append(NoteBlock(text=part.estimate.surcharge_notice))
        # Tax D4: totals below cover what can be worked out; say so and list what is left out.
        left_out = [item for item in report.not_included if item.member_id == part.member_id]
        if part.estimate.partial or left_out:
            blocks.append(NoteBlock(text=PARTIAL_TOTALS_TEXT))
        if 'summary' in params['sections']:
            e = part.estimate
            blocks.append(KvBlock(items=[('Tax year', report.tax_year), ('Realised short-term', amount(None if e.total is None else sum((l.gain for l in part.realised if l.term == 'short'), Decimal(0)))),
                ('Realised long-term', amount(None if e.total is None else sum((l.gain for l in part.realised if l.term == 'long'), Decimal(0)))),
                ('Exemption used', amount(e.exempt_used)), ('Long-term taxable', amount(e.lt_taxable)),
                ('Estimated tax', amount(None if e.slab_missing else e.total))]))
            labels = {'ltcg_above_exemption': 'LTCG above exemption', 'equity_stcg': 'Equity STCG',
                      'slab_gains': 'Slab-rate gains', 'surcharge': 'Surcharge', 'cess': 'Cess'}
            blocks.append(TableBlock(columns=['Estimate', 'Rate', 'Tax'], rows=[
                [labels[l.key], _rate(l.rate), amount(l.amount)] for l in e.lines], numeric=[1, 2]))
        if 'realised' in params['sections']:
            blocks.append(TextBlock(text='Realised gains'))
            amcs = defaultdict(lambda: [Decimal(0), Decimal(0)])
            for line in part.realised:
                amcs[line.amc][line.term != 'long'] += line.gain
            blocks.append(TableBlock(columns=['Fund house', 'Long-term', 'Short-term'], rows=[
                [clean_text(amc), amount(lt), amount(st)] for amc, (lt, st) in sorted(amcs.items())
                if part.estimate.total is not None], numeric=[1, 2]))
            lines = part.realised + ([] if params['unknown_apart'] else [l for l in incomplete if l.sold is not None])
            blocks.append(_lot_table(db, lines, show_folios=params['show_folios']))
        if 'unrealised' in params['sections']:
            lines = part.unrealised + ([] if params['unknown_apart'] else [l for l in incomplete if l.sold is None])
            blocks.extend([TextBlock(text='Unrealised gains'), _lot_table(db, lines,
                unrealised=True, show_folios=params['show_folios'])])
            totals = report if len(report.parts) == 1 else tax_report(db,
                member_ids=[part.member_id], tax_year=params['tax_year'], today=today_ist())
            blocks.extend([TextBlock(text='Unrealised total'), TableBlock(
                columns=['Term', 'Gain'], rows=[['Long-term', amount(totals.unrealised_lt)],
                    ['Short-term', amount(totals.unrealised_st)], ['Total', amount(totals.unrealised)]],
                numeric=[1])])
        if 'idcw' in params['sections']:
            blocks.extend([TextBlock(text='IDCW income and TDS'), TableBlock(columns=['Fund', 'Date', 'Type', 'Amount'],
                rows=[[clean_text(db.get(Scheme, l.scheme_id).name), l.date.isoformat(),
                       'TDS' if l.kind == 'tds' else 'IDCW income', amount(l.amount)] for l in part.income], numeric=[3])])
        if 'schedule' in params['sections']:
            blocks.extend(_schedule(db, part.realised, params['show_folios']))
        if params['unknown_apart'] and incomplete:
            # The incomplete collection includes more than unknown purchase dates.
            # Keep each reason truthful and sold/open columns separate.
            for reason, label in (('unknown_date', 'Unknown purchase dates'),
                                  ('tax_rule_missing', TAX_UNAVAILABLE),
                                  ('nav_2018_missing', BLOCKED_TEXT['nav_2018_missing'])):
                lines = [line for line in incomplete if line.reason == reason]
                if not lines:
                    continue
                blocks.append(TextBlock(text=label))
                for is_open in (False, True):
                    selected = [line for line in lines if (line.sold is None) == is_open]
                    if selected:
                        blocks.append(_lot_table(db, selected, unrealised=is_open, show_folios=params['show_folios']))
        if left_out:
            blocks.extend([TextBlock(text=NOT_INCLUDED_TITLE), TableBlock(
                columns=['Fund', 'Sold or held', 'Why', 'Units', 'Value'],
                rows=[[clean_text(item.fund), 'Sold' if item.kind == 'sold' else 'Held', item.text,
                       format(item.units, 'f'), amount(item.value)] for item in left_out], numeric=[3, 4])])
        parts.append(PrintPart(heading=clean_text(part.name), blocks=blocks))
        progress(clean_text(part.name), i+1, len(report.parts))
    parts.append(_rules_part(db, report))
    members = len(report.parts)
    sold = sum(len(p.realised)+sum(l.sold is not None for l in p.unknown+p.unavailable_lots) for p in report.parts)
    unknown = sum(line.reason == 'unknown_date' for p in report.parts for line in p.unknown)
    chips = [f'{members} '+('member' if members == 1 else 'members'), f'{sold} '+('lot sold' if sold == 1 else 'lots sold')]
    if unknown and params['unknown_apart']:
        chips.append(f'{unknown} '+('lot' if unknown == 1 else 'lots')+' with unknown date, listed separately')
    if report.partial:
        chips.append('Partial totals')
    chips.append('Rules '+report.rule_version)
    name = report.parts[0].name if report.parts else 'Family'
    label = file_label(name.split()[-1])+'-family' if params['for'] == 'family' else file_label(name)
    return PrintDocument(kind='tax', title='Capital Gains & Tax Report', subtitle='FY '+report.tax_year,
        file_name=f'Capital-Gains-Tax_{label}_FY{report.tax_year}.pdf', parts=parts, chips=chips, rule_version=report.rule_version)
