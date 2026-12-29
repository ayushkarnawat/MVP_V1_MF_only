"""Remove identifiers before a question reaches any resolver or classifier."""
import re

_IDENTIFIERS = re.compile(
    r'(?<!\w)[A-Z]{5}\d{4}[A-Z](?!\w)'
    r'|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}\b'
    r'|(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)'
    r'|(?<!\d)(?:\+?91[ -]?)?[6-9]\d{4}[ -]?\d{5}(?!\d)'
    r'|(?:(?:folio|फ़ोलियो)(?:\s*(?:no\.?|number|नंबर))?\s*[:#-]?\s*)\d[\d/ -]*',
    re.IGNORECASE,
)


def redact(text: str) -> str:
    return _IDENTIFIERS.sub('[removed]', text)
