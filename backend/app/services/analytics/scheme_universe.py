"""Scheme-universe ingestion from AMFI's NAVAll.txt bulk file — PRD-04
FR-3/FR-4's shared data-gap fix (Phase 4 design doc, section 1).

`mfapi.in`'s bulk scheme list (`import_/enrich.py`'s `MfApiClient.get_scheme_list`)
has no category field, and a per-scheme category lookup across the whole
~40,000-scheme universe is infeasible. AMFI's `NAVAll.txt` groups every
live scheme under a category header line in one bulk file instead — live-
verified this session as directly joinable with `schemes.sebi_category`
with zero string-format reconciliation, since both ultimately parse
mfapi.in's own `meta.scheme_category` text.

Same disk-cache idiom as `import_/enrich.py`'s `MfApiClient` (this is a
bulk universe file, not a resolve-once-per-key value, so it doesn't use
`nav.py`/`arn_lookup.py`'s per-row DB cache idiom), 24h TTL.
"""

from __future__ import annotations

import re
import uuid
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import httpx

from app.services.source_watch.hooks import client_hooks
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import commit_off_loop
from app.models.reference import NavHistory, Scheme
from app.models.enums import SchemePlanType
from app.services.explore.peer_rule import PoolRow

NAV_ALL_URL = "https://portal.amfiindia.com/spages/NAVAll.txt"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parent.parent.parent.parent / ".cache" / "amfi_navall"
NAV_ALL_TTL = timedelta(hours=24)
# A scheme with no NAV in this window has matured or closed: not a peer.
_LIVE_WITHIN = timedelta(days=30)
_CATEGORY_HEADER_RE = re.compile(r"^(?:Open Ended|Close Ended|Interval Fund) Schemes\((.+)\)$")
# "cumulative" is how some houses (ICICI Prudential) spell the Growth option.
_OPTION_WORDS = re.compile(r"\b(growth|cumulative|idcw|idwc|income\s+distribution|dividend|payout|reinvestment|bonus)\b")
_GROWTH_WORDS = {"growth", "cumulative"}


@dataclass
class UniverseRow:
    amfi_code: str
    isin: str | None
    name: str
    amc_name: str
    sebi_category: str
    isin_reinvest: str | None = None
    base_name: str | None = None
    plan: str | None = None
    nav: Decimal | None = None
    nav_date: date | None = None
    option: str | None = None


def _cache_valid(path: Path, ttl: timedelta) -> bool:
    if not path.exists():
        return False
    mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return datetime.now(timezone.utc) - mtime < ttl


def _parse_nav_all(text: str) -> list[UniverseRow]:
    """NAVAll.txt is a flat, stateful stream: a category header line, then
    one or more AMC-name lines, then that AMC's scheme rows, repeating,
    blank lines throughout. Neither header nor AMC lines contain `;`.

    AMFI changed the scheme-row shape live in Aug 2026: the historical
    6-field row (`code;isinGrowth;isinReinvest;name;nav;date`, plan/option
    baked into `name` as free text) became 8 fields
    (`code;isinGrowth;isinReinvest;name;plan;option;nav;date`), name now
    bare. Both are accepted so a future reversion doesn't silently break
    this again — the old 6-field check silently dropped every row,
    zeroing out every category universe (root cause of every held fund
    showing "Insufficient History" regardless of actual track record,
    confirmed live 2026-08-19). A scheme row before any header/AMC line
    has been seen is skipped rather than guessed at."""
    rows: list[UniverseRow] = []
    current_category: str | None = None
    current_amc: str | None = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        header_match = _CATEGORY_HEADER_RE.match(line)
        if header_match:
            current_category = header_match.group(1)
            continue

        if ";" not in line:
            current_amc = line
            continue

        fields = line.split(";")
        if fields[0] == "Scheme Code" or len(fields) not in (6, 8):
            continue
        if current_category is None or current_amc is None:
            continue

        fields = [f.strip() for f in fields]
        base_name = plan = option = None
        if len(fields) == 6:
            code, isin_growth, isin_reinvest, name, _nav, _date = fields
        else:
            code, isin_growth, isin_reinvest, base_name, plan, option, _nav, _date = fields
            # Some funds have a blank Plan/Option (8 Oct); skip empty parts
            # so the name doesn't end in "- -".
            name = " - ".join(part for part in (base_name, plan, option) if part)
        isin = isin_growth if isin_growth != "-" else (isin_reinvest if isin_reinvest != "-" else None)
        try:
            nav = Decimal(_nav) if _nav not in ("N.A.", "-", "") else None
            if nav is not None and not nav.is_finite():
                nav = None
        except InvalidOperation:
            nav = None
        try:
            nav_date = datetime.strptime(_date, "%d-%b-%Y").date()
        except ValueError:
            nav_date = None
        rows.append(
            UniverseRow(
                amfi_code=code,
                isin=isin,
                name=name,
                amc_name=current_amc,
                sebi_category=current_category,
                isin_reinvest=isin_reinvest if isin_reinvest not in ("-", "") else None,
                base_name=base_name, plan=plan or None, nav=nav, nav_date=nav_date, option=option or None,
            )
        )
    return rows


# AMFI's NAVAll.txt headings are supplied per AMC, so one SEBI category appears under
# several spellings (9 Oct: 101 headings for ~80 categories). Peers are matched on this
# canonical form. Explicit rename lists, no fuzzy matching or adjacent-category merges.
_PREFIX_ALIASES = {
    "Equity Schemes": "Equity Scheme",
    "Hybrid Schemes": "Hybrid Scheme",
    "Solution Oriented Schemes": "Solution Oriented Scheme",
    "Solution Oriented Schemes **": "Solution Oriented Scheme",
    "Income/Debt Oriented Schemes": "Debt Scheme",
}
_CATEGORY_ALIASES = {
    "Equity Scheme - ELSS- Tax Saver Fund": "Equity Scheme - ELSS",
    "Equity Scheme - Sectoral Fund": "Equity Scheme - Sectoral/ Thematic",
    "Equity Scheme - Thematic Fund": "Equity Scheme - Sectoral/ Thematic",
    "Hybrid Scheme - Balanced Advantage Fund/ Dynamic Asset Allocation":
        "Hybrid Scheme - Dynamic Asset Allocation or Balanced Advantage",
    "Hybrid Scheme - Equity Savings Fund": "Hybrid Scheme - Equity Savings",
    "Hybrid Scheme - Multi Asset Allocation Fund": "Hybrid Scheme - Multi Asset Allocation",
    "Debt Scheme - Banking and PSU Debt Fund": "Debt Scheme - Banking and PSU Fund",
    "Debt Scheme - Dynamic Term Fund": "Debt Scheme - Dynamic Bond",
    "Debt Scheme - Low Duration Fund": "Debt Scheme - Ultra Short to Short Term Fund",
    "Debt Scheme - Floater Fund": "Debt Scheme - Floating Interest Rates Fund",
    "Debt Scheme - Ultra Short Term Fund": "Debt Scheme - Ultra Short Duration Fund",
    "Debt Scheme - Short Term Fund": "Debt Scheme - Short Duration Fund",
    "Debt Scheme - Medium Term Fund": "Debt Scheme - Medium Duration Fund",
    "Debt Scheme - Medium to Long Term Fund": "Debt Scheme - Medium to Long Duration Fund",
    "Debt Scheme - Long Term Fund": "Debt Scheme - Long Duration Fund",
}


def canonical_category(category: str) -> str:
    text = " ".join(category.replace("’", "'").split())
    prefix, sep, rest = text.partition(" - ")
    if sep:
        text = f"{_PREFIX_ALIASES.get(prefix, prefix)} - {rest}"
    return _CATEGORY_ALIASES.get(text, text)


# The index/ETF word rule moved here unchanged from performance_ranking.py:
# whole words only, so "Indexation" is not an index fund.
_INDEX_FUND_WORDS = re.compile(r"\b(?:index|etfs?)\b", re.I)


def is_index_fund(name: str | None, sebi_category: str | None) -> bool:
    """True for an index fund or ETF (never ranked against active funds).

    No model flag exists, so two plain signals are read: the index/ETF words in
    the scheme name, or the stored regulator category being an index or ETF one
    (AMFI spells these "Other Scheme - Index Funds", "Other Scheme - Other ETFs",
    "Index Funds - Equity Funds", "Exchange Traded Funds (ETFs) - Equity ETF", and
    so on, under either prefix spelling). The category catches index funds whose
    name has no such word, e.g. a debt index fund named after its maturity date.
    Never inferred from the fund's return level.
    """
    if _INDEX_FUND_WORDS.search(name or ""):
        return True
    category = " ".join((sebi_category or "").split())
    return bool(_INDEX_FUND_WORDS.search(category) or re.search(r"\bexchange traded\b", category, re.I))


@dataclass
class CategoryPeers:
    schemes: list[Scheme]                      # one series per fund: the ranked set
    fund_count: int                            # funds in the category, any plan ("N in category")
    representative_of: dict[uuid.UUID, uuid.UUID]  # scheme ids of represented funds -> the Growth series
    excluded_funds: list[tuple[str, str]] = field(default_factory=list)
    # Every series of a fund that was left out for having no Growth series. A held fund is labelled "no Growth
    # option" only when it is in here, never merely because peers came back empty or the fund is not in the universe.
    excluded_scheme_ids: set[uuid.UUID] = field(default_factory=set)


def plan_matches(scheme_plan: SchemePlanType | None, wanted: SchemePlanType | None) -> bool:
    """Whether a peer series belongs in a pool for `wanted`. `get_category_peers` already checked each peer's plan
    against its stored plan or AMFI's own data, so a stored unknown plan passes here; an unknown request takes any plan."""
    return wanted is None or scheme_plan is None or scheme_plan == wanted


def _is_growth_option(scheme: Scheme, row: UniverseRow | None, normalized_base_name: str) -> bool:
    option_words = (row.option or "").strip().lower() if row else ""
    if not option_words:
        name = " ".join(scheme.name.lower().split())
        suffix = name[len(normalized_base_name):] if normalized_base_name and name.startswith(normalized_base_name) else ""
        if suffix and not suffix[:1].isalnum():
            option_words = suffix
        else:
            # The older NAVAll layout has no base name: the option words sit after the fund's name, after " - ".
            parts = name.split(" - ", 1)
            option_words = parts[1] if len(parts) == 2 else ""
    found = set(_OPTION_WORDS.findall(option_words))
    if found:
        return found <= _GROWTH_WORDS
    # No option word anywhere. With a blank option field there is no evidence of an income option (older funds
    # are named without one), so the series stays; a filled option that names no Growth word ("Quarterly
    # Option", "Monthly Payment Plan") is an income option and does not.
    return not ((row.option or "").strip() if row else "")


class SchemeUniverseClient:
    def __init__(self, cache_dir: Path | None = None):
        self.cache_dir = Path(cache_dir) if cache_dir else DEFAULT_CACHE_DIR
        self._rows: list[UniverseRow] | None = None

    async def _fetch_nav_all_text(self) -> str:
        async with httpx.AsyncClient(event_hooks=client_hooks("amfi_nav_all"), timeout=30.0, follow_redirects=True) as client:
            resp = await client.get(NAV_ALL_URL)
            resp.raise_for_status()
            return resp.text

    async def _get_rows(self) -> list[UniverseRow]:
        if self._rows is not None:
            return self._rows

        cache_path = self.cache_dir / "nav_all.txt"
        if _cache_valid(cache_path, NAV_ALL_TTL):
            text = cache_path.read_text(encoding="utf-8")
        else:
            text = await self._fetch_nav_all_text()
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(text, encoding="utf-8")

        self._rows = _parse_nav_all(text)
        return self._rows

    async def get_category_universe(self, db: Session, sebi_category: str) -> list[Scheme]:
        """Every scheme tagged `sebi_category` in NAVAll.txt, get-or-created
        against local `schemes` keyed by `amfi_code`. New rows get
        `plan_name_variant=None` — irrelevant for return-ranking, which
        operates per scheme code/NAV series regardless of direct/regular.
        Degrades to an empty list (not a crash) on a fetch failure."""
        try:
            rows = await self._get_rows()
        except httpx.HTTPError:
            return []

        from app.services.analytics.scheme_master import plan_type_for

        # Only live schemes are peers (9 Oct): AMFI keeps matured FMPs and closed funds in
        # NAVAll with their last NAV (39% of rows), which made a ~0% "return" and got them
        # ranked. A row with no parseable date is kept -- there's nothing to judge it by.
        live_since = date.today() - _LIVE_WITHIN
        matched = [
            r for r in rows
            if canonical_category(r.sebi_category) == canonical_category(sebi_category)
            and (r.nav_date is None or r.nav_date >= live_since)
        ]
        if not matched:
            return []

        existing = {
            s.amfi_code: s
            for s in db.query(Scheme).filter(Scheme.amfi_code.in_([r.amfi_code for r in matched])).all()
        }
        result: list[Scheme] = []
        created_any = False
        for row in matched:
            scheme = existing.get(row.amfi_code)
            if scheme is None:
                scheme = Scheme(
                    id=uuid.uuid4(),
                    amfi_code=row.amfi_code,
                    isin=row.isin,
                    name=row.name,
                    amc_name=row.amc_name,
                    sebi_category=row.sebi_category,
                    plan_name_variant=None,
                    isin_reinvest=row.isin_reinvest, base_name=row.base_name,
                    plan_type=plan_type_for(row),
                )
                db.add(scheme)
                existing[row.amfi_code] = scheme
                created_any = True
            result.append(scheme)

        if created_any:
            await commit_off_loop(db)
        return result


    async def get_category_peers(
        self, db: Session, sebi_category: str, plan_type: SchemePlanType | None
    ) -> CategoryPeers:
        """One series per fund: the holding's plan type (Direct vs Direct, Regular vs
        Regular), Growth option. IDCW NAVs drop at each payout, so their NAV returns
        understate the fund; a held IDCW plan is ranked by its fund's Growth series.
        plan_type None (unknown) -> any plan."""
        from app.services.analytics.scheme_master import plan_type_for

        universe = await self.get_category_universe(db, sebi_category)
        if not universe:
            # Includes an AMFI fetch failure, which get_category_universe already turns
            # into []; don't fetch again here and raise instead.
            return CategoryPeers(schemes=[], fund_count=0, representative_of={})
        rows = {r.amfi_code: r for r in await self._get_rows()}

        def fund_base_name(scheme: Scheme) -> str:
            row = rows.get(scheme.amfi_code)
            return (row.base_name if row else None) or scheme.base_name or scheme.name

        def scheme_plan(scheme: Scheme) -> SchemePlanType | None:
            row = rows.get(scheme.amfi_code)
            return scheme.plan_type or (plan_type_for(row) if row else None)

        funds: dict[tuple[str, str], list[Scheme]] = {}
        for scheme in universe:
            base = fund_base_name(scheme)
            funds.setdefault((scheme.amc_name, " ".join(base.lower().split())), []).append(scheme)

        peers: list[Scheme] = []
        representative_of: dict[uuid.UUID, uuid.UUID] = {}
        excluded_funds: list[tuple[str, str]] = []
        excluded_scheme_ids: set[uuid.UUID] = set()
        for (_, base_name), members in funds.items():
            candidates = [s for s in members if plan_type is None or scheme_plan(s) == plan_type]
            if not candidates:
                continue  # the fund has no series of this plan type
            growth = [s for s in candidates if _is_growth_option(s, rows.get(s.amfi_code), base_name)]
            if not growth:
                excluded_funds.append((fund_base_name(members[0]), "no_growth_series"))
                excluded_scheme_ids.update(s.id for s in members)
                continue
            representative = min(growth, key=lambda s: s.amfi_code or "")
            peers.append(representative)
            for s in members:
                representative_of[s.id] = representative.id
        return CategoryPeers(
            schemes=peers, fund_count=len(funds), representative_of=representative_of,
            excluded_funds=excluded_funds, excluded_scheme_ids=excluded_scheme_ids,
        )


scheme_universe_client = SchemeUniverseClient()


async def get_category_universe(db: Session, sebi_category: str) -> list[Scheme]:
    return await scheme_universe_client.get_category_universe(db, sebi_category)


async def get_category_peers(db: Session, sebi_category: str, plan_type: SchemePlanType | None) -> CategoryPeers:
    return await scheme_universe_client.get_category_peers(db, sebi_category, plan_type)


def load_pool(db: Session, category_key: str, plan_type: str | None, *, on: date | None = None) -> list[PoolRow]:
    """Read a category/plan pool and its stored price bounds without session writes."""
    columns = (
        Scheme.id, Scheme.amfi_code, Scheme.family_key, Scheme.plan_type,
        Scheme.option_kind, Scheme.name,
    )
    price_join = NavHistory.scheme_id == Scheme.id
    if on is not None:
        price_join = price_join & (NavHistory.date <= on)
    statement = (
        select(*columns, func.min(NavHistory.date), func.max(NavHistory.date))
        .outerjoin(NavHistory, price_join)
        .where(Scheme.sebi_category == category_key, Scheme.plan_type == plan_type)
        .group_by(*columns)
        .order_by(Scheme.id)
    )
    with db.no_autoflush:
        rows = db.execute(statement).all()
    return [
        PoolRow(
            scheme_id=scheme_id, amfi_code=amfi_code, fund_key=family_key or str(scheme_id),
            plan_type=plan.value if plan is not None else "unknown", option_kind=option_kind or "other", nav_date=last,
            history_days=(last - first).days if first is not None and last is not None else 0,
            # Match Explore search's Institutional/Retail class exclusion.
            is_legacy_class=any(word in name.lower() for word in ("institutional", "retail")),
        )
        for scheme_id, amfi_code, family_key, plan, option_kind, name, first, last in rows
    ]
