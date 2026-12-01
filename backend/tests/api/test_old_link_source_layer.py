"""Existing import clients retain their response fields after IN-2."""

from unittest.mock import AsyncMock, patch

from app.services.import_ import file_storage
from tests.api.import_helpers import _authed_headers_and_member, _parse, family_result

OLD_CONFIRM_KEYS = {"added", "skipped", "import_id", "warnings", "people", "upload_group_id"}
OLD_HISTORY_KEYS = {
    "import_id", "household_member_id", "uploaded_at", "statement_from_date", "statement_to_date",
    "status", "new_transactions_count", "upload_group_id", "member_name", "group_people_count",
}


def test_old_import_routes_answer_with_old_keys(client, tmp_path, monkeypatch):
    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)
    headers, member_id = _authed_headers_and_member(client, "+919000000102", name="Rahul")
    parsed = _parse(client, headers, member_id, family_result([{"name": "Rahul", "pan": None}]), tmp_path)
    assert parsed.status_code == 200
    with (
        patch("app.api.imports._prefetch_member_nav_history", new=AsyncMock()),
        patch("app.api.imports.rebuild_member_snapshots"),
        patch("app.services.import_.deletion.rebuild_member_snapshots"),
        patch("app.api.imports._dispatch_recompute_and_release_claim_on_failure"),
    ):
        confirmed = client.post("/imports/confirm", headers=headers, json={
            "session_id": parsed.json()["session_id"], "household_member_id": member_id,
            "scheme_confirmations": [],
        })
        assert confirmed.status_code == 200
        body = confirmed.json()
        assert OLD_CONFIRM_KEYS <= body.keys() and body["held"] == 0
        assert body["added"] == 1 and body["skipped"] == 0
        history = client.get("/imports/history", headers=headers)
        assert history.status_code == 200 and len(history.json()) == 1
        assert OLD_HISTORY_KEYS <= history.json()[0].keys()
        assert history.json()[0]["import_id"] == body["import_id"]
        deleted = client.delete(f"/imports/{body['import_id']}", headers=headers)
        assert deleted.status_code == 200
        assert {"deleted_transactions_count", "removed_member_ids", "deleted_file"} <= deleted.json().keys()
        assert deleted.json()["deleted_transactions_count"] == 1
