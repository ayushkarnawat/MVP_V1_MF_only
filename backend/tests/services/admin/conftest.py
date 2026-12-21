from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.admin import AdminUser
from app.models.enums import ImportStatus, SourceCasType, TransactionType
from app.models.folio import Folio
from app.models.imports import Import
from app.models.reference import Scheme
from app.models.source_difference import SourceDifference
from app.models.transaction import Transaction
from app.models.transaction_import import TransactionImport
from tests.api.admin.conftest import family_sharma  # noqa: F401

NOW = datetime(2026, 11, 30, 12, tzinfo=timezone.utc)


@pytest.fixture
def quality_family(db_session, family_sharma, monkeypatch):
    from unittest.mock import Mock
    monkeypatch.setattr("app.services.admin.quality._build_dispatcher", lambda:Mock(dispatch=Mock(return_value=False)))
    actor = AdminUser(name="Invented Ops", email="quality@example.test", role="ops", status="active")
    scheme = Scheme(name="Alpha Flexi Cap", amc_name="Alpha", sebi_category="Flexi Cap")
    db_session.add_all([actor, scheme])
    db_session.flush()
    folios = {}
    for key in ("rahul", "asha", "priya"):
        folio = Folio(household_member_id=family_sharma[key].id, scheme_id=scheme.id, folio_number="998841")
        db_session.add(folio)
        folios[key] = folio
    db_session.commit()
    return actor, family_sharma, folios


def held_pair(db, family, member, sources, ends, *, candidates=1):
    _, people, folios = family
    imports = []
    for source, end in zip(sources, ends):
        imp = Import(household_member_id=people[member].id, status=ImportStatus.CONFIRMED,
                     source_cas_type=source, statement_to_date=end, uploaded_at=NOW, confirmed_at=NOW)
        db.add(imp)
        db.flush()
        imports.append(imp)
    saved = []
    for occurrence in range(1, candidates + 1):
        txn = Transaction(folio_id=folios[member].id, import_id=imports[1].id, date=date(2026, 11, 13),
            type=TransactionType.PURCHASE_SIP, amount=Decimal("5000"), units=Decimal("41.812"),
            nav=Decimal("119.5839"), occurrence=occurrence)
        db.add(txn)
        db.flush()
        db.add(TransactionImport(transaction_id=txn.id, transaction_date=txn.date, import_id=imports[1].id))
        saved.append(str(txn.id))
    diff = SourceDifference(member_id=people[member].id, folio_id=folios[member].id, import_id=imports[0].id,
        kind="held_ambiguous", created_at=NOW, detail={"rows": [{"date":"2026-11-12", "type":"purchase",
        "amount":"5000", "units":"41.812", "nav":"119.5839", "balance":None, "stamp_duty":None,
        "external_ref":None}], "candidates":saved})
    db.add(diff)
    db.commit()
    return diff


@pytest.fixture
def held_cas_vs_mfc(db_session, quality_family):
    return held_pair(db_session, quality_family, "priya", (SourceCasType.CAMS, SourceCasType.MFCENTRAL),
                     (date(2026, 11, 30), date(2026, 11, 30)), candidates=2)


@pytest.fixture
def held_cas_vs_cas(db_session, quality_family):
    return held_pair(db_session, quality_family, "asha", (SourceCasType.CAMS, SourceCasType.KFINTECH),
                     (date(2026, 10, 31), date(2026, 11, 30)))


@pytest.fixture
def held_mfc_vs_mfc(db_session, quality_family):
    return held_pair(db_session, quality_family, "rahul", (SourceCasType.MFCENTRAL, SourceCasType.MFCENTRAL),
                     (date(2026, 10, 28), date(2026, 11, 28)))
