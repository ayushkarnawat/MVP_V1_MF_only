import asyncio
from datetime import date

import pytest

from app.models.reference import NavHistory
from app.services.dashboard import holdings
from app.services.tax.classes import TaxClass
from app.services.tax.report import tax_report
from tests.services.tax.test_g1_p5 import ON, dated_book  # noqa: F401
from tests.services.test_segregation import pocket_book  # noqa: F401


@pytest.mark.parametrize('unmatched', [False, True])
def test_unknown_split_holding_serializes(pocket_book, monkeypatch, unmatched):
    db, member, _, pocket, folios, event, _, _, _ = pocket_book

    class Clock(date):
        @classmethod
        def today(cls):
            return cls(2026, 10, 5)

    monkeypatch.setattr(holdings, 'date', Clock)
    if unmatched:
        folios[0].folio_key = 'unmatched-synthetic-folio'
    else:
        db.delete(db.get(NavHistory, (pocket.id, event.date)))
    db.flush()
    rows = asyncio.run(holdings.compute_holdings(db, [member.id], stored_only=True))
    [row] = [row for row in rows if row.scheme_id == str(pocket.id)]
    result = row.model_dump(mode='json')
    assert result['status'] == 'side_pocket'
    assert result['segregation']['approximate'] is True
    assert result['segregation']['main_share_pct'] is None
    assert result['segregation']['parent_scheme_id'] == (None if unmatched else str(folios[0].scheme_id))


def test_tax_report_keeps_purchase_window_rules_for_open_debt(dated_book):
    db, member, position = dated_book
    position('Debt Scheme - Liquid Fund', date(2023, 3, 31))
    result = tax_report(db, member_ids=[member.id], tax_year='2026-27', today=ON)
    [line] = result.parts[0].unrealised
    assert line.tax_class is TaxClass.OTHER_DEBT
    assert line.term == 'long' and line.rule_version == 'g1-test'
    assert result.unavailable_funds == []
