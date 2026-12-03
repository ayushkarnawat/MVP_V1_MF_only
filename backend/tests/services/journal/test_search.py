import uuid
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest

from app.models.reference import Scheme
from app.models.user import HouseholdMember, User
from app.services.journal.notes import NoteLinkIn, NoteNotFound, create_note, soft_delete
from app.services.journal.search import (
    CollectionFilter, create_collection, delete_collection, list_collections,
    reorder_collections, search_notes,
)

TODAY = date(2027, 1, 2)


@pytest.fixture
def journal_seed(db_session):
    user = User(phone_number="+919000009102", created_at=datetime(2026, 12, 2, tzinfo=timezone.utc))
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name="Priya", created_at=datetime(2026, 12, 2, tzinfo=timezone.utc))
    fund = Scheme(name="Alpha Flexi Cap", amc_name="Alpha", sebi_category="Flexi Cap")
    db_session.add_all([member, fund])
    db_session.flush()
    rows = [
        ("fund_note", "Alpha Flexi Cap: manager change", "Will review after 6 months.", date(2026, 7, 2)),
        ("free_note", "Harvest ₹1.25 L LTCG before March", "Annual exemption", date(2026, 11, 18)),
        ("life_event", "Priya's job change", "Income uneven for about 6 months.", date(2026, 11, 5)),
        ("advisor_ca", "Annual review with CA", "Discussed debt fund taxation.", date(2026, 10, 28)),
        ("goal", "Arjun's college fund · 2034", "Target recorded", date(2026, 9, 14)),
    ]
    notes = []
    for i, (kind, title, body, on) in enumerate(rows + [("fund_note", f"Record {n}", "A saved view", date(2026, 6, n)) for n in range(1, 14)]):
        notes.append(create_note(db_session, user_id=user.id, member_id=member.id if i == 2 else None,
            type_key=kind, title=title,
            body_doc={"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": body}]}]},
            links=[NoteLinkIn("scheme", str(fund.id))] if i == 0 else [], note_date=on,
            tags=["tax"] if i in (1, 3) else [], review_on=TODAY if i in (0, 1) else None,
            now=datetime(2026, 12, 2, tzinfo=timezone.utc)))
    return SimpleNamespace(user_id=user.id, member_id=member.id, fund_id=fund.id, notes=notes)


def titles(db, seed, **kwargs):
    return [n.title for n in search_notes(db, user_id=seed.user_id, today=TODAY, **kwargs)]


def test_search_tax_two_results(db_session, journal_seed):
    assert len(titles(db_session, journal_seed)) == 18
    assert titles(db_session, journal_seed, q="tax") == ["Harvest ₹1.25 L LTCG before March", "Annual review with CA"]


def test_search_by_linked_fund_name(db_session, journal_seed):
    journal_seed.notes[0].title = "Manager change"
    db_session.flush()
    items = search_notes(db_session, user_id=journal_seed.user_id, today=TODAY, q="alpha flexi")
    assert [n.title for n in items] == ["Manager change"]
    assert items[0].chips == [NoteLinkIn("scheme", str(journal_seed.fund_id))]
    assert items[0].excerpt == "Will review after 6 months."
    assert items[0].has_review is True


def test_fund_links_are_labeled_in_two_queries_for_many_notes(db_session, journal_seed):
    from dataclasses import asdict
    from sqlalchemy import event
    from app.models.journal import JournalNoteLink
    seed = journal_seed
    for note in seed.notes[1:]:
        db_session.add(JournalNoteLink(note_id=note.id, kind='scheme', target_id=str(seed.fund_id), is_explicit=True))
    db_session.flush()
    statements = []
    def record(conn, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    engine = db_session.get_bind()
    event.listen(engine, 'before_cursor_execute', record)
    try:
        items = search_notes(db_session, user_id=seed.user_id, today=TODAY)
    finally:
        event.remove(engine, 'before_cursor_execute', record)
    assert len(items) == 18 and len(statements) == 2
    for item in items:
        assert [asdict(link) for link in item.links] == [
            {'kind': 'scheme', 'target_id': str(seed.fund_id), 'label': 'Alpha Flexi Cap'}]


def test_review_due_view(db_session, journal_seed):
    assert titles(db_session, journal_seed, view="review_due") == ["Harvest ₹1.25 L LTCG before March", "Alpha Flexi Cap: manager change"]


def test_collection_applies_filter(db_session, journal_seed):
    seed = journal_seed
    collection = create_collection(db_session, user_id=seed.user_id, name="Priya", filter=CollectionFilter(member_id=seed.member_id))
    assert titles(db_session, seed, **collection.filter) == ["Priya's job change"]
    assert list_collections(db_session, user_id=seed.user_id) == [collection]


def test_filters_trash_pin_dates_tags_and_account(db_session, journal_seed):
    seed = journal_seed
    seed.notes[0].pinned = True
    db_session.flush()
    assert titles(db_session, seed, view="pinned") == [seed.notes[0].title]
    assert titles(db_session, seed, type_key="life_event", date_from=date(2026, 11, 5), date_to=date(2026, 11, 5)) == ["Priya's job change"]
    assert titles(db_session, seed, tag="tax") == ["Harvest ₹1.25 L LTCG before March", "Annual review with CA"]
    assert titles(db_session, seed, link=NoteLinkIn("scheme", str(seed.fund_id))) == [seed.notes[0].title]
    assert titles(db_session, seed, q="%") == []
    soft_delete(db_session, user_id=seed.user_id, note_id=seed.notes[0].id)
    assert titles(db_session, seed, view="pinned") == []
    assert titles(db_session, seed, view="trash") == [seed.notes[0].title]
    assert search_notes(db_session, user_id=uuid.uuid4(), today=TODAY) == []


def test_collection_reorder_delete_and_foreign_ids(db_session, journal_seed):
    seed = journal_seed
    a, b = [create_collection(db_session, user_id=seed.user_id, name=name, filter=CollectionFilter(tag="tax")) for name in ("A", "B")]
    with pytest.raises(NoteNotFound):
        delete_collection(db_session, user_id=uuid.uuid4(), collection_id=a.id)
    with pytest.raises(ValueError):
        reorder_collections(db_session, user_id=seed.user_id, collection_ids=[b.id, b.id])
    reorder_collections(db_session, user_id=seed.user_id, collection_ids=[b.id, a.id])
    assert list_collections(db_session, user_id=seed.user_id) == [b, a]
    delete_collection(db_session, user_id=seed.user_id, collection_id=a.id)
    assert list_collections(db_session, user_id=seed.user_id) == [b]
