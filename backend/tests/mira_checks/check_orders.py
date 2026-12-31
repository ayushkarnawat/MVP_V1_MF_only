"""6b check script: 60 order screens (buy, sell, SIP, switch, payment/OTP, ambiguities, advice guard)."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import random
import re
from datetime import date
from decimal import Decimal

from alembic.migration import MigrationContext
from alembic.operations import Operations

from app.models.enums import Relationship, SchemePlanType
from app.models.mira import MiraOutgoing
from app.models.reference import SchemeFacts
from app.models.tax import MemberTaxProfile
from app.services.import_.crypto import encrypt_bytes
from app.services.mira.guards import guard_blocks
from app.services.mira.money_text import rupees
from app.services.mira.order_check import check_order, read_order
from b_cases import SEED, add_holding, format_failures, make_member, make_scheme, make_user

_ADVICE_RE = re.compile(
    r'\b(?:you should|must|avoid|wait before|don\'t buy|don\'t sell|buy now|sell now)\b|'
    r'आपको\s+(?:खरीदना|बेचना|रुकना)\s+चाहिए|मत\s+(?:खरीदें|बेचें)',
    re.I,
)
_TO_HINDI_DIGITS = str.maketrans('0123456789', '०१२३४५६७८९')

_PAYMENT_TEMPLATES = [
    (['Pay using Debit Card', '4111 2222 3333 4444', 'CVV 123', 'Expiry 08/29'], ('4111', '2222', '3333', '4444', '123')),
    (['Card 3782 822463 10005', 'Pay ₹10,000'], ('3782', '822463', '10005', '10,000')),
    (['Enter the code sent to your mobile', '482910'], ('482910',)),
    (['ओटीपी दर्ज करें', '654321', 'Resend OTP'], ('654321',)),
    (['Enter UPI PIN', 'Pay ₹15,000'], ('15,000',)),
    (['Verify', 'Enter the 6 digit code we sent', 'Code', '739201'], ('739201',)),
    (['Credit Card details', '5500 1111 2222 3333', 'Valid Thru 11/28', 'CVV 456'], ('5500', '1111', '2222', '3333', '456')),
    (['Net Banking', 'Razorpay', 'Pay ₹25,000'], ('25,000',)),
    (['Enter MPIN to proceed', 'Pay using BillDesk', '₹8,000'], ('8,000',)),
    (['कोड डालें', '918273', 'Valid Thru 09/30'], ('918273',)),
]

_ACTION_LABELS = {
    'en': {'sell': 'Sell / Redeem', 'buy': 'Buy', 'sip': 'SIP', 'payment': 'Payment'},
    'hi': {'sell': 'बिक्री / रिडीम', 'buy': 'खरीद', 'sip': 'SIP', 'payment': 'भुगतान'},
}


def _seed_tax_rules(db_session) -> None:
    path = Path(__file__).resolve().parents[2] / 'alembic/versions/0067_tax_rules_seed_2026_27.py'
    spec = importlib.util.spec_from_file_location('mira_check_order_tax_seed', path)
    seed = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(seed)
    seed.op = Operations(MigrationContext.configure(db_session.connection()))
    seed.upgrade()


def _field(sheet, key: str):
    return next((f for f in (sheet.fields or []) if f.key == key), None)


def _rows(sheet):
    return [r for b in sheet.right if b.type == 'rows' for r in b.rows]


def _check_no_advice(sheet) -> str | None:
    if not guard_blocks(sheet.left) or not guard_blocks(sheet.right):
        return 'guard_blocks rejected sheet'
    for block in [*sheet.left, *sheet.right]:
        if _ADVICE_RE.search(block.plain):
            return f'advice phrase in block: {block.plain}'
    for row in _rows(sheet):
        if _ADVICE_RE.search(row.label) or (row.sub and _ADVICE_RE.search(row.sub)):
            return f'advice phrase in row: {row.label}'
    return None


def test_orders(db_session):
    _seed_tax_rules(db_session)
    rng = random.Random(SEED)
    today = date(2026, 12, 29)

    # Build one reusable synthetic family per language ('en', 'hi') plus one stranger.
    stranger = make_user(db_session, phone='+919000010099')
    stranger_member = make_member(db_session, stranger, name='Karan')

    families = {}
    for idx, lang in enumerate(('en', 'hi')):
        user = make_user(db_session, phone=f'+91900001000{idx}', lang=lang)
        asha = make_member(db_session, user, name='Asha', relationship=Relationship.SELF)
        vikram = make_member(db_session, user, name='Vikram', relationship=Relationship.SPOUSE)
        child = make_member(db_session, user, name='Rohan', relationship=Relationship.CHILD)
        for m in (asha, vikram):
            db_session.add(MemberTaxProfile(
                member_id=m.id, regime='new', slab_rate=Decimal('0.30'),
                income_band='up_to_50l', residency='resident',
            ))
        db_session.add(MiraOutgoing(
            user_id=user.id,
            label='Home EMI',
            amount_encrypted=encrypt_bytes(b'25000'),
            frequency='monthly',
            next_date=date(2026, 12, 5),
            source='manual',
        ))
        families[lang] = (user, asha, vikram, child)

    direct_flexi = make_scheme(
        db_session, name='Nova Flexi Cap Direct Growth', base_name='Nova Flexi Cap',
        amfi=890001, plan_type=SchemePlanType.DIRECT, family_key='nova-flexi',
    )
    regular_flexi = make_scheme(
        db_session, name='Nova Flexi Cap Regular Growth', base_name='Nova Flexi Cap',
        amfi=890002, plan_type=SchemePlanType.REGULAR, family_key='nova-flexi',
    )
    large_cap = make_scheme(
        db_session, name='Nova Large Cap Direct Growth', base_name='Nova Large Cap',
        amfi=890003, plan_type=SchemePlanType.DIRECT, family_key='nova-large',
    )
    for sc in (direct_flexi, regular_flexi, large_cap):
        db_session.add(SchemeFacts(
            scheme_id=sc.id,
            extraction_status='extracted',
            exit_load=[{'pct': '1', 'days_max': 365}, {'pct': '0', 'days_max': None}],
        ))
    db_session.flush()

    for lang, (user, asha, vikram, child) in families.items():
        add_holding(db_session, asha, direct_flexi, folio_number='20001111', units=Decimal('200.000'), on=today)
        add_holding(db_session, vikram, direct_flexi, folio_number='30001111', units=Decimal('150.000'), on=today)
        add_holding(db_session, asha, large_cap, folio_number='40002222', units=Decimal('50.000'), on=today)
        add_holding(db_session, child, large_cap, folio_number='50008888', units=Decimal('300.000'), on=today)
    add_holding(db_session, stranger_member, large_cap, folio_number='60009999', units=Decimal('400.000'), on=today)

    failures: list[str] = []
    total = 60

    # First 10 cases: payment / card / OTP screens (must not be read at all).
    for case_idx in range(10):
        lang = 'en' if case_idx % 2 == 0 else 'hi'
        user = families[lang][0]
        raw_lines, forbidden_tokens = _PAYMENT_TEMPLATES[case_idx]
        lines = list(raw_lines)
        if case_idx % 3 == 1:
            rng.shuffle(lines)

        parsed = read_order(lines)
        if parsed.kind != 'payment' or any(x is not None for x in (parsed.fund, parsed.amount, parsed.units, parsed.folio_tail)):
            failures.append(f'case {case_idx + 1} (payment): expected payment with empty fields, got {parsed}')
            continue

        sheet = check_order(db_session, user, lines=lines, today=today)
        adv_err = _check_no_advice(sheet)
        if adv_err:
            failures.append(f'case {case_idx + 1} (payment): {adv_err}')
            continue
        dumped = sheet.model_dump_json()
        leaked = [tok for tok in forbidden_tokens if tok in dumped]
        action_f = _field(sheet, 'action')
        if leaked or not action_f or action_f.value != _ACTION_LABELS[lang]['payment']:
            failures.append(f'case {case_idx + 1} (payment): leaked={leaked}, action={action_f}')

    # Remaining 50 cases: buy, sell, SIP, switch, amount/units, label order, nearly-same fund, family/foreign folio, over-units.
    scenarios = [
        'buy_amount',
        'sell_amount',
        'sell_units',
        'sip_heavy',
        'switch_out',
        'regular_warn',
        'ambig_fund',
        'child_folio',
        'stranger_folio',
        'ambig_folio',
        'over_units',
        'unclear_amount',
    ]
    for idx in range(50):
        case_num = 11 + idx
        lang = rng.choice(('en', 'hi'))
        user, asha, vikram, _ = families[lang]
        scenario = scenarios[idx % len(scenarios)]
        use_hindi_digits = (idx % 4 == 3)
        label_after = (idx % 2 == 1)
        with_distractors = (idx % 3 == 0)

        def fmt_num(n: int) -> str:
            s = f'{n:,}'
            return s.translate(_TO_HINDI_DIGITS) if use_hindi_digits else s

        # Defaults
        expected_kind = 'buy'
        expected_fund = direct_flexi.name
        expected_fund_unsure = False
        expected_amount: Decimal | None = None
        expected_units: Decimal | None = None
        expected_amount_unsure = False
        expected_folio_unsure = False
        expected_mark: str | None = None
        hidden_names: tuple[str, ...] = ()

        if scenario == 'buy_amount':
            expected_kind = 'buy'
            amt = rng.choice((5000, 10000, 25000))
            expected_amount = Decimal(amt)
            action_line = rng.choice(('Buy', 'Invest Now', 'खरीद'))
            fund_line = direct_flexi.name
            val_lines = [f'{fmt_num(amt)} Amount' if label_after else f'Amount ₹{fmt_num(amt)}']
            folio_line = 'Folio 20001111'
        elif scenario == 'sell_amount':
            expected_kind = 'sell'
            amt = rng.choice((2000, 4000, 5000))
            expected_amount = Decimal(amt)
            action_line = rng.choice(('Redeem', 'Sell', 'रिडीम'))
            fund_line = direct_flexi.name
            val_lines = [f'₹{fmt_num(amt)}' if label_after else f'रकम ₹{fmt_num(amt)}']
            folio_line = 'Folio 30001111'  # Vikram's adult folio in same family
        elif scenario == 'sell_units':
            expected_kind = 'sell'
            u = rng.choice((10, 20, 25))
            expected_units = Decimal(u)
            action_line = rng.choice(('Redeem', 'Withdraw'))
            fund_line = expected_fund = large_cap.name
            val_lines = [f'{fmt_num(u)} units' if label_after else f'Units to redeem: {fmt_num(u)}']
            folio_line = 'Folio 40002222'
        elif scenario == 'sip_heavy':
            expected_kind = 'sip'
            amt = rng.choice((3000, 5000))
            expected_amount = Decimal(amt)
            action_line = rng.choice(('Start SIP', 'SIP', 'एसआईपी'))
            fund_line = expected_fund = large_cap.name
            val_lines = [f'SIP amount ₹{fmt_num(amt)}']
            folio_line = 'Every 5th of month'
            expected_mark = 'q'
        elif scenario == 'switch_out':
            expected_kind = 'sell'
            u = rng.choice((10, 15))
            expected_units = Decimal(u)
            action_line = 'Switch Out'
            fund_line = expected_fund = large_cap.name
            val_lines = [f'{fmt_num(u)} यूनिट' if label_after else f'Units: {fmt_num(u)}']
            folio_line = 'Folio 40002222'
        elif scenario == 'regular_warn':
            expected_kind = 'buy'
            amt = 5000
            expected_amount = Decimal(amt)
            action_line = 'Buy'
            fund_line = regular_flexi.name
            val_lines = [f'Amount {fmt_num(amt)}']
            folio_line = None
            expected_mark = 'q'
            expected_fund = regular_flexi.name
        elif scenario == 'ambig_fund':
            expected_kind = 'buy'
            amt = 5000
            expected_amount = Decimal(amt)
            action_line = 'Buy'
            fund_line = 'Nova Flexi Cap'
            val_lines = [f'Amount ₹{fmt_num(amt)}']
            folio_line = None
            expected_fund = 'Nova Flexi Cap'
            expected_fund_unsure = True
            expected_mark = 'ask'
        elif scenario == 'child_folio':
            expected_kind = 'sell'
            amt = 5000
            expected_amount = Decimal(amt)
            action_line = 'Redeem'
            fund_line = large_cap.name
            val_lines = [f'Amount {fmt_num(amt)}']
            folio_line = 'Folio 8888'
            expected_fund = large_cap.name
            expected_folio_unsure = True
            expected_mark = 'x'
            hidden_names = ('Rohan',)
        elif scenario == 'stranger_folio':
            expected_kind = 'sell'
            amt = 5000
            expected_amount = Decimal(amt)
            action_line = 'Redeem'
            fund_line = large_cap.name
            val_lines = [f'Amount {fmt_num(amt)}']
            folio_line = 'Folio 9999'
            expected_fund = large_cap.name
            expected_folio_unsure = True
            expected_mark = 'x'
            hidden_names = ('Karan',)
        elif scenario == 'ambig_folio':
            expected_kind = 'sell'
            amt = 2000
            expected_amount = Decimal(amt)
            action_line = 'Redeem'
            fund_line = direct_flexi.name
            val_lines = [f'Amount {fmt_num(amt)}']
            folio_line = 'Folio 1111'  # matches both Asha (20001111) and Vikram (30001111)
            expected_folio_unsure = True
            expected_mark = 'ask'
        elif scenario == 'over_units':
            expected_kind = 'sell'
            u = 500
            expected_units = Decimal(u)
            action_line = 'Redeem'
            fund_line = large_cap.name
            val_lines = [f'{fmt_num(u)} units']
            folio_line = 'Folio 40002222'
            expected_fund = large_cap.name
            expected_mark = 'x'
        else:  # unclear_amount
            expected_kind = 'sell'
            action_line = 'Redeem'
            fund_line = large_cap.name
            val_lines = [fmt_num(10000)]  # bare number without label or ₹
            folio_line = 'Folio 40002222'
            expected_fund = large_cap.name
            expected_amount_unsure = True
            expected_mark = 'ask'

        lines = [action_line, fund_line, *val_lines]
        if folio_line:
            lines.append(folio_line)
        if with_distractors:
            lines.extend(['NAV ₹120.50', 'Available units 650'])
        rng.shuffle(lines)
        lines.append('Confirm')

        sheet = check_order(db_session, user, lines=lines, today=today)
        adv_err = _check_no_advice(sheet)
        if adv_err:
            failures.append(f'case {case_num} ({scenario}): {adv_err}')
            continue

        errs: list[str] = []
        action_f = _field(sheet, 'action')
        if not action_f or action_f.value != _ACTION_LABELS[lang][expected_kind]:
            errs.append(f'action expected {_ACTION_LABELS[lang][expected_kind]}, got {action_f}')

        fund_f = _field(sheet, 'fund')
        if not fund_f or fund_f.unsure != expected_fund_unsure or (not expected_fund_unsure and fund_f.value != expected_fund):
            errs.append(f'fund expected ({expected_fund}, unsure={expected_fund_unsure}), got {fund_f}')

        if expected_amount is not None:
            amt_f = _field(sheet, 'amount')
            if not amt_f or amt_f.value != rupees(expected_amount) or amt_f.unsure:
                errs.append(f'amount expected {rupees(expected_amount)}, got {amt_f}')
        if expected_amount_unsure:
            amt_f = _field(sheet, 'amount')
            if not amt_f or not amt_f.unsure:
                errs.append(f'amount expected unsure=True, got {amt_f}')
        if expected_units is not None:
            unit_f = _field(sheet, 'units')
            if not unit_f or Decimal(unit_f.value) != expected_units or unit_f.unsure:
                errs.append(f'units expected {expected_units}, got {unit_f}')
        owner = {'sell_amount': ('30001111', vikram.name), 'sell_units': ('40002222', asha.name),
                 'switch_out': ('40002222', asha.name), 'over_units': ('40002222', asha.name)}.get(scenario)
        if owner:
            fol_f, person_f = _field(sheet, 'folio'), _field(sheet, 'person')
            if not fol_f or fol_f.unsure or not (fol_f.value or '').endswith(owner[0][-4:]):
                errs.append(f'folio expected to end in {owner[0][-4:]}, got {fol_f}')
            if not person_f or person_f.unsure or person_f.value != owner[1]:
                errs.append(f'person expected {owner[1]}, got {person_f}')
        if expected_folio_unsure:
            fol_f = _field(sheet, 'folio')
            if not fol_f or not fol_f.unsure:
                errs.append(f'folio expected unsure=True, got {fol_f}')
        if expected_mark is not None:
            marks = {r.mark for r in _rows(sheet)}
            if expected_mark not in marks:
                errs.append(f'expected mark {expected_mark!r} in {marks}')
        dumped = sheet.model_dump_json()
        for hidden in hidden_names:
            if hidden in dumped:
                errs.append(f'hidden name {hidden!r} leaked')
        if scenario in ('child_folio', 'stranger_folio', 'over_units', 'unclear_amount'):
            if any(b.type == 'figure' for b in sheet.right):
                errs.append('unexpected FigureBlock')

        if errs:
            failures.append(f'case {case_num} ({scenario}, {lang}): ' + '; '.join(errs))

    assert not failures, format_failures('orders', total, failures)
    print(f'orders: {total} of {total} right')
