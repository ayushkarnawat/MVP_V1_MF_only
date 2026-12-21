import uuid
from datetime import datetime, timezone

import pytest
from sqlalchemy import select

from app.models.journal import JournalNote
from app.models.user import User
from app.services.journal.doc import doc_text, validate_doc
from app.services.journal.notes import NoteNotFound, create_note
from app.services.journal.types import (
    BUILTIN_TYPES, archive_type, create_type, merge_types, recolour_type,
    rename_type, template_for, type_counts,
)


@pytest.fixture
def owner(db_session):
    user = User(phone_number="+919000009101", created_at=datetime(2026, 12, 2, tzinfo=timezone.utc))
    db_session.add(user)
    db_session.flush()
    return user.id


def test_builtin_order_and_labels():
    assert [(t.key, t.label, t.token) for t in BUILTIN_TYPES] == [
        ("fund_note", "Fund note", "--c3"), ("goal", "Goal", "--c1"),
        ("life_event", "Life event", "--c7"), ("market_view", "Market view", "--c6"),
        ("advisor_ca", "Advisor / CA", "--c4"), ("idea_watchlist", "Idea / watchlist", "--c2"),
        ("lesson", "Lesson learnt", "--c5"), ("free_note", "Free note", None),
    ]


@pytest.mark.parametrize("key,headings", [
    ("advisor_ca", ["What we discussed", "What we decided", "Action items"]),
    ("fund_note", ["Why I'm holding", "What would change my mind"]),
])
def test_specified_template_headings(key, headings):
    doc = template_for(key, None)
    assert validate_doc(doc) == doc
    assert [n["content"][0]["text"] for n in doc["content"] if n["type"] == "heading"] == headings


@pytest.mark.parametrize("key", ["goal", "life_event", "market_view", "idea_watchlist", "lesson", "free_note"])
def test_other_builtin_templates_are_valid_empty_documents(key):
    doc = template_for(key, None)
    assert validate_doc(doc) == doc
    assert doc_text(doc) == ""
    assert not any(n["type"] == "heading" for n in doc.get("content", []))


def test_custom_type_template_from_headings(db_session, owner):
    headings = ["Policy and insurer", "Premium and renewal date", "What I decided"]
    custom = create_type(db_session, user_id=owner, name="Insurance review", colour="pink", headings=headings)
    assert custom.colour == "pink"
    doc = template_for("custom", custom)
    assert validate_doc(doc) == doc
    assert [n["content"][0]["text"] for n in doc["content"] if n["type"] == "heading"] == headings
    doc["content"].clear()
    assert [n["content"][0]["text"] for n in template_for("custom", custom)["content"] if n["type"] == "heading"] == headings


def test_merge_moves_notes(db_session, owner):
    source = create_type(db_session, user_id=owner, name="First", colour="pink")
    target = create_type(db_session, user_id=owner, name="Second", colour="sky")
    for custom in (source, source, target):
        create_note(db_session, user_id=owner, member_id=None, type_key="custom", custom_type_id=custom.id,
                    title="A note", body_doc={"type": "doc"}, links=[])
    assert merge_types(db_session, user_id=owner, source_id=source.id, target_id=target.id) == 2
    assert type_counts(db_session, user_id=owner)[str(target.id)] == 3
    assert all(n.custom_type_id == target.id for n in db_session.scalars(select(JournalNote)))
    assert source.archived_at is not None


def test_type_mutations_are_scoped_and_validate_palette(db_session, owner):
    custom = create_type(db_session, user_id=owner, name="First", colour="pink")
    for action in (rename_type, recolour_type, archive_type):
        kwargs = {"name": "Renamed"} if action == rename_type else {"colour": "teal"} if action == recolour_type else {}
        with pytest.raises(NoteNotFound):
            action(db_session, user_id=uuid.uuid4(), type_id=custom.id, **kwargs)
    rename_type(db_session, user_id=owner, type_id=custom.id, name="Renamed")
    recolour_type(db_session, user_id=owner, type_id=custom.id, colour="teal")
    assert (custom.name, custom.colour) == ("Renamed", "teal")
    with pytest.raises(ValueError):
        recolour_type(db_session, user_id=owner, type_id=custom.id, colour="#EC4899")
    archive_type(db_session, user_id=owner, type_id=custom.id, now=datetime(2026, 12, 2, tzinfo=timezone.utc))
    assert custom.archived_at is not None


def test_invalid_types_and_merge_leave_rows_unchanged(db_session, owner):
    custom = create_type(db_session, user_id=owner, name="First", colour="pink")
    with pytest.raises(ValueError):
        merge_types(db_session, user_id=owner, source_id=custom.id, target_id=custom.id)
    with pytest.raises(NoteNotFound):
        merge_types(db_session, user_id=owner, source_id=custom.id, target_id=uuid.uuid4())
    assert custom.archived_at is None
    for key in ("unknown", "custom"):
        with pytest.raises(ValueError):
            template_for(key, None)
