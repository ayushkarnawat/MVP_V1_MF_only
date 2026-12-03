import uuid
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.models.folio import Folio
from app.models.reference import Scheme
from app.models.vault import StatementRequest
from app.services.vault import requests, registrars
from tests.services.vault.test_vault_documents import family

NOW = datetime(2026, 12, 3, tzinfo=timezone.utc)


def test_registry_has_both_soa_pages():
    from app.services.source_watch.registry import entry_for
    for key, url in registrars.REGISTRAR_PAGES.items():
        entry = entry_for(key + "_soa_request_page")
        assert entry.url == url and entry.users_sent_here
    assert registrars.REGISTRAR_PAGES == {
        "cams": "https://www.camsonline.com/Investors/Statements/Single-Folio-Account-Statement",
        "kfintech": "https://mfs.kfintech.com/investor/General/AccountStatement",
    }
    assert "last five transactions" in registrars.REGISTRAR_LIMITATIONS["cams"]


@pytest.mark.parametrize("source", ["cas_cams", "mfcentral_detailed"])
def test_registrar_from_cas_fact_mfc_fact_and_fallback(source):
    folio = SimpleNamespace(scheme=SimpleNamespace(amc_name="Alpha"))
    fact = SimpleNamespace(state="known", value="cams", source=source)
    assert registrars.registrar_for(folio, {"registrar": fact}, {"Alpha": "kfintech"}) == "cams"
    assert registrars.registrar_for(folio, {}, {"Alpha": "kfintech"}) == "kfintech"
    assert registrars.registrar_for(folio, {}, {}) is None


@pytest.fixture
def folios(db_session, family):
    user, member = family[0][0], family[1][0]
    result = []
    for i, amc in enumerate(["Alpha", "Alpha", "Beacon"]):
        scheme = Scheme(name=f"Invented {i}", amc_name=amc, sebi_category="Flexi Cap")
        db_session.add(scheme)
        db_session.flush()
        row = Folio(household_member_id=member.id, scheme_id=scheme.id, folio_number=str(2210+i))
        db_session.add(row)
        result.append(row)
    db_session.flush()
    return user, member, result


def test_plan_groups_cams_2_kfintech_1(db_session, folios, monkeypatch):
    user, member, rows = folios
    monkeypatch.setattr(requests, "get_setting", lambda *a: {"Alpha": "cams", "Beacon": "kfintech"})
    plan = requests.request_plan(db_session, user_id=user.id, member_id=member.id)
    assert [(g.registrar, len(g.folios)) for g in plan.groups] == [("cams", 2), ("kfintech", 1)]
    assert all(f.preselected for g in plan.groups for f in g.folios)
    assert "last five transactions" in plan.groups[0].limitation


def test_plan_for_one_folio(db_session, folios):
    user, member, rows = folios
    plan = requests.request_plan(db_session, user_id=user.id, member_id=member.id, folio_id=rows[0].id)
    assert [f.folio_id for g in plan.groups for f in g.folios] == [rows[0].id]
    with pytest.raises(ValueError):
        requests.request_plan(db_session, user_id=uuid.uuid4(), member_id=member.id)


def test_overdue_24h_once_expired_72h(db_session, folios, monkeypatch):
    user, member, rows = folios
    notify = Mock()
    monkeypatch.setattr(requests, "notify", notify)
    req = requests.create_request(db_session, user_id=user.id, member_id=member.id, registrar="cams",
        folio_ids=[rows[0].id], period_from=None, period_to=None, now=NOW)
    assert requests.tick_requests(db_session, NOW+timedelta(hours=23)) == (0, 0)
    assert requests.tick_requests(db_session, NOW+timedelta(hours=24)) == (1, 0)
    assert requests.tick_requests(db_session, NOW+timedelta(hours=25)) == (0, 0)
    assert requests.tick_requests(db_session, NOW+timedelta(hours=72)) == (0, 1)
    assert req.status == "expired" and notify.call_count == 2


def test_matching_soa_closes_and_notifies(db_session, folios, monkeypatch):
    from tests.services.vault.test_vault_documents import file
    user, member, rows = folios
    notify = Mock()
    monkeypatch.setattr(requests, "notify", notify)
    req = requests.create_request(db_session, user_id=user.id, member_id=member.id, registrar="cams",
        folio_ids=[rows[0].id, rows[1].id], period_from=date(2026, 1, 1), period_to=date(2026, 11, 30), now=NOW)
    doc = file(db_session, user, member, kind="soa", folio_id=rows[0].id, issuer="CAMS",
        period_from=date(2026, 1, 1), period_to=date(2026, 11, 30))
    doc.created_at = NOW + timedelta(minutes=1)
    assert requests.close_on_match(db_session, doc, NOW) is None
    doc2 = file(db_session, user, member, kind="soa", data=b"another", folio_id=rows[1].id, issuer="CAMS",
        period_from=date(2026, 1, 1), period_to=date(2026, 11, 30))
    doc2.created_at = NOW + timedelta(minutes=1)
    assert requests.close_on_match(db_session, doc2, NOW) == req
    assert req.status == "arrived" and notify.call_count == 1
    assert requests.close_on_match(db_session, doc2, NOW) is None


def test_request_rejects_foreign_folio_and_reversed_period(db_session, folios):
    user, member, rows = folios
    for ids, start, end in [([uuid.uuid4()], None, None), ([rows[0].id], date(2026, 12, 1), date(2026, 1, 1))]:
        with pytest.raises(ValueError):
            requests.create_request(db_session, user_id=user.id, member_id=member.id, registrar="cams",
                folio_ids=ids, period_from=start, period_to=end, now=NOW)


def test_tick_boundaries_without_database(monkeypatch):
    db = Mock()
    row = StatementRequest(id=uuid.uuid4(), user_id=uuid.uuid4(), member_id=uuid.uuid4(),
        registrar="cams", status="waiting", requested_at=NOW)
    db.scalars.return_value.all.return_value = [row]
    monkeypatch.setattr(requests, "get_setting", lambda db, key, default: default)
    notify = Mock()
    monkeypatch.setattr(requests, "notify", notify)
    assert requests.tick_requests(db, NOW + timedelta(hours=23)) == (0, 0)
    assert requests.tick_requests(db, NOW + timedelta(hours=24)) == (1, 0)
    assert requests.tick_requests(db, NOW + timedelta(hours=25)) == (0, 0)
    assert requests.tick_requests(db, NOW + timedelta(hours=72)) == (0, 1)
    assert notify.call_count == 2


def test_close_requires_all_folios_and_matching_period_without_database(monkeypatch):
    from app.models.vault import VaultDocument
    user, member, a, b = (uuid.uuid4() for _ in range(4))
    req = StatementRequest(id=uuid.uuid4(), user_id=user, member_id=member, registrar="cams", status="waiting",
        requested_at=NOW, folio_ids=[str(a), str(b)], period_from=date(2026, 1, 1), period_to=date(2026, 11, 30))
    def doc(folio):
        return VaultDocument(id=uuid.uuid4(), user_id=user, member_id=member, folio_id=folio,
            kind="soa", status="filed", issuer="CAMS", created_at=NOW,
            period_from=req.period_from, period_to=req.period_to)
    first, second = doc(a), doc(b)
    db = Mock()
    db.scalars.side_effect = [Mock(all=lambda: [req]), [first], Mock(all=lambda: [req]), [first, second]]
    notify = Mock()
    monkeypatch.setattr(requests, "notify", notify)
    assert requests.close_on_match(db, first, NOW) is None
    assert requests.close_on_match(db, second, NOW) is req
    assert req.status == "arrived" and notify.call_count == 1
