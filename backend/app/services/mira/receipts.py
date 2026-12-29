from datetime import date
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import func, select

from app.models.mira import MiraReceipt
from app.models.reference import NavHistory
from app.services.mira.errors import MiraError
from app.services.mira.schemas import Receipt, Row

if TYPE_CHECKING:
    from app.services.mira.skills.base import SkillResult


def _value(value):
    return value.isoformat() if isinstance(value, date) else str(value)


def save_receipt(db, turn, result: 'SkillResult') -> str:
    key = turn.skill_keys[-1]
    receipt = MiraReceipt(
        user_id=turn.user_id, turn_id=turn.id, skill_key=key, skill_version=1,
        inputs={'formula': result.formula, 'rows': [
            {'label': f'{group}.{index}.{name}', 'value': _value(figure.value)}
            for group, rows in result.rows.items() for index, row in enumerate(rows)
            for name, figure in row.items()
        ]},
        figures=[{'label': figure.key, 'value': _value(figure.value)} for figure in result.figures],
        data_dates={key: day.isoformat() for key, day in result.data_dates.items()},
        missing=list(result.missing), rule_version='1',
    )
    db.add(receipt)
    db.flush()
    return str(receipt.id)


def open_receipt(db, user, id) -> Receipt:
    try:
        receipt_id = UUID(str(id))
    except ValueError:
        raise MiraError('not_found') from None
    row = db.scalar(select(MiraReceipt).where(MiraReceipt.id == receipt_id, MiraReceipt.user_id == user.id))
    if row is None:
        raise MiraError('not_found')
    nav_date = db.scalar(select(func.max(NavHistory.date)))
    previous = row.data_dates.get('nav')
    return Receipt(
        id=str(row.id), title=row.skill_key, formula=row.inputs.get('formula', ''),
        inputs=[Row(**item) for item in row.inputs.get('rows', [])],
        figures=[Row(**item) for item in row.figures],
        data_dates=[Row(label=key, value=value) for key, value in row.data_dates.items()],
        left_out=row.missing, rule_version=row.rule_version,
        newer_data=bool(previous and nav_date and nav_date > date.fromisoformat(previous)),
    )
