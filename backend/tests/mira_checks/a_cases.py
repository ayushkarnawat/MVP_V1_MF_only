"""Shared deterministic case builders and DB snapshot helpers for 6a Mira checks."""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select

from app.db.base import Base
from app.models.enums import Relationship
from app.models.folio import Folio
from app.models.journal import JournalNote
from app.models.reference import Scheme, StockMaster
from app.models.tax import TaxRuleRow, TaxRuleStatus
from app.models.user import HouseholdMember, User
from app.services.import_.crypto import encrypt_pan, hash_pan
from app.services.vault.reading import Reading

SEED = 20261231


@dataclass(frozen=True)
class JobCase:
    index: int
    kind: str
    lang: str
    text: str
    patch: dict[str, Any] | None = None
    expected_member_key: str | None = None
    expected_amount: Decimal | None = None
    expected_date: date | None = None
    expected_extra: dict[str, Any] = field(default_factory=dict)
    modify_after_yes: bool = False


@dataclass(frozen=True)
class PaperCase:
    index: int
    expected_kind: str
    lines: list[str]
    filename: str
    reading: Reading | None
    expected_member_key: str | None = None
    two_people_fit: bool = False
    expected_amount: str | None = None
    expected_amount_unsure: bool = False
    secrets: tuple[str, ...] = ()


def build_family(db_session) -> dict[str, Any]:
    """Create a made-up household with members, schemes, stocks, and a joint folio."""
    now = datetime.now(timezone.utc)
    user = User(phone_number='9000000601', created_at=now)
    db_session.add(user)
    db_session.flush()

    arjun = HouseholdMember(
        user_id=user.id,
        name='Arjun',
        relationship=Relationship.SELF,
        created_at=now,
        pan_encrypted=encrypt_pan('ABCDE1234K'),
        pan_lookup_hash=hash_pan('ABCDE1234K'),
    )
    meera = HouseholdMember(
        user_id=user.id,
        name='Meera',
        relationship=Relationship.SPOUSE,
        created_at=now,
        pan_encrypted=encrypt_pan('BXQPS5678L'),
        pan_lookup_hash=hash_pan('BXQPS5678L'),
    )
    db_session.add_all([arjun, meera])
    db_session.flush()

    dawn = Scheme(
        name='Dawn Equity Direct Growth',
        amc_name='Dawn AMC',
        sebi_category='Flexi Cap',
        is_active=True,
        search_key='dawn equity direct growth',
    )
    horizon = Scheme(
        name='Horizon Balanced Direct Growth',
        amc_name='Horizon AMC',
        sebi_category='Balanced Advantage',
        is_active=True,
        search_key='horizon balanced direct growth',
    )
    db_session.add_all([dawn, horizon])
    db_session.flush()

    # Joint folio number held by both Arjun and Meera so folio-only matching asks when two people fit.
    db_session.add_all([
        Folio(household_member_id=arjun.id, scheme_id=dawn.id, folio_number='99001122/01'),
        Folio(household_member_id=meera.id, scheme_id=dawn.id, folio_number='99001122/01'),
        Folio(household_member_id=arjun.id, scheme_id=horizon.id, folio_number='88002233/02'),
    ])

    for isin, sector in (
        ('INE000A01011', 'Information Technology'),
        ('INE000A01012', 'Financial Services'),
        ('INE000A01013', 'Healthcare'),
    ):
        db_session.add(StockMaster(isin=isin, name=isin, sector=sector, as_of_date=date(2026, 12, 1), source='test'))

    db_session.add(TaxRuleRow(
        tax_class='equity_oriented',
        tax_year='2025-26',
        version_no=1,
        version_label='v1',
        effective_from=date(2025, 4, 1),
        status=TaxRuleStatus.ACTIVE,
    ))
    db_session.commit()

    return {
        'user': user,
        'members': {'arjun': arjun, 'meera': meera},
        'schemes': {'dawn': dawn, 'horizon': horizon},
        'pans': {'arjun': hash_pan('ABCDE1234K'), 'meera': hash_pan('BXQPS5678L')},
    }


# Mira's own job tables, and the app's note of what to work out again: no data of the person's.
_NOT_DATA = ('mira_jobs', 'mira_job_steps', 'analytics_recompute_status')


def table_counts(db) -> dict[str, int]:
    """Count active rows across every domain table (excluding Mira job tables)."""
    counts: dict[str, int] = {}
    for table in Base.metadata.sorted_tables:
        if table.name in _NOT_DATA:
            continue
        query = select(func.count()).select_from(table)
        if 'deleted_at' in table.c:
            query = query.where(table.c.deleted_at.is_(None))
        if table.name == 'journal_note_links':      # an undone note keeps its links, as the Journal page's delete does
            query = query.where(table.c.note_id.in_(select(JournalNote.id).where(JournalNote.deleted_at.is_(None))))
        counts[table.name] = int(db.scalar(query) or 0)
    return counts


def dump_rows(db) -> dict[str, list[dict[str, Any]]]:
    """Snapshot active rows field by field across every domain table."""
    snapshot: dict[str, list[dict[str, Any]]] = {}
    for table in Base.metadata.sorted_tables:
        if table.name in _NOT_DATA:
            continue
        query = select(table)
        if 'deleted_at' in table.c:
            query = query.where(table.c.deleted_at.is_(None))
        if table.name == 'journal_note_links':
            query = query.where(table.c.note_id.in_(select(JournalNote.id).where(JournalNote.deleted_at.is_(None))))
        rows = [dict(row) for row in db.execute(query).mappings()]
        rows.sort(key=lambda r: str(r))
        snapshot[table.name] = rows
    return snapshot


def format_failures(label: str, failures: list[str]) -> str:
    shown = failures[:10]
    header = f'{label}: {len(failures)} failed (showing {len(shown)}):'
    return '\n'.join([header, *shown])


def generate_job_cases(today: date) -> list[JobCase]:
    """Build 100 deterministic spoken job cases across all 9 kinds and 3 languages."""
    rng = random.Random(SEED)
    kinds_counts = (
        ('gold', 12),
        ('property', 11),
        ('member', 11),
        ('contact', 11),
        ('note', 11),
        ('reminder', 11),
        ('watchlist', 11),
        ('watch', 11),
        ('report', 11),
    )
    langs = ('en', 'hi', 'hinglish')
    member_keys = ('arjun', 'meera')
    member_display = {'arjun': 'Arjun', 'meera': 'Meera'}
    past_dates = (
        (date(2025, 3, 15), '15/03/2025'),
        (date(2025, 8, 12), '12/08/2025'),
        (date(2026, 1, 20), '20/01/2026'),
        (date(2026, 5, 10), '10/05/2026'),
    )
    future_dates = (
        (date(2028, 1, 15), '15/01/2028'),
        (date(2028, 3, 20), '20/03/2028'),
        (date(2028, 6, 10), '10/06/2028'),
        (date(2028, 9, 25), '25/09/2028'),
    )
    gold_amounts = (
        (Decimal('50000'), '₹50,000'),
        (Decimal('80000'), '₹80,000'),
        (Decimal('125000'), '₹1,25,000'),
        (Decimal('150000'), '₹1.5 lakh'),
    )
    prop_amounts = (
        (Decimal('3000000'), '₹30 lakh', '400001'),
        (Decimal('5000000'), '₹50 lakh', '560001'),
        (Decimal('8000000'), '₹80 lakh', '110001'),
    )
    rel_choices = (
        ('sibling', 'brother', 'बहन', 'sister'),
        ('parent', 'father', 'पिता', 'mother'),
        ('child', 'son', 'बेटा', 'daughter'),
    )
    contact_roles = (
        ('ca', 'CA', 'सीए', 'CA'),
        ('ria', 'advisor', 'सलाहकार', 'advisor'),
        ('mf_distributor', 'distributor', 'डिस्ट्रीब्यूटर', 'distributor'),
    )

    cases: list[JobCase] = []
    idx = 0
    for kind, count in kinds_counts:
        for i in range(count):
            idx += 1
            lang = langs[(idx + i) % 3]
            mkey = member_keys[(idx + i) % 2]
            mname = member_display[mkey]

            if kind == 'gold':
                dt, dt_str = rng.choice(past_dates)
                amt, amt_str = rng.choice(gold_amounts)
                grams = rng.choice(('5', '10', '20'))
                if lang == 'en':
                    text = f'add {grams} gram 22k gold coin for {mname} on {dt_str} {amt_str}'
                elif lang == 'hi':
                    text = f'{mname} के लिए {grams} ग्राम 22 कैरेट सोना सिक्का {dt_str} को {amt_str} जोड़ो'
                else:
                    text = f'{mname} ke liye {grams} gram 22k gold coin {dt_str} ko {amt_str} liya'
                modify = i < 4
                cases.append(JobCase(
                    index=idx, kind=kind, lang=lang, text=text,
                    expected_member_key=mkey, expected_amount=amt, expected_date=dt,
                    modify_after_yes=modify,
                ))

            elif kind == 'property':
                dt, dt_str = rng.choice(past_dates)
                amt, amt_str, pin = rng.choice(prop_amounts)
                if lang == 'en':
                    text = f'add flat in {pin} for {mname} on {dt_str} {amt_str}'
                elif lang == 'hi':
                    text = f'{mname} के लिए फ्लैट {pin} में {dt_str} को {amt_str} जोड़ो'
                else:
                    text = f'{mname} ke liye flat {pin} mein {dt_str} ko {amt_str} liya'
                modify = i < 3
                cases.append(JobCase(
                    index=idx, kind=kind, lang=lang, text=text,
                    expected_member_key=mkey, expected_amount=amt, expected_date=dt,
                    modify_after_yes=modify,
                ))

            elif kind == 'member':
                rel_key, en_w, hi_w, hg_w = rng.choice(rel_choices)
                new_name = 'Kiran ' + chr(65 + i)
                if lang == 'en':
                    text = f'add family member {en_w}'
                elif lang == 'hi':
                    text = f'परिवार का सदस्य जोड़ो {hi_w}'
                else:
                    text = f'family member jodo {hg_w}'
                modify = i < 3
                cases.append(JobCase(
                    index=idx, kind=kind, lang=lang, text=text,
                    patch={'fields': {'name': new_name}},
                    expected_extra={'name': new_name, 'relationship': rel_key},
                    modify_after_yes=modify,
                ))

            elif kind == 'contact':
                role_key, en_r, _, hg_r = rng.choice(contact_roles)
                cname = f'Suresh{idx}'
                if lang == 'en':
                    text = f'add {en_r} contact for {mname}'
                    patch = {'fields': {'name': cname}}
                elif lang == 'hi':
                    text = f'{mname} के लिए संपर्क जोड़ो'
                    patch = {'fields': {'name': cname, 'role': role_key}}
                else:
                    text = f'{mname} ke liye {hg_r} contact jodo'
                    patch = {'fields': {'name': cname}}
                cases.append(JobCase(
                    index=idx, kind=kind, lang=lang, text=text,
                    patch=patch, expected_member_key=mkey,
                    expected_extra={'name': cname, 'role': role_key},
                ))

            elif kind == 'note':
                topic = f'Check ELSS lock-in {idx}'
                if lang == 'en':
                    text = f'add note: {topic} for {mname}'
                elif lang == 'hi':
                    text = f'नोट लिखो: {topic} {mname} के लिए'
                else:
                    text = f'likho: {topic} {mname} ke liye'
                cases.append(JobCase(
                    index=idx, kind=kind, lang=lang, text=text,
                    expected_member_key=mkey, expected_extra={'title_part': topic},
                ))

            elif kind == 'reminder':
                dt, dt_str = rng.choice(future_dates)
                rtitle = f'Pay LIC {idx}'
                if lang == 'en':
                    text = f'remind me on {dt_str} for {mname} to {rtitle}'
                elif lang == 'hi':
                    text = f'{mname} के लिए {dt_str} को {rtitle} याद दिलाना'
                else:
                    text = f'{mname} ke liye {dt_str} ko {rtitle} yaad dilana'
                cases.append(JobCase(
                    index=idx, kind=kind, lang=lang, text=text,
                    expected_member_key=mkey, expected_date=dt,
                    expected_extra={'title_part': rtitle},
                ))

            elif kind == 'watchlist':
                scheme_key = 'dawn' if i % 2 == 0 else 'horizon'
                sname = 'Dawn Equity' if scheme_key == 'dawn' else 'Horizon Balanced'
                if lang == 'en':
                    text = f'add {sname} to watchlist'
                elif lang == 'hi':
                    text = f'{sname} को वॉचलिस्ट में जोड़ो'
                else:
                    text = f'{sname} ko watchlist mein jodo'
                cases.append(JobCase(
                    index=idx, kind=kind, lang=lang, text=text,
                    expected_extra={'scheme_key': scheme_key},
                ))

            elif kind == 'watch':
                variant = i % 3
                if variant == 0:
                    val = Decimal('1000000')
                    if lang == 'en':
                        text = 'watch when portfolio crosses 10 lakh'
                    elif lang == 'hi':
                        text = 'जब पोर्टफोलियो 10 लाख से ऊपर जाए तो नज़र रखो'
                    else:
                        text = 'jab portfolio 10 lakh cross kare to watch lagao'
                    cases.append(JobCase(
                        index=idx, kind=kind, lang=lang, text=text,
                        expected_amount=val, expected_extra={'skill_key': 'portfolio.total_value'},
                    ))
                elif variant == 1:
                    val = Decimal('5')
                    if lang == 'en':
                        text = 'alert me when my portfolio drops 5%'
                    elif lang == 'hi':
                        text = 'जब पोर्टफोलियो एक दिन 5% गिरे तो नज़र रखो'
                    else:
                        text = 'jab portfolio ek din 5% gire to alert lagao'
                    cases.append(JobCase(
                        index=idx, kind=kind, lang=lang, text=text,
                        expected_amount=val, expected_extra={'skill_key': 'portfolio.benchmark_gap'},
                    ))
                else:
                    val = Decimal('25')
                    if lang == 'en':
                        text = 'alert me when IT sector share goes above 25%'
                    elif lang == 'hi':
                        text = 'जब IT sector 25% से ऊपर जाए तो नज़र रखो'
                    else:
                        text = 'jab IT sector share 25% se upar jaye alert lagao'
                    cases.append(JobCase(
                        index=idx, kind=kind, lang=lang, text=text,
                        expected_amount=val, expected_extra={'skill_key': 'overlap.sector'},
                    ))

            elif kind == 'report':
                rkind = 'tax' if i % 2 == 0 else 'journal'
                if rkind == 'tax':
                    if lang == 'en':
                        text = f'generate tax report for {mname} for FY26'
                    elif lang == 'hi':
                        text = f'{mname} के लिए टैक्स रिपोर्ट बनाओ'
                    else:
                        text = f'{mname} ke liye tax report banao'
                else:
                    if lang == 'en':
                        text = f'generate journal report for {mname}'
                    elif lang == 'hi':
                        text = f'{mname} के लिए जर्नल रिपोर्ट बनाओ'
                    else:
                        text = f'{mname} ke liye journal report banao'
                cases.append(JobCase(
                    index=idx, kind=kind, lang=lang, text=text,
                    expected_member_key=mkey, expected_extra={'report_kind': rkind},
                ))

    assert len(cases) == 100
    return cases


def generate_paper_cases(family: dict[str, Any]) -> list[PaperCase]:
    """Build 150 deterministic paper cases across 12 kinds with varied order, caps, Hindi, amounts, and secrets."""
    rng = random.Random(SEED)
    pans = family['pans']

    def _reading(doc_class: str, *, pan_hash: str | None = None, folios: tuple[str, ...] = (), investor: str | None = None) -> Reading:
        return Reading(
            doc_class=doc_class,
            issuer='Invented Issuer',
            folio_numbers=folios,
            pan_hash=pan_hash,
            pan_masked=None,
            investor_name=investor,
            scheme_hint=None,
            period_from=None,
            period_to=None,
            pages=2,
            locked=False,
        )

    # 12 kinds: 10 from _KIND_RULES + 2 left_out kinds ('other' and 'unreadable').
    kind_specs: list[tuple[str, int, list[list[str]], str]] = [
        ('policy', 14, [
            ['Life Insurance Policy', 'Policy Number: POL-1102', 'Sum Assured'],
            ['HEALTH POLICY SCHEDULE', 'NOMINEE: MEERA', 'INSURANCE PREMIUM DUE'],
            ['TERM PLAN', 'Policyholder: Arjun', 'Nominee: Meera'],
            ['जीवन बीमा पॉलिसी', 'Insurance Policy Receipt'],
        ], 'other'),
        ('demat statement', 13, [
            ['NSDL Demat Statement', 'DP ID: IN300123'],
            ['CDSL DEPOSITORY', 'BOID: 1200001122334455', 'Demat Holdings'],
            ['डीमैट स्टेटमेंट', 'NSDL DP ID: IN300456'],
        ], 'other'),
        ('gains report', 13, [
            ['Capital Gains Report', 'STCG and LTCG Summary'],
            ['REALISED GAIN STATEMENT', 'CAPITAL GAIN FOR FY 2025-26'],
            ['पूंजीगत लाभ रिपोर्ट', 'Capital Gains Statement'],
        ], 'other'),
        ('nominee letter', 12, [
            ['Nomination Registration', 'Nominee Letter'],
            ['NOMINATION ACKNOWLEDGEMENT', 'NOMINEE DETAILS'],
            ['नामांकन पत्र', 'Nomination Registration'],
        ], 'other'),
        ('jewellery bill', 13, [
            ['Jewellery Bill', '22K Gold Hallmark HUID'],
            ['TANISHQ INVOICE', 'MAKING CHARGES', '22K GOLD EXCHANGE POLICY: 30 DAYS'],
            ['आभूषण बिल', 'Jewellery Hallmark 22K'],
        ], 'other'),
        ('sale deed', 12, [
            ['Sale Deed', 'Sub-Registrar Office', 'Stamp Duty Paid'],
            ['CONVEYANCE DEED', 'IMMOVABLE PROPERTY', 'TITLE DEED'],
            ['बिक्री विलेख', 'Sale Deed Registration'],
        ], 'other'),
        ('deposit receipt', 13, [
            ['Fixed Deposit Receipt', 'Maturity Date: 01-Jan-2028'],
            ['TERM DEPOSIT', 'FDR NO: 445566', 'MATURITY AMOUNT'],
            ['सावधि जमा रसीद', 'Fixed Deposit Receipt'],
        ], 'other'),
        ('loan statement', 13, [
            ['Home Loan Statement', 'EMI Principal Outstanding'],
            ['LOAN ACCOUNT SUMMARY', 'REPAYMENT SCHEDULE', 'INSURANCE PREMIUM'],
            ['गृह ऋण विवरण', 'Home Loan Statement'],
        ], 'other'),
        ('rent agreement', 12, [
            ['Rent Agreement', 'Monthly Rent', 'Landlord and Tenant'],
            ['LEAVE AND LICENSE', 'LEASE DEED', 'PET POLICY APPLIES'],
            ['किराया समझौता', 'Rent Agreement'],
        ], 'other'),
        ('statement', 13, [
            ['Consolidated Account Statement', 'CAMS Mutual Fund'],
            ['KFINTECH STATEMENT OF ACCOUNT', 'FOLIO SUMMARY'],
            ['म्यूचुअल फंड विवरण', 'Mutual Fund Statement'],
        ], 'cas'),
        ('photo of something else', 11, [
            ['Lunch Menu', 'Masala Dosa', 'Filter Coffee'],
            ['ELECTRICITY BILL', 'DOMESTIC METER', 'UNITS CONSUMED'],
            ['भोजन मेनू', 'Restaurant Receipt'],
        ], 'other'),
        ('photo of something else', 11, [
            [],
        ], 'unreadable'),
    ]

    amount_variants = (
        ('₹1,25,000', '125000', False),
        ('Rs. 1.25 lakh', '125000.00', True),
        ('₹१,२५,०००', '125000', True),
        (None, None, False),
    )

    secret_samples = (
        ('PAN: ZYXWV9876Q', 'ZYXWV9876Q'),
        ('Account number 123456789012', '123456789012'),
        ('Card 4532 1122 3344 5566', '4532 1122 3344 5566'),
        ('Phone: 9876501234', '9876501234'),
    )

    cases: list[PaperCase] = []
    idx = 0
    for expected_kind, count, templates, doc_class in kind_specs:
        for i in range(count):
            idx += 1
            base_lines = list(rng.choice(templates))
            if base_lines:
                # Vary line order and case deterministically.
                if i % 2 == 1:
                    base_lines = list(reversed(base_lines))
                if i % 3 == 0:
                    base_lines = [ln.upper() for ln in base_lines]

            amt_text, expected_amt, expected_unsure = amount_variants[idx % len(amount_variants)]
            if doc_class == 'unreadable' or not base_lines:
                amt_text, expected_amt, expected_unsure = None, None, False
            if amt_text:
                base_lines.append(f'Amount {amt_text}')

            secrets: list[str] = []
            filename = f'paper_{idx}.pdf'
            if base_lines and i % 4 == 0:
                sec_line, sec_val = secret_samples[idx % len(secret_samples)]
                base_lines.append(sec_line)
                secrets.append(sec_val)
                if sec_val == 'ZYXWV9876Q':
                    filename = f'ZYXWV9876Q_paper_{idx}.pdf'

            # Person matching: 10 cases where two people fit (joint folio), rest 1 person via PAN or folio.
            two_fit = expected_kind != 'photo of something else' and i == 1 and idx <= 125
            if expected_kind == 'photo of something else':
                reading = _reading(doc_class)
                mkey = None
                two_fit = False
            elif two_fit:
                reading = _reading(doc_class, pan_hash=None, folios=('99001122/01',), investor=None)
                mkey = None
            elif i % 3 == 0:
                reading = _reading(doc_class, pan_hash=None, folios=('88002233/02',), investor='Arjun')
                mkey = 'arjun'
            else:
                mkey = 'arjun' if (idx + i) % 2 == 0 else 'meera'
                mname = 'Arjun' if mkey == 'arjun' else 'Meera'
                reading = _reading(doc_class, pan_hash=pans[mkey], investor=mname)

            cases.append(PaperCase(
                index=idx,
                expected_kind=expected_kind,
                lines=base_lines,
                filename=filename,
                reading=reading,
                expected_member_key=mkey,
                two_people_fit=two_fit,
                expected_amount=expected_amt,
                expected_amount_unsure=expected_unsure,
                secrets=tuple(secrets),
            ))

    assert len(cases) == 150
    return cases
