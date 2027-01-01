import hashlib
import json

from sqlalchemy import delete, select

from app.models.enums import ConsentAction, ConsentDocumentType, ConsentPurpose, Relationship
from app.models.mira import (MiraBriefing, MiraFeedback, MiraInvestigation, MiraJob,
                             MiraJobStep, MiraMemory, MiraPreference, MiraReceipt,
                             MiraSuggestion, MiraThread, MiraTurn, MiraUsageDaily)
from app.models.user import HouseholdMember
from app.services.admin import content
from app.services.legal.consent import latest_state, record_consent
from app.services.legal.registry import LegalDocument
from app.services.mira.dates import today_ist
from app.services.mira.errors import MiraError
from app.services.mira.head_change import on_hold
from app.services.mira.limits import DAILY_QUESTIONS
from app.services.mira.schemas import ConsentKey, ConsentText, Lang, MiraStatus
from app.services.settings import flag_enabled, get_setting

CONSENT_KEYS = ('mira', 'mira_journal', 'mira_vault', 'mira_voice', 'mira_pictures', 'mira_training')


def _published(db, key):
    row = content.current(db, 'consent', key, on=today_ist())
    if row is None:
        return None
    text = json.dumps(row.body, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return LegalDocument(ConsentDocumentType(key), str(row.version), key,
                         (ConsentPurpose(key),), text, hashlib.sha256(text.encode()).hexdigest())


def consent_texts(db, language: Lang) -> list[ConsentText]:
    """What the person reads before saying yes. A key without a published text is left out: it cannot be given."""
    texts = []
    for key in CONSENT_KEYS:
        row = content.current(db, 'consent', key, on=today_ist())
        body = row.body if row is not None and isinstance(row.body, dict) else {}
        text = (body.get('text_hi') if language == 'hi' else None) or body.get('text')
        if text:
            title, _, rest = text.strip().partition('\n')
            texts.append(ConsentText(key=key, version=str(row.version), title=title, body=rest.strip()))
    return texts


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
    today = today_ist()
    enabled = flag_enabled(db, 'mira', account_id=user.id)
    usage = db.get(MiraUsageDaily, (user.id, today))
    daily_limit = get_setting(db, 'mira.questions_a_day', DAILY_QUESTIONS, on=today)
    voice_on = enabled and flag_enabled(db, 'mira_voice', account_id=user.id)
    pictures_on = enabled and flag_enabled(db, 'mira_pictures', account_id=user.id)
    offer = [key for key, on in (('mira_voice', voice_on), ('mira_pictures', pictures_on))
             if on and consent['mira'] and consent[key] is None and _published(db, key) is not None]
    name = db.scalar(select(HouseholdMember.name).where(
        HouseholdMember.user_id == user.id, HouseholdMember.relationship == Relationship.SELF)) or ''
    return MiraStatus(
        enabled=enabled, mode='full' if flag_enabled(db, 'mira_model', account_id=user.id) else 'quick',
        language=pref.language if pref else 'en', consent=consent,
        suggestions=enabled and flag_enabled(db, 'mira_suggestions', account_id=user.id),
        voice=voice_on and bool(consent['mira_voice']),
        pictures=pictures_on and bool(consent['mira_pictures']),
        questions_left=max(0, daily_limit - (usage.questions if usage else 0)),
        popup=pref.show_popup if pref else True, name=name,
        saved_chats_days=pref.saved_chats_days if pref else None,
        remember_facts=pref.remember_facts if pref else True, offer=offer,
    )


def set_preferences(db, user, *, language: Lang | None = None, popup: bool | None = None,
                    saved_chats_days: int | None = None, remember_facts: bool | None = None) -> MiraStatus:
    """`saved_chats_days` 0 turns saving off, and the saved chats go at once."""
    pref = _ensure_preference(db, user.id)
    if language is not None:
        pref.language = language
    if popup is not None:
        pref.show_popup = popup
    if remember_facts is not None:
        pref.remember_facts = remember_facts
    if saved_chats_days == 0:
        if pref.saved_chats_days is not None:
            _erase_threads(db, user)
        pref.saved_chats_days = None
    elif saved_chats_days is not None:
        pref.saved_chats_days = saved_chats_days
    db.flush()
    return load_status(db, user)


def _ensure_preference(db, user_id):
    pref = db.get(MiraPreference, user_id)
    if pref is None:
        if db.get_bind().dialect.name == 'postgresql':
            from sqlalchemy.dialects.postgresql import insert
        else:
            from sqlalchemy.dialects.sqlite import insert
        db.execute(insert(MiraPreference).values(user_id=user_id).on_conflict_do_nothing(index_elements=['user_id']))
        pref = db.get(MiraPreference, user_id, populate_existing=True)
    return pref


def _erase_threads(db, user):
    turns = select(MiraTurn.id).where(MiraTurn.user_id == user.id)
    db.execute(delete(MiraFeedback).where(MiraFeedback.turn_id.in_(turns)))
    for cls in (MiraReceipt, MiraTurn, MiraThread):
        db.execute(delete(cls).where(cls.user_id == user.id))


def has_saved_data(db, user) -> bool:
    """Saved chats or memories: what "delete everything" on the settings page deletes."""
    if on_hold(db, user.id):
        return False
    return any(db.scalar(select(cls.id).where(cls.user_id == user.id, *more).limit(1)) is not None
               for cls, more in ((MiraThread, (MiraThread.saved.is_(True),)), (MiraMemory, (MiraMemory.confirmed_at.is_not(None),))))


def _erase_chats(db, user):
    briefings = select(MiraBriefing.id).where(MiraBriefing.user_id == user.id)
    jobs = select(MiraJob.id).where(MiraJob.user_id == user.id, MiraJob.status != 'done')
    _erase_threads(db, user)
    db.execute(delete(MiraInvestigation).where(MiraInvestigation.briefing_id.in_(briefings)))
    db.execute(delete(MiraJobStep).where(MiraJobStep.job_id.in_(jobs)))
    for cls in (MiraMemory, MiraBriefing, MiraSuggestion):
        db.execute(delete(cls).where(cls.user_id == user.id))
    db.execute(delete(MiraJob).where(MiraJob.user_id == user.id, MiraJob.status != 'done'))


def set_consent(db, user, key: ConsentKey, given: bool, evidence, version: str | None = None) -> MiraStatus:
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
        if given and version is not None and version != doc.version:
            raise MiraError('changed', language)  # a newer text was published while they were reading
        if doc is None and (previous := state.get(ConsentPurpose(item))) is not None:
            doc = LegalDocument(previous.document_type, previous.document_version, item,
                                (ConsentPurpose(item),), '', previous.document_sha256)
        if doc is not None:
            documents.append(doc)
    if key == 'mira' and given and on_hold(db, user.id):
        _erase_chats(db, user)           # the chats of the head before this one
    record_consent(db, user_id=user.id, documents=documents,
                   action=ConsentAction.GIVEN if given else ConsentAction.WITHDRAWN,
                   surface='mira', evidence=evidence)
    if key == 'mira' and given:
        _ensure_preference(db, user.id)
    if key == 'mira' and not given:
        _erase_chats(db, user)
    db.flush()
    return load_status(db, user)
