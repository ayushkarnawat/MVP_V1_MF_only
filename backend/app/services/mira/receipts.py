"""A receipt freezes the figures of one answer. Opening it later shows the same figures, in words."""
from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import func, select

from app.models.enums import ImportStatus
from app.models.folio import Folio
from app.models.imports import Import
from app.models.mira import MiraReceipt
from app.models.reference import NavHistory
from app.models.user import HouseholdMember
from app.services.mira.errors import MiraError
from app.services.mira.money_text import day, show
from app.services.mira.schemas import Receipt, Row
from app.services.mira.status import load_status
from app.services.mira.templates.working import TEXTS

if TYPE_CHECKING:
    from app.services.mira.skills.base import Figure, SkillResult


# Ids and app links that a skill needs for its buttons. They say nothing to a person, so no receipt shows them.
_TECHNICAL = {'scheme_id', 'member_id', 'folio_id', 'href', 'a', 'b'}


def _raw(value):
    return value.isoformat() if isinstance(value, date) else str(value)


def _stored(figure: 'Figure') -> dict:
    return {'key': figure.key, 'value': _raw(figure.value), 'unit': figure.unit, 'owner': figure.owner,
            'period': figure.period, 'as_of': figure.as_of.isoformat() if figure.as_of else None}


def _data_mark(db, user_id) -> dict:
    """The newest price of this account's own funds and its newest confirmed statement."""
    members = select(HouseholdMember.id).where(HouseholdMember.user_id == user_id)
    price = db.scalar(select(func.max(NavHistory.date)).where(NavHistory.scheme_id.in_(
        select(Folio.scheme_id).where(Folio.household_member_id.in_(members)))))
    imported = db.scalar(select(func.count(Import.id)).where(
        Import.household_member_id.in_(members), Import.status == ImportStatus.CONFIRMED))
    return {'price': price.isoformat() if price else None, 'imports': imported}


# Answers that start from a gesture on the screen. They are no skills, so no question can choose them.
_SCREEN_ANSWERS = {'circle.points': 1}


def save_receipt(db, turn, skill_key: str, result: 'SkillResult') -> str:
    from app.services.mira.registry import all_skills
    version = _SCREEN_ANSWERS.get(skill_key) or next(entry.version for entry in all_skills() if entry.key == skill_key)
    receipt = MiraReceipt(
        user_id=turn.user_id, turn_id=turn.id, skill_key=skill_key, skill_version=version,
        inputs={'rows': {group: [{name: _stored(figure) for name, figure in row.items()} for row in rows]
                         for group, rows in result.rows.items()},
                'mark': _data_mark(db, turn.user_id)},
        figures=[_stored(figure) for figure in result.figures],
        data_dates={key: value.isoformat() for key, value in result.data_dates.items()},
        missing=list(result.missing), rule_version=str(version),
    )
    db.add(receipt)
    db.flush()
    return str(receipt.id)


def _word(key: str, language: str) -> str:
    text = TEXTS.get(key)
    # A label that was forgotten reads as plain words. The tests name every key that has none.
    return text[language][0] if text else key.split('.')[-1].replace('_', ' ').capitalize()


def _row(figure: dict, language: str, prefix: str = '') -> Row:
    return Row(label=prefix + _word(f"figure.{figure['key']}", language),
               value=show(figure['value'], figure['unit'], language), sub=figure['owner'] or None)


def _rows(groups: dict, language: str) -> list[Row]:
    result = []
    for rows in groups.values():
        for row in rows:
            name = (row.get('name') or row.get('fund_name') or {}).get('value', '')
            result += [_row(figure, language, f'{name}: ' if name else '') for key, figure in row.items()
                       if key not in ('name', 'fund_name') and figure['key'] not in _TECHNICAL]
    return result


def open_receipt(db, user, id) -> Receipt:
    language = load_status(db, user).language
    try:
        receipt_id = UUID(str(id))
    except ValueError:
        raise MiraError('not_found', language) from None
    row = db.scalar(select(MiraReceipt).where(MiraReceipt.id == receipt_id, MiraReceipt.user_id == user.id))
    if row is None:
        raise MiraError('not_found', language)
    return Receipt(
        id=str(row.id), title=_word(f'{row.skill_key}.title', language), formula=_word(f'{row.skill_key}.formula', language),
        inputs=_rows(row.inputs.get('rows', {}), language),
        figures=[_row(figure, language) for figure in row.figures],
        data_dates=[Row(label=_word(f'date.{key}', language), value=day(date.fromisoformat(value), language))
                    for key, value in row.data_dates.items()],
        left_out=row.missing, rule_version=row.rule_version,
        newer_data=row.inputs.get('mark') != _data_mark(db, user.id),
    )
