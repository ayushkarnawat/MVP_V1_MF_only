"""T6 check: the "while you were away" pop-up for 60 made-up families."""
import random
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal as D
from types import SimpleNamespace as NS

from app.models.mira import MiraPreference, MiraWorldEvent
from app.services.mira import briefing
from tests.mira_checks.e_cases import BUY, CHILD, SEED, SELF, SPOUSE, TODAY, add, family, fund, holder, indian, report

NOW = datetime(2026, 12, 29, 18, tzinfo=timezone.utc)
SINCE = NOW - timedelta(days=1, hours=9)
BEFORE, DAY = date(2026, 12, 24), date(2026, 12, 28)
KINDS = ['falls'] * 18 + ['made up'] * 12 + ['new money'] * 8 + ['not held'] * 8 + ['too small'] * 7 + ['only the child'] * 7


def test_popup(db_session, monkeypatch):
    db, rng = db_session, random.Random(SEED)
    async def no_fetch(*a, **k):
        raise AssertionError('a price was fetched')
    monkeypatch.setattr('app.services.dashboard.nav._fetch_nav_history_uncached', no_fetch)
    def market(name, last, sector, category='Equity Scheme - Flexi Cap Fund'):
        return fund(db, name, category, sector, [(BEFORE, '100'), (DAY, '100'), (TODAY, last)]), D(last)
    tech = [market(f'Invented Tech {i} Growth', last, 'Information Technology') for i, last in enumerate(('97', '96.5', '95'))]
    other = [market(f'Invented Bank {i} Growth', last, 'Banks', 'Equity Scheme - Large Cap Fund') for i, last in enumerate(('100.2', '101', '108'))]
    for name, last in (('Invented Nifty 50 Index Fund', '99.5'), ('Invented Nifty IT Index Fund', '96')):
        market(name, last, None, 'Other Scheme - Index Funds')
    add(db, MiraWorldEvent(kind='sector', title='Invented technology report', starts_at=datetime(2026, 12, 28, 11, tzinfo=timezone.utc),
        tags=[{'kind': 'sector', 'key': 'it_tech', 'foreign': False, 'main': True}], source_urls=['https://invented.invalid/1'],
        moves_json=[dict(name='Invented Nifty IT Index Fund', change_pct='-4', on=TODAY.isoformat(), stands_for='sector:it_tech')]))
    wrong, told = [], 0
    for n, kind in enumerate(KINDS):
        user, (me, spouse, child) = family(db, (f'Asha{n}', SELF), (f'Bela{n}', SPOUSE), (f'Kabir{n}', CHILD))
        db.add(MiraPreference(user_id=user.id, last_seen_at=SINCE))
        language = ('en', 'hi')[n % 2]
        monkeypatch.setattr(briefing, 'load_status', lambda *a: NS(enabled=True, consent={'mira': 'given'}, popup=True, language=language))
        change, total = {}, D('0')
        def buys(who, choice, units, on=date(2026, 12, 1), nav='100', counts=True):
            nonlocal total
            scheme, last = choice
            holder(db, who, scheme)(BUY, on, units, nav)
            if counts:
                moved = units * (last - 100) if on < TODAY else D('0')      # money put in today is no growth
                change[scheme] = change.get(scheme, D('0')) + moved
                total += moved
        buys(me, other[0], D(rng.randrange(500, 3000)))
        if kind in ('falls', 'made up', 'new money'):
            for who in (me, spouse) if n % 3 else (spouse,):
                buys(who, rng.choice(tech), D(rng.randrange(1500, 9000)))
        if kind == 'made up':
            buys(spouse, other[2], D(rng.randrange(9000, 12000)))
        if kind == 'new money':
            choice = rng.choice(tech)
            buys(me, choice, D(rng.randrange(1000, 90000)), on=TODAY, nav=choice[1])
        if kind == 'too small':
            buys(me, rng.choice(tech), D(rng.randrange(10, 400)))       # 4% of at most 36,000 is under 2,000
        if n % 2 or kind == 'only the child':
            buys(child, rng.choice(tech), D(rng.randrange(20000, 50000)), counts=False)
        db.flush()
        value = briefing.make_briefing(db, user, SINCE, NOW)
        expected = kind in ('falls', 'made up', 'new money')
        if (value is not None) != expected:
            wrong.append(f'{n} {kind}: expected {"a" if expected else "no"} pop-up, got {value and value.facts["figures"]}')
            continue
        if not expected:
            continue
        told += 1
        techs = {scheme: moved for scheme, moved in change.items() if scheme in [f for f, _ in tech] and moved}
        scheme = max(techs, key=lambda f: abs(techs[f]))
        figures = value.facts['figures']
        if (D(figures['change']), value.facts['scheme_id']) != (techs[scheme], str(scheme.id)):
            wrong.append(f'{n} {kind}: expected {scheme.name} {techs[scheme]}, got {figures["change"]}')
        if D(figures['total_change']) != total:
            wrong.append(f'{n} {kind}: expected in all {total}, got {figures["total_change"]}')
        text = value.sentences[language]
        down = {'en': 'is **down', 'hi': 'नीचे'}[language]
        needed = [scheme.name, indian(techs[scheme]), indian(total)]
        if any(part not in text for part in needed) or (total < 0) != (down in text.split(scheme.name, 1)[1].split('**', 1)[1]) or str(child.id) in value.facts['member_ids']:
            wrong.append(f'{n} {kind}: wrong words {text!r}, needed {needed}')
        row = briefing.save_briefing(db, user, value)
        shown = briefing.current(db, user, NOW)
        if row is None or shown is None or scheme.name not in str(shown.model_dump()):
            wrong.append(f'{n} {kind}: saved but not shown')
        if briefing.current(db, user, NOW + timedelta(days=1)) is not None or briefing.make_briefing(db, user, NOW, NOW + timedelta(hours=8)) is not None:
            wrong.append(f'{n} {kind}: shown twice')
    report('pop-up', wrong, len(KINDS))
    assert told == 38
