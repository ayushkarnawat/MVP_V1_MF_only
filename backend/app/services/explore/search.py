"""Market search over stored reference data, with household variant selection."""
import re
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import Numeric, String, and_, cast, func, inspect, literal, or_, select, text, union_all
from sqlalchemy.orm import Session, aliased

from app.models.enums import DisclosureBatchStatus, SchemePlanType
from app.models.reference import DisclosureBatch, ExploreFundMetrics, NavHistory, Scheme, SchemeFundManager, SchemeHolding, StockMaster
from app.services.explore.held import held_scheme_ids
from app.services.explore.normalise import normalise_name
from app.services.explore.schemas import FundRow, NameGroup, SearchResult, StockGroup
from app.services.fund_page.schemas import plain
from app.services.home.movers import STALE_FEED_DAYS

INCLUDE_MANAGER_AND_STOCK_GROUPS = False


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _eligible(scheme=Scheme):
    return and_(~func.lower(scheme.name).like("%institutional%"),
                ~func.lower(scheme.name).like("%retail%"))


def _token_match(column, tokens: list[str]):
    return and_(*(or_(column.like(f"{token}%"), column.like(f"% {token}%")) for token in tokens))


def _matches(name: str, tokens: list[str]) -> bool:
    words = normalise_name(name).split()
    return all(any(word.startswith(token) for word in words) for token in tokens)


def _family(scheme: Scheme) -> str:
    # Nullable search columns must never collapse unrelated, not-yet-backfilled rows.
    return scheme.family_key or str(scheme.id)


def _representative(rows: list[Scheme], held: frozenset[UUID]) -> Scheme:
    held_rows = [s for s in rows if s.id in held]
    live = [s for s in rows if s.is_active]
    return min(held_rows or live or rows, key=lambda s: (
        s.id not in held,
        not (s.plan_type == SchemePlanType.DIRECT and s.option_kind == "growth"),
        s.option_kind != "growth", s.name.casefold(), str(s.id),
    ))


def _normalised(column, dialect: str):
    if dialect == "sqlite":
        return func.explore_normalise(column)
    value = func.regexp_replace(func.lower(func.replace(column, "&", " and ")),
                                r"[^[:alnum:][:space:]]|_", " ", "g")
    for pattern, replacement in (
        (r"\mincome\s+distribution\s+cum\s+capital\s+withdrawal\M", "idcw"),
        (r"\mre\s+invest(ment)?\M", r"reinvest\1"),
        (r"\m(payout|reinvestment)\s+of\s+idcw\M", r"dividend \1"),
        (r"\m(fund|scheme|plan|option)\M", " "),
        (r"\mdir\M", "direct"), (r"\mreg\M", "regular"),
        (r"\midcw\M", "dividend"), (r"\mcumulative\M", "growth"),
    ):
        value = func.regexp_replace(value, pattern, replacement, "g")
    return func.trim(func.regexp_replace(value, r"\s+", " ", "g"))


def _other_groups(db: Session, tokens: list[str], limit: int):
    dialect = db.get_bind().dialect.name
    if dialect == "sqlite":
        db.connection().connection.driver_connection.create_function(
            "explore_normalise", 1, normalise_name, deterministic=True)
    sibling = aliased(Scheme)
    live_sibling = select(sibling.id).where(
        sibling.family_key == Scheme.family_key, sibling.is_active.is_(True), _eligible(sibling),
    ).correlate(Scheme).exists()
    eligible = and_(_eligible(), or_(Scheme.is_active.is_(True), ~live_sibling))
    count = func.count(func.distinct(func.coalesce(Scheme.family_key, cast(Scheme.id, String)))).label("fund_count")
    limit = min(limit, 5)
    houses = db.execute(select(Scheme.amc_name, count).where(
        eligible, _token_match(_normalised(Scheme.amc_name, dialect), tokens),
    ).group_by(Scheme.amc_name).order_by(count.desc(), Scheme.amc_name).limit(limit))
    house_rows = [NameGroup(name=name, fund_count=count) for name, count in houses]
    if not INCLUDE_MANAGER_AND_STOCK_GROUPS:
        return house_rows, [], []
    latest_managers = select(SchemeFundManager.scheme_id,
                             func.max(SchemeFundManager.reference_period).label("period")).group_by(
                                 SchemeFundManager.scheme_id).subquery()
    managers = db.execute(select(SchemeFundManager.manager_name, count).join(
        Scheme, Scheme.id == SchemeFundManager.scheme_id).join(latest_managers, and_(
            SchemeFundManager.scheme_id == latest_managers.c.scheme_id,
            SchemeFundManager.reference_period == latest_managers.c.period)).where(
                eligible, _token_match(_normalised(SchemeFundManager.manager_name, dialect), tokens),
            ).group_by(SchemeFundManager.manager_name).order_by(count.desc(), SchemeFundManager.manager_name).limit(limit))
    manager_rows = [NameGroup(name=name, fund_count=count) for name, count in managers]
    latest_batches = select(DisclosureBatch.scheme_id,
                            func.max(DisclosureBatch.as_of_date).label("period")).where(
                                DisclosureBatch.status == DisclosureBatchStatus.WRITTEN).group_by(
                                    DisclosureBatch.scheme_id).subquery()
    stocks = db.execute(select(StockMaster.isin, StockMaster.name, count).select_from(StockMaster).join(
        SchemeHolding, SchemeHolding.isin == StockMaster.isin).join(
            DisclosureBatch, DisclosureBatch.id == SchemeHolding.batch_id).join(
                Scheme, Scheme.id == DisclosureBatch.scheme_id).join(latest_batches, and_(
                    DisclosureBatch.scheme_id == latest_batches.c.scheme_id,
                    DisclosureBatch.as_of_date == latest_batches.c.period)).where(
                        eligible, DisclosureBatch.status == DisclosureBatchStatus.WRITTEN,
                        or_(_token_match(_normalised(StockMaster.name, dialect), tokens),
                            func.lower(StockMaster.isin) == "".join(tokens)),
                    ).group_by(StockMaster.isin, StockMaster.name).order_by(
                        count.desc(), StockMaster.name, StockMaster.isin).limit(limit))
    return house_rows, manager_rows, [StockGroup(isin=isin, name=name, fund_count=count) for isin, name, count in stocks]


# Short-query typo help (owner-approved, 14 Dec). Trigrams barely overlap on a 3 or 4
# letter word with two letters swapped ("danw" shares one trigram with "dawn"), so a
# short misspelled name can sink below funds that only match the query's other words.
# A bounded Damerau-Levenshtein distance (optimal string alignment: a swap of two
# neighbouring letters costs 1) ranks such near misses first among the fuzzy-only
# matches, and swapped-letter spellings of a short word are also matched in SQL so a
# fund trigram similarity misses entirely can still be found. Everything else ranks
# exactly as before.
SHORT_TOKEN_MAX = 6
SHORT_QUERY_MAX_TOKENS = 3
MAX_SWAP_VARIANTS = 12


def edit_distance(a: str, b: str, max_distance: int = 2) -> int:
    """Damerau-Levenshtein distance (OSA) of two strings, capped at max_distance + 1."""
    if a == b:
        return 0
    cap = max_distance + 1
    if abs(len(a) - len(b)) > max_distance:
        return cap
    previous_previous: list[int] = []
    previous = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        current = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                current[j] = min(current[j], previous_previous[j - 2] + 1)
        if min(current) > max_distance:
            return cap
        previous_previous, previous = previous, current
    return min(previous[-1], cap)


def _token_budget(token: str) -> int:
    return 1 if len(token) <= 4 else 2


def _short_tokens(tokens: list[str]) -> list[str]:
    if len(tokens) > SHORT_QUERY_MAX_TOKENS:
        return []
    return [t for t in tokens if t.isalpha() and 3 <= len(t) <= SHORT_TOKEN_MAX]


def typo_distance(search: str, tokens: list[str]) -> int | None:
    """Summed distance of the query's short words to the closest words of a search key.

    None when the query has no short words or one of them is not within its budget
    (1 edit up to 4 letters, 2 for 5 or 6). A word is compared whole and as the
    prefix of the same length, so "danw" reaches both "dawn" and "dawnstar".
    """
    short = _short_tokens(tokens)
    if not short:
        return None
    words = search.split()
    total = 0
    for token in short:
        budget = _token_budget(token)
        best = min((min(edit_distance(token, word, budget), edit_distance(token, word[:len(token)], budget))
                    for word in words), default=budget + 1)
        if best > budget:
            return None
        total += best
    return total


def _swap_variants(tokens: list[str]) -> list[list[str]]:
    variants = []
    for index, token in enumerate(tokens):
        if token not in _short_tokens(tokens):
            continue
        for i in range(len(token) - 1):
            if token[i] != token[i + 1]:
                swapped = token[:i] + token[i + 1] + token[i] + token[i + 2:]
                variants.append([*tokens[:index], swapped, *tokens[index + 1:]])
    return variants[:MAX_SWAP_VARIANTS]


def _key_matches(dialect: str, key: str, tokens: list[str], column):
    similarity = literal(Decimal("0"), type_=Numeric(8, 6))
    condition = _token_match(column, tokens)
    if dialect == "postgresql":
        similarity = func.word_similarity(key, column).cast(Numeric(8, 6))
        # SQLite deliberately keeps no fuzzy fallback, so the swap rescue is Postgres only.
        condition = or_(condition, literal(key).bool_op("<%")(column),
                        *(_token_match(column, variant) for variant in _swap_variants(tokens)))
    return similarity, condition


def _search_statement(dialect: str, raw: str, key: str, tokens: list[str], *, use_metrics: bool = False):
    similarity = literal(Decimal("0"), type_=Numeric(8, 6))
    if re.fullmatch(r"INF[0-9A-Z]{9}", raw.upper()):
        condition = or_(Scheme.isin == raw.upper(), Scheme.isin_reinvest == raw.upper())
    elif re.fullmatch(r"[0-9]+", raw):
        condition = Scheme.amfi_code == raw
    else:
        similarity, condition = _key_matches(dialect, key, tokens, Scheme.search_key)
        if use_metrics:
            metrics = ExploreFundMetrics
            stored_similarity, stored_condition = _key_matches(dialect, key, tokens, metrics.search_key)
            stored = select(metrics.scheme_id.label("id"), stored_similarity.label("similarity"),
                            metrics.search_key.label("matched_search_key")).where(stored_condition)
            # Per fund, not per pool: a fund added after J2's last write (no metrics row yet) stays
            # searchable through its scheme key. A primary-key lookup, so it is cheap.
            has_metrics = select(metrics.scheme_id).where(metrics.scheme_id == Scheme.id).correlate(Scheme).exists()
            fallback = select(Scheme.id, similarity.label("similarity"),
                              Scheme.search_key.label("matched_search_key")).where(~has_metrics, condition)
            candidates = union_all(stored, fallback).subquery()
            return select(Scheme, candidates.c.similarity, candidates.c.matched_search_key).join(
                candidates, candidates.c.id == Scheme.id).where(_eligible())
    return select(Scheme, similarity.label("similarity"),
                  Scheme.search_key.label("matched_search_key")).where(_eligible(), condition)


def search_funds(db: Session, user_id: UUID, q: str, limit: int = 8, *, now: datetime | None = None) -> SearchResult:
    now = now or utc_now()
    result = SearchResult(computed_at=now)
    raw = q.strip()
    key = normalise_name(raw)
    tokens = key.split()
    shortcut = re.fullmatch(r"INF[0-9A-Z]{9}", raw.upper())
    numeric = re.fullmatch(r"[0-9]+", raw)
    if len(key) < 2 and not numeric:
        result.hint = "type_more"
        return result
    limit = max(1, min(limit, 50))
    dialect = db.get_bind().dialect.name
    if dialect == "postgresql" and not (shortcut or numeric):
        db.execute(text("SET LOCAL pg_trgm.word_similarity_threshold = 0.3"))
    # Also supports X1-only reference databases before the X2 migration is applied.
    use_metrics = inspect(db.connection()).has_table(ExploreFundMetrics.__tablename__)
    statement = _search_statement(dialect, raw, key, tokens, use_metrics=use_metrics)
    matched = db.execute(statement).all()
    families: dict[str, list[Scheme]] = defaultdict(list)
    if matched:
        matches = statement.subquery()
        expansion = select(Scheme).join(matches, or_(
            and_(Scheme.family_key.is_not(None), Scheme.family_key == matches.c.family_key),
            and_(Scheme.family_key.is_(None), Scheme.id == matches.c.id),
        )).where(_eligible()).distinct()
        for scheme in db.scalars(expansion):
            families[_family(scheme)].append(scheme)
    held = held_scheme_ids(db, user_id)
    fuzzy = {scheme.id: score for scheme, score, _ in matched}
    search_keys = {scheme.id: stored_key for scheme, _, stored_key in matched}

    def rank(scheme: Scheme):
        search = search_keys.get(scheme.id) or ""
        tier = (0 if normalise_name(scheme.name) == key else 1 if search.startswith(key)
                else 2 if _matches(search, tokens) else 3)
        # Only fuzzy-only matches (tier 3) take the typo tie-break; tiers 0 to 2 are untouched.
        typo = typo_distance(search, tokens) if tier == 3 else None
        near = (0, typo) if typo is not None else (1, 0)
        return (tier, near, not scheme.is_active, -(fuzzy.get(scheme.id) or Decimal("0")),
                scheme.name.casefold(), str(scheme.id))

    best_match: dict[str, Scheme] = {}
    best_rank = {}
    for scheme, _, _ in matched:
        family = _family(scheme)
        scheme_rank = rank(scheme)
        if family not in best_rank or scheme_rank < best_rank[family]:
            best_match[family], best_rank[family] = scheme, scheme_rank
    representatives = [_representative(rows, held) for rows in families.values()]
    representatives.sort(key=lambda s: (s.id not in held, rank(best_match[_family(s)])))
    result.total_matches = len(representatives)
    chosen = representatives[:limit]
    latest_nav = select(NavHistory.scheme_id, func.max(NavHistory.date).label("date")).where(
        NavHistory.scheme_id.in_([s.id for s in chosen])).group_by(NavHistory.scheme_id).subquery()
    navs = {row.scheme_id: row for row in db.scalars(select(NavHistory).join(latest_nav, and_(
        NavHistory.scheme_id == latest_nav.c.scheme_id, NavHistory.date == latest_nav.c.date)))}
    for scheme in chosen:
        nav = navs.get(scheme.id)
        flags = []
        if nav is None:
            flags.append("no_nav")
        elif (now.astimezone(ZoneInfo("Asia/Kolkata")).date() - nav.date).days > STALE_FEED_DAYS:
            flags.append("stale")
        row = FundRow(scheme_id=scheme.id, name=scheme.name, amc_name=scheme.amc_name,
                      category=scheme.sebi_category, plan=scheme.plan_type, option=scheme.option_kind,
                      held=scheme.id in held, nav=plain(nav.nav, 4) if nav else None,
                      nav_date=nav.date if nav else None, data_flags=flags)
        (result.your_funds if row.held else result.all_funds).append(row)
    result.as_of = max((nav.date for nav in navs.values()), default=None)
    if not (shortcut or numeric):
        result.fund_houses, result.managers, result.stocks = _other_groups(db, tokens, limit)
    return result
