import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, ForeignKey, Index, String, Uuid, false, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import (
    InvestorType,
    MemberNameSource,
    MemberOrigin,
    MemberPanConflict,
    MemberPanSource,
    Relationship,
    enum_column,
)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (Index("ix_users_deletion_scheduled_at", "deletion_scheduled_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    phone_number: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    onboarding_step: Mapped[str | None] = mapped_column(String)
    onboarding_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    investor_type: Mapped[InvestorType | None] = mapped_column(enum_column(InvestorType))
    # Six life goals, 1 to 6 per user (migration 0053 swapped the CHECK and
    # dropped the old single primary_goal column). Always ASSIGN a new list --
    # in-place .append() isn't tracked.
    # none_as_null: None must be SQL NULL -- a JSON null fails Postgres's
    # ck_users_primary_goals_allowed.
    primary_goals: Mapped[list[str] | None] = mapped_column(
        JSON(none_as_null=True).with_variant(JSONB(none_as_null=True), "postgresql")
    )
    pending_deletion: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    deletion_scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    contact_suggestions_dismissed: Mapped[list[str] | None] = mapped_column(
        JSON(none_as_null=True), nullable=True, default=list, server_default="[]",
    )


class UserWatchlist(Base):
    __tablename__ = "user_watchlist"
    __table_args__ = (Index("ix_user_watchlist_scheme_id", "scheme_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    scheme_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("schemes.id"), primary_key=True)
    added_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False,
                                             server_default=text("CURRENT_TIMESTAMP"))
    alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, server_default=text("false"))


class HouseholdMember(Base):
    __tablename__ = "household_members"
    # unique=True: enforces the "one PAN, one household member, system-wide"
    # invariant at the DB level, not just in application code, closing a
    # TOCTOU race where two concurrent imports of the same PAN under
    # different accounts could both see "no match" and both backfill
    # (Fix 6, 2026-09-18 whole-branch review). Unique + nullable is safe on
    # both SQLite and Postgres -- both allow multiple NULLs in a unique
    # index, so members with no PAN backfilled yet don't collide with each
    # other; only non-null hashes are constrained to be distinct, which is
    # exactly the semantic this invariant needs.
    __table_args__ = (
        Index("ix_household_members_pan_lookup_hash", "pan_lookup_hash", unique=True),
        CheckConstraint(
            "relationship IS NULL OR relationship <> 'other' OR relationship_other_label IS NOT NULL",
            name="ck_member_other_label",
        ),
        CheckConstraint(
            "(detected_pan_encrypted IS NULL) = (detected_pan_hash IS NULL)",
            name="ck_member_detected_pan_pair",
        ),
        CheckConstraint(
            "pan_conflict IS NULL OR detected_pan_hash IS NOT NULL",
            name="ck_member_pan_conflict_has_pan",
        ),
        # Non-unique by spec: the same detected PAN can sit on more than one
        # detected row of one user until those are merged.
        Index("ix_member_user_detected_pan_hash", "user_id", "detected_pan_hash"),
        Index(
            "ix_household_members_one_head_per_user",
            "user_id",
            unique=True,
            sqlite_where=text("is_head"),
            postgresql_where=text("is_head"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String, nullable=False)
    # NULL until the user picks one in the Complete profile popup (optional).
    relationship: Mapped[Relationship | None] = mapped_column(enum_column(Relationship))
    relationship_other_label: Mapped[str | None] = mapped_column(String)
    # Contact details only: unverified (no OTP) and not unique (decision Q8).
    phone_number: Mapped[str | None] = mapped_column(String)
    email: Mapped[str | None] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pan_encrypted: Mapped[str | None] = mapped_column(String)
    pan_lookup_hash: Mapped[str | None] = mapped_column(String)
    # Non-null = the PAN above is a *pending* upload-time claim that becomes
    # permanent on Confirm Import (set back to NULL) or is released on
    # discard/expiry. NULL with a PAN set = permanent. See
    # app/services/import_/pan_claims.py.
    pan_pending_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    origin: Mapped[MemberOrigin] = mapped_column(
        enum_column(MemberOrigin), nullable=False,
        default=MemberOrigin.MANUAL, server_default=MemberOrigin.MANUAL.value,
    )
    name_source: Mapped[MemberNameSource] = mapped_column(
        enum_column(MemberNameSource), nullable=False,
        default=MemberNameSource.USER_ENTERED, server_default=MemberNameSource.USER_ENTERED.value,
    )
    name_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # use_alter + an explicit name (F4): imports.household_member_id already
    # points the other way, and without it SQLAlchemy can't order the
    # CREATE/DROP of the two tables on Postgres.
    detected_from_import_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(
            "imports.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_household_members_detected_from_import_id",
        )
    )
    pan_source: Mapped[MemberPanSource | None] = mapped_column(enum_column(MemberPanSource))
    pan_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Only for a PAN another account holds (pan_conflict set): same
    # encrypt_pan / hash_pan as pan_encrypted, kept off the unique index.
    detected_pan_encrypted: Mapped[str | None] = mapped_column(String)
    detected_pan_hash: Mapped[str | None] = mapped_column(String)
    pan_conflict: Mapped[MemberPanConflict | None] = mapped_column(enum_column(MemberPanConflict))
    reminders_off_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    is_head: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=false()
    )
