import uuid
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfWriter

from app.models.user import HouseholdMember, User
from app.models.vault import VaultDocument
from app.services.import_.file_storage import LocalFileStorage
from app.services.stored_objects import store
from app.services.vault.documents import DuplicateDocument, delete_documents, file_document, list_documents, save_report, stream_document


@pytest.fixture
def family(db_session, tmp_path, monkeypatch):
    monkeypatch.setattr(store, "vault_file_storage", LocalFileStorage(str(tmp_path)))
    users = [User(phone_number=f"+91910000002{i}", created_at=datetime.now(timezone.utc)) for i in range(2)]
    db_session.add_all(users)
    db_session.flush()
    members = [HouseholdMember(user_id=u.id, name=f"Invented {i}", created_at=datetime.now(timezone.utc)) for i, u in enumerate(users)]
    db_session.add_all(members)
    db_session.flush()
    return users, members


def file(db, user, member=None, **kw):
    return file_document(db, user_id=user.id, member_id=member.id if member else None,
                         data=kw.pop("data", b"invented photo"), name="photo.png", mime="image/png",
                         kind=kw.pop("kind", "other"), source="upload", title="Invented document", **kw)


def test_save_report_is_listed_as_family_report(db_session, family):
    users, members = family
    second = HouseholdMember(user_id=users[0].id, name="Invented Third", created_at=datetime.now(timezone.utc))
    db_session.add(second)
    db_session.flush()
    writer = PdfWriter()
    writer.add_blank_page(100, 100)
    pdf = BytesIO()
    writer.write(pdf)
    doc = save_report(db_session, user_id=users[0].id, member_ids=[members[0].id, second.id],
                      kind="tax", params={"tax_year": "2026-27"}, pdf=pdf.getvalue(), title="Family tax report")
    assert (doc.kind, doc.report_kind, doc.member_id, doc.source) == ("report", "tax", None, "created")
    assert doc.member_ids == [str(members[0].id), str(second.id)]
    assert list_documents(db_session, user_id=users[0].id, member_id=None, kind=None) == [doc]
    assert list_documents(db_session, user_id=users[0].id, member_id=second.id, kind="report") == [doc]


def test_identical_generated_reports_are_separate_documents(db_session, family):
    users, members = family
    writer, stream = PdfWriter(), BytesIO()
    writer.add_blank_page(100, 100)
    writer.write(stream)
    params = {'tax_year': '2026-27', 'for': str(members[0].id)}
    first, second = [save_report(db_session, user_id=users[0].id, member_ids=[members[0].id],
        kind='tax', params=params, pdf=stream.getvalue(), title=title) for title in ('Original', 'Created again')]
    assert first.id != second.id and first.stored_object_id != second.stored_object_id
    assert first.title == 'Original' and first.report_params == second.report_params == params
    assert len(list_documents(db_session, user_id=users[0].id, member_id=None, kind='report')) == 2
    delete_documents(db_session, user_id=users[0].id, ids=[second.id])
    assert stream_document(db_session, user_id=users[0].id, document_id=first.id)[0] == stream.getvalue()


def test_identical_user_uploaded_reports_are_still_deduplicated(db_session, family):
    users, _ = family
    writer, stream = PdfWriter(), BytesIO()
    writer.add_blank_page(100, 100)
    writer.write(stream)
    def upload():
        return file_document(db_session, user_id=users[0].id, data=stream.getvalue(), name='uploaded-report.pdf',
            mime='application/pdf', kind='report', source='upload', member_id=None, title='Uploaded report')
    original = upload()
    with pytest.raises(DuplicateDocument) as exc:
        upload()
    assert exc.value.existing_id == original.id


def test_list_filters_member_kind_and_hides_deleted(db_session, family):
    users, members = family
    a = file(db_session, users[0], members[0], kind="soa")
    b = file(db_session, users[0], data=b"second")
    file(db_session, users[1], members[1])
    assert list_documents(db_session, user_id=users[0].id, member_id=members[0].id, kind="soa") == [a]
    assert delete_documents(db_session, user_id=users[0].id, ids=[b.id, b.id]) == 1
    assert list_documents(db_session, user_id=users[0].id, member_id=None, kind=None) == [a]
    assert db_session.get(VaultDocument, b.id).deleted_at is not None


def test_duplicate_only_within_family(db_session, family):
    users, _ = family
    a = file(db_session, users[0])
    with pytest.raises(DuplicateDocument) as exc:
        file(db_session, users[0])
    assert exc.value.existing_id == a.id
    b = file(db_session, users[1])
    assert b.id != a.id


def test_journal_duplicate_does_not_hide_existing_vault_document(db_session, family):
    users, _ = family
    store.put(db_session, owner_user_id=users[0].id, data=b"invented photo", name="photo.png",
              mime="image/png", kind="journal_attachment")
    doc = file(db_session, users[0])
    with pytest.raises(DuplicateDocument) as exc:
        file(db_session, users[0])
    assert exc.value.existing_id == doc.id


def test_stream_and_delete_refuse_foreign_ids(db_session, family):
    users, _ = family
    a = file(db_session, users[0])
    assert stream_document(db_session, user_id=users[0].id, document_id=a.id) == (b"invented photo", "image/png", "photo.png")
    for wrong in (users[1].id, uuid.uuid4()):
        with pytest.raises(store.ObjectNotFound):
            stream_document(db_session, user_id=wrong, document_id=a.id)
        with pytest.raises(store.ObjectNotFound):
            delete_documents(db_session, user_id=wrong, ids=[a.id])
    with pytest.raises(store.ObjectNotFound):
        delete_documents(db_session, user_id=users[0].id, ids=[a.id, uuid.uuid4()])
    assert stream_document(db_session, user_id=users[0].id, document_id=a.id)[0] == b"invented photo"
    delete_documents(db_session, user_id=users[0].id, ids=[a.id])
    assert db_session.get(store.StoredObject, a.stored_object_id).wrapped_key is None


def test_foreign_member_and_pan_metadata_rejected(db_session, family):
    users, members = family
    with pytest.raises(ValueError):
        file(db_session, users[0], members[1])
    with pytest.raises(ValueError):
        save_report(db_session, user_id=users[0].id, member_ids=[], kind="tax",
                    params={"pan": "ABCDE1234F"}, pdf=b"invented", title="Tax")
    with pytest.raises(ValueError):
        file(db_session, users[0], issuer="ABCDE1234F")


def test_cas_and_locked_pdf_never_reach_storage(db_session, family):
    users, _ = family
    path = Path(__file__).resolve().parents[4] / "Docs/CAS Files/synthetic/pdfs/realistic/r1_first_jobber_riya_3yr.pdf"
    from app.services.vault.reading import unlock
    encrypted = path.read_bytes()
    for data in (encrypted, unlock(encrypted, "MF@123")):
        with pytest.raises(ValueError):
            file_document(db_session, user_id=users[0].id, data=data, name="SOA_2210.pdf", mime="application/pdf",
                          kind="soa", source="upload", member_id=None, title="Invented")
    assert db_session.query(store.StoredObject).count() == 0
