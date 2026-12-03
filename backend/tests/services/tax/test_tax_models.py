from decimal import Decimal as D

from sqlalchemy import Numeric


def test_tax_models_are_registered_and_decimal():
    from app.db.base import Base
    from app.models.tax import TaxRuleRow, MemberTaxProfile, TaxRuleStatus
    from app.models.enums import TransactionType
    from app.models.reference import Scheme

    assert TaxRuleRow.__table__ is Base.metadata.tables['tax_rules']
    assert MemberTaxProfile.__table__ is Base.metadata.tables['member_tax_profiles']
    assert {'tax_class', 'tax_class_override'} <= set(Scheme.__table__.columns.keys())
    assert TransactionType.TDS.value == 'tds'
    assert TaxRuleStatus.ACTIVE.value == 'active'
    for name in ('stcg_rate', 'ltcg_rate', 'exemption_amount', 'surcharge_cap', 'cess', 'stt_rate', 'stamp_duty_rate'):
        assert isinstance(TaxRuleRow.__table__.c[name].type, Numeric)
        assert TaxRuleRow.__table__.c[name].type.asdecimal
    assert not any('pan' in c.name.lower() for c in MemberTaxProfile.__table__.columns)
    fk = next(iter(MemberTaxProfile.__table__.c.member_id.foreign_keys))
    assert fk.ondelete == 'CASCADE'
