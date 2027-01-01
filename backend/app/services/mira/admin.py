"""Mira admin overview, switches, limits, testers, and suggestion counts."""
from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import settings
from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.app_settings import AppSetting, FeatureFlag
from app.models.enums import Relationship
from app.models.degraded import DegradedPart
from app.models.mira import (
    MiraFeedback,
    MiraJob,
    MiraModelRelease,
    MiraSuggestion,
    MiraTurn,
    MiraUsageDaily,
)
from app.models.user import HouseholdMember, User
from app.services.admin.audit import audit
from app.services.admin.settings_admin import (
    SettingsError,
    _change,
    _live_setting,
    _normalize,
    _setting_view,
    propose_flag,
    setting_spec,
)
from app.services.mira.dates import today_ist
from app.services.mira.limits import DAILY_QUESTIONS, MAX_CHARACTERS
from app.services.mira.registry import all_skills
from app.services.mira.status import CONSENT_KEYS
from app.services.settings import flag_enabled, get_setting

_FLAG_LABELS: tuple[tuple[str, str], ...] = (
    ("mira", "Mira"),
    ("mira_model", "Mira: language model"),
    ("mira_checker", "Mira: checker"),
    ("mira_voice", "Mira: voice"),
    ("mira_pictures", "Mira: pictures"),
    ("mira_suggestions", "Mira: suggestions"),
)


class MiraAdminSwitch(BaseModel):
    key: str
    label: str
    on: bool


class MiraAdminTile(BaseModel):
    label: str
    value: str | int


class MiraAdminTopic(BaseModel):
    label: str
    count: int | str
    helpful: int | None
    note: str


class MiraAdminNeed(BaseModel):
    title: str
    detail: str
    href: str


class MiraAdminHealth(BaseModel):
    label: str
    value: str
    ok: bool


class MiraAdminLimits(BaseModel):
    questions_a_day: int
    characters: int


class MiraAdminTester(BaseModel):
    id: str
    label: str
    on: bool


class MiraAdminOverview(BaseModel):
    switches: list[MiraAdminSwitch]
    tiles: list[MiraAdminTile]
    topics: list[MiraAdminTopic]
    needs: list[MiraAdminNeed]
    health: list[MiraAdminHealth]
    limits: MiraAdminLimits
    testers: list[MiraAdminTester]


class MiraSuggestionMonth(BaseModel):
    month: str
    shown: int | str
    makes_sense: int | str
    does_not: int | str
    ahead: int | str
    behind: int | str
    waiting: int | str


def _mask_count(count: int) -> int | str:
    return "under 5" if 1 <= count <= 4 else count


def _latest_flag(db: Session, key: str) -> FeatureFlag | None:
    return db.scalar(
        select(FeatureFlag)
        .where(
            FeatureFlag.key == key,
            FeatureFlag.environment == settings.environment,
            FeatureFlag.approved_by.is_not(None),
        )
        .order_by(FeatureFlag.at.desc(), FeatureFlag.id.desc())
        .limit(1)
    )


def _pack_names() -> tuple[str, ...]:
    return tuple(sorted({skill.pack for skill in all_skills()}))


def _switches(db: Session) -> list[MiraAdminSwitch]:
    items = [
        MiraAdminSwitch(key=key, label=label, on=flag_enabled(db, key))
        for key, label in _FLAG_LABELS
    ]
    packs_off = set(get_setting(db, "mira.packs_off", []))
    for pack in _pack_names():
        items.append(
            MiraAdminSwitch(
                key=f"pack:{pack}",
                label=f"Pack: {pack.replace('_', ' ').title()}",
                on=pack not in packs_off,
            )
        )
    return items


def _tiles(db: Session, now: datetime) -> list[MiraAdminTile]:
    today = today_ist()
    since = now - timedelta(days=7)
    questions_today = int(
        db.scalar(select(func.coalesce(func.sum(MiraUsageDaily.questions), 0)).where(MiraUsageDaily.day == today)) or 0
    )
    active_today = int(
        db.scalar(
            select(func.count())
            .select_from(MiraUsageDaily)
            .where(MiraUsageDaily.day == today, MiraUsageDaily.questions > 0)
        )
        or 0
    )
    turns_7d = int(
        db.scalar(select(func.count()).select_from(MiraTurn).where(MiraTurn.created_at >= since)) or 0
    )
    jobs_7d = int(
        db.scalar(select(func.count()).select_from(MiraJob).where(MiraJob.created_at >= since)) or 0
    )
    return [
        MiraAdminTile(label="Questions today", value=_mask_count(questions_today)),
        MiraAdminTile(label="Active people today", value=_mask_count(active_today)),
        MiraAdminTile(label="Turns (7 days)", value=_mask_count(turns_7d)),
        MiraAdminTile(label="Jobs (7 days)", value=_mask_count(jobs_7d)),
    ]


def _topics(db: Session) -> list[MiraAdminTopic]:
    # Never select question_encrypted or blocks here.
    turn_rows = db.execute(select(MiraTurn.id, MiraTurn.skill_keys, MiraTurn.outcome)).all()
    feedback_rows = db.execute(select(MiraFeedback.turn_id, MiraFeedback.helpful)).all()
    feedback_by_turn: dict[object, list[bool]] = defaultdict(list)
    for turn_id, helpful in feedback_rows:
        feedback_by_turn[turn_id].append(bool(helpful))

    counts: dict[str, int] = defaultdict(int)
    fb_total: dict[str, int] = defaultdict(int)
    fb_yes: dict[str, int] = defaultdict(int)
    failed_counts: dict[str, int] = defaultdict(int)

    for turn_id, skill_keys, outcome in turn_rows:
        keys = skill_keys if isinstance(skill_keys, list) and skill_keys else ["general"]
        fb = feedback_by_turn.get(turn_id, [])
        for key in keys:
            name = str(key)
            counts[name] += 1
            if outcome in ("failed", "error"):
                failed_counts[name] += 1
            for val in fb:
                fb_total[name] += 1
                if val:
                    fb_yes[name] += 1

    topics: list[MiraAdminTopic] = []
    for key in sorted(counts, key=lambda k: (-counts[k], k)):
        total_fb = fb_total[key]
        helpful = round(fb_yes[key] * 100 / total_fb) if total_fb >= 5 else None
        note = "Some failed turns" if failed_counts[key] >= 5 else ""
        topics.append(
            MiraAdminTopic(
                label=key,
                count=_mask_count(counts[key]),
                helpful=helpful,
                note=note,
            )
        )
    return topics


def _needs(db: Session) -> list[MiraAdminNeed]:
    items: list[MiraAdminNeed] = []
    explainers = int(
        db.scalar(
            select(func.count())
            .select_from(ContentVersion)
            .where(ContentVersion.kind == "mira_explainer", ContentVersion.status.in_(("draft", "approved")))
        )
        or 0
    )
    if explainers:
        items.append(
            MiraAdminNeed(
                title="Explainers in review",
                detail=f"{_mask_count(explainers)} waiting",
                href="/admin/content",
            )
        )

    consents = int(
        db.scalar(
            select(func.count())
            .select_from(ContentVersion)
            .where(
                ContentVersion.kind == "consent",
                ContentVersion.key.in_(CONSENT_KEYS),
                ContentVersion.status.in_(("draft", "approved")),
            )
        )
        or 0
    )
    if consents:
        items.append(
            MiraAdminNeed(
                title="Mira consent drafts",
                detail=f"{_mask_count(consents)} not published",
                href="/admin/content",
            )
        )

    releases = int(
        db.scalar(
            select(func.count())
            .select_from(MiraModelRelease)
            .where(MiraModelRelease.approved_by.is_(None))
        )
        or 0
    )
    if releases:
        items.append(
            MiraAdminNeed(
                title="Model release waiting",
                detail=f"{_mask_count(releases)} awaiting approval",
                href="/admin/mira",
            )
        )
    return items


def _health(db: Session, now: datetime) -> list[MiraAdminHealth]:
    since = now - timedelta(days=7)
    durations = [
        int(ms)
        for ms in db.scalars(
            select(MiraTurn.duration_ms).where(MiraTurn.created_at >= since, MiraTurn.duration_ms.is_not(None))
        ).all()
    ]
    avg_ms = round(sum(durations) / len(durations)) if durations else None
    failed_turns = int(
        db.scalar(
            select(func.count())
            .select_from(MiraTurn)
            .where(MiraTurn.created_at >= since, MiraTurn.outcome.in_(("failed", "error")))
        )
        or 0
    )
    failed_jobs = int(
        db.scalar(
            select(func.count())
            .select_from(DegradedPart)
            .where(DegradedPart.feature == 'mira', DegradedPart.last_seen >= now - timedelta(hours=24),
                   DegradedPart.kind.in_(('nightly_part_failed', 'watch_failed', 'reminder_failed',
                                          'job_followup_failed', 'job_recovered', 'job_file_cleanup',
                                          'statement_journal_failed', 'statement_followup_failed',
                                          'briefing_job_failed', 'world_job_failed', 'jobs_expire_failed')))
        )
        or 0
    )
    return [
        MiraAdminHealth(
            label="Model mode",
            value="Full" if flag_enabled(db, "mira_model") else "Quick",
            ok=True,
        ),
        MiraAdminHealth(
            label="Average turn time",
            value=f"{avg_ms} ms" if avg_ms is not None else "—",
            ok=avg_ms is None or avg_ms < 6000,
        ),
        MiraAdminHealth(
            label="Failed turns (7d)",
            value=str(_mask_count(failed_turns)),
            ok=failed_turns == 0,
        ),
        MiraAdminHealth(
            label="Failed tasks (24 hours)",
            value=str(_mask_count(failed_jobs)),
            ok=failed_jobs == 0,
        ),
    ]


def _limits(db: Session) -> MiraAdminLimits:
    today = today_ist()
    return MiraAdminLimits(
        questions_a_day=get_setting(db, "mira.questions_a_day", DAILY_QUESTIONS, on=today),
        characters=get_setting(db, "mira.characters", MAX_CHARACTERS, on=today),
    )


def _testers(db: Session, q: str | None = None) -> list[MiraAdminTester]:
    flag = _latest_flag(db, "mira")
    allow_set = set(flag.allow_list) if flag is not None else set()
    users = db.scalars(select(User).where(User.pending_deletion.is_(False)).order_by(User.created_at.desc()).limit(50)).all()
    user_ids = {u.id for u in users}
    digits = "".join(ch for ch in (q or "") if ch.isdigit())
    if len(digits) >= 4:
        matched = db.scalars(
            select(User)
            .where(User.pending_deletion.is_(False), User.phone_number.endswith(digits))
            .order_by(User.created_at.desc())
            .limit(50)
        ).all()
        for match in matched:
            if match.id not in user_ids:
                users.append(match)
                user_ids.add(match.id)
    if not users and not allow_set:
        return []
    for raw_id in allow_set:
        try:
            extra = db.get(User, UUID(str(raw_id)))
        except ValueError:
            extra = None
        if extra is not None and extra.id not in user_ids:
            users.append(extra)
            user_ids.add(extra.id)

    names = {
        row.user_id: row.name
        for row in db.scalars(
            select(HouseholdMember).where(
                HouseholdMember.user_id.in_(user_ids),
                HouseholdMember.relationship == Relationship.SELF,
            )
        ).all()
    }
    testers: list[MiraAdminTester] = []
    for user in users:
        raw_name = (names.get(user.id) or "").strip()
        first_name = raw_name.split()[0] if raw_name else "User"
        last2 = (user.phone_number or "")[-2:]
        label = f"{first_name} ••{last2}" if last2 else first_name
        uid = str(user.id)
        testers.append(MiraAdminTester(id=uid, label=label, on=uid in allow_set))
    testers.sort(key=lambda item: (not item.on, item.label.casefold(), item.id))
    return testers


def overview(db: Session, q: str | None = None) -> MiraAdminOverview:
    now = datetime.now(timezone.utc)
    return MiraAdminOverview(
        switches=_switches(db),
        tiles=_tiles(db, now),
        topics=_topics(db),
        needs=_needs(db),
        health=_health(db, now),
        limits=_limits(db),
        testers=_testers(db, q=q),
    )


def _write_setting_in_tx(db: Session, locked_actor: AdminUser, key: str, value: object, reason: str) -> None:
    today = today_ist()
    previous = _live_setting(db, key, today)
    before = _setting_view(previous) if previous is not None else {"key": key, "value": setting_spec(key).default}
    row = AppSetting(
        key=key,
        value=value,
        effective_from=today,
        reason=reason,
        set_by=str(locked_actor.id),
        approved_by=str(locked_actor.id) if locked_actor.role == "owner" else None,
    )
    db.add(row)
    db.flush()
    audit(db, locked_actor, "settings.propose", f"setting:{row.id}", before=before, after=_setting_view(row), reason=reason)


def set_switch(db: Session, actor: AdminUser, key: str, on: bool, reason: str | None = None) -> MiraAdminOverview:
    effective_reason = (reason or "").strip() or "Changed on the Mira page"
    flag_keys = {k for k, _ in _FLAG_LABELS}
    if key in flag_keys:
        current = _latest_flag(db, key)
        allow_list = list(current.allow_list) if current is not None else []
        row_id = propose_flag(db, actor, key, settings.environment, on, allow_list, reason=effective_reason)
        row = db.get(FeatureFlag, row_id, populate_existing=True)
        if row is not None and row.approved_by is None:
            raise SettingsError(409, "needs_approval")
    elif key.startswith("pack:"):
        pack = key.removeprefix("pack:")
        if pack not in _pack_names():
            raise SettingsError(400, "unknown_switch")
        with _change(db, actor, "settings.draft", effective_reason) as locked_actor:
            previous = _live_setting(db, "mira.packs_off", today_ist())
            packs_off = list(previous.value) if previous is not None and isinstance(previous.value, list) else []
            if on:
                packs_off = [p for p in packs_off if p != pack]
            elif pack not in packs_off:
                packs_off.append(pack)
            value = _normalize("mira.packs_off", sorted(set(packs_off)))
            _write_setting_in_tx(db, locked_actor, "mira.packs_off", value, effective_reason)
    else:
        raise SettingsError(400, "unknown_switch")
    return overview(db)


def set_limits(db: Session, actor: AdminUser, questions_a_day: int, characters: int) -> MiraAdminOverview:
    q_val = _normalize("mira.questions_a_day", questions_a_day)
    c_val = _normalize("mira.characters", characters)
    reason = "Updated Mira limits"
    with _change(db, actor, "settings.draft", reason) as locked_actor:
        _write_setting_in_tx(db, locked_actor, "mira.questions_a_day", q_val, reason)
        _write_setting_in_tx(db, locked_actor, "mira.characters", c_val, reason)
    return overview(db)


def set_testers(db: Session, actor: AdminUser, account_ids: list[str]) -> MiraAdminOverview:
    current = _latest_flag(db, "mira")
    current_on = current.on if current is not None else False
    row_id = propose_flag(
        db,
        actor,
        "mira",
        settings.environment,
        current_on,
        account_ids,
        reason="Updated Mira testers",
    )
    row = db.get(FeatureFlag, row_id, populate_existing=True)
    if row is not None and row.approved_by is None:
        raise SettingsError(409, "needs_approval")
    return overview(db)


def suggestions_summary(db: Session) -> list[MiraSuggestionMonth]:
    rows = db.execute(
        select(MiraSuggestion.created_at, MiraSuggestion.reaction, MiraSuggestion.later_result_json)
    ).all()
    buckets: dict[str, dict[str, int]] = defaultdict(
        lambda: {"shown": 0, "makes_sense": 0, "does_not": 0, "ahead": 0, "behind": 0, "waiting": 0}
    )
    for created_at, reaction, later_result in rows:
        month = created_at.strftime("%Y-%m")
        b = buckets[month]
        b["shown"] += 1
        if reaction == "useful":
            b["makes_sense"] += 1
        elif reaction == "not_useful":
            b["does_not"] += 1
        fund = later_result.get('fund_return_pct') if isinstance(later_result, dict) else None
        middle = later_result.get('category_middle_pct') if isinstance(later_result, dict) else None
        outcome = ('ahead' if Decimal(fund) >= Decimal(middle) else 'behind') if fund is not None and middle is not None else None
        if outcome == "ahead":
            b["ahead"] += 1
        elif outcome == "behind":
            b["behind"] += 1
        else:
            b["waiting"] += 1
    return [
        MiraSuggestionMonth(
            month=month,
            shown=_mask_count(b["shown"]),
            makes_sense=_mask_count(b["makes_sense"]),
            does_not=_mask_count(b["does_not"]),
            ahead=_mask_count(b["ahead"]),
            behind=_mask_count(b["behind"]),
            waiting=_mask_count(b["waiting"]),
        )
        for month, b in sorted(buckets.items(), reverse=True)
    ]
