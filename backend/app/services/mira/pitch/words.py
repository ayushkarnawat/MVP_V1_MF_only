"""Verdict-word guard for Pitch Check: facts and questions only, never a verdict."""
import re

VERDICT_WORDS_RE = re.compile(
    r'\b(?:scam|fraud|cheat|fake|good|bad|best|worst|safe|unsafe|buy|sell|avoid|skip|stay\s+away|must|recommend)\b|'
    r'धोखा|घोटाला|अच्छा|बुरा|सही|गलत|सुरक्षित|बचें|खरीदें|बेचें|न\s*खरीदें',
    re.I,
)


def has_verdict_word(text: str) -> bool:
    return bool(VERDICT_WORDS_RE.search(text))
