"""What a skill needs besides person, fund, period and amount, read from the person's own words.

Every value is checked against our own tables or a fixed list. What is not found is asked for, never guessed."""
import re
from dataclasses import dataclass, field
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select

from app.models.reference import ExploreFundMetrics, Scheme, StockMaster
from app.models.user import HouseholdMember
from app.services.explore.lists import key_for
from app.services.mira.own_limits import _SECTOR_WORDS
from app.services.mira.patterns import matching_keys
from app.services.mira.resolve import _GENERIC_FUND, _NON_PEOPLE, _NOT_NAMES, _query_tokens, find_funds
from app.services.news.normalise import sector_key


@dataclass(frozen=True)
class Asked:
    values: dict = field(default_factory=dict)
    ask: str | None = None                                  # the key of an approved question
    options: tuple[tuple[dict, str], ...] = ()              # what each button stands for, and its label


def _any(words: str) -> re.Pattern:
    return re.compile(r'(?<![\w\u0900-\u097f])(?:' + words + r')(?![\w\u0900-\u097f])', re.I)


# --- Two or three funds -------------------------------------------------------------------------------------------

_OVERLAP = _any(r'overlap\w*|(?:in )?common|same (?:stocks|shares|companies)|duplicat\w+|ओवरलैप|एक जैसे')
_COMPARE = _any(r'compar\w+|versus|vs|side by side|differen\w+|against|tulna|fark|farak|antar|तुलना|फर्क|फ़र्क|अंतर')
_BETWEEN_FUNDS = re.compile(r"\s*(?:,|&|\b(?:and|or|vs\.?|versus|with|against|aur|ya)\b|(?<![\u0900-\u097f])(?:और|या)(?![\u0900-\u097f]))\s*", re.I)
_PAIR_WORDS = _any(r'compar\w+|overlap\w*|between|(?:in )?common|same|stocks?|shares|companies|side by side|differen\w+|duplicat\w+|'
                   r'much|there|between|dono|tulna|fark|farak|antar|beech|kitn[aie]|karo|kijiye|तुलना|फर्क|फ़र्क|अंतर|ओवरलैप|बीच|दोनों|कीजिए|करो|एक जैसे')


def _named(words: str) -> bool:
    tokens = _query_tokens(words)
    return bool({t.casefold() for t in tokens} - _GENERIC_FUND) and (bool(_NON_PEOPLE.search(words)) or any(
        t[0].isupper() and t.casefold() not in _NOT_NAMES | _GENERIC_FUND for t in tokens))


def _fund_parts(text: str) -> list[str]:
    parts = [_PAIR_WORDS.sub(' ', part) for part in _BETWEEN_FUNDS.split(text)]
    return [part for part in parts if {t.casefold() for t in _query_tokens(part)} - _GENERIC_FUND]


def pair_skill(text: str) -> str | None:
    """Two named funds with "overlap" or "compare" say by themselves what is asked."""
    if len([part for part in _fund_parts(text) if _named(part)]) < 2:
        return None
    return 'overlap.two_funds' if _OVERLAP.search(text) else 'explore.compare' if _COMPARE.search(text) else None


def _same_fund(ctx, options):
    """Plans of one fund are one fund here: the direct growth plan stands for it, as on the Compare page."""
    rows = list(ctx.db.scalars(select(Scheme).where(Scheme.id.in_([UUID(o.key) for o in options]))))
    if len({row.family_key for row in rows}) != 1 or not rows[0].family_key:
        return None
    def rank(row):
        name = row.name.casefold()
        return ('direct' not in name, 'growth' not in name, name)
    return str(min(rows, key=rank).id)


def _funds(ctx, text, page):
    found = []
    for part in _fund_parts(text)[:3]:
        match = find_funds(ctx.db, ctx.user, part)
        key = match.options[0].key if match.kind == 'one' else _same_fund(ctx, match.options) if match.kind == 'choose' else None
        if key is None:
            return found, match.options if match.kind == 'choose' else (), True
        if key not in found:
            found.append(key)
    if len(found) == 1 and page.scheme_id and page.scheme_id not in found:
        found.insert(0, page.scheme_id)       # "compare this with Nova"
    return found, (), False


def _two_funds(ctx, entry, text, page, slots):
    found, options, unclear = _funds(ctx, text, page)
    if unclear or len(found) < 2:
        if entry.key == 'overlap.two_funds' or len(found) + bool(options) < 2:
            return Asked(ask='ask.which_funds')
        return Asked(ask='ask.which_funds', options=tuple(({'scheme_ids': [*found, o.key]}, o.label) for o in options[:3]))
    if entry.key == 'overlap.two_funds':
        return Asked({'fund': found[0], 'fund_b': found[1]})
    return Asked({'scheme_ids': found[:3]})


# --- One fund -----------------------------------------------------------------------------------------------------

_POINTS = _any(r'this|it|its|that|same|yeh|ye|is fund|isk[aei]|isi|यह|ये|इस|इसक[ाेी]|इसी')


def _looks_named(text: str, words: str) -> bool:
    """"similar to zeta midway" or "my Zeta SIP" name a fund, even one we do not know. "Did my SIP go through" does not."""
    said = text.strip()
    for word in words.split():
        at = r'(?<![\w\u0900-\u097f])' + re.escape(word) + r'(?![\w\u0900-\u097f])'
        if re.search(r'(?<![\w])(?:to|like|than|of) (?:the )?' + at, said, re.I) or re.search(at + r'(?: \S+){0,2} (?:jais[aei]|जैस[ाेी])', said, re.I):
            return True
        if word[0].isupper() and not word.isupper() and any(m.start() > 0 for m in re.finditer(at, said)):
            return True
    return False


def _one_fund(ctx, name, text, page, slots, extra=()):
    if slots.fund_id:
        return Asked({name: slots.fund_id})
    words = ' '.join(t for t in _query_tokens(text) if t.casefold() not in extra)
    if {t.casefold() for t in _query_tokens(words)} - _GENERIC_FUND:
        match = find_funds(ctx.db, ctx.user, words)
        if match.kind == 'one':
            return Asked({name: match.options[0].key})
        if match.kind == 'none' and not _POINTS.search(text) and _looks_named(text, words):      # not the fund on the page
            return Asked(ask='ask.which_fund')
        if match.kind == 'choose':
            return Asked(ask='ask.which_fund', options=tuple(({name: o.key}, o.label) for o in match.options[:3]))
    return Asked({name: page.scheme_id}) if page.scheme_id else Asked(ask='ask.which_fund')


# --- Category, fund house and filters -----------------------------------------------------------------------------

_SPOKEN = ((r'large ?& ?mid|large and mid|लार्ज (?:एंड|और) मिड', 'large & mid'), (r'largecap|लार्ज ?कैप', 'large cap'), (r'midcap|मिड ?कैप', 'mid cap'),
           (r'smallcap|स्मॉल ?कैप', 'small cap'), (r'flexicap|flexi|फ्लेक्सी ?कैप', 'flexi cap'), (r'multicap|मल्टी ?कैप', 'multi cap'),
           (r'tax[- ]sav(?:er|ing)|80c|ईएलएसएस', 'elss'), (r'index|इंडेक्स', 'index funds'), (r'लिक्विड', 'liquid'), (r'gilt|गिल्ट', 'gilt'),
           (r'ओवरनाइट', 'overnight'), (r'आर्बिट्राज', 'arbitrage'), (r'sector(?:al)?|theme|thematic|सेक्टोरल', 'sectoral'), (r'contra|कॉन्ट्रा', 'contra'))


def _category_names(raw: str) -> list[str]:
    name = re.split(r'\s+-\s+', raw)[-1]
    return [re.sub(r'\s+', ' ', re.sub(r'\b(?:funds?|schemes?)\b', ' ', part, flags=re.I)).strip().casefold() for part in name.split('/')]


def _category(ctx, text) -> str | None:
    said = text.casefold()
    for pattern, words in _SPOKEN:
        said = re.sub(r'(?<![\w\u0900-\u097f])(?:' + pattern + r')(?![\w\u0900-\u097f])', words, said)
    said = re.sub(r'\b(\w+ cap) cap\b', r'\1', said).replace(' and ', ' & ')
    said = re.sub(r'\bindex funds funds?\b', 'index funds', said)
    rows = ctx.db.execute(select(ExploreFundMetrics.category_key, ExploreFundMetrics.category_raw).where(
        ExploreFundMetrics.category_key.is_not(None), ExploreFundMetrics.category_raw.is_not(None)).distinct())
    best = max(((len(name), key) for key, raw in rows for name in _category_names(raw) + [key.casefold().replace('_', ' ')]
                if name and re.search(r'(?<!\w)' + re.escape(name.replace(' and ', ' & ')) + r'(?!\w)', said)), default=None)
    return best[1] if best else None


def _house(ctx, text) -> str | None:
    best = None
    for name in ctx.db.scalars(select(ExploreFundMetrics.amc_name).distinct()):
        short = re.sub(r'\b(?:mutual fund|asset management|company|limited|ltd|amc)\b', ' ', name, flags=re.I).strip()
        if short and _any(re.escape(short)).search(text) and (best is None or len(short) > len(best[0])):
            best = (short, key_for(name))
    return best[1] if best else None


_NUMBER = r'(\d+(?:\.\d+)?)'
_COST_WORD = _any(r'costs?|expenses?|expense ratio|ter|charges?|fees?|kharch\w*|खर्च|ख़र्च')
_RETURN_WORD = _any(r'returns?|रिटर्न|munafa')


def _filters(ctx, text):
    values = {}
    if category := _category(ctx, text):
        values['category'] = category
    if house := _house(ctx, text):
        values['amc'] = house
    plain = text.replace(',', '')
    percent = re.search(_NUMBER + r'\s*(?:%|percent|per cent|प्रतिशत)', plain, re.I)
    if percent and _COST_WORD.search(text) and not _RETURN_WORD.search(text) and 0 <= Decimal(percent[1]) <= 10:
        values['cost_max'] = percent[1]
    elif percent and _RETURN_WORD.search(text) and not _COST_WORD.search(text):
        values['ret3y_min'] = percent[1]
    size = re.search(_NUMBER + r'\s*(?:crores?|cr|करोड़)', plain, re.I)
    if size:
        values['size_min'] = size[1]
    risk = _any(r'low|moderate|medium|high|kam|zyada|कम|मध्यम|ज्यादा').search(text) if _any(r'risk\w*|jokhim|रिस्क|जोखिम|swings?|volatil\w+').search(text) else None
    if risk:
        values['risk'] = {'low': 'low', 'kam': 'low', 'कम': 'low', 'moderate': 'moderate', 'medium': 'moderate', 'मध्यम': 'moderate'}.get(risk[0].casefold(), 'high')
    if _any(r'regular|रेगुलर').search(text):
        values['plan'] = 'regular'
    if _any(r'cheap\w*|low(?:est)? cost|lowest expenses?|sast[aei]|सस्ते|सस्ता').search(text):
        values.update(sort='cost', dir='asc')
    elif _any(r'largest|biggest|bade|बड़े').search(text):
        values.update(sort='size', dir='desc')
    return Asked(values) if values else Asked(ask='ask.which_category')


# --- A company and a sector ---------------------------------------------------------------------------------------

_STOCK_NOISE = frozenset('''mutual stock stocks share shares company companies hold holds holding holdings contain contains containing include includes including exposure
through inside have own owns invest invests scheme schemes find search list money total sum paisa paise kitna laga lagaa liya kin kis
शेयर कंपनी किन किस फंड्स फंडों लगा पैसा रखते'''.split())


def _company_name(name: str) -> str:
    return ' '.join(w for w in re.findall(r'[\w&]+', name.casefold()) if w not in ('limited', 'ltd', 'the'))


def _companies(ctx, text) -> tuple[list[tuple[str, str]], str]:
    """Listed companies whose name has every word that is left, whole names first."""
    words = [t for t in _query_tokens(text) if t.casefold() not in _STOCK_NOISE | _GENERIC_FUND]
    said = ' '.join(words).casefold()
    if not said:
        return [], ''
    rows = ctx.db.execute(select(StockMaster.isin, StockMaster.name, StockMaster.nse_symbol)).all()
    exact = [(isin, name) for isin, name, symbol in rows if _company_name(name) == said or (symbol or '').casefold() == said]
    if exact:
        return exact, ' '.join(words)
    wanted = said.split()
    found = [(isin, name) for isin, name, _ in rows if all(w in _company_name(name).split() for w in wanted)]
    return sorted(found, key=lambda row: (len(row[1]), row[1])), ' '.join(words)


def _sector(text) -> str | None:
    words = re.findall(r'[\u0900-\u097f]+|[\w&]+', text)
    for size in (4, 3, 2, 1):
        for i in range(len(words) - size + 1):
            name = ' '.join(words[i:i + size])
            if name.casefold() in ('it', 'power') and name != 'IT' and not re.search(re.escape(name) + r'\s+(?:sector|stocks|shares|companies)', text, re.I):
                continue                      # "it" is a word, "IT" is a sector
            key = _SECTOR_WORDS.get(name.casefold()) or sector_key(name)
            if key:
                return key
    return None


# --- Explanations and pages ---------------------------------------------------------------------------------------

_TERMS = tuple((key, _any(words)) for key, words in (
    ('xirr_differs', r'(?:two|both|dono|another|different|दोनों) (?:xirrs?|returns?|रिटर्न).*|(?:xirrs?|returns?|रिटर्न).*(?:differ\w*|another|not (?:the )?same|alag|अलग)'),
    ('tax_allowance', r'1\.25 lakh|(?:tax[- ]free |ltcg )?(?:allowance|exemption)|छूट'),
    ('ltcg_stcg', r'ltcg|stcg|(?:long|short)[- ]term (?:capital )?gains?|capital gains?|कैपिटल गेन\w*'),
    ('fifo_lots', r'fifo|first in first out|lots?'), ('exit_load', r'exit load|एग्ज़िट लोड|एग्जिट लोड'),
    ('expense_ratio', r'expense ratio|ter|एक्सपेंस रेश्यो'), ('regular_direct', r'regular|direct(?: plans?)?|रेगुलर|डायरेक्ट'),
    ('growth_idcw', r'idcw|dividend|growth (?:option|plan)|आईडीसीडब्ल्यू'), ('aum', r'aum|assets under management|fund size'),
    ('rolling_return', r'rolling returns?'), ('absolute_return', r'absolute returns?'), ('cagr', r'cagr|सीएजीआर'), ('xirr', r'xirr|एक्सआईआरआर'),
    ('benchmark', r'benchmarks?|बेंचमार्क'), ('drawdown', r'draw ?downs?'), ('volatility', r'volatil\w+|standard deviation'),
    ('riskometer', r'risk[- ]?o[- ]?meter|रिस्कोमीटर'), ('overlap', r'overlap|ओवरलैप'), ('credit_rating', r'credit ratings?|aaa'),
    ('duration', r'duration'), ('debt_fund', r'(?:debt|liquid|gilt) funds?|डेट फंड'), ('index_fund', r'index funds?|etfs?|इंडेक्स फंड'),
    ('elss', r'elss|tax sav\w+|ईएलएसएस'), ('flexi_cap', r'flexi ?cap|फ्लेक्सी ?कैप'),
    ('cap_size', r'(?:large|mid|small|multi) ?caps?|(?:लार्ज|मिड|स्मॉल) ?कैप|market cap\w*'), ('allocation', r'asset allocation|allocation|एलोकेशन'),
    ('swp', r'swps?|systematic withdrawal(?: plan)?|एसडब्ल्यूपी'), ('stp', r'stps?|systematic transfer(?: plan)?|एसटीपी'),
    ('sip', r'sips?|systematic investment(?: plan)?|एसआईपी|सिप'), ('lumpsum', r'lump ?sum|एकमुश्त'), ('switch', r'switch\w*|स्विच'),
    ('cas', r'cas|consolidated account statement'), ('folio', r'folios?|फोलियो'), ('nominee', r'nominees?|nomination|नॉमिनी'),
    ('kyc', r'kyc|केवाईसी'), ('sgb', r'sgbs?|sovereign gold bonds?'), ('cess', r'cess|सेस'), ('nav', r'nav|net asset value|एनएवी'),
    ('units', r'units?|यूनिट'), ('mutual_fund', r'mutual funds?|म्यूचुअल फंड|म्यूच्यूअल फंड')))
_WORKINGS = {'xirr_differs': 'xirr_differs', 'cagr': 'cagr', 'fifo_lots': 'fifo_lots', 'nav': 'nav', 'expense_ratio': 'ter', 'xirr': 'xirr'}
_PAGES = tuple((key, _any(words)) for key, words in (
    ('contacts', r'contacts?|nominees?|advisers?|कॉन्टैक्ट\w*'), ('journal', r'journal|notes?|diary|जर्नल|नोट्स?'),
    ('gold', r'gold|sona|sone|jewell?ery|सोना|सोने|गोल्ड'), ('property', r'property|properties|house|flat|land|real estate|ghar|प्रॉपर्टी|घर'),
    ('statement', r'statements?|cas|import|upload cas|स्टेटमेंट'), ('vault', r'vault|documents?|papers?|policy|policies|pdf|वॉल्ट|कागज़?|दस्तावेज़?')))

_NOTE_NOISE = frozenset('journal journals note notes diary wrote write written find search entry entries decision decisions when why recorded saved open look '
                        'likha likhi likhe tha thi the dhundo dhoondo khojo जर्नल नोट नोट्स डायरी लिखा लिखी था थी ढूंढो खोजो क्या क्यों कब'.split())
_PAPER_NOISE = frozenset('vault document documents doc docs paper papers file files find search open saved stored uploaded pdf copy look where kahan dhundo dhoondo '
                         'kholo kagaz kagaj वॉल्ट कागज कागज़ दस्तावेज दस्तावेज़ फाइल फ़ाइल ढूंढो खोजो खोलो कहाँ कहां'.split())
_NAME_NOISE = frozenset('fund funds find search look up named called name names by catalogue explore market scheme schemes dhundo dhoondo khojo naam ढूंढो खोजो नाम फंड'.split())


def _left(text, noise) -> str:
    return ' '.join(t for t in _query_tokens(text) if t.casefold() not in noise)


# --- Why did it move ----------------------------------------------------------------------------------------------

_ALL_MONEY = _any(r'portfolio|total|net worth|wealth|my (?:money|investments?|value)|everything|sab|paisa|पोर्टफोलियो|कुल|पैसा|निवेश')
_A_SIP = _any(r'sips?|instalments?|installments?|kist|किस्त|एसआईपी')
_THIS_FUND = _any(r'(?:this|the|that|same|yeh|ye|is|mera|my) (?:fund|scheme)|it|similar funds?|यह फंड|इस फंड|मेरा फंड')


def _why(ctx, text, page, slots):
    if _A_SIP.search(text):
        found = _one_fund(ctx, 'scheme_id', text, page, slots, extra=_STOCK_NOISE)
        return _with(found, kind='sip')
    if _ALL_MONEY.search(text):
        return Asked({'kind': 'total', 'scheme_id': None})
    named = _left(text, frozenset('why fall fell fallen drop dropped rise rose risen up down move moved change changed today yesterday lose lost gain gained '
                                  'kyun kyon gira giri badha bada kal क्यों गिरा बढ़ा गिरे'.split()))
    match = find_funds(ctx.db, ctx.user, named) if {t.casefold() for t in _query_tokens(named)} - _GENERIC_FUND else None
    if match and match.kind == 'one':
        return Asked({'kind': 'fund', 'scheme_id': match.options[0].key})
    sector = _sector(text)
    if sector:
        fund = slots.fund_id or page.scheme_id
        if not fund:
            return Asked({'sector': sector}, ask='ask.which_fund')
        return Asked({'kind': 'sector', 'sector': sector, 'scheme_id': fund})
    if match and match.kind == 'choose':
        return Asked(ask='ask.which_fund', options=tuple(({'kind': 'fund', 'scheme_id': o.key}, o.label) for o in match.options[:3]))
    fund = page.scheme_id or slots.fund_id
    if fund:
        return Asked({'kind': 'fund', 'scheme_id': fund})
    return Asked(ask='ask.which_fund') if _THIS_FUND.search(text) else Asked({'kind': 'total', 'scheme_id': None})


def _with(asked: Asked, **values) -> Asked:
    return Asked({**asked.values, **values} if asked.values else {}, asked.ask,
                 tuple(({**option, **values}, label) for option, label in asked.options))


def _without_people(ctx, text: str) -> str:
    """"How much of Bela's money is in Infosys": whose it is stands in the slots, and is no part of the company's name."""
    names = list(ctx.db.scalars(select(HouseholdMember.name).where(HouseholdMember.user_id == ctx.user.id)))
    whole = sorted({part for name in names for part in (name, name.split()[0])}, key=len, reverse=True)
    # A family name may be a company's too ("Bajaj Finance"), so it goes only when it owns something.
    owning = sorted({part for name in names for part in name.split()}, key=len, reverse=True)
    if not whole:
        return text
    words = '(?:' + '|'.join(map(re.escape, whole)) + ")(?:['’]s)?|(?:" + '|'.join(map(re.escape, owning)) + ")['’]s"
    return re.sub(r'(?<![\w\u0900-\u097f])(?:' + words + r')(?![\w\u0900-\u097f])', ' ', text, flags=re.I)


def read_inputs(ctx, entry, text, page, slots) -> Asked:
    """The values `entry` needs from this question, or what to ask first."""
    key = entry.key
    if key == 'tax.sale_what_if':
        fund = _one_fund(ctx, 'fund', text, page, slots)
        if slots.member_id is None:
            people = list(ctx.db.scalars(select(HouseholdMember).where(
                HouseholdMember.user_id == ctx.user.id, HouseholdMember.id.in_(ctx.member_ids))))
            people = [m for m in people if getattr(m.relationship, 'value', m.relationship) != 'child']
            if len(people) == 1:
                person = people[0].id
            else:
                return Asked(fund.values, ask='ask.which_person', options=tuple(({'member_id': str(m.id)}, m.name) for m in people))
        else:
            person = slots.member_id
        if fund.ask:
            return fund
        if slots.amount is None:
            return Asked({'member_id': person, **fund.values}, ask='ask.how_much')
        return Asked({'member_id': person, **fund.values})
    if key in ('overlap.stock', 'explore.holds_stock', 'records.journal', 'records.vault'):
        text = _without_people(ctx, text)
    if key in ('overlap.two_funds', 'explore.compare'):
        return _two_funds(ctx, entry, text, page, slots)
    if key == 'explain.why_moved':
        return _why(ctx, text, page, slots)
    if key == 'explore.find':
        words = _left(text, _NAME_NOISE)
        return Asked({'text': words}) if words else Asked(ask='ask.which_fund')
    if key == 'explore.filter':
        return _filters(ctx, text)
    if key == 'explore.category':
        found = _category(ctx, text)
        return Asked({'category': found}) if found else Asked(ask='ask.which_category')
    if key == 'explore.holds_stock':
        found, _ = _companies(ctx, text)
        if len(found) == 1:
            return Asked({'isin': found[0][0]})
        return Asked(ask='ask.which_company', options=tuple(({'isin': isin}, name) for isin, name in found[:3]))
    if key == 'overlap.stock':
        found, said = _companies(ctx, text)
        name = _company_name(found[0][1]) if len(found) == 1 else said if found or _named(said) else None
        return Asked({'stock': name} if name else {})
    if key == 'overlap.sector':
        found = _sector(text)
        return Asked({'sector': found} if found else {})
    if key == 'explain.term':
        found = next((topic for topic, words in _TERMS if words.search(text)), None)
        return Asked({'topic': found}) if found else Asked(ask='ask.which_term')
    if key == 'explain.how_calculated':
        found = next((_WORKINGS[topic] for topic, words in _TERMS if topic in _WORKINGS and words.search(text)), None)
        return Asked({'topic': found} if found else {})
    if key == 'explain.app_help':
        found = next((name for name, words in _PAGES if words.search(text)), None)
        return Asked({'page': found}) if found else Asked(ask='ask.which')
    if key == 'records.journal':
        return Asked({'text': _left(text, _NOTE_NOISE) or ' '})      # no word left: the latest note
    if key == 'records.vault':
        words = _left(text, _PAPER_NOISE)
        return Asked({'text': words}) if words else Asked(ask='ask.which_paper')
    for name, info in entry.inputs.model_fields.items():
        if info.is_required() and name in ('fund', 'fund_id', 'scheme_id') and not slots.fund_id:
            return _one_fund(ctx, name, text, page, slots, extra=frozenset({'like', 'similar', 'load', 'exit', 'same', 'fund', 'funds', 'scheme', 'jaise', 'जैसे', 'फंड'}))
        if info.is_required() and name == 'amount' and slots.amount is None:
            return Asked(ask='ask.how_much')
    return Asked()


_LET_GO = re.compile(r"^\s*(?:no|nope|nah|none|nothing|never ?mind|leave it|forget it|skip|stop|cancel|ok(?:ay)?|thanks?|thank you|nahi|nahin|rehne do|chhodo|chodo|"
                     r"kuch nahi|shukriya|dhanyavaad|dhanyavad|नहीं|रहने दो|रहने दीजिए|छोड़ो|छोड़िए|कुछ नहीं|शुक्रिया|धन्यवाद)(?![\w\u0900-\u097f])[\s.!।]*(?:it|thanks?|thank you|you|please|so much)?[\s.!।]*$", re.I)


def completes(text: str) -> bool:
    """A short reply such as "Infosys" answers what Mira asked; a new question does not."""
    return (len(text.split()) <= 6 and not _LET_GO.search(text) and not text.rstrip().endswith('?') and not matching_keys(text) and not re.match(
        r'\s*(?:what|how|why|show|which|who|when|where|is|are|do|does|did|can|could|should|tell|explain|find|compare|my|'
        r'kya|kitn[aie]|kaise|kyun|kab|kaun|kahan|mera|meri|mere|क्या|कितन[ाीे]|कैसे|क्यों|कब|कौन|कहाँ|मेरा|मेरी|मेरे)(?![\w\u0900-\u097f])', text, re.I))
