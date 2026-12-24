import asyncio
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock

from app.models.reference import Scheme
from app.services.analytics import category_ranking


def test_funds_come_in_scheme_id_order(db_session, monkeypatch):
    ids = [uuid.UUID(int=n) for n in (900, 2, 700, 4, 500, 6, 300, 8)]
    for sid in ids:
        db_session.add(Scheme(id=sid, name=f"Invented Fund {sid.int}",
                             amc_name="Invented AMC", sebi_category=""))
    db_session.commit()
    monkeypatch.setattr(category_ranking, "compute_holdings", AsyncMock(
        return_value=[SimpleNamespace(scheme_id=str(sid)) for sid in ids]))
    result = asyncio.run(category_ranking.compute_category_ranking(db_session, [uuid.uuid4()]))
    assert [row.scheme_id for row in result.funds] == [str(sid) for sid in sorted(ids)]
