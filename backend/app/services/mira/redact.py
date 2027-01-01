"""Remove identifiers before a question reaches any resolver or classifier."""
import re

_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
# Plain letters and digits only: Hindi can touch a number ("मोबाइल9876543210", "ABCDE1234Fहै").
_START, _END = r'(?<![a-z0-9])', r'(?![a-z0-9])'
_PAN = _START + r'[\s_-]*'.join([*[r'[a-z]'] * 5, *[r'\d'] * 4, r'[a-z]']) + _END
_MONEY = (r'(?:₹|(?<![a-z])rs\.?|(?<![a-z])inr|रु\.?)\s*\d[\d,]*(?:\.\d+)?'
          r'|(?<![\w.])\d[\d,]*(?:\.\d+)?\s*(?:crores?|cr|lakhs?|lacs?|thousand|hazaa?r|rupees|rupaye|rupay|rupaya|करोड़|करोड़|लाख|हज़ार|हजार|रुपये|रुपए|रुपया)(?![\w\u0900-\u097f])')
_DATES = (r'(?<!\d)\d{1,2}[-/.]\d{1,2}[-/.](?:19|20)\d{2}(?!\d)|(?<!\d)(?:19|20)\d{2}-\d{2}-\d{2}(?!\d)'
          r'|(?<![\d/.-])(?:19|20)\d{2}(?:\s+(?:19|20)\d{2})+(?![\d/.-])(?!\s*\d)')
_NUMBER_WORD = r'(?:\s*(?:is|are|ka|ki|number|numbers|num|nos?\.?|id|नंबर|नम्बर|संख्या|क्रमांक|का|की|है))*\s*[:#-]?\s*'
_MORE = r'(?:\s*(?:,|&|and|aur|और)\s*(?:[a-z]{1,4}[-_ ]*)?\d{4,}(?:[ /-]\d+)*)*'
_LABELLED = re.compile(
    r'(?<![\w\u0900-\u097f])(?:(?:folios?|फ़ोलियो|फ़ोलियो|फोलियो|a/c|aadhaa?r|आधार)' + _NUMBER_WORD + r'(?:[a-z]+[-_ ]*)?\d(?:[\d\s/.()_-]*\d)?' + _MORE
    + r'|(?:accounts?|acct|khaa?ta|demat|client|dp|अकाउंट|खाता|खाते|डीमैट)' + _NUMBER_WORD
    + r'(?:[a-z]{1,4}[-_ ]*)?(?=(?:[\s/._-]*\d){5})\d(?:[\d\s/._-]*\d)?' + _MORE + ')', re.I)
_IDENTIFIERS = re.compile(
    r'(?<!\d)\d{5,}/\d+(?!\d)|' + _PAN + r'|(?<![\w.+-])[\w.+-]+@[\w.-]+'
    r'|' + _START + r'(?:\d[ .()_-]*){8,}\d' + _END +
    r'|' + _START + r'(?:(?:\+?91|0)[ ()_-]*)?[6-9](?:[ ()_-]*\d){9}(?!\d)', re.I)


def redact(text: str) -> str:
    text = ' '.join(text.translate(_DIGITS).split())
    # Hide the secret, keep the word: "फोन पर पासवर्ड मांग रहा है" must still be seen as a fraud call.
    text = re.sub(r'(?<!\w)(password|पासवर्ड|passcode)(\s*(?:[:=]|is\s|hai\s|है\s)\s*|\s+(?=\S*[\d@#$%!*]))\S+', r'\1 [removed]', text, flags=re.I)
    text = re.sub(r'(?<!\w)(otp|ओटीपी|pin|पिन)\s*(?:[:=]|is|hai|है)?\s*\d{3,}', r'\1 [removed]', text, flags=re.I)
    text = re.sub(r'(?<!\w)(?:account|acct|a/c)\s+(?:number\s+|no\.?\s+)?ending\s+(?:with\s+|in\s+)?\d+', '[removed]', text, flags=re.I)
    kept: list[str] = []

    def protect(match):
        kept.append(match[0])
        return '\ue000' + chr(0xe100 + len(kept) - 1) + '\ue001'
    text = re.sub(_MONEY, protect, text, flags=re.I)
    text = _LABELLED.sub('[removed]', text)      # before the dates: "aadhaar 2023 2024 2025" is no list of years
    text = re.sub(_DATES, protect, text)
    text = _IDENTIFIERS.sub('[removed]', text)
    for index, words in enumerate(kept):
        text = text.replace('\ue000' + chr(0xe100 + index) + '\ue001', words)
    return text


def model_text(text: str) -> str:
    """Long unlabelled numbers may be identifiers. Only understood money keeps its digits."""
    from app.services.mira.resolve import read_amounts
    text = redact(text)
    spans = [m.span() for m in re.finditer(_MONEY, text, re.I) if read_amounts(m[0])]
    return re.sub(r'\d{6,}', lambda m: m[0] if any(a <= m.start() and m.end() <= b for a, b in spans)
                  else '0' * len(m[0]), text)
