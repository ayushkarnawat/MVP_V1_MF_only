"""About me: risk comfort, emergency months, loans, and Mira limits (B5)."""
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.assets import Asset, AssetLiability
from app.models.mira import MiraGoalProfile, MiraMemory
from app.models.user import User
from app.services.import_.crypto import decrypt_bytes
from app.services.mira.errors import MiraError
from app.services.mira.money_text import rupees
from app.services.mira.schemas import Lang, Next, React, Row, RowsBlock
from app.services.mira.status import load_status
from app.services.mira.templates import say, sentences


@dataclass(frozen=True)
class LoanInfo:
    asset_name: str
    kind: str
    emi: Decimal | None


@dataclass(frozen=True)
class LimitInfo:
    id: UUID
    text: str


@dataclass(frozen=True)
class About:
    comfort: str | None
    emergency_months: int | None
    loans: tuple[LoanInfo, ...]
    limits: tuple[LimitInfo, ...]


def _text(key: str, language: Lang, **slots) -> str:
    if key in sentences():
        return say(key, language, **slots)
    return key


def _about_row(db: Session, user: User) -> MiraGoalProfile | None:
    return db.scalar(
        select(MiraGoalProfile).where(MiraGoalProfile.user_id == user.id, MiraGoalProfile.goal == 'about_me')
    )


def _get_or_create_about_row(db: Session, user: User) -> MiraGoalProfile:
    row = _about_row(db, user)
    if row is None:
        row = MiraGoalProfile(user_id=user.id, goal='about_me', name='about_me', movable=False, included=True)
        db.add(row)
        db.flush()
    return row


def save_about(
    db: Session,
    user: User,
    *,
    comfort: str | None = None,
    emergency_months: int | None = None,
    skip: str | None = None,
) -> MiraGoalProfile:
    """Save comfort, emergency months, or mark one of the six questions as skipped."""
    row = _get_or_create_about_row(db, user)
    if comfort is not None:
        row.comfort = comfort
    if emergency_months is not None:
        row.emergency_months = emergency_months
    if skip == 'comfort' and row.comfort is None:
        row.comfort = 'skipped'
    elif skip == 'emergency' and row.emergency_months is None:
        row.emergency_months = -1
    elif skip == 'loans':
        row.included = False
    db.flush()
    return row


def next_question(db: Session, user: User, language: Lang = 'en') -> tuple[str, str] | None:
    """Return (key, prompt) for the first unanswered and unskipped question, or None."""
    row = _about_row(db, user)
    if row is None or row.comfort is None:
        return ('comfort', say('goal.ask.fall', language))
    if row.emergency_months is None:
        return ('emergency', say('goal.ask.emergency', language))
    if row.included:
        has_loans = db.scalar(
            select(AssetLiability.id)
            .join(Asset, Asset.id == AssetLiability.asset_id)
            .where(Asset.user_id == user.id, Asset.status == 'active', AssetLiability.closed_on.is_(None))
        )
        if has_loans is None:
            return ('loans', say('goal.ask.loans', language))
    return None


def about(db: Session, user: User) -> About:
    """Return comfort, emergency_months, active loans from the app, and decrypted limits."""
    row = _about_row(db, user)
    comfort = None if (row is None or row.comfort == 'skipped') else row.comfort
    emergency = None if (row is None or row.emergency_months is None or row.emergency_months < 0) else row.emergency_months

    loan_rows = db.execute(
        select(Asset.name, AssetLiability.kind, AssetLiability.emi)
        .join(AssetLiability, AssetLiability.asset_id == Asset.id)
        .where(Asset.user_id == user.id, Asset.status == 'active', AssetLiability.closed_on.is_(None))
    ).all()
    loans = tuple(LoanInfo(asset_name=name, kind=kind, emi=emi) for name, kind, emi in loan_rows)

    mem_rows = db.scalars(
        select(MiraMemory)
        .where(MiraMemory.user_id == user.id, MiraMemory.kind == 'limit')
        .order_by(MiraMemory.confirmed_at, MiraMemory.id)
    ).all()
    limits = tuple(
        LimitInfo(id=m.id, text=decrypt_bytes(m.text_encrypted).decode('utf-8'))
        for m in mem_rows
    )
    return About(comfort=comfort, emergency_months=emergency, loans=loans, limits=limits)


def forget(db: Session, user: User, target_id: UUID) -> None:
    """Delete a MiraMemory or MiraGoalProfile row belonging to `user`."""
    language = load_status(db, user).language
    mem = db.scalar(select(MiraMemory).where(MiraMemory.id == target_id, MiraMemory.user_id == user.id))
    if mem is not None:
        db.execute(delete(MiraMemory).where(MiraMemory.id == target_id, MiraMemory.user_id == user.id))
        db.flush()
        return
    goal = db.scalar(select(MiraGoalProfile).where(MiraGoalProfile.id == target_id, MiraGoalProfile.user_id == user.id))
    if goal is not None:
        db.execute(delete(MiraGoalProfile).where(MiraGoalProfile.id == target_id, MiraGoalProfile.user_id == user.id))
        db.flush()
        return
    raise MiraError('not_found', language)


def what_i_know(db: Session, user: User) -> list[RowsBlock]:
    """Screen k6: list what Mira knows (comfort, emergency months, loans, limits) with Right/Change/Forget."""
    language = load_status(db, user).language
    info = about(db, user)
    rows: list[Row] = []

    if info.comfort is not None:
        rows.append(Row(label=_text('about.comfort', language), value=info.comfort))
    if info.emergency_months is not None:
        rows.append(Row(label=_text('about.emergency', language), value=str(info.emergency_months)))
    for loan in info.loans:
        rows.append(Row(
            label=loan.asset_name,
            value=rupees(loan.emi) if loan.emi is not None else loan.kind,
        ))
    for limit in info.limits:
        lid = str(limit.id)
        rows.append(Row(
            label=limit.text,
            actions=[
                Next(label=_text('about.right', language), do=React(kind='react', target='memory', id=lid, value='right')),
                Next(label=_text('about.change', language), do=React(kind='react', target='memory', id=lid, value='change')),
                Next(label=_text('about.forget', language), do=React(kind='react', target='memory', id=lid, value='forget')),
            ],
        ))

    if not rows:
        return []
    return [RowsBlock(type='rows', style='cards', plain=_text('about.title', language), rows=rows)]
