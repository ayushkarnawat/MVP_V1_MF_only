"""Remove identifiers before a question reaches any resolver or classifier."""
import re

_DIGITS = str.maketrans('०१२३४५६७८९', '0123456789')
_PAN = r'(?<!\w)' + r'[\s_-]*'.join([*[r'[a-z]'] * 5, *[r'\d'] * 4, r'[a-z]']) + r'(?!\w)'
_IDENTIFIERS = re.compile(
    _PAN + r'|\b[\w.+-]+@[\w.-]+\b'
    r'|(?:folio|फ़ोलियो|फोलियो|a/c|account\s+number|demat|aadhaar|आधार)'
    r'(?:\s*(?:is|number|num|no\.?|नंबर|है))*\s*[:#-]?\s*(?:[a-z]+[-_ ]*)?\d(?:[\d\s/.()_-]*\d)?'
    r'|(?<!\w)(?:\d[ .()_-]*){8,}\d(?!\w)'
    r'|(?<!\w)(?:(?:\+?91|0)[ ()_-]*)?[6-9](?:[ ()_-]*\d){9}(?!\d)'
    r'|(?<!\w)\d{9,}(?!\w)', re.I)
_MONEY = re.compile(r'₹\s*\d[\d,]*(?:\.\d+)?|\b\d+(?:\.\d+)?\s*(?:crores?|lakhs?|rupees|करोड़|लाख|रुपये)\b', re.I)


def redact(text: str) -> str:
    text = ' '.join(text.translate(_DIGITS).split())
    amounts: list[str] = []
    def protect(match):
        amounts.append(match[0])
        return '\ue000' + chr(0xe100 + len(amounts) - 1) + '\ue001'
    text = _MONEY.sub(protect, text)
    text = _IDENTIFIERS.sub('[removed]', text)
    for index, amount in enumerate(amounts):
        text = text.replace('\ue000' + chr(0xe100 + index) + '\ue001', amount)
    return text
