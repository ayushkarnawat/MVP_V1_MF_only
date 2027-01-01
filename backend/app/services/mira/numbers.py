"""Amounts and counts written in words: "paune do lakh", "एक लाख पचास हजार", "last three months"."""
import re
from decimal import Decimal

_EN = ('one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
       'seventeen eighteen nineteen twenty').split()
_WORDS = {word: n for n, word in enumerate(_EN, 1)}
_WORDS.update({'thirty': 30, 'forty': 40, 'fifty': 50, 'sixty': 60, 'seventy': 70, 'eighty': 80, 'ninety': 90})
_WORDS.update({f'{ten}{gap}{one}': _WORDS[ten] + _WORDS[one] for ten in
               ('twenty', 'thirty', 'forty', 'fifty', 'sixty', 'seventy', 'eighty', 'ninety')
               for one in _EN[:9] for gap in (' ', '-')})
_HI = ('एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस '
       'इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस '
       'सैंतीस अड़तीस उनतालीस चालीस इकतालीस बयालीस तैंतालीस चौवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास '
       'इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ '
       'उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी बयासी '
       'तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे '
       'सत्तानवे अट्ठानवे निन्यानवे').split()
_WORDS.update({word: n for n, word in enumerate(_HI, 1)})
_WORDS.update({'पाँच': 5, 'छः': 6, 'छ': 6, 'पन्द्रह': 15, 'पचीस': 25, 'ek': 1, 'do': 2, 'teen': 3, 'char': 4, 'chaar': 4,
               'paanch': 5, 'panch': 5, 'chhe': 6, 'chhah': 6, 'chah': 6, 'che': 6, 'saat': 7, 'sat': 7, 'aath': 8, 'nau': 9,
               'das': 10, 'dus': 10, 'gyarah': 11, 'barah': 12, 'baarah': 12, 'terah': 13, 'chaudah': 14, 'pandrah': 15,
               'solah': 16, 'satrah': 17, 'atharah': 18, 'unnis': 19, 'bees': 20, 'bis': 20, 'pachees': 25, 'pachis': 25,
               'pachchis': 25, 'tees': 30, 'tis': 30, 'paintis': 35, 'chalis': 40, 'chaalis': 40, 'paintalis': 45,
               'pachas': 50, 'pachaas': 50, 'saath': 60, 'sattar': 70, 'pachhattar': 75, 'pachattar': 75, 'assi': 80, 'nabbe': 90})
# Words that are a number and nothing else: "one", "do", "saath", "bees" also mean other things.
NUMBER_WORDS = frozenset(w for w, n in _WORDS.items() if n > 2 and w not in ('char', 'che', 'sat', 'saath', 'bis', 'tis', 'das', 'dus', 'छ'))
_SCALE = (r'(?:lakhs?|lacs?|crores?|cr|thousand|hazaa?r|hundred|sau|लाख|करोड़|करोड़|हज़ार|हज़ार|हजार|सौ)(?![\w\u0900-\u097f])')
_NUMBER = '|'.join(sorted(map(re.escape, _WORDS), key=len, reverse=True))
_EDGE = r'(?<![\w\u0900-\u097f])'
_FRACTION = re.compile(_EDGE + r'(?P<f>sava|sawa|सवा|sadhe|saadhe|saade|saadey|saadhey|sadey|sade|saarhe|sarhe|साढ़े|साड़े|साढे|साडे|paune|पौने)[\s-]+(?:(?P<n>\d{1,2}|' + _NUMBER + r')\s+)?(?=' + _SCALE + ')')
_ADDED = re.compile(_EDGE + r'(?P<n>\d+|' + _NUMBER + r')\s+(?:(?:aur|and|और)\s+)?'
                    r'(?P<part>\d+\s*/\s*\d+|½|(?:a\s+)?half|aadha|adha|आधा)\s+(?=' + _SCALE + ')')
_HALF = re.compile(_EDGE + r'(?P<n>\d{1,2}|' + _NUMBER + r')\s+and\s+a\s+half\s+(?=' + _SCALE + ')')
_FIXED = {'dedh': '1.5', 'derh': '1.5', 'डेढ़': '1.5', 'डेढ़': '1.5', 'डेढ': '1.5', 'dhai': '2.5', 'dhaai': '2.5', 'ढाई': '2.5',
          'aadha': '0.5', 'adha': '0.5', 'आधा': '0.5', 'half a': '0.5', 'paun': '0.75', 'पौन': '0.75', 'a': '1'}
_ALONE = re.compile(_EDGE + '(?:' + '|'.join(sorted(map(re.escape, _FIXED), key=len, reverse=True)) + r')\s+(?=' + _SCALE + ')')
_PLAIN = re.compile(_EDGE + '(?:' + _NUMBER + r')\s+(?=' + _SCALE + ')')
_COUNT = re.compile(_EDGE + '(' + _NUMBER + r')(?=\s+(?:months?|years?|weeks?|days?|mahin[aeo]n?|saalon|saal|haft[aeo]n?|dinon|din|महीन(?:ा|े|ों)|सालों|साल|हफ्त(?:ा|े|ों)|दिनों|दिन)(?![\w\u0900-\u097f]))')


def _digit(word: str) -> int:
    return int(word) if word.isdigit() else _WORDS[word]


def words_to_digits(text: str, *, scale: str | None = None) -> str:
    """Only words directly before lakh, crore and so on: "do" and "das" also have other meanings."""
    def fraction(match):
        kind = match['f']
        number = _digit(match['n']) if match['n'] else 1
        shift = Decimal('0.25') if kind in ('sava', 'sawa', 'सवा') else Decimal('-0.25') if kind in ('paune', 'पौने') else Decimal('0.5')
        return f'{number + shift:g} '
    patterns = [_ADDED, _FRACTION, _HALF, _ALONE, _PLAIN]
    if scale is not None:
        patterns = [re.compile(p.pattern.replace(_SCALE, scale)) for p in patterns]
    def added(match):
        part = match['part']
        # "add kar do aadha tola": do is "do it" there, and 5000 and half a lakh are two amounts.
        figure = not re.search(r'[^\d\s/½]', part)
        joined = re.search(r'(?:aur|and|और)\s', match[0])
        verb = match['n'] == 'do' and re.search(r'(?<!\w)(?:kar|laga|daal|dal|bata|jod|likh|rakh|dikha|de|add|note)\s+$', match.string[:match.start()])
        if verb or not (figure or joined) or _digit(match['n']) >= 100:
            return match[0]
        if '/' in part:
            numerator, denominator = map(Decimal, part.split('/'))
            if not denominator:
                return 'unknown '
            extra = numerator / denominator
        else:
            extra = Decimal('0.5')
        return f"{_digit(match['n']) + extra:g} "
    text = patterns[0].sub(added, text)
    text = patterns[1].sub(fraction, text)
    text = patterns[2].sub(lambda match: f"{_digit(match['n'])}.5 ", text)
    text = patterns[3].sub(lambda match: _FIXED[match[0].strip()] + ' ', text)
    return patterns[4].sub(lambda match: f'{_WORDS[match[0].strip()]} ', text)


def field_number(value: str | None, *, weight: bool = False) -> str | None:
    """Read a whole field using the sentence reader; never accept an unread remainder."""
    from app.services.mira.resolve import _MULTIPLIERS, read_amounts
    if value is None:
        return None
    raw = value.strip().casefold().translate(str.maketrans('०१२३४५६७८९', '0123456789'))
    if weight:
        from app.services.mira.jobs.say import _extract_weight_and_strip
        grams, remainder = _extract_weight_and_strip(raw)
        if grams is not None and not remainder.strip():
            return str(grams)
    # A plain count also goes through the same number-word rules.
    raw = words_to_digits(words_to_digits(raw) + ' lakh').removesuffix(' lakh')
    raw = re.sub(r'^(?:₹|rs\.?|inr)\s*', '', raw)
    raw = re.sub(r'\s*(?:/-|rupees?|rs\.?|inr|रुपये|रुपए|%)$', '', raw).strip()
    if re.fullmatch(r'\d[\d, ]*(?:\.\d+)?', raw) and ' ' in raw:
        grouped = raw.replace(' ', ',')
        if not re.fullmatch(r'(?:\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})*,\d{3})(?:\.\d+)?', grouped):
            return None
        raw = grouped
    term = r'(?P<number>\d[\d,]*(?:\.\d+)?)\s*(?P<unit>lakhs?|lacs?|crores?|cr|k|l|thousand|hazaa?r|hundred|sau|लाख|करोड़|हजार|हज़ार|सौ)?'
    if not re.fullmatch(r'(?:' + term + r')(?:\s+' + re.sub(r'\?P<\w+>', '?:', term) + ')*', raw):
        return None
    terms = list(re.finditer(term, raw))
    total, previous = Decimal('0'), None
    for match in terms:
        unit = match['unit']
        if len(terms) > 1 and unit is None:
            return None
        scale = _MULTIPLIERS.get(unit, Decimal('1'))
        if previous is not None and scale >= previous:
            return None
        amounts = read_amounts('₹' + match[0])
        if len(amounts) != 1:
            return None
        total += amounts[0].value
        previous = scale
    return str(total) if total.is_finite() and total > 0 else None


def counts_to_digits(text: str) -> str:
    return _COUNT.sub(lambda match: str(_WORDS[match[1]]), text)
