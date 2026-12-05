import importlib.util
from datetime import date
from decimal import Decimal as D
from pathlib import Path

import pytest
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db.base import Base
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.services.tax.classes import TaxClass
from app.services.tax.rules import NoTaxRule, profile_choices, rule_for


@pytest.fixture
def seeded():
    engine = create_engine('sqlite://')
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        path = Path(__file__).resolve().parents[3] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
        spec = importlib.util.spec_from_file_location('tax_seed', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.op = Operations(MigrationContext.configure(conn))
        module.upgrade()
    with Session(engine) as db:
        yield db
    engine.dispose()


def test_rule_for_active_by_sale_date(seeded):
    row = seeded.query(TaxRuleRow).filter_by(tax_class='equity_oriented').one()
    row.status = TaxRuleStatus.RETIRED
    row.effective_to = date(2026, 12, 31)
    seeded.add(TaxRuleRow(tax_class='equity_oriented', tax_year='2026-27', version_no=2, version_label='v2026.2', effective_from=date(2027, 1, 1), status=TaxRuleStatus.ACTIVE, stcg_rate=D('0.25')))
    seeded.add(TaxRuleRow(tax_class='equity_oriented', tax_year='2026-27', version_no=3, version_label='draft', effective_from=date(2026, 4, 1), status=TaxRuleStatus.DRAFT, stcg_rate=D('0.99')))
    seeded.flush()
    assert rule_for(seeded, TaxClass.EQUITY_ORIENTED, date(2026, 12, 31)).stcg_rate == D('0.20')
    assert rule_for(seeded, TaxClass.EQUITY_ORIENTED, date(2027, 1, 1)).version == 'v2026.2'


def test_no_rule_before_first_version(seeded):
    with pytest.raises(NoTaxRule):
        rule_for(seeded, TaxClass.EQUITY_ORIENTED, date(2026, 3, 31))


def test_specified_variant_and_other_debt(seeded):
    sale = date(2026, 9, 1)
    assert rule_for(seeded, TaxClass.SPECIFIED, sale, bought_on=date(2023, 3, 31)).long_term_months == 24
    assert rule_for(seeded, TaxClass.SPECIFIED, sale, bought_on=date(2023, 4, 1)).slab_based
    assert rule_for(seeded, TaxClass.SPECIFIED, sale).long_term_months is None
    # other_debt is a per-lot display class; its rule is the 'specified' row for the purchase window.
    old = rule_for(seeded, TaxClass.OTHER_DEBT, sale, bought_on=date(2021, 5, 10))
    assert old.tax_class == TaxClass.SPECIFIED and old.long_term_months == 24
    assert rule_for(seeded, 'other_debt', sale, bought_on=date(2023, 4, 1)).slab_based


def test_profile_choices_are_decimal(seeded):
    choices = profile_choices(seeded, date(2026, 12, 1))
    assert choices.slabs['old'] == [D('0'), D('0.05'), D('0.20'), D('0.30')]
    assert choices.bands[-1] == ('above_5cr', D('0.25'), D('0.37'))
