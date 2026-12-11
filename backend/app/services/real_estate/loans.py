"""Pure loan schedule estimates. Annual rates are percentages, not fractions."""
from __future__ import annotations

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP, localcontext

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.assets import AssetLiability

_ZERO = Decimal(0)
_MAX_MONTHLY_RATE = Decimal("0.025")
_RATE_TOLERANCE = Decimal("1e-24")


def _decimal(value: Decimal, name: str, *, zero: bool = False) -> None:
    if not isinstance(value, Decimal):
        raise TypeError(f"{name} must be Decimal")
    if not value.is_finite() or value < 0 or (not zero and value == 0):
        raise ValueError(f"{name} must be finite and {'nonnegative' if zero else 'positive'}")


def _payment(amount: Decimal, monthly_rate: Decimal, months: int) -> Decimal:
    if monthly_rate == 0:
        return amount / months
    return amount * monthly_rate / (1 - (1 + monthly_rate) ** -months)


def _remaining(terms: LoanTerms, count: int) -> Decimal:
    if count == 0:
        return terms.amount
    with localcontext() as ctx:
        ctx.prec = 40
        i = terms.rate / 1200
        if i == 0:
            return max(_ZERO, terms.amount - terms.emi * count)
        growth = (1 + i) ** count
        return max(_ZERO, terms.amount * growth - terms.emi * (growth - 1) / i)


@dataclass(frozen=True)
class LoanTerms:
    amount: Decimal
    emi: Decimal
    rate: Decimal
    months: int

    def __post_init__(self) -> None:
        for name in ("amount", "emi", "rate"):
            _decimal(getattr(self, name), name, zero=name == "rate")
        if self.rate > 30:
            raise ValueError("Annual rate must be from 0 to 30 percent")
        if type(self.months) is not int or self.months <= 0:
            raise ValueError("months must be a positive integer")
        with localcontext() as ctx:
            ctx.prec = 40
            if self.rate > 0 and self.emi <= self.amount * (self.rate / 1200):
                raise ValueError("EMI must exceed the monthly interest to repay the loan")

    @property
    def displayed_emi(self) -> Decimal:
        return self.emi.quantize(Decimal(1), rounding=ROUND_HALF_UP)

    @property
    def final_emi(self) -> Decimal:
        with localcontext() as ctx:
            ctx.prec = 40
            i = self.rate / 1200
            final_payment = min(self.emi, _remaining(self, self.months - 1) * (1 + i))
            return final_payment.quantize(Decimal(1), rounding=ROUND_HALF_UP)


def _newton_rate(amount: Decimal, emi: Decimal, months: int) -> Decimal | None:
    rate = Decimal("0.008333333333333333333333333333")
    for _ in range(50):
        q = 1 + rate
        denominator = 1 - q ** -months
        derivative = amount * (denominator - rate * months * q ** (-months - 1)) / denominator**2
        if derivative == 0:
            return None
        candidate = rate - (_payment(amount, rate, months) - emi) / derivative
        if not _ZERO < candidate < _MAX_MONTHLY_RATE:
            return None
        if abs(candidate - rate) < _RATE_TOLERANCE:
            return candidate
        rate = candidate
    return None


def _solve_rate(amount: Decimal, emi: Decimal, months: int) -> Decimal:
    low_payment = _payment(amount, _ZERO, months)
    high_payment = _payment(amount, _MAX_MONTHLY_RATE, months)
    if not low_payment <= emi <= high_payment:
        raise ValueError("Solved annual rate must be from 0 to 30 percent")
    if emi == low_payment:
        return _ZERO
    if emi == high_payment:
        return Decimal(30)
    result = _newton_rate(amount, emi, months)
    if result is None:
        low, high = _ZERO, _MAX_MONTHLY_RATE
        for _ in range(100):
            result = (low + high) / 2
            if _payment(amount, result, months) < emi:
                low = result
            else:
                high = result
            if high - low < _RATE_TOLERANCE:
                break
    return result * 1200


def solve(*, amount: Decimal | None = None, emi: Decimal | None = None,
          rate: Decimal | None = None, months: int | None = None) -> LoanTerms:
    """Solve exactly one missing term; retain the unrounded or typed EMI."""
    if sum(value is None for value in (amount, emi, rate, months)) != 1:
        raise ValueError("Supply exactly three loan terms")
    for name, value in (("amount", amount), ("emi", emi), ("rate", rate)):
        if value is not None:
            _decimal(value, name, zero=name == "rate")
    if rate is not None and rate > 30:
        raise ValueError("Annual rate must be from 0 to 30 percent")
    if months is not None and (type(months) is not int or months <= 0):
        raise ValueError("months must be a positive integer")
    with localcontext() as ctx:
        ctx.prec = 40
        if rate is None:
            assert amount is not None and emi is not None and months is not None
            rate = _solve_rate(amount, emi, months)
        elif amount is None:
            assert emi is not None and months is not None
            amount = emi / _payment(Decimal(1), rate / 1200, months)
        elif emi is None:
            assert months is not None
            emi = _payment(amount, rate / 1200, months)
        else:
            i = rate / 1200
            if emi <= amount * i:
                raise ValueError("EMI must exceed the monthly interest to repay the loan")
            n = amount / emi if i == 0 else -(1 - amount * i / emi).ln() / (1 + i).ln()
            nearest = n.to_integral_value(rounding=ROUND_HALF_UP)
            if abs(n - nearest) < _RATE_TOLERANCE:
                n = nearest
            months = int(n.to_integral_value(rounding=ROUND_CEILING))
    assert amount is not None and emi is not None and rate is not None and months is not None
    return LoanTerms(amount, emi, rate, months)


def balance_after(terms: LoanTerms, first_emi_date: date, today: date) -> Decimal:
    """Count scheduled EMI dates inclusively, clamping the original day each month."""
    if today < first_emi_date:
        return terms.amount
    elapsed = (today.year - first_emi_date.year) * 12 + today.month - first_emi_date.month
    due_day = min(first_emi_date.day, monthrange(today.year, today.month)[1])
    count = elapsed + (today.day >= due_day)
    return _ZERO if count >= terms.months else _remaining(terms, count)


def ltv(outstanding: Decimal, value: Decimal) -> Decimal | None:
    _decimal(outstanding, "outstanding", zero=True)
    _decimal(value, "value", zero=True)
    return outstanding / value * 100 if value else None


def current_balance(db: Session, loan: AssetLiability, on: date) -> tuple[Decimal | None, date, str]:
    from app.services.assets.liabilities import latest_balance

    observation = latest_balance(db, loan.id, on)
    if observation is not None and observation.source != 'estimate':
        return observation.outstanding, observation.as_on, observation.source
    if all(value is not None for value in
           (loan.original_amount, loan.emi, loan.rate_pct, loan.tenure_months, loan.start_date)):
        terms = LoanTerms(loan.original_amount, loan.emi, loan.rate_pct, loan.tenure_months)
        return balance_after(terms, loan.start_date, on), on, 'estimate'
    if observation is not None:
        return observation.outstanding, observation.as_on, observation.source
    return None, on, 'estimate'



def edit(db: Session, loan: AssetLiability, changes: dict[str, Decimal | int | str | date], *, on: date) -> None:
    """Edit terms while appending, never replacing, balance observations."""
    from app.services.assets.liabilities import BalanceIn, add_balance

    if loan.closed_on is not None:
        raise ValueError('Loan is already closed')
    first = changes.get('first_emi_date', loan.start_date)
    if first is not None and first > on:
        raise ValueError('First EMI date cannot be in the future')
    balance_on = changes.get('as_on', on)
    if 'outstanding' in changes and (balance_on > on or (first is not None and balance_on < first)):
        raise ValueError('Balance date must be between the first EMI date and today')
    from app.models.assets import LiabilityBalance
    amount = changes.get('amount', loan.original_amount)
    if 'outstanding' in changes and amount is not None and changes['outstanding'] > amount:
        raise ValueError('Outstanding cannot exceed the loan amount')
    if 'first_emi_date' in changes and db.scalar(select(LiabilityBalance.id).where(
            LiabilityBalance.liability_id == loan.id, LiabilityBalance.as_on < first).limit(1)) is not None:
        raise ValueError('First EMI date cannot be after an existing balance date')
    fields = {'amount':'original_amount', 'emi':'emi', 'rate':'rate_pct', 'months':'tenure_months'}
    if changes.keys() & fields.keys():
        values = {key: changes.get(key, getattr(loan, column)) for key, column in fields.items()}
        terms = solve(**values) if None in values.values() else LoanTerms(**values)
        for key, column in fields.items():
            setattr(loan, column, getattr(terms, key))
    for key, column in (('first_emi_date', 'start_date'), ('lender', 'lender'),
                        ('borrower_share_pct', 'borrower_share_pct')):
        if key in changes:
            setattr(loan, column, changes[key])
    db.flush()
    db.refresh(loan)
    if 'outstanding' in changes:
        add_balance(db, loan.id, BalanceIn(outstanding=changes['outstanding'],
            as_on=balance_on, source=changes.get('source', 'manual')))


def close(db: Session, loan: AssetLiability, *, on: date) -> None:
    """Keep the liability and its observations; closed_on removes it from active totals."""
    if loan.start_date is not None and on < loan.start_date:
        raise ValueError('Close date cannot precede the first EMI date')
    if loan.closed_on is None:
        loan.closed_on = on
        db.flush()
