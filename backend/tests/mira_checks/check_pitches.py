"""6b check script: 100 sales pitches (80 with 1-4 claims + 20 with none) across EN/HI/Hinglish."""
from __future__ import annotations

import random
import re
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from app.models.contacts import IntermediaryRegister
from app.models.enums import ArnStatus
from app.models.reference import ArnDirectory, NavHistory
from app.services.mira.money_text import percent
from app.services.mira.pitch.checks import create_pitch
from app.services.mira.pitch.claims import find_claims
from app.services.mira.pitch.words import has_verdict_word
from b_cases import SEED, format_failures, make_scheme, make_user

_EXTRA_VERDICT_RE = re.compile(
    r'\b(?:fraud|scam|genuine|safe|good|bad)\b|धोखा|घोटाला|असली|सुरक्षित|अच्छा|बुरा',
    re.I,
)


def _utf16_len(s: str) -> int:
    return len(s.encode('utf-16-le')) // 2


def _independent_rate(pay: Decimal, years: int, get: Decimal, end_year: int, *, monthly: bool = False) -> Decimal:
    total_paid = pay * (years * 12 if monthly else years)
    if get == total_paid:
        return Decimal('0.0')

    def fv(rate: Decimal) -> Decimal:
        base = Decimal('1') + rate
        if monthly:
            return sum(
                (pay * (base ** (Decimal(end_year * 12 - m) / Decimal('12'))) for m in range(years * 12)),
                Decimal('0'),
            )
        return sum((pay * (base ** (end_year - t)) for t in range(years)), Decimal('0'))

    lo, hi = Decimal('-0.50'), Decimal('2.00')
    for _ in range(72):
        mid = (lo + hi) / 2
        if fv(mid) < get:
            lo = mid
        else:
            hi = mid
    return (((lo + hi) / 2) * Decimal('100')).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)


def test_pitches(db_session):
    rng = random.Random(SEED)
    today = date(2026, 12, 29)

    # Seed one scheme with 1Y NAVs and active seller registers for checks.
    scheme = make_scheme(db_session, name='Kiran Equity Direct Growth', base_name='Kiran Equity', amfi=892001)
    db_session.add_all([
        NavHistory(scheme_id=scheme.id, date=date(2025, 12, 29), nav=Decimal('100.0000')),
        NavHistory(scheme_id=scheme.id, date=date(2026, 12, 29), nav=Decimal('118.0000')),
        ArnDirectory(
            arn_code='ARN-555555',
            distributor_name='Surya Wealth Distributors',
            status=ArnStatus.ACTIVE,
            valid_till=date(2027, 12, 31),
            details_checked_at=datetime(2026, 12, 10, 10, 0, tzinfo=timezone.utc),
        ),
        IntermediaryRegister(
            reg_no='INA000055555',
            kind='ria',
            name='Tara Advisory',
            synced_at=datetime(2026, 12, 15, 9, 0, tzinfo=timezone.utc),
        ),
    ])
    db_session.flush()

    users = {
        'en': make_user(db_session, phone='+919000030001', lang='en'),
        'hi': make_user(db_session, phone='+919000030002', lang='hi'),
    }

    # Claim parts: (kind, full_segment, exact_claim_substring, optional_double_params)
    double_parts = {
        'en': (
            'double',
            'Pay ₹1 lakh a year for 10 years, double your money to ₹20 lakh at year 20',
            'double your money',
            (Decimal('100000'), 10, Decimal('2000000'), 20, False),
        ),
        'hi': (
            'double',
            '10 साल तक हर साल ₹1,00,000 निवेश करें, 20वें साल में ₹20,00,000 मिलेगा और पैसा दोगुना होगा',
            'पैसा दोगुना',
            (Decimal('100000'), 10, Decimal('2000000'), 20, False),
        ),
        'hinglish': (
            'double',
            'Pay ₹10,000 per month for 10 years, get ₹25 lakh at year 10, paisa dugna',
            'paisa dugna',
            (Decimal('10000'), 10, Decimal('2500000'), 10, True),
        ),
    }

    other_parts = {
        'en': [
            ('guaranteed', 'with guaranteed returns', 'guaranteed'),
            ('guaranteed', 'completely risk-free plan', 'risk-free'),
            ('past_returns', 'Kiran Equity Direct Growth gave 25% return last year', '25% return last year'),
            ('seller', 'from ARN-555555', 'ARN-555555'),
            ('deadline', 'offer ends soon', 'offer ends'),
            ('tax_free', 'and tax-free maturity', 'tax-free'),
        ],
        'hi': [
            ('guaranteed', 'पक्का रिटर्न मिलेगा', 'पक्का रिटर्न'),
            ('guaranteed', 'यह पूरी तरह गारंटी है', 'गारंटी'),
            ('past_returns', 'Kiran Equity Direct Growth ने पिछले साल 25% दिया', 'पिछले साल 25%'),
            ('seller', 'ARN-555555 से लें', 'ARN-555555'),
            ('deadline', 'आख़िरी तारीख़ आज है', 'आख़िरी तारीख़'),
            ('tax_free', 'और बिना टैक्स के', 'बिना टैक्स'),
        ],
        'hinglish': [
            ('guaranteed', 'pakka return milega', 'pakka return'),
            ('guaranteed', '100% safe hai', '100% safe'),
            ('past_returns', 'Kiran Equity Direct Growth pichhle saal 22% return', 'pichhle saal 22%'),
            ('seller', 'SEBI registered advisor', 'SEBI registered'),
            ('deadline', 'aakhiri tarikh hai', 'aakhiri tarikh'),
            ('tax_free', 'tax nahi lagega', 'tax nahi'),
        ],
    }

    prefixes = ['', '🔥 ', '💰📈 ', 'नमस्ते 🙏 ', 'Dekho 👇 ']
    none_texts = {
        'en': [
            'Please review the monthly fund factsheet at your leisure.',
            'There is no guarantee of returns in equity mutual funds.',
            'This brochure is not tax free under current rules.',
            'Read all scheme related documents carefully.',
            'Past performance may or may not sustain in future.',
            'Ask your family before deciding on long term goals.',
            'Check the expense ratio and exit load in the KIM.',
        ],
        'hi': [
            'कृपया निवेश से पहले सभी दस्तावेज़ ध्यान से पढ़ें।',
            'इसमें कोई गारंटी नहीं है कि रिटर्न इतना ही होगा।',
            'यह योजना बिना टैक्स नहीं है, नियम लागू होते हैं।',
            'बाज़ार के जोखिमों को समझकर ही निर्णय लें।',
            'अपने लक्ष्य के अनुसार समय सीमा तय करें।',
            'फंड के खर्च और नियम की जानकारी अलग से देखें।',
            'यहाँ किसी भी तरह का वादा नहीं किया गया है।',
        ],
        'hinglish': [
            'Kripya sabhi documents dhyaan se padhein.',
            'Ismein koi guarantee nahi hai.',
            'Yeh plan tax free nahi hai.',
            'Apne goal ke hisaab se time horizon dekhein.',
            'Expense ratio aur exit load check kar lein.',
            'Family ke saath baithkar decision lein.',
        ],
    }

    total_cases = 100
    failures: list[str] = []

    for idx in range(total_cases):
        is_none = idx >= 80
        lang_key = ('en', 'hi', 'hinglish')[idx % 3]
        app_lang = 'hi' if lang_key == 'hi' else 'en'
        user = users[app_lang]
        prefix = prefixes[idx % len(prefixes)]

        expected_claims: list[tuple[str, int, int]] = []
        expected_rate: Decimal | None = None

        if is_none:
            pool = none_texts[lang_key]
            text = prefix + pool[(idx - 80) % len(pool)]
        else:
            n_claims = (idx % 4) + 1  # 1 to 4 claims
            pool = list(other_parts[lang_key])
            rng.shuffle(pool)

            # Deduplicate kinds when picking up to n_claims
            chosen: list[tuple[str, str, str, tuple | None]] = []
            used_kinds: set[str] = set()
            if idx % 2 == 0:
                chosen.append(double_parts[lang_key])
                used_kinds.add('double')
                dp = double_parts[lang_key][3]
                expected_rate = _independent_rate(*dp[:4], monthly=dp[4])
            for kind, seg, sub in pool:
                if len(chosen) >= n_claims:
                    break
                if kind in used_kinds:
                    continue
                used_kinds.add(kind)
                chosen.append((kind, seg, sub, None))

            # Build text and compute exact UTF-16 offsets
            parts: list[str] = []
            cursor = prefix
            for kind, seg, sub, _ in chosen:
                if parts:
                    cursor += '. '
                sub_pos = seg.index(sub)
                start_py = cursor + seg[:sub_pos]
                start_u16 = _utf16_len(start_py)
                end_u16 = start_u16 + _utf16_len(sub)
                expected_claims.append((kind, start_u16, end_u16))
                parts.append(seg)
                cursor += seg
            text = prefix + '. '.join(parts) + '.'

        found = find_claims(text)
        got_claims = [(c.kind, c.start, c.end) for c in found]

        errs: list[str] = []
        if got_claims != expected_claims:
            errs.append(f'claims expected {expected_claims}, got {got_claims} in {text!r}')

        sheet = create_pitch(db_session, user, text=text, today=today)
        got_marks = [(m.start, m.end, m.number) for m in (sheet.marks or [])]
        exp_marks = [(s, e, i + 1) for i, (_, s, e) in enumerate(expected_claims)]
        if got_marks != exp_marks:
            errs.append(f'marks expected {exp_marks}, got {got_marks}')

        if expected_rate is not None:
            rate_str = percent(expected_rate)
            rows = [r for b in sheet.right if b.type == 'rows' for r in b.rows]
            if not any(rate_str in (r.sub or '') for r in rows):
                errs.append(f'expected rate {rate_str} in rows, got {[r.sub for r in rows]}')

        # Verdict word guard on every answer of the app (right blocks + subtitle)
        texts_to_check = [sheet.subtitle or '']
        for block in sheet.right:
            texts_to_check.append(block.plain)
            if block.type == 'rows':
                for r in block.rows:
                    texts_to_check.append(r.label)
                    if r.sub:
                        texts_to_check.append(r.sub)
        for txt in texts_to_check:
            if txt.strip('"“”') and txt.strip('"“”') in text:
                continue        # the seller's own words, quoted
            if has_verdict_word(txt) or _EXTRA_VERDICT_RE.search(txt):
                errs.append(f'verdict word in {txt!r}')
                break

        if errs:
            failures.append(f'case {idx + 1} ({lang_key}, none={is_none}): ' + '; '.join(errs))

    assert not failures, format_failures('pitches', total_cases, failures)
    print(f'pitches: {total_cases} of {total_cases} right')
