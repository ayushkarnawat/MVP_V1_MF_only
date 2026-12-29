"""Reviewed, published explanations only. Callers own transactions."""
from datetime import date

from sqlalchemy import or_, select

from app.models.admin_modules import ContentVersion
from app.models.mira import MiraLibrarySection as Section
from app.services.admin import content
from app.services.mira.dates import today_ist
from app.services.mira.library_drafts import DRAFTS, REVIEW_DUE


def load_library_drafts(db, actor):
    content.authorize(actor)
    created = []
    for topic, en_heading, en_body, hi_heading, hi_body in DRAFTS:
        if db.scalar(select(ContentVersion.id).where(
                ContentVersion.kind == 'mira_explainer', ContentVersion.key == topic).limit(1)):
            continue
        body = {'en': {'heading': en_heading, 'body': en_body},
                'hi': {'heading': hi_heading, 'body': hi_body}, 'review_due_on': REVIEW_DUE}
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
