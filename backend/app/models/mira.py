"""Mira's account data and shared reference material."""
import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import (JSON, Boolean, CheckConstraint, Date, DateTime, ForeignKey,
                        Index, Integer, Numeric, String, Text, Uuid, text)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

JSON_TYPE = JSON().with_variant(JSONB(), "postgresql")
FTS_EXPRESSION = "to_tsvector('simple', coalesce(heading,'')||' '||coalesce(body,''))"


def now() -> datetime:
    return datetime.now(timezone.utc)


class Identified:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)


class Owned:
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)


class MemberScoped:
    member_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("household_members.id", ondelete="CASCADE"))


class MiraThread(Identified, Owned, Base):
    __tablename__ = "mira_threads"
    member_scope: Mapped[str | None] = mapped_column(String)
    page_context: Mapped[dict] = mapped_column(JSON_TYPE, default=dict)
    slots: Mapped[dict] = mapped_column(JSON_TYPE, default=dict)
    saved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_turn_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MiraTurn(Identified, Owned, Base):
    __tablename__ = "mira_turns"
    thread_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("mira_threads.id", ondelete="CASCADE"), index=True)
    question_encrypted: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(8))
    route_step: Mapped[str] = mapped_column(String(32))
    skill_keys: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    blocks: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    outcome: Mapped[str | None] = mapped_column(String)
    model_version: Mapped[str | None] = mapped_column(String)
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MiraReceipt(Identified, Owned, Base):
    __tablename__ = "mira_receipts"
    turn_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("mira_turns.id", ondelete="CASCADE"), index=True)
    skill_key: Mapped[str] = mapped_column(String)
    skill_version: Mapped[int] = mapped_column(Integer)
    inputs: Mapped[dict] = mapped_column(JSON_TYPE, default=dict)
    figures: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    data_dates: Mapped[dict] = mapped_column(JSON_TYPE, default=dict)
    missing: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    rule_version: Mapped[str] = mapped_column(String)


class MiraFeedback(Identified, Base):
    __tablename__ = "mira_feedback"
    turn_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("mira_turns.id", ondelete="CASCADE"), index=True)
    helpful: Mapped[bool] = mapped_column(Boolean)
    reason_code: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MiraUsageDaily(Base):
    __tablename__ = "mira_usage_daily"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    day: Mapped[date] = mapped_column(Date, primary_key=True)
    questions: Mapped[int] = mapped_column(Integer, default=0)
    model_questions: Mapped[int] = mapped_column(Integer, default=0)
    model_ms: Mapped[int] = mapped_column(Integer, default=0)


class MiraPreference(Base):
    __tablename__ = "mira_preferences"
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    language: Mapped[str] = mapped_column(String(8), default="en")
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    show_popup: Mapped[bool] = mapped_column(Boolean, default=True)
    saved_chats_days: Mapped[int | None] = mapped_column(Integer)  # None: not saved, gone after 24 hours
    remember_facts: Mapped[bool] = mapped_column(Boolean, default=True)  # each fact still needs its own yes
    busy_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))  # one question at a time, see limits.py
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class MiraLibrarySection(Identified, Base):
    __tablename__ = "mira_library_sections"
    __table_args__ = (Index("ix_mira_library_fts", text(FTS_EXPRESSION), postgresql_using="gin").ddl_if(dialect="postgresql"),)
    content_version_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"))
    topic_key: Mapped[str] = mapped_column(String)
    heading: Mapped[str] = mapped_column(Text)
    body: Mapped[str] = mapped_column(Text)
    language: Mapped[str] = mapped_column(String(8))
    review_due_on: Mapped[date | None] = mapped_column(Date)
    search_vector: Mapped[str | None] = mapped_column(Text)


class MiraModelRelease(Identified, Base):
    __tablename__ = "mira_model_releases"
    __table_args__ = (
        CheckConstraint("kind IN ('model','checker')", name="ck_mira_release_kind"),
        Index('uq_mira_release_active_kind', 'kind', unique=True,
              postgresql_where=text('active'), sqlite_where=text('active')),
    )
    kind: Mapped[str] = mapped_column(String, default='model', server_default='model')
    name: Mapped[str] = mapped_column(String)
    file_sha256: Mapped[str] = mapped_column(String(64))
    licence: Mapped[str] = mapped_column(String)
    test_scores: Mapped[dict] = mapped_column(JSON_TYPE, default=dict)
    active: Mapped[bool] = mapped_column(Boolean, default=False)
    approved_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("admin_users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MiraMemory(Identified, Owned, Base):
    __tablename__ = "mira_memories"
    __table_args__ = (CheckConstraint("kind IN ('name','tax','limit','goal','style')", name="ck_mira_memory_kind"),)
    kind: Mapped[str] = mapped_column(String)
    text_encrypted: Mapped[str] = mapped_column(Text)
    source_turn_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("mira_turns.id", ondelete="SET NULL"))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MiraWatch(Identified, Owned, MemberScoped, Base):
    __tablename__ = "mira_watches"
    skill_key: Mapped[str] = mapped_column(String)
    inputs: Mapped[dict] = mapped_column(JSON_TYPE, default=dict)
    condition: Mapped[dict] = mapped_column(JSON_TYPE, default=dict)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_fired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class UserReminder(Identified, Owned, MemberScoped, Base):
    __tablename__ = "user_reminders"
    title: Mapped[str] = mapped_column(Text)
    link: Mapped[str | None] = mapped_column(String)
    next_on: Mapped[date] = mapped_column(Date)
    repeat: Mapped[str | None] = mapped_column(String)
    channels: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class MiraBriefing(Identified, Owned, Base):
    __tablename__ = "mira_briefings"
    since: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    until: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    facts_json: Mapped[dict] = mapped_column(JSON_TYPE, default=dict)
    text_encrypted: Mapped[str | None] = mapped_column(Text)
    model: Mapped[str | None] = mapped_column(String)
    shown_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reaction: Mapped[str | None] = mapped_column(String)


class MiraWorldEvent(Identified, Base):
    __tablename__ = "mira_world_events"
    kind: Mapped[str] = mapped_column(String)
    title: Mapped[str] = mapped_column(Text)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    moves_json: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    source_urls: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    tags: Mapped[list] = mapped_column(JSON_TYPE, default=list)


class MiraGoalProfile(Identified, Owned, MemberScoped, Base):
    __tablename__ = "mira_goal_profiles"
    goal: Mapped[str] = mapped_column(String)
    name: Mapped[str] = mapped_column(String)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(24, 8))
    target_date: Mapped[date | None] = mapped_column(Date)
    movable: Mapped[bool] = mapped_column(Boolean, default=False)
    included: Mapped[bool] = mapped_column(Boolean, default=True)
    comfort: Mapped[str | None] = mapped_column(String)
    emergency_months: Mapped[int | None] = mapped_column(Integer)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MiraSuggestion(Identified, Owned, Base):
    __tablename__ = "mira_suggestions"
    kind: Mapped[str] = mapped_column(String)
    scheme_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("schemes.id", ondelete="SET NULL"))
    amount: Mapped[Decimal | None] = mapped_column(Numeric(24, 8))
    reasons_json: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    risks_json: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    rule_version: Mapped[str] = mapped_column(String)
    score_as_of: Mapped[date | None] = mapped_column(Date)
    reaction: Mapped[str | None] = mapped_column(String)
    later_result_json: Mapped[dict | None] = mapped_column(JSON_TYPE)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MiraInvestigation(Identified, Base):
    __tablename__ = "mira_investigations"
    briefing_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("mira_briefings.id", ondelete="CASCADE"), index=True)
    recipe: Mapped[str] = mapped_column(String)
    guesses_json: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    checks_json: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    open_points: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    later_result: Mapped[dict | None] = mapped_column(JSON_TYPE)


class MiraPitch(Identified, Owned, MemberScoped, Base):
    __tablename__ = "mira_pitches"
    source_kind: Mapped[str] = mapped_column(String)
    text_encrypted: Mapped[str] = mapped_column(Text)
    claims: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    checks: Mapped[list] = mapped_column(JSON_TYPE, default=list)
    rule_version: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class MiraPromise(Identified, Owned, MemberScoped, Base):
    __tablename__ = "mira_promises"
    pitch_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("mira_pitches.id", ondelete="CASCADE"))
    claim_key: Mapped[str] = mapped_column(String)
    promised: Mapped[str | None] = mapped_column(Text)
    told_on: Mapped[date | None] = mapped_column(Date)
    told_by_encrypted: Mapped[str | None] = mapped_column(Text)
    vault_document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vault_documents.id", ondelete="SET NULL"))
    found: Mapped[dict | None] = mapped_column(JSON_TYPE)
    status: Mapped[str] = mapped_column(String, default="open")
    return_by: Mapped[date | None] = mapped_column(Date)


class MiraJob(Identified, Owned, MemberScoped, Base):
    __tablename__ = "mira_jobs"
    kind: Mapped[str] = mapped_column(String)
    status: Mapped[str] = mapped_column(String)
    preview_encrypted: Mapped[str | None] = mapped_column(Text)
    preview_hash: Mapped[str | None] = mapped_column(String(64))
    source: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MiraJobStep(Identified, Base):
    __tablename__ = "mira_job_steps"
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("mira_jobs.id", ondelete="CASCADE"), index=True)
    step_no: Mapped[int] = mapped_column(Integer)
    action: Mapped[str] = mapped_column(String)
    target_kind: Mapped[str] = mapped_column(String)
    target_id: Mapped[str | None] = mapped_column(String)
    before_encrypted: Mapped[str | None] = mapped_column(Text)
    done_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    undone_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class MiraOutgoing(Identified, Owned, MemberScoped, Base):
    __tablename__ = "mira_outgoings"
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, server_default=text('CURRENT_TIMESTAMP'))
    label: Mapped[str] = mapped_column(String)
    amount_encrypted: Mapped[str] = mapped_column(Text)
    frequency: Mapped[str] = mapped_column(String)
    next_date: Mapped[date] = mapped_column(Date)
    source: Mapped[str | None] = mapped_column(String)
    document_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("vault_documents.id", ondelete="SET NULL"))
    ended_on: Mapped[date | None] = mapped_column(Date)
