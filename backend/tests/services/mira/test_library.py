from datetime import date, timedelta

import pytest
from sqlalchemy import select

from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.mira import MiraLibrarySection
from app.services.admin import content


@pytest.fixture
def actor(db_session):
    row = AdminUser(name='Invented Editor', email='editor@example.test', role='owner', status='active')
    db_session.add(row)
    db_session.flush()
    return row


def test_drafts_are_loaded_once_without_publication(db_session, actor):
    from app.services.mira.library import load_library_drafts
    from app.services.mira.library_drafts import DRAFTS
    assert len(load_library_drafts(db_session, actor)) == 40
    assert load_library_drafts(db_session, actor) == []
    versions = list(db_session.scalars(select(ContentVersion)))
    assert len(versions) == 40 and {r.status for r in versions} == {'draft'}
    assert all(r.approved_by is None and r.published_at is None for r in versions)
    sections = list(db_session.scalars(select(MiraLibrarySection)))
    assert len(sections) == 80
    for topic, heading, body, hi_heading, hi_body in DRAFTS:
        assert {(s.language, s.heading, s.body) for s in sections if s.topic_key == topic} == {
            ('en', heading, body), ('hi', hi_heading, hi_body)}


def test_unapproved_or_expired_section_is_not_used(db_session, actor):
    from app.services.mira.library import find_section, load_library_drafts
    rows = load_library_drafts(db_session, actor)
    row = next(r for r in rows if r.key == 'nav')
    assert find_section(db_session, 'nav', 'en') is None
    content.approve(db_session, actor, row.id, reason='Synthetic review')
    assert find_section(db_session, 'nav', 'en') is None
    content.publish(db_session, actor, row.id, reason='Synthetic publication')
    section = find_section(db_session, 'nav', 'hi')
    assert section is not None and section.language == 'hi'
    section.review_due_on = date.today() - timedelta(days=1)
    db_session.flush()
    assert find_section(db_session, 'nav', 'hi') is None
    assert find_section(db_session, 'nav', 'en') is not None
    row.effective_from = date.today() + timedelta(days=1)
    db_session.flush()
    assert find_section(db_session, 'nav', 'en') is None


def test_admin_accepts_explainer_kind():
    from app.api.admin.content import Draft
    assert Draft(kind='mira_explainer', key='nav', body={}, effective_from=date.today(), reason='Review').kind == 'mira_explainer'


def test_publishing_new_explainer_version_creates_sections_in_same_transaction(db_session, actor):
    from app.services.mira.library import find_section
    body = {
        'en': {'heading': 'New NAV Heading', 'body': 'New NAV explanation body.'},
        'hi': {'heading': 'नया NAV शीर्षक', 'body': 'नया NAV विवरण।'},
    }
    draft_row = content.draft(db_session, actor, kind='mira_explainer', key='custom_topic',
                              body=body, effective_from=date.today(), reason='New version', needs_legal_ok=True)
    assert find_section(db_session, 'custom_topic', 'en') is None
    content.approve(db_session, actor, draft_row.id, reason='Approved')
    assert find_section(db_session, 'custom_topic', 'en') is None
    content.publish(db_session, actor, draft_row.id, reason='Published')
    en_sec = find_section(db_session, 'custom_topic', 'en')
    hi_sec = find_section(db_session, 'custom_topic', 'hi')
    assert en_sec is not None and en_sec.heading == body['en']['heading'] and en_sec.body == body['en']['body']
    assert hi_sec is not None and hi_sec.heading == body['hi']['heading'] and hi_sec.body == body['hi']['body']


def test_consent_texts_reach_admin_as_drafts_and_work_after_a_persons_yes(db_session, actor):
    """Without a published text nobody can say yes to Mira, so the six approved texts must get there."""
    from app.services.mira.library import load_consent_drafts
    from app.services.mira.status import CONSENT_KEYS, consent_texts
    rows = load_consent_drafts(db_session, actor)
    assert {row.key for row in rows} == set(CONSENT_KEYS)
    assert all(row.kind == 'consent' and row.status == 'draft' and row.needs_legal_ok for row in rows)
    assert load_consent_drafts(db_session, actor) == [] and consent_texts(db_session, 'en') == []
    with pytest.raises(PermissionError):
        content.publish(db_session, actor, rows[0].id, reason='No approval yet')
    for row in rows:
        content.approve(db_session, actor, row.id, reason='Synthetic review')
        content.publish(db_session, actor, row.id, reason='Synthetic publication')
    english, hindi = consent_texts(db_session, 'en'), consent_texts(db_session, 'hi')
    assert [text.key for text in english] == [text.key for text in hindi] == list(CONSENT_KEYS)
    assert all(text.title and text.body for text in (*english, *hindi)) and english[0].body != hindi[0].body


def test_explainers_are_published_only_in_an_owners_name_and_consents_never(db_session, actor):
    from app.services.mira.library import load_consent_drafts, load_library_drafts, publish_library_drafts
    load_library_drafts(db_session, actor), load_consent_drafts(db_session, actor)
    support = AdminUser(name='Invented Support', email='support@example.test', role='support', status='active')
    db_session.add(support)
    db_session.flush()
    with pytest.raises(PermissionError):
        publish_library_drafts(db_session, support)
    edited = db_session.scalar(select(ContentVersion).where(ContentVersion.key == 'nav'))
    edited.body = {**edited.body, 'en': {'heading': 'NAV', 'body': 'Changed by hand in Admin.'}}
    db_session.flush()
    assert publish_library_drafts(db_session, actor) == 39      # a text somebody changed waits for that person
    assert publish_library_drafts(db_session, actor) == 0
    states = {(row.kind, row.status) for row in db_session.scalars(select(ContentVersion)) if row.key != 'nav'}
    assert states == {('mira_explainer', 'published'), ('consent', 'draft')}
