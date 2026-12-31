"""6b check script: 30 families and months for outgoings (SIPs, loans, insurance, typed, holidays, child exclusion)."""
from __future__ import annotations

import calendar
import random
from datetime import date
from decimal import Decimal

from app.models.assets import Asset, AssetLiability, AssetOwner, LiabilityBalance, PropertyRecurringItem
from app.models.enums import Relationship, TransactionType
from app.models.transaction import Transaction
from app.services.mira import outgoings
from app.services.mira.errors import MiraError
from b_cases import SEED, add_holding, format_failures, make_member, make_scheme, make_user


def _build_sip_history(db, member, scheme, folio_number: str, amount: Decimal, anchor_day: int, last_seen: date) -> None:
    # 3 monthly SIP instalments ending 2026-12-<day>
    dates_list = [
        date(2026, 10, min(anchor_day, 31)),
        date(2026, 11, min(anchor_day, 30)),
        date(2026, 12, min(anchor_day, 31)),
    ]
    folio, imp = add_holding(
        db, member, scheme, folio_number=folio_number,
        units=Decimal('10.000'), nav=Decimal('50.0000'),
        txn_type=TransactionType.PURCHASE_SIP, txn_date=dates_list[0],
        on=last_seen, last_seen_as_of=last_seen,
    )
    # Replace initial txn date/amount with exact 3 SIP instalments
    db.query(Transaction).filter(Transaction.folio_id == folio.id).delete()
    db.flush()
    for on in dates_list:
        db.add(Transaction(
            folio_id=folio.id,
            import_id=imp.id,
            type=TransactionType.PURCHASE_SIP,
            date=on,
            amount=amount,
            units=(amount / Decimal('50')).quantize(Decimal('0.001')),
            nav=Decimal('50.0000'),
        ))
    db.flush()


def test_months(db_session, monkeypatch):
    rng = random.Random(SEED)
    scheme = make_scheme(db_session, name='Horizon Monthly Direct Growth', base_name='Horizon Monthly', amfi=891001)

    total_cases = 30
    failures: list[str] = []

    # Mix of target months including short months (Feb non-leap, Apr, Jun, Sep, Nov) and leap Feb 2028.
    target_months = [
        date(2027, 2, 1),   # short month, non-leap (31st -> 28th, Sunday = bank holiday)
        date(2028, 2, 1),   # leap year (31st / 29th -> 29 Feb)
        date(2027, 4, 1),   # 30-day month (31st -> 30th)
        date(2027, 1, 1),   # Republic Day (26 Jan) + 2nd Sat (9 Jan)
        date(2027, 8, 1),   # Independence Day (15 Aug)
        date(2027, 10, 1),  # Gandhi Jayanti (2 Oct)
        date(2027, 6, 1),   # 30-day month + stopped SIP scenario
        date(2027, 9, 1),   # 30-day month
        date(2027, 11, 1),  # 30-day month
        date(2027, 3, 1),   # 31-day month
    ]

    for idx in range(total_cases):
        lang = 'en' if idx % 2 == 0 else 'hi'
        target = target_months[idx % len(target_months)]
        month_str = target.strftime('%Y-%m')
        last_dom = calendar.monthrange(target.year, target.month)[1]

        # Set today_ist to start of target month so ended_on = today_ist removes ended payments from target month.
        today_val = target.replace(day=15)
        monkeypatch.setattr('app.services.mira.dates.today_ist', lambda d=today_val: d)

        user = make_user(db_session, phone=f'+9190000200{idx:02d}', lang=lang)
        adult = make_member(db_session, user, name=f'Adult {idx}', relationship=Relationship.SELF)
        spouse = make_member(db_session, user, name=f'Spouse {idx}', relationship=Relationship.SPOUSE)
        has_child = (idx % 6 == 5)  # 5 cases with a child whose payments must stay out
        child = make_member(db_session, user, name=f'Child {idx}', relationship=Relationship.CHILD) if has_child else None

        expected_items: list[tuple[date, Decimal]] = []
        holiday_dates_expected: set[date] = set()

        # 1. Active SIP (clamped to month end when anchor_day == 31 or 29)
        if idx % 5 != 4:
            sip_day = 31 if target.month in (2, 4, 6, 9, 11) else rng.choice((5, 10, 15, 28))
            sip_amt = Decimal(rng.choice(('1250.50', '2500.00', '3333.25', '5000.00')))
            if target == date(2027, 6, 1) and idx % 2 == 0:
                # Stopped SIP: statement date 2027-05-31 (missed >= 3 since Dec 2026) -> 0
                _build_sip_history(db_session, adult, scheme, f'FOL-{idx}-S', sip_amt, sip_day, date(2027, 5, 31))
            else:
                _build_sip_history(db_session, adult, scheme, f'FOL-{idx}-A', sip_amt, sip_day, date(2026, 12, 31))
                due_sip = date(target.year, target.month, min(sip_day, last_dom))
                expected_items.append((due_sip, sip_amt))

        # 2. Child SIP or typed payment (must stay out!)
        if child is not None:
            child_sip_amt = Decimal('1500.00')
            _build_sip_history(db_session, child, scheme, f'FOL-{idx}-C', child_sip_amt, 10, date(2026, 12, 31))
            try:
                outgoings.add(db_session, user, outgoings.OutgoingIn(
                    label='Child class fee', amount=Decimal('800.00'), frequency='monthly',
                    next_date=date(target.year, target.month, 12), member_id=child.id, confirmed=True,
                ))
                failures.append(f'case {idx + 1}: a payment was saved for a child')
            except MiraError:
                pass

        # 3. Real estate asset with active loan, closed loan, and insurance
        if idx % 3 != 2:
            asset = Asset(
                user_id=user.id, name=f'Flat {idx}', asset_class='real_estate', subtype='flat',
                status='active', acquired_on_precision='day', cost_basis_kind='purchase',
                entry_precision='exact', source='manual',
            )
            db_session.add(asset)
            db_session.flush()
            db_session.add_all([
                AssetOwner(asset_id=asset.id, household_member_id=adult.id, share_pct=Decimal('50')),
                AssetOwner(asset_id=asset.id, household_member_id=spouse.id, share_pct=Decimal('50')),
            ])
            # Active loan (100% shared across adult+spouse)
            emi = Decimal(rng.choice(('12000.50', '18500.00', '22400.75')))
            loan_day = rng.choice((7, 14, 21))
            db_session.add(AssetLiability(
                asset_id=asset.id, kind='home_loan',
                start_date=date(2026, 1, loan_day), emi=emi, tenure_months=120,
            ))
            expected_items.append((date(target.year, target.month, loan_day), emi))

            # Closed loan (closed_on <= target) -> must NOT count
            db_session.add(AssetLiability(
                asset_id=asset.id, kind='top_up',
                start_date=date(2025, 1, 5), emi=Decimal('4500.00'), tenure_months=60,
                closed_on=target,
            ))

            # Zero-balance loan -> must NOT count
            zero_loan = AssetLiability(
                asset_id=asset.id, kind='lap',
                start_date=date(2025, 1, 6), emi=Decimal('3200.00'), tenure_months=60,
            )
            db_session.add(zero_loan)
            db_session.flush()
            db_session.add(LiabilityBalance(
                liability_id=zero_loan.id, as_on=target, outstanding=Decimal('0'), source='manual',
            ))

            # Insurance (annual in target.month, or ended before target)
            ins_amt = Decimal('4800.25')
            ins_day = 18
            db_session.add(PropertyRecurringItem(
                asset_id=asset.id, kind='insurance', amount=ins_amt,
                frequency='annual', from_date=date(2026, target.month, ins_day),
            ))
            expected_items.append((date(target.year, target.month, ins_day), ins_amt))

            # Ended property item -> must NOT count
            db_session.add(PropertyRecurringItem(
                asset_id=asset.id, kind='maintenance', amount=Decimal('900.00'),
                frequency='monthly', from_date=date(2026, 1, 20), to_date=date(target.year, target.month, 3),
            ))

        # 4. Typed payments (monthly, annual, once, ended, bank holiday)
        monthly_amt = Decimal(rng.choice(('750.25', '1100.00', '2000.50')))
        monthly_day = 31 if target.month == 2 else 11
        outgoings.add(db_session, user, outgoings.OutgoingIn(
            label='Society fee', amount=monthly_amt, frequency='monthly',
            next_date=date(2026, 12, monthly_day), member_id=adult.id, confirmed=True,
        ))
        expected_items.append((date(target.year, target.month, min(monthly_day, last_dom)), monthly_amt))

        if idx % 2 == 0:
            once_amt = Decimal('3100.40')
            once_day = 26 if target.month == 1 else (15 if target.month == 8 else (2 if target.month == 10 else 9))
            once_date = date(target.year, target.month, once_day)
            outgoings.add(db_session, user, outgoings.OutgoingIn(
                label='Annual club', amount=once_amt, frequency='once',
                next_date=once_date, member_id=spouse.id, confirmed=True,
            ))
            expected_items.append((once_date, once_amt))
            if (once_date.month, once_date.day) in ((1, 26), (8, 15), (10, 2)) or once_date.weekday() == 6 or (
                once_date.weekday() == 5 and (once_date.day - 1) // 7 in (1, 3)
            ):
                holiday_dates_expected.add(once_date)

        # Ended typed payment -> must NOT count
        ended = outgoings.add(db_session, user, outgoings.OutgoingIn(
            label='Ended gym', amount=Decimal('1999.00'), frequency='monthly',
            next_date=date(target.year, target.month, 4), member_id=adult.id, confirmed=True,
        ))
        outgoings.remove(db_session, user, ended.id)

        db_session.flush()

        # Compute expected total, heavy day, and heavy day sum independently
        expected_total = sum((amt for _, amt in expected_items), Decimal('0'))
        by_day: dict[date, Decimal] = {}
        for on, amt in expected_items:
            by_day[on] = by_day.get(on, Decimal('0')) + amt
        if by_day:
            expected_heavy_day = max(sorted(by_day), key=lambda d: by_day[d])
            expected_heavy_sum = by_day[expected_heavy_day]
        else:
            expected_heavy_day = None
            expected_heavy_sum = None

        result = outgoings.month(db_session, user, month_str, None)

        errs: list[str] = []
        if result.total != expected_total:
            errs.append(f'total expected {expected_total}, got {result.total}')
        if expected_heavy_day is None:
            if result.heavy_day is not None:
                errs.append(f'heavy_day expected None, got {result.heavy_day}')
        else:
            if result.heavy_day is None or result.heavy_day.on != expected_heavy_day or result.heavy_day.total != expected_heavy_sum:
                errs.append(
                    f'heavy_day expected ({expected_heavy_day}, {expected_heavy_sum}), '
                    f'got {None if result.heavy_day is None else (result.heavy_day.on, result.heavy_day.total)}'
                )
        for h_date in holiday_dates_expected:
            h_items = [i for i in result.items if i.on == h_date]
            if not h_items or not all(i.note for i in h_items):
                errs.append(f'holiday note missing on {h_date}')

        if errs:
            failures.append(f'case {idx + 1} ({month_str}, child={has_child}): ' + '; '.join(errs))

    assert not failures, format_failures('months', total_cases, failures)
    print(f'months: {total_cases} of {total_cases} right')
