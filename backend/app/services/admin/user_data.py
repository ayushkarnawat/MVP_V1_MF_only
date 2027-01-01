"""Account-scoped export registry; no temporary archive or object-store write."""
import io
import json
import re
import uuid
import zipfile
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from enum import Enum

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.assets import (AssetReminderState, Asset, AssetOwner, AssetCashFlow, AssetValuation, AssetLiability, LiabilityBalance, GoldDetail, PropertyDetail, PropertyRecurringItem, PropertyReferenceValue)
from app.models.admin_modules import AdminNote, EmailEvent, PrivacyRequest
from app.models.analytics import AnalyticsRecomputeStatus, AnalyticsSection
from app.models.auth import AuthIdentity, ContactChangeEvent, HeadChangeRequest, OtpRequest, PendingIdentityVerification, Session as UserSession
from app.models.consent import ConsentRecord
from app.models.mira import (MiraThread, MiraTurn, MiraReceipt, MiraFeedback, MiraUsageDaily, MiraPreference, MiraMemory, MiraWatch, UserReminder, MiraBriefing, MiraGoalProfile, MiraSuggestion, MiraInvestigation, MiraPitch, MiraPromise, MiraJob, MiraJobStep, MiraOutgoing)
from app.models.contacts import Contact
from app.models.folio import Folio
from app.models.folio_fact import FolioFact, FolioFactHistory
from app.models.imports import Import
from app.models.journal import (JournalAttachment, JournalCollection, JournalNote, JournalNoteLink,
                                JournalNoteType, JournalNoteVersion, PortfolioEvent)
from app.models.stored_objects import StoredObject
from app.models.member_coverage import FolioSighting, MemberCoverage
from app.models.member_history import HouseholdMemberMerge, HouseholdMemberNameChange
from app.models.mfc_hit import MfcHit
from app.models.notifications import Notification, NotificationDelivery, NotificationPreference
from app.models.snapshot import PortfolioSnapshot
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from app.models.tax import MemberTaxProfile
from app.models.user import HouseholdMember, User, UserWatchlist
from app.models.vault import StatementInbox, StatementInboxItem, StatementPassword, StatementRequest, VaultDocument
from app.services.contacts import privacy as contacts_privacy


@dataclass(frozen=True)
class UserTable:
    model: type[Base]
    owner_column: str
    export: bool


# Children precede their parents. The registry also drives cleanup before the
# existing cascade, which remains responsible for retained CAS file deletion.
USER_DATA = (
    UserTable(MiraOutgoing, "user_id", True),
    UserTable(MiraJobStep, "job_id", True),
    UserTable(MiraJob, "user_id", True),
    UserTable(MiraPromise, "user_id", True),
    UserTable(MiraPitch, "user_id", True),
    UserTable(MiraInvestigation, "briefing_id", True),
    UserTable(MiraSuggestion, "user_id", True),
    UserTable(MiraGoalProfile, "user_id", True),
    UserTable(MiraBriefing, "user_id", True),
    UserTable(UserReminder, "user_id", True),
    UserTable(MiraWatch, "user_id", True),
    UserTable(MiraMemory, "user_id", True),
    UserTable(MiraPreference, "user_id", True),
    UserTable(MiraUsageDaily, "user_id", True),
    UserTable(MiraFeedback, "turn_id", True),
    UserTable(MiraReceipt, "user_id", True),
    UserTable(MiraTurn, "user_id", True),
    UserTable(MiraThread, "user_id", True),

    UserTable(AssetReminderState, "asset_id", True),
    UserTable(LiabilityBalance, "liability_id", True),
    UserTable(AssetOwner, "asset_id", True),
    UserTable(AssetCashFlow, "asset_id", True),
    UserTable(AssetValuation, "asset_id", True),
    UserTable(GoldDetail, "asset_id", True),
    UserTable(PropertyDetail, "asset_id", True),
    UserTable(PropertyRecurringItem, "asset_id", True),
    UserTable(PropertyReferenceValue, "asset_id", True),
    UserTable(AssetLiability, "asset_id", True),
    UserTable(Asset, "user_id", True),
    UserTable(JournalAttachment, "note_id", True), UserTable(JournalNoteLink, "note_id", True),
    UserTable(JournalNoteVersion, "note_id", True), UserTable(PortfolioEvent, "user_id", True),
    UserTable(JournalNote, "user_id", True), UserTable(JournalNoteType, "user_id", True),
    UserTable(JournalCollection, "user_id", True),
    UserTable(StatementInboxItem, "user_id", True),
    UserTable(StatementRequest, "user_id", True),
    UserTable(StatementPassword, "user_id", True),
    UserTable(VaultDocument, "user_id", True),
    UserTable(StatementInbox, "user_id", True),
    UserTable(StoredObject, "owner_user_id", True),
    UserTable(EmailEvent, "delivery_id", True),
    UserTable(NotificationDelivery, "account_id", True),
    UserTable(NotificationPreference, "account_id", True),
    UserTable(UserWatchlist, "user_id", True),
    UserTable(Notification, "account_id", True),
    UserTable(FolioFactHistory, "folio_id", True), UserTable(FolioFact, "folio_id", True),
    UserTable(FolioSighting, "folio_id", True), UserTable(MemberCoverage, "member_id", True),
    UserTable(SourceDifference, "member_id", True), UserTable(MfcHit, "user_id", True),
    UserTable(TransactionImport, "import_id", True), UserTable(Transaction, "folio_id", True),
    UserTable(Contact, "user_id", True),
    UserTable(HouseholdMemberNameChange, "household_member_id", True),
    UserTable(HouseholdMemberMerge, "user_id", True),
    UserTable(AnalyticsSection, "user_id", True), UserTable(AnalyticsRecomputeStatus, "user_id", True),
    UserTable(PortfolioSnapshot, "household_member_id", True),
    UserTable(Folio, "household_member_id", True), UserTable(Import, "household_member_id", True),
    UserTable(HeadChangeRequest, "user_id", False), UserTable(ContactChangeEvent, "user_id", False),
    UserTable(UserSession, "user_id", True), UserTable(AuthIdentity, "user_id", True),
    UserTable(PendingIdentityVerification, "matched_user_id", False),
    UserTable(OtpRequest, "identifier", False),
    UserTable(AdminNote, "account_id", False), UserTable(PrivacyRequest, "account_id", False),
    UserTable(ConsentRecord, "user_id", True),
    UserTable(MemberTaxProfile, "member_id", True),
    UserTable(HouseholdMember, "user_id", True), UserTable(User, "id", True),
)
EXCLUDED: dict[str, str] = {
    "auth_request_guard":"Hashed, address-scoped abuse controls; no account foreign key.",
    "account_deletion_surveys":"Anonymous feedback has no account identifier.",
    "admin_audit_log":"Immutable internal security evidence, retained after account erasure.",
    "email_suppressions":"Shared address suppression prevents future delivery; no account ownership.",
}

_FIELDS = {

    "mira_threads":"id user_id member_scope page_context slots saved created_at last_turn_at expires_at",
    "mira_turns":"id thread_id user_id language route_step skill_keys blocks outcome model_version duration_ms created_at",
    "mira_receipts":"id turn_id user_id skill_key skill_version inputs figures data_dates missing rule_version",
    "mira_feedback":"id turn_id helpful reason_code created_at",
    "mira_usage_daily":"user_id day questions model_questions model_ms",
    "mira_preferences":"user_id language last_seen_at show_popup saved_chats_days remember_facts updated_at",
    "mira_memories":"id user_id kind source_turn_id confirmed_at",
    "mira_watches":"id user_id member_id skill_key inputs condition active last_checked_at last_fired_at",
    "user_reminders":"id user_id member_id title link next_on repeat channels active",
    "mira_briefings":"id user_id since until facts_json model shown_at reaction",
    "mira_goal_profiles":"id user_id member_id goal name amount target_date movable included comfort emergency_months updated_at",
    "mira_suggestions":"id user_id kind scheme_id amount reasons_json risks_json rule_version score_as_of reaction later_result_json created_at",
    "mira_investigations":"id briefing_id recipe guesses_json checks_json open_points later_result",
    "mira_pitches":"id user_id member_id source_kind claims checks rule_version created_at",
    "mira_promises":"id pitch_id user_id member_id claim_key promised told_on vault_document_id found status return_by",
    "mira_jobs":"id user_id member_id kind status source created_at confirmed_at expires_at",
    "mira_job_steps":"id job_id step_no action target_kind target_id done_at undone_at",
    "mira_outgoings":"id user_id member_id label frequency next_date source document_id ended_on",

    "asset_reminder_state":"id user_id asset_id kind value_date created_at",
    "assets":"id user_id asset_class subtype name status acquired_on acquired_on_precision cost_basis_kind entry_precision source created_at updated_at",
    "asset_owners":"id asset_id household_member_id external_label share_pct",
    "asset_cash_flows":"id asset_id flow_date kind item_label quantity unit_price amount charges source is_estimate note",
    "asset_valuations":"id asset_id as_of value source note entered_by created_at",
    "asset_liabilities":"id asset_id lender original_amount start_date rate_pct tenure_months emi kind closed_on borrower_share_pct",
    "liability_balances":"id liability_id as_on outstanding source",
    "gold_details":"asset_id gold_type scheme_id isin sgb_series_id held_in form purity_code gross_weight_g fine_weight_g making_charges huid item_preset bought_online_discount pledged joint_note",
    "property_details":"asset_id group type occupancy pin locality city district state_code area_sqft area_basis display_unit possession_status tenure rr_zone_ref value_mode",
    "property_recurring_items":"id asset_id kind amount frequency from_date to_date deposit escalation_pct renewal_months vacancy_months_per_year",
    "property_reference_values":"id asset_id rate unit area_basis year zone_label source_label",
    "user_watchlist":"user_id scheme_id added_at alerts",
    "journal_attachments":"note_id stored_object_id kind name bytes",
    "journal_note_links":"note_id kind target_id is_explicit",
    "journal_note_versions":"note_id version title body_json saved_at",
    "portfolio_events":"id user_id member_id kind subject occurred_on facts from_history dismissed_at noted_by_note_id created_at",
    "journal_notes":"id user_id type custom_type_id title body_json body_text note_date tags pinned review_on snapshots version created_at updated_at deleted_at",
    "journal_note_types":"id user_id name colour template archived_at",
    "journal_collections":"id user_id name filter position",
    "stored_objects":"id owner_user_id member_id kind name mime size_bytes created_at deleted_at",
    "member_tax_profiles":"member_id regime slab_rate income_band residency updated_at",
    "vault_documents":"id user_id scope member_id member_ids folio_id scheme_id kind report_kind report_params source issuer title period_from period_to size pages status created_at deleted_at",
    "statement_requests":"id user_id member_id registrar folio_ids period_from period_to status requested_at overdue_notified_at closed_at closed_by_document_id",
    "statement_inboxes":"id user_id status created_at revoked_at last_received_at notify_attention",
    "statement_inbox_items":"id inbox_id user_id received_at sender_domain sender_masked subject attachment_name outcome reasons document_id held_until dismissed_at",
    "statement_passwords":"id user_id member_id registrar sender_domain created_at last_used_at",
    "users":"id phone_number email created_at onboarding_step onboarding_completed_at investor_type primary_goals pending_deletion deletion_scheduled_at",
    "household_members":"id user_id name relationship relationship_other_label phone_number email created_at origin name_source name_updated_at is_head",
    "imports":"id household_member_id status source_cas_type statement_from_date statement_to_date new_transactions_count duplicate_transactions_count uploaded_at confirmed_at upload_group_id",
    "folios":"id household_member_id scheme_id folio_number arn_code plan_type plan_verified has_coverage_gap last_seen_as_of last_seen_source units_check units_check_diff units_check_on",
    "transactions":"id folio_id import_id type date amount units nav stamp_duty origin cost_source balance_units occurrence",
    "transaction_imports":"transaction_id transaction_date import_id",
    "household_member_name_changes":"id household_member_id old_name new_name reason import_id changed_at",
    "household_member_merges":"id user_id kept_member_id removed_member_id removed_member_name folios_moved transactions_dropped merged_at",
    "folio_facts":"folio_id fact state value reason source as_of import_id updated_at",
    "folio_fact_history":"id folio_id fact state value reason source as_of import_id superseded_at",
    "folio_sightings":"folio_id source as_of import_id",
    "member_coverage":"member_id source first_date covered_to last_import_id folios_seen updated_at",
    "source_differences":"id member_id folio_id import_id kind detail created_at resolved_at resolution",
    "mfc_hits":"id member_id user_id reserved_at",
    "analytics_sections":"user_id scope_key section household_member_id payload computed_at failed_at",
    "analytics_recompute_status":"user_id started_at generation",
    "portfolio_snapshots":"household_member_id snapshot_month total_value computed_at invested_value is_partial missing_scheme_ids data_version",
    "auth_identities":"id user_id provider email identifier_verified_at created_at last_used_at",
    "sessions":"id user_id auth_method created_at expires_at last_active_at",
    "notifications":"id account_id kind title body facts show_in_app created_at read_at",
    "notification_deliveries":"id notification_id account_id kind channel status attempts sent_at created_at",
    "notification_preferences":"id account_id kind channel on member_id snooze_until",
    "email_events":"id delivery_id kind permanent at",
    "consent_records":"id user_id action purpose_code document_type document_version recorded_at surface related_import_id",
}
_PRIVATE_KEY = re.compile(r"pan|secret|token|password|hash|encrypted|raw_parser|preview", re.I)
_PAN = re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b", re.I)


def _safe(value):
    if isinstance(value, dict):
        return {str(k):_safe(v) for k, v in value.items()
                if not _PRIVATE_KEY.search(str(k)) and str(k).lower() not in {"link", "url"}}
    if isinstance(value, (tuple, list)):
        return [_safe(v) for v in value]
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, (Decimal, uuid.UUID)):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, str):
        value = _PAN.sub("[removed]", value)
        value = re.sub(r"https?://[^\s\"'<>]+", "[link removed]", value, flags=re.I)
        return re.sub(r"\b(?:Bearer\s+|(?:access_token|refresh_token|token|password|secret)\s*[=:]\s*)[^\s&\"'<>]+",
                      "[removed]", value, flags=re.I)
    return value


def _scope(db: Session, account_id: uuid.UUID) -> dict[str, object]:
    assets = select(Asset.id).where(Asset.user_id == account_id)
    liabilities = select(AssetLiability.id).where(AssetLiability.asset_id.in_(assets))
    members = select(HouseholdMember.id).where(HouseholdMember.user_id == account_id)
    folios = select(Folio.id).where(Folio.household_member_id.in_(members))
    imports = select(Import.id).where(Import.household_member_id.in_(members))
    deliveries = select(NotificationDelivery.id).where(NotificationDelivery.account_id == account_id)
    notes = select(JournalNote.id).where(JournalNote.user_id == account_id)
    return {"turn_id":select(MiraTurn.id).where(MiraTurn.user_id == account_id),
            "briefing_id":select(MiraBriefing.id).where(MiraBriefing.user_id == account_id),
            "job_id":select(MiraJob.id).where(MiraJob.user_id == account_id), "owner_user_id":account_id, "note_id":notes, "id":account_id, "user_id":account_id, "account_id":account_id, "matched_user_id":account_id,
            "household_member_id":members, "member_id":members, "folio_id":folios,
            "import_id":imports, "delivery_id":deliveries, "asset_id":assets, "liability_id":liabilities}


def _condition(db: Session, entry: UserTable, account_id: uuid.UUID):
    if entry.owner_column == "identifier":
        user = db.get(User, account_id)
        if user is None:
            return False
        identities = db.scalars(select(AuthIdentity).where(AuthIdentity.user_id == account_id)).all()
        identifiers = {v for v in [user.email, user.phone_number, *(r.email for r in identities),
                       *(r.provider_subject for r in identities if r.provider.value in ("email_otp", "phone_otp"))] if v}
        return or_(OtpRequest.email.in_(identifiers), OtpRequest.phone_number.in_(identifiers))
    column = getattr(entry.model, entry.owner_column)
    scope = _scope(db, account_id)[entry.owner_column]
    return column == scope if isinstance(scope, uuid.UUID) else column.in_(scope)


def export_bytes(db: Session, account_id: uuid.UUID) -> bytes:
    if db.get(User, account_id) is None:
        raise LookupError("Account not found")
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as output:
        for entry in USER_DATA:
            if not entry.export:
                continue
            if entry.model is Contact:
                records = contacts_privacy.export_for_user(db, account_id)
            else:
                rows = db.scalars(select(entry.model).where(_condition(db, entry, account_id))
                    .order_by(*entry.model.__table__.primary_key.columns)).all()
                records = [{key:getattr(row, key) for key in _FIELDS[entry.model.__tablename__].split()} for row in rows]
                readable = {
                    MiraMemory: ('text_encrypted', 'text'), MiraTurn: ('question_encrypted', 'question'),
                    MiraBriefing: ('text_encrypted', 'text'), MiraPitch: ('text_encrypted', 'text'),
                    MiraOutgoing: ('amount_encrypted', 'amount'), MiraPromise: ('told_by_encrypted', 'told_by'),
                }.get(entry.model)
                if readable:
                    from app.services.import_.crypto import decrypt_bytes
                    source, target = readable
                    for row, record in zip(rows, records):
                        value = getattr(row, source)
                        record[target] = decrypt_bytes(value).decode() if value is not None else None
            output.writestr(entry.model.__tablename__+".json", json.dumps(_safe(records), ensure_ascii=False, allow_nan=False))
    return archive.getvalue()


def prepare_erasure(db: Session, account_id: uuid.UUID) -> None:
    """Remove newer dependents before the existing hard-delete/file cascade.

    Does not commit: a failed account cascade rolls all this cleanup back.
    """
    cleanup = {EmailEvent, NotificationDelivery, NotificationPreference, Notification, UserWatchlist,
               FolioFactHistory, FolioFact, FolioSighting, MemberCoverage, SourceDifference, MfcHit}
    for entry in USER_DATA:
        if entry.model is Contact:
            contacts_privacy.delete_for_user(db, account_id)
        elif entry.model in cleanup or entry.model.__module__ == "app.models.mira":
            db.query(entry.model).filter(_condition(db, entry, account_id)).delete(synchronize_session=False)


def remaining_account_rows(db: Session, account_id: uuid.UUID) -> bool:
    # Immutable consent and internal privacy records intentionally survive.
    retained = {ConsentRecord, PrivacyRequest}
    for entry in USER_DATA:
        if entry.model not in retained and entry.owner_column in {"id", "user_id", "account_id", "owner_user_id", "matched_user_id"}:
            if db.scalar(select(entry.model).where(_condition(db, entry, account_id)).limit(1)) is not None:
                return True
    return False
