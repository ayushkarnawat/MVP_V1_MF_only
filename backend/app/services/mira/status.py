import hashlib
import json

from sqlalchemy import delete, select

from app.models.admin_modules import ContentVersion
from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose, Relationship
from app.models.mira import (MiraBriefing, MiraFeedback, MiraInvestigation, MiraJob,
                             MiraJobStep, MiraMemory, MiraPreference, MiraReceipt,
                             MiraThread, MiraTurn, MiraUsageDaily)
from app.models.user import HouseholdMember
from app.services.legal.consent import latest_state, record_consent
from app.services.legal.registry import LegalDocument
from app.services.mira.dates import today_ist
from app.services.mira.errors import MiraError
from app.services.mira.schemas import ConsentKey, Lang, MiraStatus
from app.services.settings import flag_enabled

CONSENT_KEYS = ('mira', 'mira_journal', 'mira_vault', 'mira_voice', 'mira_pictures', 'mira_training')


def _published(db, key):
    row = db.scalar(select(ContentVersion).where(
        ContentVersion.kind == 'consent', ContentVersion.key == key,
        ContentVersion.status == 'published', ContentVersion.effective_from <= today_ist(),
    ).order_by(ContentVersion.version.desc()).limit(1))
    if row is None:
        return None
    content = json.dumps(row.body, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return LegalDocument(ConsentDocumentType(key), str(row.version), key,
                         (ConsentPurpose(key),), content, hashlib.sha256(content.encode()).hexdigest())


def load_status(db, user) -> MiraStatus:
    pref = db.get(MiraPreference, user.id)
    state = latest_state(db, user.id)
    consent = dict.fromkeys(CONSENT_KEYS)
    for key in CONSENT_KEYS:
        doc, row = _published(db, key), state.get(ConsentPurpose(key))
        if (doc is not None and row is not None and row.action == ConsentAction.GIVEN
                and row.document_type == doc.document_type and row.document_version == doc.version
                and row.document_sha256 == doc.sha256):
            consent[key] = row.recorded_at.isoformat()
    if consent['mira'] is None:
        consent = dict.fromkeys(CONSENT_KEYS)
    enabled = flag_enabled(db, 'mira', account_id=user.id)
    usage = db.get(MiraUsageDaily, (user.id, today_ist()))
    name = db.scalar(select(HouseholdMember.name).where(
        HouseholdMember.user_id == user.id, HouseholdMember.relationship == Relationship.SELF)) or ''
    return MiraStatus(
        enabled=enabled, mode='full' if flag_enabled(db, 'mira_model', account_id=user.id) else 'quick',
        language=pref.language if pref else 'en', consent=consent,
        suggestions=enabled and flag_enabled(db, 'mira_suggestions', account_id=user.id),
        voice=enabled and bool(consent['mira_voice']) and flag_enabled(db, 'mira_voice', account_id=user.id),
        pictures=enabled and bool(consent['mira_pictures']) and flag_enabled(db, 'mira_pictures', account_id=user.id),
        questions_left=max(0, 60 - (usage.questions if usage else 0)),
        popup=pref.show_popup if pref else True, name=name,
    )


def set_preferences(db, user, *, language: Lang | None = None, popup: bool | None = None) -> MiraStatus:
    pref = db.get(MiraPreference, user.id)
    if pref is None:
        pref = MiraPreference(user_id=user.id)
        db.add(pref)
    if language is not None:
        pref.language = language
    if popup is not None:
        pref.show_popup = popup
    db.flush()
    return load_status(db, user)


def _erase_chats(db, user):
    turns = select(MiraTurn.id).where(MiraTurn.user_id == user.id)
    briefings = select(MiraBriefing.id).where(MiraBriefing.user_id == user.id)
    jobs = select(MiraJob.id).where(MiraJob.user_id == user.id, MiraJob.status != 'done')
    db.execute(delete(MiraFeedback).where(MiraFeedback.turn_id.in_(turns)))
    db.execute(delete(MiraInvestigation).where(MiraInvestigation.briefing_id.in_(briefings)))
    db.execute(delete(MiraJobStep).where(MiraJobStep.job_id.in_(jobs)))
    for cls in (MiraReceipt, MiraMemory, MiraTurn, MiraThread, MiraBriefing):
        db.execute(delete(cls).where(cls.user_id == user.id))
    db.execute(delete(MiraJob).where(MiraJob.user_id == user.id, MiraJob.status != 'done'))


def set_consent(db, user, key: ConsentKey, given: bool, evidence) -> MiraStatus:
    if key not in CONSENT_KEYS:
        raise MiraError('not_found', load_status(db, user).language)
    language = load_status(db, user).language
    if given and (key != 'mira' and load_status(db, user).consent['mira'] is None):
        raise MiraError('consent_needed', language)
    keys = CONSENT_KEYS if key == 'mira' and not given else (key,)
    state = latest_state(db, user.id)
    documents = []
    for item in keys:
        doc = _published(db, item)
        if given and doc is None:
            raise MiraError('consent_needed', language)
        if doc is None and (previous := state.get(ConsentPurpose(item))) is not None:
            doc = LegalDocument(previous.document_type, previous.document_version, item,
                                (ConsentPurpose(item),), '', previous.document_sha256)
        if doc is not None:
            documents.append(doc)
    record_consent(db, user_id=user.id, documents=documents,
                   action=ConsentAction.GIVEN if given else ConsentAction.WITHDRAWN,
                   surface='mira', evidence=evidence)
    if key == 'mira' and not given:
        _erase_chats(db, user)
    db.flush()
    return load_status(db, user)
