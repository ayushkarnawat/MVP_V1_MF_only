from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from pydantic import Field, ValidationError
from sqlalchemy.orm import Session

from app.models.user import User
from app.services.dashboard.member_details import require_member
from app.services.reports.document import KvBlock, NoteBlock, PrintDocument, PrintPart, TableBlock, TextBlock
from app.services.reports.registry import Progress
from app.services.reports.tax_doc import clean_text, file_label
from app.services.tax.whatif import WhatIfInputError, run_whatif
from app.services.tax.whatif_schemas import InputModel, WhatIfRequest, WhatIfResult


class WhatIfReportRequest(InputModel):
    request: WhatIfRequest
    title: str = Field(min_length=1, max_length=120)


def today_ist() -> date:
    return datetime.now(ZoneInfo('Asia/Kolkata')).date()


def _comparison(db: Session, user: User, payload: WhatIfReportRequest) -> WhatIfResult:
    if payload.request.member_id is None:
        raise HTTPException(422, detail={'code': 'member_required', 'message': 'Choose a family member first.'})
    require_member(db, user.id, payload.request.member_id)
    try:
        result = run_whatif(db, payload.request)
    except WhatIfInputError as exc:
        raise HTTPException(422, detail={'code': exc.code, 'message': exc.code.replace('_', ' ').capitalize() + '.'}) from exc
    if result.stage != 'compare':
        raise HTTPException(422, detail={'code': 'nothing_to_save', 'message': 'Finish the comparison before saving.'})
    return result


def what_if_params(db: Session, user: User, params: dict[str, Any]) -> dict[str, Any]:
    try:
        payload = WhatIfReportRequest.model_validate(params)
    except ValidationError:
        raise HTTPException(422, 'invalid_report_params') from None
    _comparison(db, user, payload)
    return payload.model_dump(mode='json')


def report_member_ids(params: dict[str, Any]) -> list[UUID]:
    return [UUID(params['request']['member_id'])]


def build_what_if_document(db: Session, user: User, params: dict[str, Any], progress: Progress) -> PrintDocument:
    payload = WhatIfReportRequest.model_validate(params)
    request = payload.request
    result = _comparison(db, user, payload)
    member = require_member(db, user.id, request.member_id)
    costs, comparison, settings = result.costs, result.result, result.settings_used
    assert costs is not None and comparison is not None
    name = clean_text(member.name)
    progress(name, 0, 1)
    names = {block.scheme_id: clean_text(block.scheme_name) for block in result.lots}
    pct = lambda value: format((value * Decimal(100)).normalize(), 'f') + '%'
    inputs = [
        KvBlock(items=[('Member', name), ('Sale date', settings.rates_as_on.isoformat()),
            ('Keep yearly return', pct(request.keep_cagr)), ('Switch yearly return', pct(request.switch_cagr)),
            ('Horizon (years)', str(request.horizon_years)), ('Rules', settings.rule_version),
            ('Rates as on', settings.rates_as_on.isoformat()), ('Exemption used', settings.exemption_used),
            ('Exemption source', settings.exemption_source), ('Income band', settings.income_band_text)]),
        TableBlock(columns=['Sell', 'By', 'Value'], rows=[
            [names[s.scheme_id], s.by, format(s.value, 'f')] for s in request.sells], numeric=[2]),
        TableBlock(columns=['Buy', 'Allocation (%)', 'Amount'], rows=[
            [clean_text(b.scheme_name), b.pct, b.amount] for b in result.buy_amounts], numeric=[1, 2]),
        TableBlock(columns=['Fund', 'Bought', 'Units', 'Cost', 'Cost for tax', 'Value', 'Term', 'Gain'], rows=[
            [clean_text(block.scheme_name), lot.purchase_date.isoformat(), lot.units, lot.cost, lot.cost_for_tax,
             lot.value, 'Long-term' if lot.long_term else 'Short-term', lot.gain or '']
            for block in result.lots for lot in block.lots], numeric=[2, 3, 4, 5, 7]),
    ]
    if request.overrides.exit_loads or request.overrides.no_exit_load:
        inputs.append(TableBlock(columns=['Exit load override', 'Rate (%)', 'Days'], rows=[
            [names[o.scheme_id], format(o.pct, 'f'), str(o.days)] for o in request.overrides.exit_loads] + [
            [names[mid], '0', '0'] for mid in request.overrides.no_exit_load], numeric=[1, 2]))
    inputs.extend(NoteBlock(text=clean_text(fact)) for fact in result.facts)
    if result.surcharge_notice:
        inputs.append(NoteBlock(text=result.surcharge_notice))
    cost_labels = [('sale_value', 'Sale value'), ('exit_load', 'Exit load'), ('stt', 'STT'),
        ('long_tax', 'Long-term tax'), ('short_tax', 'Short-term tax'), ('slab_tax', 'Slab-rate tax'),
        ('surcharge', 'Surcharge'), ('cess', 'Cess'), ('tax_total', 'Total tax'), ('stamp_duty', 'Stamp duty'),
        ('reinvestable', 'Reinvestable'), ('total_costs', 'Total costs'), ('total_costs_pct', 'Total costs (%)')]
    parts = [
        PrintPart(heading='Your inputs and assumptions', blocks=inputs),
        PrintPart(heading='Cost and tax lines, each with its rule', blocks=[TableBlock(
            columns=['Line', 'Amount', 'Rule'], rows=[
                [label, getattr(costs, key) or '', costs.rules.get(key, '')] for key, label in cost_labels], numeric=[1])]),
        PrintPart(heading='Keep vs switch result and break-even', blocks=[
            TableBlock(columns=['', 'Keep', 'Switch', 'Difference'], rows=[
                [row.label, row.keep, row.switch, row.difference] for row in comparison.rows], numeric=[1, 2, 3]),
            KvBlock(items=[('Break-even yearly return (%)', comparison.break_even_pct or 'No break-even in range'),
                ('Break-even exact (%)', comparison.break_even_exact or 'No break-even in range'),
                ('At equal returns, keep ahead by', comparison.equal_returns_keep_ahead_by or '0'),
                ('Difference per year (%)', comparison.difference_per_year_pct)])]),
        PrintPart(heading='Sensitivity grid', blocks=[TableBlock(
            columns=['Keep return (%) / Switch return (%)', *comparison.grid_switch_axis],
            rows=[[axis, *row] for axis, row in zip(comparison.grid_keep_axis, comparison.grid, strict=True)],
            numeric=list(range(6))), NoteBlock(text='Differences in rupees after tax. Positive values mean switch ends higher.')]),
        PrintPart(heading='Difference if sold in each year', blocks=[TableBlock(
            columns=['Year', 'After-tax difference (rupees)'],
            rows=[[str(year), value] for year, value in enumerate(comparison.projection, 1)], numeric=[0, 1])]),
        PrintPart(heading='A calculator, not a recommendation', blocks=[
            NoteBlock(text=result.disclaimer), TextBlock(text=result.standard_line),
            TextBlock(text=f'Rules {settings.rule_version}. Rates as on {settings.rates_as_on.isoformat()}.')]),
    ]
    progress(name, 1, 1)
    return PrintDocument(kind='what_if', title=clean_text(payload.title),
        file_name=f'What-If_{file_label(name)}_{today_ist().isoformat()}.pdf', subtitle=name,
        parts=parts, chips=[name, f'{request.horizon_years} years', f'Rules {settings.rule_version}'],
        rule_version=settings.rule_version)
