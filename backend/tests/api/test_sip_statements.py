"""The packet's 28 saved statements, through the real parser and import routes.

Run by Claude: these are TestClient tests. No reference-data fetch is live.
"""
import json
import socket
import uuid
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from unittest.mock import AsyncMock

import pytest

from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.user import HouseholdMember
from app.services.events.generators import GENERATORS
from app.services.events.registry import EventContext
from app.services.import_.parser import parse_cas_pdf_bytes
from tests.api.import_helpers import (
    PAN_DISCLAIMER_VERSION, _authed_headers_and_member, _test_db,
)

ROOT = Path(__file__).resolve().parents[3] / "Docs" / "CAS Files" / "synthetic" / "pdfs" / "sips"
ANSWERS = json.loads((ROOT / "expected.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 23, 6, tzinfo=timezone.utc)


@pytest.mark.parametrize("case", ANSWERS["cases"])
def test_sip_statements(client, tmp_path, monkeypatch, case):
    from app.api.home import get_now_ist
    from app.main import app
    from app.services.import_ import file_storage

    # The test client's own loop connects to itself on Windows; everything else is refused.
    def only_this_computer(real):
        def connect(sock, address):
            if isinstance(address, tuple) and address[0] in ("127.0.0.1", "::1"):
                return real(sock, address)
            raise AssertionError("SIP statement tests must never open a network connection")
        return connect

    monkeypatch.setattr(socket.socket, "connect", only_this_computer(socket.socket.connect))
    monkeypatch.setattr(socket.socket, "connect_ex", only_this_computer(socket.socket.connect_ex))
    monkeypatch.setattr(file_storage.default_file_storage, "_base_dir", tmp_path)
    monkeypatch.setattr("app.services.import_.service._fetch_nav_history", AsyncMock(return_value=None))
    monkeypatch.setattr("app.api.imports._prefetch_member_nav_history", AsyncMock())
    monkeypatch.setattr("app.api.imports.rebuild_member_snapshots", AsyncMock())
    monkeypatch.setattr("app.api.imports._dispatch_recompute_and_release_claim_on_failure", lambda *args: None)
    app.dependency_overrides[get_now_ist] = lambda: NOW
    headers, member = _authed_headers_and_member(client, "+919000008128", name="ASHA TEST PATEL")
    db = _test_db()
    answer = ANSWERS["cases"][case]
    try:
        for filename in answer["files"]:
            pdf = (ROOT / filename).read_bytes()
            parsed = parse_cas_pdf_bytes(pdf, "MF@123")
            for scheme in parsed.schemes:
                if db.query(Scheme).filter_by(name=scheme.name).first() is None:
                    db.add(Scheme(name=scheme.name, amfi_code=scheme.amfi, isin=scheme.isin,
                                  amc_name=scheme.amc, sebi_category="Equity Scheme - Index Fund"))
            db.commit()
            preview = client.post("/imports/parse", headers=headers,
                                  files={"file": (filename, pdf, "application/pdf")},
                                  data={"password": "MF@123", "household_member_id": member,
                                        "pan_disclaimer_version": PAN_DISCLAIMER_VERSION})
            assert preview.status_code == 200, preview.text
            confirmed = client.post("/imports/confirm", headers=headers,
                                    json={"session_id": preview.json()["session_id"],
                                          "household_member_id": member, "scheme_confirmations": []})
            assert confirmed.status_code == 200, confirmed.text

        folios = db.query(Folio).filter_by(household_member_id=uuid.UUID(member)).all()
        by_number = {f.folio_number.split("/")[0]: str(f.scheme_id) for f in folios}
        primary, second = by_number["1001"], by_number["2002"]
        response = client.get(f"/household-members/{member}/sips", headers=headers,
                              params={"include_stopped": "true"})
        assert response.status_code == 200
        rows = response.json()

        def stored_amount(paid):
            paid = Decimal(paid)
            duty = (paid * Decimal("0.00005")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            return f"{paid - duty:.2f}"

        actual = sorted((r["status"], r["sip_date"], r["series_count"], r["sip_amount"])
                        for r in rows if r["scheme_id"] == primary)
        expected = sorted((r["status"], r["last_paid"], r["series_count"], stored_amount(r["paid_amount"]))
                          for r in answer["sips"])
        assert actual == expected
        assert all("missed" not in r and "first_missed" not in r for r in rows)
        [other] = [r for r in rows if r["scheme_id"] == second]
        assert (other["status"], other["sip_amount"]) == ("active", "1999.90")

        response = client.get(f"/household-members/{member}/sips/monthly", headers=headers,
                              params={"year": 2026, "month": 12})
        assert response.status_code == 200
        monthly = response.json()
        assert sorted((r["date"], r["expected"]) for r in monthly if r["scheme_id"] == primary) == sorted(
            (r["date"], r["expected"]) for r in answer["december"])
        [other] = [r for r in monthly if r["scheme_id"] == second]
        assert (other["date"], other["expected"]) == ("2026-12-10", case.startswith(("07_", "26_")))

        # The Journal, as the nightly job sees it on the same day.
        owner = db.get(HouseholdMember, uuid.UUID(member))
        db.query(Import).filter_by(household_member_id=owner.id).update({"confirmed_at": NOW})
        db.flush()
        cards = GENERATORS["sip_stopped"](db, EventContext(owner.user_id, owner.id, None, NOW, None))
        of_fund = {str(f.id): str(f.scheme_id) for f in folios}
        assert [of_fund[c.subject.split("/")[0]] for c in cards] == [primary] * answer["journal_stopped_cards"]
    finally:
        db.close()
        app.dependency_overrides.pop(get_now_ist, None)
