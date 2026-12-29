import re

from app.services.mira.patterns_en import PATTERNS as EN
from app.services.mira.patterns_hi import PATTERNS as HI

KEYS = frozenset(EN) | frozenset(HI)
_PATTERNS = {key: re.compile('(?:' + EN[key] + ')|(?:' + HI[key] + ')', re.I) for key in sorted(KEYS)}


def matching_keys(text: str) -> list[str]:
    from app.services.mira.registry import all_skills
    normalized = re.sub(r'[^\w\s]', '', text.casefold()).strip()
    exact = {skill.key for skill in all_skills() if skill.key in KEYS
             for _, example in skill.examples
             if re.sub(r'[^\w\s]', '', example.casefold()).strip() == normalized}
    if exact:
        return sorted(exact)
    return [key for key, pattern in _PATTERNS.items() if pattern.search(text)]


def match_pattern(text: str) -> str | None:
    keys = matching_keys(text)
    return keys[0] if len(keys) == 1 else None
