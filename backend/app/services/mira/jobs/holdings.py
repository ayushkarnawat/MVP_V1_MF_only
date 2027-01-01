"""The holdings recipe: turn on-device OCR rows into a checked table note, never creating transactions."""
from __future__ import annotations

import hashlib
import json
from decimal import Decimal, InvalidOperation
from uuid import UUID

from sqlalchemy import select

from app.models.journal import JournalNote
from app.services.import_.preview_store import serialize
from app.services.journal.notes import create_note, soft_delete
from app.services.mira.errors import MiraError
from app.services.mira.numbers import field_number
from app.services.mira.jobs.recipe import Context, Draft, Preview, Source, StepDone
from app.services.mira.picture_rows import normalize_indian_digits, rows_to_table
from app.services.mira.schemas import Field, Need, Next, NextBlock, Open, Row, RowsBlock, SentenceBlock, SheetAction, OpenCell
from app.services.mira.skills.shared import line
from app.services.mira.templates.common import TEXTS as COMMON
from app.services.mira.templates.doing import TEXTS


def _fingerprint(draft: Draft) -> str:
    return hashlib.sha256(json.dumps(serialize(draft), sort_keys=True).encode()).hexdigest()


def _cell(node_type: str, text: str) -> dict:
    return {
        'type': node_type,
        'content': [{'type': 'paragraph', 'content': [{'type': 'text', 'text': text or '-'}]}],
    }


def _table_doc(columns: list[str], rows: list[dict]) -> dict:
    header = {'type': 'tableRow', 'content': [_cell('tableHeader', col.title()) for col in columns]}
    body_rows = [
        {
            'type': 'tableRow',
            'content': [
                _cell('tableCell', str(row.get('fund') or '')),
                _cell('tableCell', str(row.get('units') or '-')),
                _cell('tableCell', str(row.get('value') or '-')),
            ],
        }
        for row in rows
    ]
    return {'type': 'doc', 'content': [{'type': 'table', 'content': [header, *body_rows]}]}


class Holdings:
    kind = 'holdings'

    def read(self, ctx: Context, source: Source) -> Draft:
        if not source.rows:
            raise MiraError('bad_file', ctx.language)
        table = rows_to_table(source.rows)
        # The engine keeps the source until the yes. The lines are read now, so nothing of the picture stays in it.
        source.rows.clear()
        if not table.rows:
            raise MiraError('bad_file', ctx.language)
        # Keep only the parsed table; never store raw OCR boxes, confidences, or image data.
        return {'columns': table.columns, 'rows': table.rows}

    def change_fields(self, ctx: Context, draft: Draft, fields: dict) -> Draft:
        rows = [dict(r) for r in draft['rows']]
        for key, value in fields.items():
            if not key.startswith('row_') or '_' not in key[4:]:
                raise MiraError('not_found', ctx.language)
            rest = key[4:]
            idx_str, col = rest.split('_', 1)
            try:
                idx = int(idx_str)
            except ValueError:
                raise MiraError('not_found', ctx.language) from None
            if idx < 0 or idx >= len(rows) or col not in ('fund', 'units', 'value'):
                raise MiraError('not_found', ctx.language)
            if col in ('units', 'value') and value is not None:
                parsed = field_number(value)
                rows[idx][col] = parsed or value
            else:
                rows[idx][col] = value
            rows[idx][f'unsure_{col}'] = col in ('units', 'value') and (value is None or parsed is None)
            rows[idx]['unsure'] = bool(
                rows[idx].get('unsure_fund') or rows[idx].get('unsure_units') or rows[idx].get('unsure_value')
            )
        return {**draft, 'rows': rows}

    def preview(self, ctx: Context, draft: Draft) -> Preview:
        rows = draft['rows']
        columns = draft.get('columns', ['fund', 'units', 'value'])
        preview = Preview(draft=dict(draft), fingerprint=_fingerprint(draft))

        table_rows: list[Row] = []
        unsure_keys: list[str] = []
        for idx, r in enumerate(rows):
            fund_key = f'row_{idx}_fund'
            units_key = f'row_{idx}_units'
            value_key = f'row_{idx}_value'
            u_fund = bool(r.get('unsure_fund'))
            u_units = bool(r.get('unsure_units'))
            u_value = bool(r.get('unsure_value'))
            unsure = bool(r.get('unsure') or u_fund or u_units or u_value)

            if u_value:
                unsure_keys.append(value_key)
            if u_units:
                unsure_keys.append(units_key)
            if u_fund:
                unsure_keys.append(fund_key)

            row_label = r.get('fund') or f'Row {idx + 1}'
            preview.fields.append(Field(key=value_key, label=row_label, value=r.get('value'), kind='money', unsure=u_value or (unsure and not u_units and not u_fund)))
            preview.fields.append(Field(key=units_key, label=row_label, value=r.get('units'), kind='text', unsure=u_units))
            preview.fields.append(Field(key=fund_key, label=row_label, value=r.get('fund'), kind='text', unsure=u_fund))

            table_rows.append(Row(
                label=r.get('fund') or '',
                value=r.get('value'),
                sub=r.get('units'),
                warn=unsure,
                cells=[str(r.get('units') or '-'), str(r.get('value') or '-')],
                field=value_key,
                # Cell 0 is the units, cell 1 the value: only what was hard to read can be typed over.
                open_cells=[OpenCell(cell=cell, field=key) for cell, key, open_ in (
                    (0, units_key, u_units), (1, value_key, u_value or (unsure and not u_units and not u_fund))) if open_],
                mark='ask' if unsure else 'ok',
            ))

        if unsure_keys:
            preview.needs = Need(
                kind='field',
                key=unsure_keys[0],
                text=line(ctx, TEXTS, 'picture.unclear', count=len(unsure_keys)),
            )

        not_stored_text = line(ctx, TEXTS, 'picture.not_stored')
        add_stmt_label = COMMON['button.add_statement'][ctx.language][0]
        compare_label = line(ctx, TEXTS, 'compare.title')
        preview.blocks = [
            RowsBlock(type='rows', style='table', plain='; '.join(r.label for r in table_rows),
                      head=columns, rows=table_rows),
            SentenceBlock(type='sentence', plain=not_stored_text, text=not_stored_text, small=True),
            NextBlock(type='next', plain=f'{compare_label} {add_stmt_label}', style='foot',
                      items=[
                          Next(label=compare_label, primary=True, do=SheetAction(kind='sheet', sheet='compare')),
                          Next(label=add_stmt_label, do=Open(kind='open', href='/import')),
                      ]),
        ]
        preview.steps = [Row(label=line(ctx, TEXTS, 'job.nothing_saved'), mark='ok')]
        return preview

    def do(self, ctx: Context, preview: Preview) -> list[StepDone]:
        columns = preview.draft.get('columns', ['fund', 'units', 'value'])
        rows = preview.draft.get('rows', [])
        note = create_note(
            ctx.db,
            user_id=ctx.user.id,
            member_id=None,
            type_key='free_note',
            title=line(ctx, TEXTS, 'picture.holdings_title'),
            body_doc=_table_doc(columns, rows),
            links=[],
        )
        ctx.toast = line(ctx, TEXTS, 'job.done')
        return [StepDone('journal_note', str(note.id), {'version': note.version, 'title': note.title})]

    def depends_on(self, ctx: Context, step: StepDone) -> str | None:
        note = ctx.db.scalar(select(JournalNote).where(JournalNote.id == UUID(step.target_id), JournalNote.user_id == ctx.user.id))
        if note is None or note.deleted_at is not None:
            return None
        before = step.before or {}
        if note.version != before.get('version', 1) or note.title != before.get('title'):
            return note.title
        return None

    def undo(self, ctx: Context, step: StepDone) -> None:
        note = ctx.db.scalar(select(JournalNote).where(
            JournalNote.id == UUID(step.target_id), JournalNote.user_id == ctx.user.id, JournalNote.deleted_at.is_(None),
        ))
        if note is not None:
            soft_delete(ctx.db, user_id=ctx.user.id, note_id=note.id)


recipe = Holdings()
