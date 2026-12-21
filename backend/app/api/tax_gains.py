"""Account-scoped, read-only Tax & Gains routes."""
from dataclasses import fields
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.home import get_now_ist
from app.db.session import get_db
from app.models.user import HouseholdMember, User
from app.services.auth.session import get_data_user
from app.services.dashboard.member_details import require_member
from app.services.import_.coverage import latest_statement_end
from app.services.tax.classes import TaxClass
from app.services.tax.estimate import ZERO
from app.services.tax.report import available_tax_years, tax_report, tax_year_bounds
from app.services.tax.rules import NoTaxRule, rule_for
from app.services.tax.schemas import TaxGainsOut, TaxRates, TaxTiles, TaxYearsOut

router = APIRouter(tags=['tax-gains'])


def _tax_gains(db, user, member_id, tax_year, now):
    today = now.astimezone(ZoneInfo('Asia/Kolkata')).date()
    year = today.year if today.month >= 4 else today.year-1
    tax_year = tax_year if tax_year is not None else f'{year}-{(year+1)%100:02}'
    if member_id is not None:
        require_member(db,user.id,member_id)
        ids = [member_id]
    else:
        ids = list(db.scalars(select(HouseholdMember.id).where(HouseholdMember.user_id == user.id)
                             .order_by(HouseholdMember.created_at,HouseholdMember.id)))
    try:
        _, end = tax_year_bounds(tax_year)
        report = tax_report(db,member_ids=ids,tax_year=tax_year,today=today)
    except ValueError:
        raise HTTPException(422,'invalid_tax_year') from None
    except NoTaxRule:
        raise HTTPException(422,'no_rules_for_year') from None
    try:
        rule = rule_for(db,TaxClass.EQUITY_ORIENTED,min(today,end))
    except NoTaxRule:
        rule = None
        # The tiles then show no rate. Say so, so a missing rule is found by us and not by a stakeholder.
        from app.services.admin import degraded
        degraded.record_degraded("Tax and gains", "no_equity_rate_rule", tax_year, "rate tiles are empty")
    values = {field.name:getattr(report,field.name) for field in fields(report)}
    money_fields = ('realised_st','realised_lt','lt_exempt','lt_taxable','estimated_tax',
                    'unrealised','unrealised_lt','unrealised_st')
    tiles = TaxTiles(**{key:values[key] for key in money_fields},
        rates=TaxRates(equity_stcg=rule.stcg_rate if rule else None,equity_ltcg=rule.ltcg_rate if rule else None,
                       cess=rule.cess_rate if rule else None),
        exemption=sum((part.estimate.exemption for part in report.parts),ZERO))
    dates = [latest_statement_end(db,mid) for mid in ids]
    return TaxGainsOut(**values,year_label=f'FY {tax_year} (Apr–Mar)',
        available_years=available_tax_years(db,today=today),tiles=tiles,
        slab_missing=[{'member_id':part.member_id,'name':part.name} for part in report.parts if part.estimate.slab_missing],
        has_sales=any(part.realised or any(line.sold for line in part.unknown+part.unavailable_lots) for part in report.parts),
        statements_to=min(dates) if dates and all(day is not None for day in dates) else None)


@router.get('/household/aggregate/tax-gains',response_model=TaxGainsOut)
def aggregate_tax_gains(tax_year: str | None = None,user: User = Depends(get_data_user),
    db: Session = Depends(get_db),now: datetime = Depends(get_now_ist)):
    return _tax_gains(db,user,None,tax_year,now)


@router.get('/household-members/{member_id}/tax-gains',response_model=TaxGainsOut)
def member_tax_gains(member_id: UUID,tax_year: str | None = None,user: User = Depends(get_data_user),
    db: Session = Depends(get_db),now: datetime = Depends(get_now_ist)):
    return _tax_gains(db,user,member_id,tax_year,now)


@router.get('/tax-gains/years',response_model=TaxYearsOut)
def tax_years(user: User = Depends(get_data_user),db: Session = Depends(get_db),
              now: datetime = Depends(get_now_ist)):
    return TaxYearsOut(available_years=available_tax_years(db,today=now.astimezone(ZoneInfo('Asia/Kolkata')).date()))
