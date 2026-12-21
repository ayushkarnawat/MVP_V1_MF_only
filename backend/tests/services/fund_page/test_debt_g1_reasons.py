from datetime import date
from decimal import Decimal
from types import SimpleNamespace

import pytest

from app.services.fund_page import debt_copy
from app.services.fund_page.debt_composition import debt_state_notes
from app.services.fund_page.schemas import DebtProfileOut


@pytest.mark.parametrize('missing', [
    'ytm', 'modified_duration', 'macaulay_duration', 'average_maturity',
])
@pytest.mark.parametrize('has_batch', [True, False])
def test_missing_profile_metric_has_fixed_reason(missing, has_batch):
    values = dict(ytm=Decimal('6'), modified_duration=Decimal('1.9'),
        macaulay_duration=Decimal('2'), average_maturity=Decimal('3'),
        prc_rate_class=1, prc_credit_class=1, riskometer=2)
    values[missing] = None
    basis = {name: 'file_footer' for name in values}
    basis['modified_duration'] = 'factsheet'
    basis[missing] = None
    profile = DebtProfileOut(**values, basis=basis, as_of={})
    scheme = SimpleNamespace(sebi_category='Debt Scheme - Liquid Fund',
        name='Synthetic Liquid Fund', amc_name='Alpha Mutual Fund')
    batch = SimpleNamespace(as_of_date=date(2026, 10, 31)) if has_batch else None
    notes = debt_state_notes(scheme, batch, [], profile, date(2026, 11, 10))
    assert any(note.card == missing and note.reason == 'no_footer'
        and note.sentence == debt_copy.NO_FOOTER for note in notes)
    if not has_batch:
        assert notes[0].card == 'holdings'
        assert notes[0].reason == 'no_file_for_type'
