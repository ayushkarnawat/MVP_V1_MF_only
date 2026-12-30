import re

from app.services.mira.patterns_en import PATTERNS as EN
from app.services.mira.patterns_hi import PATTERNS as HI

KEYS = frozenset(EN) | frozenset(HI)
_PATTERNS = {key: re.compile('(?:' + EN[key] + ')|(?:' + HI[key] + ')', re.I) for key in sorted(KEYS)}


def matching_keys(text: str) -> list[str]:
    text = ' '.join(text.split())
    from app.services.mira.registry import all_skills
    normalized = re.sub(r'[^\w\s]', '', text.casefold()).strip()
    exact = {skill.key for skill in all_skills() if skill.key in KEYS
             for _, example in skill.examples
             if re.sub(r'[^\w\s]', '', example.casefold()).strip() == normalized}
    if exact:
        return sorted(exact)
    scores = {key: max((len(re.findall(r'[a-z0-9]+|[\u0900-\u097f]+', match[0].casefold()))
                        for match in pattern.finditer(text)), default=0)
              for key, pattern in _PATTERNS.items()}
    # A definition of a fund category is more specific than the generic definition route.
    if scores.get('explore.category'):
        scores.pop('explain.term', None)
    best = max(scores.values(), default=0)
    return [key for key, score in scores.items() if score == best and best > 0]


def match_pattern(text: str) -> str | None:
    keys = matching_keys(text)
    return keys[0] if len(keys) == 1 else None
