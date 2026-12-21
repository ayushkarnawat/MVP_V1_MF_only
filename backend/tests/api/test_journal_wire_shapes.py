"""Exact wire shapes the journal UI adapter (frontend/src/features/journal/api.ts) relies on.

If a key here changes, update the adapter and its contract test
(frontend/src/features/journal/api.contract.test.tsx) in the same change.
"""

from tests.api.test_journal_routes import api, payload  # noqa: F401  (pytest fixture)
from tests.services.events.test_worth_noting import account, event  # noqa: F401
from tests.services.journal.test_links import portfolio  # noqa: F401

NOTE_KEYS = {"id", "user_id", "type_key", "custom_type_id", "title", "body_doc", "note_date", "tags", "pinned",
             "review_on", "snapshot", "version", "created_at", "updated_at", "deleted_at", "links"}
LIST_KEYS = {"id", "type_key", "custom_type_id", "title", "excerpt", "note_date", "tags", "chips", "has_review",
             "pinned", "links"}
TYPE_KEYS = {"id", "name", "colour", "template", "archived_at"}


def test_note_shape_and_fund_link_label(api, portfolio):
    saved = api.post("/journal/notes", json=payload(portfolio)).json()
    assert set(saved) == NOTE_KEYS
    fetched = api.get(f"/journal/notes/{saved['id']}").json()
    assert set(fetched) == NOTE_KEYS
    assert fetched["body_doc"]["content"][0]["content"][0]["text"] == "My view"
    assert {"kind": "scheme", "target_id": str(portfolio.scheme_id), "label": "Alpha Flexi Cap"} in fetched["links"]
    assert {"kind": "member", "target_id": str(portfolio.member_id)} in fetched["links"]


def test_list_shape_chips_are_link_objects(api, portfolio):
    api.post("/journal/notes", json=payload(portfolio))
    row = api.get("/journal/notes").json()[0]
    assert set(row) == LIST_KEYS
    assert {"kind": "scheme", "target_id": str(portfolio.scheme_id)} in row["chips"]
    assert row["links"] == [{"kind": "scheme", "target_id": str(portfolio.scheme_id), "label": "Alpha Flexi Cap"}]


def test_type_responses_do_not_leak_the_owner(api, portfolio):
    created = api.post("/journal/types", json={"name": "Insurance", "colour": "pink", "headings": ["Review"]})
    assert created.status_code == 201
    assert set(created.json()) == TYPE_KEYS
    type_id = created.json()["id"]
    listed = api.get("/journal/types").json()
    assert set(listed) == {"builtins", "custom", "counts"}
    assert set(listed["builtins"][0]) == {"key", "label", "token"}
    assert [set(row) for row in listed["custom"]] == [TYPE_KEYS]
    assert listed["counts"][type_id] == 0
    assert set(api.put(f"/journal/types/{type_id}", json={"name": "Cover"}).json()) == TYPE_KEYS
    assert set(api.post(f"/journal/types/{type_id}/archive").json()) == TYPE_KEYS


def test_link_label_is_rejected_on_write(api, portfolio):
    # The UI adapter strips display labels before sending; the request model forbids them.
    body = payload(portfolio, links=[{"kind": "scheme", "target_id": str(portfolio.scheme_id), "label": "Alpha"}])
    assert api.post("/journal/notes", json=body).status_code == 422
