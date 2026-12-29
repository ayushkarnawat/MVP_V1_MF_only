"""Notification settings; callers commit the transaction."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.notifications import NotificationKind, NotificationPreference
from app.models.user import HouseholdMember, User
from app.services.settings import flag_enabled, get_setting

_MIRA_KINDS = ("mira_watch", "personal_reminder")


class ChannelPref(BaseModel):
    on: bool
    locked: bool


class KindPref(BaseModel):
    kind: str
    label: str
    required: bool
    in_app: ChannelPref | None
    email: ChannelPref | None


class PreferencesOut(BaseModel):
    kinds: list[KindPref]
    snooze_until: datetime | None
    monthly_day: int


class PreferenceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    kind: str
    channel: Literal["in_app", "email"]
    on: bool
    member_id: uuid.UUID | None = None


class PreferencesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[PreferenceItem] = Field(default_factory=list)
    snooze_until: AwareDatetime | None | Literal["keep"] = "keep"


def read_preferences(db: Session, account_id: uuid.UUID) -> PreferencesOut:
    rows = db.scalars(select(NotificationPreference).where(
        NotificationPreference.account_id == account_id,
        NotificationPreference.member_id.is_(None),
    )).all()
    choices = {(r.kind, r.channel): r for r in rows}
    kinds = []
    mira = flag_enabled(db, "mira", account_id=account_id)
    for kind in db.scalars(select(NotificationKind).order_by(NotificationKind.sort_order, NotificationKind.key)):
        if kind.key in _MIRA_KINDS and not mira:
            continue  # only Mira sends these, so there is nothing to choose while she is off

        def channel_pref(channel: str) -> ChannelPref | None:
            if channel not in kind.channels:
                return None
            row = choices.get((kind.key, channel))
            on = True if not kind.can_turn_off else row.on if row else kind.default_on.get(channel, False)
            return ChannelPref(on=on, locked=not kind.can_turn_off)

        kinds.append(KindPref(kind=kind.key, label=kind.label, required=not kind.can_turn_off,
                              in_app=channel_pref("in_app"), email=channel_pref("email")))
    snooze = choices.get(("*", "*"))
    return PreferencesOut(kinds=kinds, snooze_until=snooze.snooze_until if snooze else None,
                          monthly_day=get_setting(db, "reminders.day_of_month", 10))


def _lock_account(db: Session, account_id: uuid.UUID) -> None:
    # Same per-account lock as notification planning; also serializes upserts.
    db.execute(update(User).where(User.id == account_id).values(id=User.id))


def _put(db: Session, account_id: uuid.UUID, kind: str, channel: str, *,
         on: bool, member_id: uuid.UUID | None = None, snooze_until: datetime | None = None) -> None:
    row = db.scalar(select(NotificationPreference).where(
        NotificationPreference.account_id == account_id,
        NotificationPreference.kind == kind, NotificationPreference.channel == channel,
        NotificationPreference.member_id == member_id,
    ).execution_options(populate_existing=True))
    if row is None:
        db.add(NotificationPreference(account_id=account_id, kind=kind, channel=channel,
                                      member_id=member_id, on=on, snooze_until=snooze_until))
    else:
        row.on = on
        row.snooze_until = snooze_until
    db.flush()


def write_preferences(db: Session, account_id: uuid.UUID, data: PreferencesIn) -> None:
    # Validate the whole batch before making any change.
    for item in data.items:
        kind = db.get(NotificationKind, item.kind)
        if kind is None or item.channel not in kind.channels:
            raise ValueError("Unknown notification kind or channel")
        if not kind.can_turn_off and not item.on:
            raise ValueError("Required notifications cannot be turned off")
        if item.member_id is not None:
            member = db.get(HouseholdMember, item.member_id)
            if member is None or member.user_id != account_id:
                raise ValueError("Unknown household member")
    _lock_account(db, account_id)
    for item in data.items:
        _put(db, account_id, item.kind, item.channel, on=item.on, member_id=item.member_id)
    if data.snooze_until != "keep":
        _put(db, account_id, "*", "*", on=True, snooze_until=data.snooze_until)


def unsubscribe(db: Session, account_id: uuid.UUID, kind: str) -> None:
    _lock_account(db, account_id)
    # A member override must not keep sending this kind after unsubscribe.
    db.execute(update(NotificationPreference).where(
        NotificationPreference.account_id == account_id,
        NotificationPreference.kind == kind, NotificationPreference.channel == "email",
    ).values(on=False))
    _put(db, account_id, kind, "email", on=False)
