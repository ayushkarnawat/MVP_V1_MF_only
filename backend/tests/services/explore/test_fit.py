import inspect
import hashlib
import importlib.util
import json
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from fastapi import HTTPException

from app.models.admin import AdminUser
from app.models.admin_modules import ContentVersion
from app.models.analytics import AnalyticsSection
from app.models.consent import ConsentRecord
from app.models.enums import AssetType, ConsentAction, DisclosureBatchStatus, ImportStatus, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding, StockMaster
from app.models.transaction import Transaction
from app.models.user import HouseholdMember, User
from app.services.explore.fit import overlap_rows, portfolio_fit, seed_fit_consent
from tests.fixtures.explore.synthetic_households import APPROVED_TEXT, AS_OF, CANDIDATE, HOUSEHOLDS, ISINS, NOW


@pytest.fixture
def fit_data(db_session):
    db = db_session
    owner = AdminUser(email="fit@example.invalid", name="Example Owner", role="owner", status="active", created_at=NOW)
    db.add(owner)
    db.flush()
    seed_fit_consent(db, now=NOW)
    doc = db.query(ContentVersion).filter_by(key="explore_portfolio_fit").one()
    doc.status, doc.approved_by, doc.published_at = "published", owner.id, NOW
    scheme = Scheme(name="Example Candidate", amc_name="Example AMC", sebi_category="Flexi Cap")
    held = Scheme(name="Example Held", amc_name="Example AMC", sebi_category="Flexi Cap")
    db.add_all([scheme, held])
    db.flush()
    batch = DisclosureBatch(scheme_id=scheme.id, as_of_date=AS_OF, amc_name="Example AMC", status=DisclosureBatchStatus.WRITTEN, written_at=NOW)
    db.add(batch)
    db.flush()
    for isin, weight in zip(ISINS, CANDIDATE):
        db.add(SchemeHolding(batch_id=batch.id, isin=isin, instrument_name=f"Example Stock {isin[-1]}", asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal(weight), market_value=Decimal("100")))
    families = []
    for i, (name, weights) in enumerate(HOUSEHOLDS):
        user = User(phone_number=f"synthetic-fit-{i}", created_at=NOW)
        db.add(user)
        db.flush()
        members = [HouseholdMember(user_id=user.id, name=f"{name} {j}", created_at=NOW) for j in range(2)]
        db.add_all(members)
        db.flush()
        imp = Import(household_member_id=members[0].id, status=ImportStatus.CONFIRMED, uploaded_at=NOW)
        db.add(imp)
        db.flush()
        for j, member in enumerate(members[:2 if i == 0 else 1]):
            folio = Folio(household_member_id=member.id, scheme_id=held.id, folio_number=f"SYN-{i}-{j}")
            db.add(folio)
            db.flush()
            db.add(Transaction(folio_id=folio.id, import_id=imp.id, date=AS_OF, type=TransactionType.PURCHASE, units=Decimal("1"), amount=Decimal("100"), nav=Decimal("100")))
        db.add(ConsentRecord(user_id=user.id, purpose_code="explore_portfolio_fit", document_type="explore_portfolio_fit", document_version="1", document_sha256=hashlib.sha256(APPROVED_TEXT.encode()).hexdigest(), action=ConsentAction.GIVEN, recorded_at=NOW, surface="explore"))
        if weights is not None:
            for key, values, member_id in [("combined", weights, None), (str(members[0].id), ("5", "0", "0"), members[0].id), (str(members[1].id), ("0", "10", "0"), members[1].id)]:
                payload = {"rows": [{"isin": isin, "instrument_name": f"Example Stock {isin[-1]}", "exposure_pct": weight, "contributing_funds": [{"scheme_id": str(held.id), "scheme_name": held.name}]} for isin, weight in zip(ISINS, values)], "holdings_as_of": AS_OF.isoformat(), "total_portfolio_value": "100", "truncated": False, "total_stock_count": 3}
                db.add(AnalyticsSection(user_id=user.id, scope_key=key, section="stock_holdings", household_member_id=member_id, payload={"stock_holdings": payload} if key == "combined" else payload, computed_at=NOW))
        families.append((user, members))
    db.flush()
    return families, scheme, batch


def fit(db, data, index=0, scope="family"):
    return portfolio_fit(db, data[0][index][0].id, data[1].id, scope, now=NOW)


def test_overlap_equals_hand_check_on_ten_households(db_session, fit_data):
    expected = ["54.80", "0.00", "75.00", "99.80", "7.04", "40.00", "35.00", "24.80", "99.60", None]
    for i, value in enumerate(expected):
        result = fit(db_session, fit_data, i).model_dump(mode="json")
        assert result.get("reason") == "no_lookthrough" if value is None else result["overlap_pct"] == value
    assert len(fit(db_session, fit_data).shared_stocks[0].held_via) == 1


def test_overlap_synchronous_red():
    rows = overlap_rows([("INE000000001", "Example Stock", Decimal("40"))], [{"isin": "INE000000001", "instrument_name": "Example Stock", "exposure_pct": "10", "contributing_funds": []}])
    assert rows[0].shared == Decimal("10")


def test_no_portfolio(db_session, fit_data, monkeypatch):
    monkeypatch.setattr("app.services.explore.fit.held_scheme_ids", lambda *_: frozenset())
    assert fit(db_session, fit_data).reason == "no_portfolio"


def test_no_lookthrough(db_session, fit_data):
    assert fit(db_session, fit_data, 9).reason == "no_lookthrough"


def test_candidate_without_disclosure(db_session, fit_data):
    fit_data[2].status = DisclosureBatchStatus.PENDING
    db_session.flush()
    assert fit(db_session, fit_data).reason == "no_disclosure"
    assert fit(db_session, fit_data, 9).reason == "no_lookthrough"


def test_consent_required_before_consent(db_session, fit_data):
    user = fit_data[0][0][0]
    assert portfolio_fit(db_session, uuid4(), fit_data[1].id, "family", now=NOW).reason == "consent_required"
    db_session.add(ConsentRecord(user_id=user.id, purpose_code="explore_portfolio_fit", document_type="explore_portfolio_fit", document_version="1", document_sha256=hashlib.sha256(APPROVED_TEXT.encode()).hexdigest(), action=ConsentAction.WITHDRAWN, recorded_at=NOW, surface="profile"))
    db_session.flush()
    assert fit(db_session, fit_data).reason == "consent_required"


def test_published_version_and_hash_required(db_session, fit_data):
    doc = db_session.query(ContentVersion).filter_by(key="explore_portfolio_fit").one()
    doc.body = {"text": "Changed text"}
    db_session.flush()
    assert fit(db_session, fit_data).reason == "consent_required"
    doc.status = "draft"
    db_session.flush()
    assert fit(db_session, fit_data).reason == "consent_required"


def test_member_scope_changes_exposure(db_session, fit_data):
    members = fit_data[0][0][1]
    assert fit(db_session, fit_data, scope=str(members[0].id)).overlap_pct == Decimal("5")
    assert fit(db_session, fit_data, scope=str(members[1].id)).overlap_pct == Decimal("10")
    with pytest.raises(HTTPException) as error:
        fit(db_session, fit_data, scope=str(fit_data[0][1][1][0].id))
    assert error.value.status_code == 404


def test_caveat_fields_present(db_session, fit_data):
    result = fit(db_session, fit_data)
    assert result.caveats == ["disclosure_may_be_weeks_old", "overlap_not_good_or_bad"]
    assert result.as_of == AS_OF and result.computed_at == NOW
    assert result.basis == "look-through, as of 2026-11-30"
    assert result.partial is False
    assert (result.portfolio_stocks_counted, result.portfolio_stocks_total) == (3, 3)


def test_truncated_130_equity_stocks_returns_floor(db_session, fit_data):
    section = db_session.get(AnalyticsSection, (fit_data[0][0][0].id, "combined", "stock_holdings"))
    all_rows = [{"isin": f"INE{i:09d}", "instrument_name": f"Example {i}", "exposure_pct": "0.5", "contributing_funds": []} for i in range(130)]
    section.payload = {"stock_holdings": dict(section.payload["stock_holdings"], rows=all_rows[:100], truncated=True, total_stock_count=130)}
    db_session.flush()
    result = fit(db_session, fit_data)
    assert result.overlap_pct == Decimal("1.50") and result.partial is True
    assert (result.portfolio_stocks_counted, result.portfolio_stocks_total) == (100, 130)
    assert "portfolio_list_truncated" in result.caveats


def test_latest_written_batch_and_duplicate_isin_weights(db_session, fit_data):
    db_session.add(SchemeHolding(batch_id=fit_data[2].id, isin=ISINS[0], instrument_name="Example Duplicate", asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal("5"), market_value=Decimal("1")))
    db_session.add(DisclosureBatch(scheme_id=fit_data[1].id, amc_name="Example AMC", as_of_date=AS_OF + timedelta(days=1), status=DisclosureBatchStatus.PENDING))
    db_session.flush()
    assert fit(db_session, fit_data, 5).overlap_pct == Decimal("45")


def test_missing_isin_resolves_unique_stock_name(db_session, fit_data):
    section = db_session.get(AnalyticsSection, (fit_data[0][0][0].id, "combined", "stock_holdings"))
    section.payload = {"stock_holdings": dict(section.payload["stock_holdings"], rows=[dict(row, isin=None) for row in section.payload["stock_holdings"]["rows"]])}
    db_session.add_all([StockMaster(isin=isin, name=f"Example Stock {isin[-1]}", as_of_date=AS_OF, source="synthetic") for isin in ISINS])
    db_session.flush()
    assert fit(db_session, fit_data).overlap_pct == Decimal("54.8")


def test_unknown_scheme_is_404(db_session, fit_data):
    with pytest.raises(HTTPException) as error:
        portfolio_fit(db_session, fit_data[0][0][0].id, uuid4(), "family", now=NOW)
    assert error.value.status_code == 404


def test_golden_payload_and_no_get_writes(db_session, fit_data, monkeypatch):
    monkeypatch.setattr(db_session, "commit", lambda: pytest.fail("GET committed"))
    monkeypatch.setattr(db_session, "flush", lambda *_: pytest.fail("GET flushed"))
    result = fit(db_session, fit_data).model_dump(mode="json")
    for row in result["shared_stocks"]:
        row["held_via"][0]["scheme_id"] = "00000000-0000-0000-0000-000000000001"
    assert result == json.loads((Path(__file__).parents[2] / "golden/explore/portfolio_fit.json").read_text())


def test_consent_draft_registration_and_sqlite_migration(db_session, fit_data):
    db_session.query(ContentVersion).delete()
    db_session.flush()
    seed_fit_consent(db_session, now=NOW)
    seed_fit_consent(db_session, now=NOW)
    doc = db_session.query(ContentVersion).filter_by(key="explore_portfolio_fit").one()
    assert doc.body == {"text": APPROVED_TEXT}
    assert doc.status == "draft" and doc.needs_legal_ok
    spec = importlib.util.spec_from_file_location("fit_migration", Path(__file__).parents[3] / "alembic/versions/0077_x1_fit_consent.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.op = Operations(MigrationContext.configure(db_session.connection()))
    module.upgrade()
    module.downgrade()
    assert module.down_revision == "0076"


def test_route_matches_service(db_session, fit_data):
    from app.api.explore_fit import get_portfolio_fit
    assert not inspect.iscoroutinefunction(get_portfolio_fit)
    result = get_portfolio_fit(scheme_id=fit_data[1].id, scope="family", user=fit_data[0][0][0], db=db_session, now=NOW)
    assert result.overlap_pct == Decimal("54.8")


def test_empty_household_and_reason_precedence(db_session, fit_data):
    user, members = fit_data[0][9]
    folio_ids = db_session.query(Folio.id).filter(Folio.household_member_id.in_([m.id for m in members]))
    db_session.query(Transaction).filter(Transaction.folio_id.in_(folio_ids)).delete(synchronize_session=False)
    db_session.flush()
    assert fit(db_session, fit_data, 9).reason == "no_portfolio"


def test_uses_newest_written_disclosure(db_session, fit_data):
    batch = DisclosureBatch(scheme_id=fit_data[1].id, as_of_date=AS_OF + timedelta(days=1),
                            amc_name="Example AMC", status=DisclosureBatchStatus.WRITTEN, written_at=NOW)
    db_session.add(batch)
    db_session.flush()
    db_session.add(SchemeHolding(batch_id=batch.id, isin=ISINS[0], instrument_name="Example Stock 1",
                                asset_type=AssetType.EQUITY_DOMESTIC, market_value=Decimal("1"), pct_to_nav=Decimal("1")))
    db_session.flush()
    result = fit(db_session, fit_data)
    assert result.overlap_pct == Decimal("1")
    assert result.as_of == AS_OF


def test_stored_only_never_recomputes(db_session, fit_data, monkeypatch):
    from app.services.analytics import lookthrough
    def forbidden(*args, **kwargs):
        pytest.fail("Fit recomputed Analytics")
    monkeypatch.setattr(lookthrough, "compute_stock_holdings", forbidden)
    monkeypatch.setattr(lookthrough, "get_lookthrough_table", forbidden)
    assert fit(db_session, fit_data).overlap_pct == Decimal("54.8")


def test_ambiguous_stock_names_are_not_guessed(db_session, fit_data):
    section = db_session.get(AnalyticsSection, (fit_data[0][0][0].id, "combined", "stock_holdings"))
    payload = section.payload["stock_holdings"]
    section.payload = {"stock_holdings": dict(payload, rows=[dict(row, isin=None) for row in payload["rows"]])}
    db_session.add_all([StockMaster(isin=isin, name="Example Stock 1", as_of_date=AS_OF, source="synthetic") for isin in ISINS[:2]])
    db_session.flush()
    assert fit(db_session, fit_data).overlap_pct == Decimal("0")


def test_round_only_after_summing_shared_weights():
    rows = overlap_rows([(isin, "Example", Decimal("0.004")) for isin in ISINS],
                        [{"isin": isin, "instrument_name": "Example", "exposure_pct": "1"} for isin in ISINS])
    assert sum((row.shared for row in rows), Decimal("0")) == Decimal("0.012")


@pytest.mark.parametrize("failed_seed", ["vault", "fit"])
def test_startup_seeds_have_independent_transactions(monkeypatch, failed_seed):
    from unittest.mock import MagicMock
    import app.main as main
    from app.services.admin import content
    from app.services.explore import fit as fit_service

    from app.services.explore import category_explainers
    # H2-7 added a third startup seed (category explainers) with its own session and commit.
    sessions = [MagicMock(), MagicMock(), MagicMock()]
    for session in sessions:
        session.__enter__.return_value = session
    factory = MagicMock(side_effect=sessions)
    monkeypatch.setattr(main, "SessionLocal", factory)
    lock = MagicMock()
    monkeypatch.setattr(main, "_lock_admin_state", lock)
    vault_seed = MagicMock(side_effect=ValueError("vault failed") if failed_seed == "vault" else None)
    fit_seed = MagicMock(side_effect=ValueError("fit failed") if failed_seed == "fit" else None)
    monkeypatch.setattr(content, "seed_consents_at_startup", vault_seed)
    monkeypatch.setattr(fit_service, "seed_fit_consent", fit_seed)
    explainer_seed = MagicMock()
    monkeypatch.setattr(category_explainers, "seed_category_explainers", explainer_seed)
    main._seed_consent_drafts()
    assert factory.call_count == 3
    explainer_seed.assert_called_once_with(sessions[2])
    sessions[2].commit.assert_called_once_with()
    vault_seed.assert_called_once_with(sessions[0])
    fit_seed.assert_called_once_with(sessions[1])
    assert lock.call_count == 3
    sessions[0].commit.assert_called_once_with() if failed_seed == "fit" else sessions[0].commit.assert_not_called()
    sessions[1].commit.assert_called_once_with() if failed_seed == "vault" else sessions[1].commit.assert_not_called()
    assert sessions[0].__exit__.call_args.args[0] is (ValueError if failed_seed == "vault" else None)
    assert sessions[1].__exit__.call_args.args[0] is (ValueError if failed_seed == "fit" else None)


def test_fit_seed_import_failure_does_not_escape_or_undo_vault(monkeypatch):
    import builtins
    from unittest.mock import MagicMock
    import app.main as main
    from app.services.admin import content

    session = MagicMock()
    session.__enter__.return_value = session
    monkeypatch.setattr(main, "SessionLocal", lambda: session)
    monkeypatch.setattr(main, "_lock_admin_state", lambda db: None)
    vault_seed = MagicMock()
    monkeypatch.setattr(content, "seed_consents_at_startup", vault_seed)
    original_import = builtins.__import__
    def failing_import(name, *args, **kwargs):
        if name in ("app.services.explore.fit", "app.services.explore.category_explainers"):
            raise ImportError("fit import failed")
        return original_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, "__import__", failing_import)
    main._seed_consent_drafts()
    vault_seed.assert_called_once_with(session)
    session.commit.assert_called_once_with()


def test_fit_seeding_preserves_admin_published_text(db_session, fit_data):
    doc = db_session.query(ContentVersion).filter_by(key="explore_portfolio_fit").one()
    doc.body = {"text": "Example Admin-published custom wording"}
    db_session.flush()
    before = (doc.id, doc.body.copy(), doc.status, doc.version, doc.published_at.replace(tzinfo=None), doc.approved_by)
    seed_fit_consent(db_session, now=NOW)
    seed_fit_consent(db_session, now=NOW)
    db_session.flush()
    db_session.refresh(doc)
    assert db_session.query(ContentVersion).filter_by(key="explore_portfolio_fit").count() == 1
    assert (doc.id, doc.body, doc.status, doc.version, doc.published_at.replace(tzinfo=None), doc.approved_by) == before
