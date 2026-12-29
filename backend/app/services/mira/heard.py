"""Pure transcript selection and cleanup for Mira voice input."""
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from rapidfuzz.distance import Levenshtein

from app.services.mira.errors import MiraError
from app.services.mira.resolve import FundOption, read_amounts, read_people
from app.services.mira.schemas import Chip, Lang, Option

MAX_HEARD_CHARS = 500

# Only "SIP" and its common speech-to-text mishearings are corrected silently.
SIP_MISHEARINGS: tuple[str, ...] = (
    "s.i.p.",
    "s.i.p",
    "s i p",
    "sipe",
    "sip",
    "एसआईपी",
    "एस आई पी",
    "सिप",
)
_SIP_PATTERN = re.compile(
    r"(?<!\w)(?:" + "|".join(re.escape(item) for item in SIP_MISHEARINGS) + r")(?!\w)",
    re.IGNORECASE,
)

_MONEY_WORDS = re.compile(
    r"(?<!\w)(?:sip|nav|xirr|elss|swp|stp|lumpsum|folio|fund|tax|returns?|rupees?|lakhs?|crores?"
    r"|फंड|रिटर्न|टैक्स|फ़ोलियो|निवेश|लाख|करोड़|रुपये)(?!\w)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Heard:
    text: str
    language: Lang
    chips: tuple[Chip, ...] = ()


def normalize_sip(text: str) -> str:
    """Replace 'SIP' and its known mishearings with 'SIP'."""
    return _SIP_PATTERN.sub("SIP", text)


def truncate_at_word(text: str, limit: int = MAX_HEARD_CHARS) -> str:
    """Cut text at a word boundary without exceeding `limit` characters."""
    cleaned = " ".join(text.split())
    if len(cleaned) <= limit:
        return cleaned
    cut = cleaned[:limit]
    if limit < len(cleaned) and not cleaned[limit].isspace() and " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip()


def _safe_people(text: str, people: Sequence[Any]) -> list[Any]:
    if not people:
        return []
    try:
        return read_people(text, people, {})
    except MiraError:
        return []


_COMMON_WORDS: frozenset[str] = frozenset(
    {
        "a", "about", "am", "an", "and", "are", "as", "asking", "at", "be", "been",
        "can", "could", "did", "do", "does", "doing", "for", "from", "fund", "funds",
        "give", "had", "has", "have", "he", "her", "his", "how", "i", "in", "is",
        "it", "its", "me", "my", "of", "on", "or", "our", "portfolio", "scheme",
        "she", "should", "show", "sip", "tell", "that", "the", "their", "these",
        "they", "this", "those", "to", "was", "we", "were", "what", "when", "where",
        "which", "who", "will", "with", "would", "you", "your",
        "direct", "regular", "growth", "plan", "idcw", "dividend", "mutual",
        "का", "की", "के", "को", "में", "से", "पर", "है", "हैं", "था", "थी", "थे",
        "क्या", "कैसे", "कहाँ", "कब", "कौन", "कितना", "कितनी", "कितने",
        "मुझे", "मेरा", "मेरी", "मेरे", "हमारा", "हमारी", "हमारे", "दिखाओ", "बताओ",
        "फंड", "रुपये", "लाख", "करोड़", "पोर्टफोलियो",
    }
)
# One letter away from a family name, but an everyday word.
_NEVER_A_NAME: frozenset[str] = frozenset(
    {"money", "month", "months", "monthly", "today", "total", "value", "years", "year", "bought", "names", "stock",
     "stocks", "invest", "return", "returns", "share", "shares", "union", "their", "there", "these", "after", "since"}
)
# Words that say what kind of fund or firm it is, not which one.
_KIND_WORDS: frozenset[str] = frozenset(
    {"large", "mid", "small", "cap", "midcap", "smallcap", "largecap", "flexi", "multi", "multicap", "focused", "index",
     "nifty", "sensex", "50", "100", "500", "next", "equity", "debt", "liquid", "hybrid", "balanced", "advantage",
     "elss", "tax", "saver", "gold", "silver", "etf", "bond", "short", "long", "term", "duration", "overnight",
     "opportunities", "value", "india", "bank", "banking", "life", "sun", "insurance", "financial", "services",
     "capital", "trust", "global", "union", "one", "new", "money", "market", "investment", "investments", "managers",
     "sector", "pharma", "technology", "infrastructure", "consumption", "option", "savings", "income"}
)
_AMC_FILLER: frozenset[str] = frozenset(
    {"mutual", "fund", "asset", "management", "amc", "india", "private", "limited", "ltd"}
)


_HINDI_SIGNS = "[\u0900-\u0963\u0966-\u097f]"


def _tokens(text: str) -> list[str]:
    # \w leaves out the Hindi vowel signs and would cut one word into several.
    return re.findall(rf"(?:[^\W_]|{_HINDI_SIGNS})+", text.casefold())


def _whole_word(text: str, word: str) -> bool:
    return bool(re.search(rf"(?<!\w)(?<!{_HINDI_SIGNS})" + re.escape(word.casefold()) + rf"(?!\w)(?!{_HINDI_SIGNS})", text.casefold()))


def _fuzzy_people(text: str, people: Sequence[Any]) -> list[Any]:
    if not people:
        return []
    tokens = [tok for tok in _tokens(text) if tok not in _COMMON_WORDS]
    matches: list[Any] = []
    seen: set[str] = set()
    for member in people:
        member_name = str(getattr(member, "name", "")).strip()
        if not member_name:
            continue
        name_parts = [part for part in _tokens(member_name) if part not in _COMMON_WORDS]
        matched = any(
            tok == part
            or (len(part) >= 5 and len(tok) >= 5 and tok not in _NEVER_A_NAME and Levenshtein.distance(tok, part) == 1)
            for tok in tokens
            for part in name_parts
        )
        if matched and str(member.id) not in seen:
            seen.add(str(member.id))
            matches.append(member)
    return matches


def _match_funds(text: str, funds: Sequence[Any]) -> list[FundOption]:
    if not funds:
        return []
    text_tokens = set(_tokens(text)) - _COMMON_WORDS
    plan = next((p for p in ("regular", "direct") if _whole_word(text, p)), None)
    matched: list[FundOption] = []
    for fund in funds:
        name = str(getattr(fund, "name", "") or "").strip()
        if not name:
            continue
        amc = str(getattr(fund, "amc_name", "") or "").strip()
        house_words = {w for w in _tokens(amc) if w not in _AMC_FILLER and w not in _COMMON_WORDS}
        name_words = {w for w in _tokens(name) if w not in _COMMON_WORDS}
        house_hit = bool((house_words - _KIND_WORDS) & text_tokens)
        words_hit = name_words & text_tokens
        own_words = bool(words_hit - _KIND_WORDS) or (amc and _whole_word(text, amc.casefold().replace(" mutual fund", "")))
        if house_hit or (len(words_hit) >= 2 and own_words):
            matched.append(FundOption(str(fund.id), name))
    if plan and any(_whole_word(opt.label, plan) for opt in matched):
        matched = [opt for opt in matched if _whole_word(opt.label, plan)]
    return matched


def _score_transcript(text: str, funds: Sequence[Any], people: Sequence[Any]) -> int:
    if not text.strip():
        return -1
    matched_funds = _match_funds(text, funds)
    exact_people = _safe_people(text, people)
    fuzzy_people = [] if exact_people else _fuzzy_people(text, people)
    amounts = read_amounts(text)
    money_words = _MONEY_WORDS.findall(text)
    fund_score = (2 if any(o.label.casefold() in text.casefold() for o in matched_funds) else 1) if matched_funds else 0
    people_score = len(exact_people) * 2 + len(fuzzy_people)
    return fund_score + people_score + len(amounts) + len(money_words)


def _build_chips(text: str, funds: Sequence[Any], people: Sequence[Any]) -> tuple[Chip, ...]:
    chips: list[Chip] = []
    exact_people = _safe_people(text, people)
    if exact_people:
        if len(exact_people) == 1:
            p = exact_people[0]
            chips.append(Chip(kind="person", key=str(p.member_id), label=p.name))
        else:
            chips.append(
                Chip(
                    kind="person",
                    key=str(exact_people[0].member_id),
                    label=exact_people[0].name,
                    options=[Option(key=str(p.member_id), label=p.name) for p in exact_people],
                )
            )
    else:
        fuzzy = _fuzzy_people(text, people)
        if fuzzy:
            chips.append(
                Chip(
                    kind="person",
                    key=str(fuzzy[0].id),
                    label=str(fuzzy[0].name),
                    options=[Option(key=str(m.id), label=str(m.name)) for m in fuzzy],
                )
            )

    matched_funds = _match_funds(text, funds)
    if len(matched_funds) == 1:
        only = matched_funds[0]
        chips.append(Chip(kind="fund", key=only.key, label=only.label))
    elif len(matched_funds) > 1:
        chips.append(
            Chip(
                kind="fund",
                key=matched_funds[0].key,
                label=matched_funds[0].label,
                options=[Option(key=o.key, label=o.label) for o in matched_funds],
            )
        )
    return tuple(chips)


def best_of(
    two_texts: Mapping[Lang, str] | tuple[str, str],
    funds: Sequence[Any],
    people: Sequence[Any],
    menu_language: Lang = "en",
) -> Heard:
    """Pick the better transcript between Hindi and English without touching the database.

    The language of the menu is evaluated first and wins ties; an empty text never beats a non-empty one.
    Only 'SIP' and its mishearings are normalized; names are never silently replaced.
    """
    if isinstance(two_texts, Mapping):
        texts: dict[Lang, str] = {
            "en": normalize_sip(str(two_texts.get("en", "") or "").strip()),
            "hi": normalize_sip(str(two_texts.get("hi", "") or "").strip()),
        }
    else:
        first, second = two_texts
        texts = {
            "en": normalize_sip(str(first or "").strip()),
            "hi": normalize_sip(str(second or "").strip()),
        }

    order: tuple[Lang, Lang] = ("hi", "en") if menu_language == "hi" else ("en", "hi")
    non_empty = [lang for lang in order if texts[lang]]
    if not non_empty:
        return Heard(text="", language=menu_language, chips=())
    if len(non_empty) == 1:
        winner = non_empty[0]
    else:
        first_lang, second_lang = order
        first_score = _score_transcript(texts[first_lang], funds, people)
        second_score = _score_transcript(texts[second_lang], funds, people)
        winner = first_lang if first_score >= second_score else second_lang

    final_text = truncate_at_word(texts[winner], MAX_HEARD_CHARS)
    chips = _build_chips(final_text, funds, people)
    return Heard(text=final_text, language=winner, chips=chips)
