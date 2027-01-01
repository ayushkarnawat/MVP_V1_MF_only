"""Reviewed, published explanations only. Callers own transactions."""
from datetime import date

from sqlalchemy import or_, select

from app.models.admin_modules import ContentVersion
from app.models.mira import MiraLibrarySection as Section
from app.services.admin import content
from app.services.mira.dates import today_ist
from app.services.mira.library_drafts import DRAFTS, REVIEW_DUE
from app.services.mira.templates.consent import CONSENT


def _explainer(en_heading, en_body, hi_heading, hi_body):
    return {'en': {'heading': en_heading, 'body': en_body},
            'hi': {'heading': hi_heading, 'body': hi_body}, 'review_due_on': REVIEW_DUE}


def load_consent_drafts(db, actor):
    """The six permission texts as drafts. A person approves and publishes them in Admin: no code path does."""
    created = []
    for key, text in CONSENT.items():
        if db.scalar(select(ContentVersion.id).where(
                ContentVersion.kind == 'consent', ContentVersion.key == key).limit(1)):
            continue
        created.append(content.draft(db, actor, kind='consent', key=key, body={'text': text['en'], 'text_hi': text['hi']},
                                     effective_from=today_ist(), reason='Seed Mira consent for legal review',
                                     needs_legal_ok=True))
    return created


def publish_library_drafts(db, actor):
    """Approve and publish the explainers that still have the wording the owner approved; returns how many."""
    content.authorize(actor, 'settings.approve')
    wording = {topic: _explainer(*texts) for topic, *texts in DRAFTS}
    rows = [row for row in db.scalars(select(ContentVersion).where(
                ContentVersion.kind == 'mira_explainer', ContentVersion.status == 'draft').order_by(ContentVersion.id))
            if row.body == wording.get(row.key)]
    for row in rows:
        content.approve(db, actor, row.id, reason='Wording approved by the owner on 29 December 2026')
        content.publish(db, actor, row.id, reason='Wording approved by the owner on 29 December 2026')
    return len(rows)


def load_library_drafts(db, actor):
    content.authorize(actor)
    created = []
    for topic, en_heading, en_body, hi_heading, hi_body in DRAFTS:
        if db.scalar(select(ContentVersion.id).where(
                ContentVersion.kind == 'mira_explainer', ContentVersion.key == topic).limit(1)):
            continue
        body = _explainer(en_heading, en_body, hi_heading, hi_body)
        row = content.draft(db, actor, kind='mira_explainer', key=topic, body=body,
                            effective_from=today_ist(), reason='Seed Mira explanations for review', needs_legal_ok=True)
        for language in ('en', 'hi'):
            db.add(Section(content_version_id=row.id, topic_key=topic, language=language,
                           **body[language], review_due_on=date.fromisoformat(REVIEW_DUE)))
        created.append(row)
    db.flush()
    return created


def find_section(db, topic, language) -> Section | None:
    on = today_ist()
    # A later published revision supersedes an old one, including when its review expired.
    current = content.current(db, 'mira_explainer', topic, on=on)
    if current is None or current.approved_by is None:
        return None
    return db.scalar(select(Section).where(
        Section.content_version_id == current.id, Section.topic_key == topic, Section.language == language,
        or_(Section.review_due_on.is_(None), Section.review_due_on >= on)).order_by(Section.id).limit(1))
