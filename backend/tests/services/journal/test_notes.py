import uuid
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.journal import JournalNote, JournalNoteLink, JournalNoteVersion, PortfolioEvent
from app.models.user import HouseholdMember, User
from app.services.journal.notes import (
    EmptyNote, NoteChanges, NoteLinkIn, NoteNotFound, StaleNote, add_follow_up, create_note,
    list_versions, purge_trash, restore_from_trash, restore_version, set_pinned,
    snooze_review, soft_delete, update_note,
)

NOW = datetime(2026, 12, 2, 6, tzinfo=timezone.utc)
A = str(uuid.UUID(int=101))


def doc(text="My view"):
    return {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": text}]}]}


@pytest.fixture
def rahul(db_session):
    user = User(phone_number="+919000001112", created_at=NOW)
    db_session.add(user)
    db_session.flush()
    member = HouseholdMember(user_id=user.id, name="Rahul", created_at=NOW)
    db_session.add(member)
    db_session.flush()
    return SimpleNamespace(user_id=user.id, member_id=member.id)


def make_note(db, rahul, **kwargs):
    params = dict(user_id=rahul.user_id, member_id=rahul.member_id, type_key="fund_note",
                  title="Alpha", body_doc=doc(), links=[], now=NOW)
    params.update(kwargs)
    return create_note(db, **params)


def link_pairs(db, note):
    return {(link.kind, link.target_id) for link in db.scalars(
        select(JournalNoteLink).where(JournalNoteLink.note_id == note.id))}


def test_create_note_contract_for_what_if(db_session, rahul):
    note = create_note(db_session, user_id=rahul.user_id, member_id=rahul.member_id,
                       type_key="fund_note", title="What-If: Alpha", body_doc=doc("Comparison"),
                       links=[NoteLinkIn("scheme", A)], snapshot={"whatif": {"value": "100.25"}})
    assert link_pairs(db_session, note) == {("scheme", A), ("member", str(rahul.member_id))}
    assert note.version == 1 and note.snapshots == {"whatif": {"value": "100.25"}}


def test_empty_note_never_saved(db_session, rahul):
    with pytest.raises(EmptyNote):
        make_note(db_session, rahul, title="  ", body_doc=doc(" \n "))
    assert db_session.scalar(select(func.count()).select_from(JournalNote)) == 0


def test_stale_save_409_keeps_newer(db_session, rahul):
    note = make_note(db_session, rahul)
    update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=1,
                changes=NoteChanges(body_doc=doc("Newer")), now=NOW + timedelta(seconds=30))
    with pytest.raises(StaleNote) as error:
        update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=1,
                    changes=NoteChanges(body_doc=doc("Stale")))
    assert error.value.current.version == 2
    assert error.value.current.body_text == "Newer"


def test_stale_identity_map_cannot_overwrite(db_session, rahul):
    note = make_note(db_session, rahul)
    db_session.commit()
    assert note.version == 1
    with Session(db_session.get_bind(), autoflush=False) as other:
        update_note(other, user_id=rahul.user_id, note_id=note.id, expected_version=1,
                    changes=NoteChanges(title="New tab"), now=NOW + timedelta(seconds=5))
        other.commit()
    with pytest.raises(StaleNote) as error:
        update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=1,
                    changes=NoteChanges(title="Old tab"))
    assert error.value.current.title == "New tab"


def test_version_kept_only_after_two_minute_pause(db_session, rahul):
    note = make_note(db_session, rahul)
    for version, seconds in enumerate((30, 90), start=1):
        update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=version,
                    changes=NoteChanges(body_doc=doc(str(seconds))), now=NOW + timedelta(seconds=seconds))
    assert list_versions(db_session, user_id=rahul.user_id, note_id=note.id) == []
    update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=3,
                changes=NoteChanges(body_doc=doc("210")), now=NOW + timedelta(seconds=210))
    versions = list_versions(db_session, user_id=rahul.user_id, note_id=note.id)
    assert len(versions) == 1 and versions[0].version == 3
    assert versions[0].body_json == doc("90") and versions[0].title == "Alpha"


def test_restore_version_writes_new_version(db_session, rahul):
    note = make_note(db_session, rahul)
    for version in (1, 2):
        update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=version,
                    changes=NoteChanges(title=f"Title {version}", body_doc=doc(str(version))),
                    now=NOW + timedelta(seconds=120 * version))
    restored = restore_version(db_session, user_id=rahul.user_id, note_id=note.id, version=1, expected_version=3)
    assert restored.version == 4 and restored.title == "Alpha" and restored.body_json == doc()
    assert {v.version for v in list_versions(db_session, user_id=rahul.user_id, note_id=note.id)} == {1, 2, 3}


def test_purge_after_30_days_only(db_session, rahul):
    old = make_note(db_session, rahul)
    young = make_note(db_session, rahul)
    soft_delete(db_session, user_id=rahul.user_id, note_id=old.id, now=NOW - timedelta(days=31))
    soft_delete(db_session, user_id=rahul.user_id, note_id=young.id, now=NOW - timedelta(days=29))
    event = PortfolioEvent(user_id=rahul.user_id, kind="new_fund", subject=A, occurred_on=NOW.date(),
                           facts={}, dedupe_key="noted", noted_by_note_id=old.id)
    db_session.add(event)
    db_session.flush()
    old_id = old.id
    assert purge_trash(db_session, NOW) == 1
    assert db_session.get(JournalNote, old_id) is None
    db_session.refresh(event)
    assert event.noted_by_note_id is None
    assert db_session.get(JournalNote, young.id) is not None
    assert db_session.scalar(select(func.count()).select_from(JournalNoteLink).where(JournalNoteLink.note_id == old_id)) == 0


def test_other_account_note_is_not_found(db_session, rahul):
    note = make_note(db_session, rahul)
    stranger = uuid.uuid4()
    for action in (
        lambda: update_note(db_session, user_id=stranger, note_id=note.id, expected_version=1, changes=NoteChanges(title="bad")),
        lambda: soft_delete(db_session, user_id=stranger, note_id=note.id),
        lambda: restore_from_trash(db_session, user_id=stranger, note_id=note.id),
        lambda: list_versions(db_session, user_id=stranger, note_id=note.id),
        lambda: restore_version(db_session, user_id=stranger, note_id=note.id, version=1, expected_version=1),
        lambda: set_pinned(db_session, user_id=stranger, note_id=note.id, pinned=True),
        lambda: snooze_review(db_session, user_id=stranger, note_id=note.id, today=NOW.date()),
        lambda: add_follow_up(db_session, user_id=stranger, note_id=note.id, today=NOW.date()),
    ):
        with pytest.raises(NoteNotFound):
            action()


def test_links_union_mentions_and_event_marked(db_session, rahul):
    event = PortfolioEvent(user_id=rahul.user_id, kind="new_fund", subject=A, occurred_on=NOW.date(),
                           facts={}, dedupe_key="draft")
    db_session.add(event)
    db_session.flush()
    mention = {"type": "mention", "attrs": {"kind": "scheme", "id": A, "label": "Alpha"}}
    body = {"type": "doc", "content": [{"type": "paragraph", "content": [mention]}]}
    note = make_note(db_session, rahul, links=[NoteLinkIn("scheme", A)], body_doc=body, from_event_id=event.id)
    assert event.noted_by_note_id == note.id
    assert link_pairs(db_session, note) == {("scheme", A), ("member", str(rahul.member_id))}
    update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=1,
                changes=NoteChanges(links=[], body_doc=doc("No mention")), now=NOW)
    assert link_pairs(db_session, note) == set()


def test_foreign_member_custom_type_and_event_rejected_without_writes(db_session, rahul):
    for kwargs in ({"member_id": uuid.uuid4()}, {"custom_type_id": uuid.uuid4(), "type_key": "custom"},
                   {"from_event_id": uuid.uuid4()}, {"links": [NoteLinkIn("member", str(uuid.uuid4()))]}):
        with pytest.raises(NoteNotFound):
            make_note(db_session, rahul, **kwargs)
    assert db_session.scalar(select(func.count()).select_from(JournalNote)) == 0


def test_trash_restore_pin_snooze_follow_up(db_session, rahul):
    note = make_note(db_session, rahul, review_on=NOW.date())
    set_pinned(db_session, user_id=rahul.user_id, note_id=note.id, pinned=True)
    assert note.pinned
    snooze_review(db_session, user_id=rahul.user_id, note_id=note.id, today=date(2026, 11, 30))
    assert note.review_on == date(2027, 2, 28)
    add_follow_up(db_session, user_id=rahul.user_id, note_id=note.id, today=NOW.date())
    assert note.review_on is None and "Follow-up" in note.body_text and "2026" in note.body_text
    soft_delete(db_session, user_id=rahul.user_id, note_id=note.id, now=NOW)
    with pytest.raises(NoteNotFound):
        update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=note.version, changes=NoteChanges(title="bad"))
    restored = restore_from_trash(db_session, user_id=rahul.user_id, note_id=note.id)
    assert restored.deleted_at is None and restored.pinned


def test_invalid_edit_is_atomic(db_session, rahul):
    note = make_note(db_session, rahul)
    with pytest.raises(ValueError):
        update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=1,
                    changes=NoteChanges(body_doc={"type": "doc", "content": [{"type": "script"}]}))
    assert note.version == 1 and note.body_json == doc()


def test_removing_mention_removes_automatic_link(db_session, rahul):
    body = {"type": "doc", "content": [{"type": "paragraph", "content": [
        {"type": "mention", "attrs": {"kind": "scheme", "id": A, "label": "Alpha"}}]}]}
    note = make_note(db_session, rahul, body_doc=body)
    update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=1,
                changes=NoteChanges(body_doc=doc("Removed mention")), now=NOW)
    assert link_pairs(db_session, note) == {("member", str(rahul.member_id))}


def test_race_between_read_and_save_keeps_newer(db_session, rahul, monkeypatch):
    from sqlalchemy import update
    from app.services.journal import notes

    note = make_note(db_session, rahul)
    save = notes._save

    def racing_save(db, **kwargs):
        db.execute(update(JournalNote).where(JournalNote.id == note.id).values(
            version=2, title="Concurrent title"
        ).execution_options(synchronize_session=False))
        return save(db, **kwargs)

    monkeypatch.setattr(notes, "_save", racing_save)
    with pytest.raises(StaleNote) as error:
        update_note(db_session, user_id=rahul.user_id, note_id=note.id, expected_version=1,
                    changes=NoteChanges(title="Losing title", links=[]))
    assert error.value.current.version == 2 and error.value.current.title == "Concurrent title"
    assert link_pairs(db_session, note) == {("member", str(rahul.member_id))}
    assert list_versions(db_session, user_id=rahul.user_id, note_id=note.id) == []


def test_mutations_leave_commit_to_caller(db_session, rahul):
    db_session.commit()
    note = make_note(db_session, rahul)
    note_id = note.id
    db_session.rollback()
    assert db_session.get(JournalNote, note_id) is None


def test_purge_shreds_attachments(db_session, rahul, tmp_path, monkeypatch):
    pytest.importorskip("boto3", reason="Existing encrypted store requires boto3")
    from app.models.journal import JournalAttachment
    from app.services.import_.file_storage import LocalFileStorage
    from app.services.stored_objects import store

    storage = LocalFileStorage(str(tmp_path))
    monkeypatch.setattr(store, "default_file_storage", storage)
    note = make_note(db_session, rahul)
    obj = store.put(db_session, owner_user_id=rahul.user_id, data=b"invented attachment",
                    name="alpha.pdf", mime="application/pdf", kind="journal_attachment")
    db_session.add(JournalAttachment(note_id=note.id, stored_object_id=obj.id,
                                     kind="pdf", name=obj.name, bytes=obj.size_bytes))
    db_session.flush()
    soft_delete(db_session, user_id=rahul.user_id, note_id=note.id, now=NOW - timedelta(days=31))
    assert purge_trash(db_session, NOW) == 1
    db_session.refresh(obj)
    assert obj.wrapped_key is None and obj.deleted_at is not None
    assert db_session.get(JournalAttachment, (note.id, obj.id)) is None
    with pytest.raises(store.ObjectNotFound):
        store.read(db_session, obj.id, user_id=rahul.user_id)
