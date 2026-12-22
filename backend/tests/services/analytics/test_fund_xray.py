import ast
import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import uuid

import pytest

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
from app.services.analytics import fund_xray
from app.services.analytics.fund_xray import (
    XrayScheme, is_equity_oriented, pick_top_three, schemes_in_scope,
)


def XS(name, category, value, *, scheme_id=None, equity="90"):
    return XrayScheme(scheme_id or uuid.uuid4(), name, "Example Mutual Fund", category,
                      Decimal(equity) if equity is not None else None, Decimal(value))


def funds():
    return [XS("Alpha Flexi Cap", "Equity Scheme - Flexi Cap Fund", "1125000"),
            XS("Beacon Large Cap", "Equity Scheme - Large Cap Fund", "860000"),
            XS("Delta Short Duration", "Debt Scheme - Short Duration Fund", "610000"),
            XS("Crest Mid Cap", "Equity Scheme - Mid Cap Fund", "540000"),
            XS("Echo ELSS Tax Saver", "Equity Scheme - ELSS", "410000")]


def test_top3_skips_debt_and_names_the_larger_skipped_debt_fund():
    schemes = funds()
    result = pick_top_three(schemes)
    assert [s.name for s in result.funds] == ["Alpha Flexi Cap", "Beacon Large Cap", "Crest Mid Cap"]
    assert result.skipped_debt == schemes[2]
    assert result.scope_total == Decimal("3545000") and result.scope_schemes == 5


@pytest.mark.parametrize("extra", [[], [
    ("Arbitrage", "Hybrid Scheme - Arbitrage Fund", "9000000", "90"),
    ("Savings", "Hybrid Scheme - Equity Savings", "8000000", "64"),
], [("Debt", "Debt Scheme - Liquid Fund", "9000000", "0")]])
def test_xray_top3_identical_before_and_after_classifier(extra):
    schemes = [XS(name, "Equity Scheme - Flexi Cap Fund", value)
               for name, value in [("Alpha", "300"), ("Beacon", "200"), ("Crest", "100")]]
    schemes.extend(XS(name, category, value, equity=equity) for name, category, value, equity in extra)
    result = pick_top_three(schemes)
    assert [scheme.name for scheme in result.funds] == ["Alpha", "Beacon", "Crest"]
    assert result.scope_schemes == 3 + len(extra)
    assert result.scope_total == sum((scheme.value for scheme in schemes), Decimal("0"))


def test_is_equity_oriented_unchanged_for_every_amfi_heading(monkeypatch):
    import csv
    from app.services import fund_classification
    from app.services.analytics.equity_universe import EQUITY_CATEGORIES

    def forbidden(*args, **kwargs):
        raise AssertionError("X-Ray must not consult the classifier")

    monkeypatch.setattr(fund_classification, "classify_fund", forbidden)
    fixture = Path(__file__).resolve().parents[2] / "fixtures/classification/amfi_rows_2026-11-28.tsv"
    with fixture.open(encoding="utf-8", newline="") as stream:
        headings = {record["heading"] for record in csv.DictReader(stream, delimiter="\t")}
    allowlist = {category.casefold() for category in EQUITY_CATEGORIES}
    for heading in headings:
        category = " ".join(heading.split()).casefold()
        excluded = any(word in category for word in (
            "debt", "arbitrage", "liquid", "overnight", "low duration", "gilt",
            "money market", "income", "conservative hybrid", "gold", "silver", "overseas", "international",
        ))
        data_decided = any(word in category for word in (
            "index", "etf", "hybrid", "multi asset", "balanced advantage", "equity savings", "children",
        ))
        for equity in (None, "64.999", "65", "90"):
            expected = equity is not None and not excluded and (
                category in allowlist or data_decided and Decimal(equity) >= Decimal("65"))
            assert is_equity_oriented(XS("Example", heading, "100", equity=equity)) is expected


@pytest.mark.parametrize("value", ["300000", "540000"])
def test_no_skipped_line_when_the_debt_fund_is_smaller_than_the_third_pick(value):
    schemes = funds()
    schemes[2] = XS("Delta Short Duration", "Debt Scheme - Short Duration Fund", value)
    assert pick_top_three(schemes).skipped_debt is None


def test_gold_and_overseas_are_skipped_silently():
    schemes = [funds()[0], XS("Gold", "Other Scheme - Gold ETF", "9000000"),
               XS("Overseas", "Equity Scheme - International Fund", "8000000"),
               XS("Hybrid", "Hybrid Scheme - Multi Asset Allocation", "7000000", equity="40")]
    result = pick_top_three(schemes)
    assert result.funds == (schemes[0],) and result.skipped_debt is None
    assert result.scope_total == Decimal("25125000") and result.scope_schemes == 4


@pytest.mark.parametrize("category,equity,expected", [
    ("Equity Scheme - Arbitrage Fund", "90", False),
    ("Equity Scheme - Flexi Cap Fund", None, False),
    ("Equity Scheme - Flexi Cap Fund", "60", True),
    ("Hybrid Scheme - Equity Savings", "64.999", False),
    ("Hybrid Scheme - Equity Savings", "65", True),
])
def test_arbitrage_is_not_equity_oriented_today(category, equity, expected):
    assert is_equity_oriented(XS("Example", category, "100", equity=equity)) is expected


def test_zero_and_unvalued_funds_never_take_a_place():
    schemes = [XS("Zero", "Equity", "0"), XS("Negative", "Equity", "-100"),
               XS("No disclosure", "Equity", "200", equity=None), XS("Alpha", "Equity", "100")]
    result = pick_top_three(schemes)
    assert result.funds == (schemes[-1],)
    assert result.scope_total == Decimal("300") and result.scope_schemes == 2


def test_fewer_than_three_equity_funds_returns_what_there_is():
    schemes = funds()[:2]
    tiny_debt = XS("Debt", "Debt Scheme - Short Duration Fund", "1")
    result = pick_top_three([*schemes, tiny_debt])
    assert result.funds == tuple(schemes) and result.skipped_debt == tiny_debt
    empty = pick_top_three([])
    assert empty.funds == () and empty.skipped_debt is None
    assert empty.scope_total == Decimal("0") and empty.scope_schemes == 0


def test_ties_break_by_name_then_id():
    schemes = [XS(name, "Equity", "100", scheme_id=uuid.UUID(int=i))
               for name, i in [("Beta", 4), ("Alpha", 3), ("Alpha", 1), ("Alpha", 2)]]
    assert [s.scheme_id.int for s in pick_top_three(schemes).funds] == [1, 2, 3]


def test_is_equity_oriented_is_the_only_category_reader():
    tree = ast.parse(Path(fund_xray.__file__).read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name in (
            "is_equity_oriented", "XrayScheme", "schemes_in_scope",
        ):
            continue
        assert not any((isinstance(child, ast.Attribute) and child.attr == "sebi_category")
                       or (isinstance(child, ast.Name) and child.id == "sebi_category")
                       for child in ast.walk(node))
    schemes = funds()
    original = fund_xray.is_equity_oriented
    try:
        fund_xray.is_equity_oriented = lambda scheme: scheme == schemes[2]
        assert pick_top_three(schemes).funds == (schemes[2],)
    finally:
        fund_xray.is_equity_oriented = original


def test_member_scope_uses_that_members_top3(db_session, monkeypatch):
    priya, asha = uuid.uuid4(), uuid.uuid4()
    schemes = []
    for name in ("Alpha", "Beacon", "Crest", "Delta", "Echo", "Unvalued"):
        scheme = Scheme(id=uuid.uuid4(), name=name, base_name=name,
                        amc_name="Example Mutual Fund", sebi_category="Equity Scheme - Flexi Cap Fund")
        db_session.add(scheme)
        db_session.flush()
        batch = DisclosureBatch(id=uuid.uuid4(), scheme_id=scheme.id, amc_name=scheme.amc_name,
                                as_of_date=date(2026, 10, 31), status=DisclosureBatchStatus.WRITTEN)
        db_session.add(batch)
        db_session.flush()
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="Example Stock", isin="INE002A01018",
                                     asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal("90"),
                                     market_value=Decimal("1")))
        schemes.append(scheme)
    db_session.flush()

    def row(member, scheme, value):
        return SimpleNamespace(household_member_id=str(member), scheme_id=str(scheme.id),
                               scheme_name=scheme.name, amc_name=scheme.amc_name,
                               sebi_category=scheme.sebi_category, current_value=value)

    rows = [row(priya, schemes[0], "100"), row(priya, schemes[0], "400"),
            row(priya, schemes[1], "300"), row(priya, schemes[2], "200"),
            row(priya, schemes[3], "0"), row(priya, schemes[5], None),
            row(priya, schemes[5], "9000"), row(asha, schemes[3], "1000"), row(asha, schemes[4], "2000")]

    async def scoped_holdings(db, household_member_ids, **kwargs):
        assert db is db_session
        return [r for r in rows if uuid.UUID(r.household_member_id) in household_member_ids]

    compute = AsyncMock(side_effect=scoped_holdings)
    monkeypatch.setattr(fund_xray, "compute_holdings", compute)
    selected = asyncio.run(schemes_in_scope(db_session, [priya]))
    result = pick_top_three(selected)
    assert [s.name for s in result.funds] == ["Alpha", "Beacon", "Crest"]
    assert result.scope_total == Decimal("1000") and result.scope_schemes == 3
    assert result.funds[0].value == Decimal("500")
    assert result.funds[0].net_domestic_equity_pct == Decimal("90")
    assert all(s.scheme_id != schemes[5].id for s in selected)
    compute.assert_awaited_once_with(db_session, [priya], allow_stale_today=True, stored_only=True)
    family = pick_top_three(asyncio.run(schemes_in_scope(db_session, [priya, asha])))
    assert [s.name for s in family.funds] == ["Echo", "Delta", "Alpha"]
    assert family.scope_total == Decimal("4000") and family.scope_schemes == 5


def test_fund_xray_reads_no_import_tables():
    source = Path(fund_xray.__file__).read_text(encoding="utf-8")
    assert all(word not in source for word in ("imports", "CasImport", "source_cas_type", "folio_facts"))


NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)
AS_OF = date(2026, 10, 31)


@pytest.fixture
def assembly(monkeypatch):
    schemes = [XS("Alpha", "Equity", "400000"), XS("Beacon", "Equity", "300000"),
               XS("Crest", "Equity", "200000"), XS("Delta", "Debt Scheme - Short Duration Fund", "100000")]
    batches, holdings, settings, master = {}, {}, {}, {}

    def batch(index, weights, as_of=AS_OF, status=DisclosureBatchStatus.WRITTEN):
        scheme = schemes[index]
        b = DisclosureBatch(id=uuid.uuid4(), scheme_id=scheme.scheme_id, amc_name=scheme.amc_name,
                            as_of_date=as_of, status=status, written_at=NOW)
        batches.setdefault(scheme.scheme_id, []).append(b)
        holdings[b.id] = [SchemeHolding(batch_id=b.id, isin=isin, instrument_name=name,
                          sector_raw=sector, asset_type=AssetType.EQUITY_DOMESTIC,
                          pct_to_nav=Decimal(weight), market_value=Decimal("1"))
                         for isin, name, weight, sector in weights]
        return b

    old = [("INE001A01010", "Infosys", "6.2", "IT"), ("INE002A01010", "Asian Paints", "1.3", "Consumer"),
           ("INE003A01010", "Larsen & Toubro", "2.1", "Industrials"), ("INE004A01010", "ICICI Bank", "5.6", "Banks")]
    new = [("INE005A01010", "Bharti Airtel", "1.8", "Telecom"), ("INE003A01010", "Larsen & Toubro", "3.5", "Industrials"),
           ("INE006A01010", "Trent", "1.2", "Consumer"), ("INE001A01010", "Infosys", "5.1", "IT"),
           ("INE004A01010", "ICICI Bank", "5.9", "Banks")]
    batch(0, old, date(2026, 9, 30))
    batch(0, new)
    for index in (1, 2):
        lines = [("INE001A01010", "Infosys", "4.0", "IT")] if index == 1 else []
        batch(index, lines, date(2026, 9, 30))
        batch(index, lines)

    monkeypatch.setattr(fund_xray, "get_setting", lambda db, key, default, **kwargs: settings.get(key, default), raising=False)

    def build(name=None):
        thresholds, actions = fund_xray._read_settings(object(), NOW.date())
        stored = {s.scheme_id: sorted((b for b in batches.get(s.scheme_id, [])
                  if b.status == DisclosureBatchStatus.WRITTEN), key=lambda b: b.as_of_date, reverse=True)[:5]
                  for s in schemes}
        return fund_xray._assemble_response(schemes, stored, holdings, master, thresholds, actions,
                                           member_ids=[uuid.UUID(int=1)], member_name=name, now=NOW)

    return SimpleNamespace(build=build, schemes=schemes, batches=batches, holdings=holdings,
                           settings=settings, master=master, batch=batch)


def test_scope_uses_stored_prices_only(monkeypatch):
    compute = AsyncMock(return_value=[])
    monkeypatch.setattr(fund_xray, "compute_holdings", compute)
    db, member = object(), uuid.uuid4()
    assert asyncio.run(schemes_in_scope(db, [member])) == []
    compute.assert_awaited_once_with(db, [member], allow_stale_today=True, stored_only=True)


def test_two_newest_written_batches_regardless_of_dates(db_session):
    scheme = Scheme(id=uuid.uuid4(), name="Alpha", base_name="Alpha", amc_name="Example Mutual Fund", sebi_category="Equity")
    db_session.add(scheme)
    db_session.flush()
    for day, status in [(date(2026, 8, 31), DisclosureBatchStatus.WRITTEN),
                        (date(2026, 9, 30), DisclosureBatchStatus.WRITTEN),
                        (date(2026, 10, 15), DisclosureBatchStatus.WRITTEN),
                        (AS_OF, DisclosureBatchStatus.WRITTEN), (date(2026, 11, 15), DisclosureBatchStatus.PENDING)]:
        db_session.add(DisclosureBatch(scheme_id=scheme.id, amc_name=scheme.amc_name, as_of_date=day, status=status))
    db_session.flush()
    assert [b.as_of_date for b in fund_xray.load_batches(db_session, scheme.id)][:2] == [AS_OF, date(2026, 10, 15)]


def test_assembly_reads_stored_batches_without_writes_or_fetches(db_session, monkeypatch):
    from sqlalchemy import event
    from app.services.dashboard import nav as nav_module

    scheme = Scheme(id=uuid.uuid4(), name="Alpha", base_name="Alpha", amc_name="Example Mutual Fund", sebi_category="Equity")
    db_session.add(scheme)
    db_session.flush()
    for day, weight in [(date(2026, 9, 30), "90"), (AS_OF, "92")]:
        batch = DisclosureBatch(scheme_id=scheme.id, amc_name=scheme.amc_name, as_of_date=day,
                                status=DisclosureBatchStatus.WRITTEN, written_at=NOW)
        db_session.add(batch)
        db_session.flush()
        db_session.add(SchemeHolding(batch_id=batch.id, instrument_name="Stock", isin="INE002A01018",
            sector_raw="IT", asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal(weight), market_value=Decimal("1")))
    db_session.flush()
    row = SimpleNamespace(scheme_id=str(scheme.id), scheme_name=scheme.name, amc_name=scheme.amc_name,
                          sebi_category=scheme.sebi_category, current_value="1000")
    compute = AsyncMock(return_value=[row])
    monkeypatch.setattr(fund_xray, "compute_holdings", compute)
    monkeypatch.setattr(fund_xray, "get_setting", lambda db, key, default, **kwargs: default)
    fetched = AsyncMock(side_effect=AssertionError("No live prices during X-Ray"))
    monkeypatch.setattr(nav_module, "_fetch_nav_history", fetched)
    writes = []

    def listener(_conn, _cursor, statement, _params, _context, _many):
        if statement.lstrip().split()[0].upper() not in ("SELECT", "PRAGMA"):
            writes.append(statement)

    event.listen(db_session.bind, "before_cursor_execute", listener)
    try:
        result = asyncio.run(fund_xray.build_fund_xray(db_session, member_ids=[uuid.UUID(int=1)], member_name="Priya", now=NOW))
        assert result.funds[0].rows[0].delta == Decimal("2")
        assert result.thresholds.model_dump(mode="json")["change_pct"] == "0.25"
        assert writes == []
        fetched.assert_not_awaited()
        compute.assert_awaited_once_with(db_session, [uuid.UUID(int=1)], allow_stale_today=True, stored_only=True)
    finally:
        event.remove(db_session.bind, "before_cursor_execute", listener)


def test_states_one_month_and_holdings_not_available(assembly):
    assembly.batches[assembly.schemes[1].scheme_id] = assembly.batches[assembly.schemes[1].scheme_id][-1:]
    assembly.batches[assembly.schemes[2].scheme_id] = []
    result = assembly.build()
    assert [f.state for f in result.funds] == ["ready", "one_month", "holdings_not_available"]
    assert result.funds[1].next_month_label == date(2026, 12, 1)
    assert assembly.schemes[2].amc_name in result.funds[2].reason
    assert result.funds[0].published_on == NOW.date()


def test_no_changes_state_and_small_moves(assembly):
    assembly.batches[assembly.schemes[0].scheme_id] = []
    lines = [(f"IN{i:09d}0", f"Stock {i:02d}", "1", "IT") for i in range(32)]
    assembly.batch(0, lines, date(2026, 9, 30))
    assembly.batch(0, [(i, n, "1.2", s) for i, n, _, s in lines])
    fund = assembly.build().funds[0]
    assert fund.state == "no_changes" and fund.summary.same_count == 32
    assert fund.rows == [] and len(fund.summary.small_moves) == 3


def test_hero_counts_equal_sum_of_fund_counts(assembly):
    result = assembly.build()
    assert result.hero.changes_total == sum(f.counts.new + f.counts.exited + f.counts.moved for f in result.funds) == 6
    assert result.hero.funds_ready == 3


def test_exposure_known_answer(assembly):
    result = assembly.build()
    rows = {r.name: r for r in result.exposure.rows}
    bharti = rows["Bharti Airtel"]
    assert (bharti.before, bharti.after, bharti.delta) == (Decimal("0"), Decimal("0.72"), Decimal("0.72"))
    assert rows["Larsen & Toubro"].delta == Decimal("0.56")
    assert (rows["Infosys"].before, rows["Infosys"].after, rows["Infosys"].delta) == (Decimal("3.68"), Decimal("3.24"), Decimal("-0.44"))
    assert [r.name for r in result.hero.chips] == ["Bharti Airtel", "Larsen & Toubro", "Asian Paints"]
    assert result.exposure.count == 6 and rows["ICICI Bank"].delta == Decimal("0.12")
    assert [(c.fund_name, c.flag) for c in rows["Infosys"].caused_by] == [("Alpha", None)]
    assert result.funds[0].exposure_banner.stock == "Bharti Airtel"


def test_exposure_threshold_boundary_comes_from_the_setting(assembly):
    for weight, expected in [("0.25", 1), ("0.2475", 0)]:
        for b in assembly.batches[assembly.schemes[0].scheme_id]:
            assembly.holdings[b.id] = []
        b = assembly.batches[assembly.schemes[0].scheme_id][-1]
        assembly.holdings[b.id] = [SchemeHolding(isin="INE009A01010", instrument_name="Boundary", sector_raw="IT",
            asset_type=AssetType.EQUITY_DOMESTIC, pct_to_nav=Decimal(weight))]
        assert assembly.build().exposure.count == expected
    assembly.settings["xray.exposure_pct"] = Decimal("0.2")
    assert assembly.build().exposure.count == 0


def test_ranking_uses_values_not_weights_of_funds_outside_the_top_three(assembly):
    assembly.schemes.append(XS("Echo", "Equity", "1"))
    assembly.batch(4, [("INE009A01010", "Outside", "99", "IT")])
    assert "Outside" not in [r.name for r in assembly.build().exposure.rows]


def test_sector_table_four_months_and_missing_months_are_none(assembly):
    fund = assembly.build().funds[0]
    it = next(r for r in fund.sector_table.rows if r.sector == "IT")
    assert it.cells == [None, None, None, Decimal("-1.1")]
    assert len(fund.sector_table.months) == 4
    for month, weight in [(6, "7"), (7, "6.8"), (8, "6.5")]:
        assembly.batch(0, [("INE001A01010", "Infosys", weight, "IT")], date(2026, month, 30 if month == 6 else 31))
    it = next(r for r in assembly.build().funds[0].sector_table.rows if r.sector == "IT")
    assert it.cells == [Decimal("-0.2"), Decimal("-0.3"), Decimal("-0.3"), Decimal("-1.1")]


def test_sector_highlight_uses_the_sector_setting(assembly):
    assembly.batch(0, [("INE007A01010", "New Sector", "2.1", "New"),
                       ("INE008A01010", "Other Sector", "1.9", "Other")], date(2026, 11, 30))
    rows = {r.sector: r for r in assembly.build().funds[0].sector_table.rows}
    assert rows["New"].highlighted[-1] and not rows["Other"].highlighted[-1]
    assembly.settings["xray.highlight_sector_pct"] = Decimal("1.5")
    assert next(r for r in assembly.build().funds[0].sector_table.rows if r.sector == "Other").highlighted[-1]


def test_member_view_names_and_scope(assembly):
    result = assembly.build("Priya")
    assert (result.scope, result.member_id, result.member_name) == ("member", uuid.UUID(int=1), "Priya")
    assert result.funds[0].share_pct == Decimal("40")


def test_by_fund_summary(assembly):
    assembly.schemes.append(XS("Echo", "Equity", "1"))
    b = assembly.batch(3, [("INE009A01010", "Bond", "10", "Debt")])
    assembly.holdings[b.id][0].asset_type = AssetType.DEBT
    rows = {r.name: r for r in assembly.build().by_fund}
    assert rows["Alpha"].this_month == "changes:6"
    assert rows["Delta"].this_month == "debt_fund" and rows["Delta"].top_three[0].name == "Bond"
    assert rows["Echo"].this_month == "not_in_top3"


def test_skipped_debt_line_data(assembly):
    assembly.schemes[3] = XS("Delta Short Duration", "Debt Scheme - Short Duration Fund", "250000")
    result = assembly.build()
    assert result.skipped_debt.name == "Delta Short Duration" and result.skipped_debt.rank == 3


def test_thresholds_are_read_through_get_setting_only(assembly):
    assembly.settings.update({"xray.change_pct": Decimal("0.5"), "xray.highlight_pct": Decimal("3"),
                              "xray.highlight_sector_pct": Decimal("4"), "xray.exposure_pct": Decimal("0.2")})
    result = assembly.build()
    assert result.thresholds.model_dump(mode="json") == {"change_pct": "0.5", "highlight_pct": "3",
        "highlight_sector_pct": "4", "exposure_pct": "0.2"}
    assert result.funds[0].counts.moved == 2 and not any(r.highlighted for r in result.funds[0].rows)


def test_response_has_no_floats_and_no_account_identifiers(assembly):
    def walk(value):
        assert not isinstance(value, float)
        if isinstance(value, dict):
            assert not ({"pan", "email", "phone"} & value.keys())
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(assembly.build().model_dump())


def test_empty_scope_keeps_settings_thresholds(assembly):
    assembly.schemes.clear()
    result = assembly.build()
    assert result.funds == [] and result.by_fund == [] and result.hero.changes_total == 0
    assert result.data_as_of is None and result.pair is None
    assert result.thresholds.exposure_pct == Decimal("0.1")


def test_master_canonical_name_does_not_erase_a_disclosed_rename(assembly):
    from app.services.analytics.disclosure_diff import MasterEntry

    assembly.batches[assembly.schemes[0].scheme_id] = []
    assembly.batch(0, [("INE009A01010", "Zenith Foods", "1.1", "IT")], date(2026, 9, 30))
    assembly.batch(0, [("INE009A01010", "Zenith Brands", "1.1", "IT")])
    assembly.master["INE009A01010"] = MasterEntry("Zenith Brands", "IT")
    fund = assembly.build().funds[0]
    assert len(fund.rows) == 1 and fund.rows[0].kind == "renamed"
    assert fund.rows[0].was_name == "Zenith Foods" and fund.counts.moved == 0


def test_banner_direction_matches_combined_exposure(assembly):
    for index, before, after in [(0, "1", "3"), (1, "5", "1")]:
        assembly.batches[assembly.schemes[index].scheme_id] = []
        assembly.batch(index, [("INE009A01010", "Shared Stock", before, "IT")], date(2026, 9, 30))
        assembly.batch(index, [("INE009A01010", "Shared Stock", after, "IT")])
    banner = assembly.build().funds[0].exposure_banner
    assert (banner.before, banner.after, banner.direction) == (Decimal("1.9"), Decimal("1.5"), "fell")


def test_a_by_hand_house_with_other_funds_stored_is_not_called_unreadable():
    house = next(name for name, entry in fund_xray.AMC_DISCLOSURE_RESOLVERS.items()
                 if entry.kind == fund_xray.DisclosureResolverKind.MANUAL)
    assert "does not publish" in fund_xray._unavailable_reason(house)
    assert fund_xray._unavailable_reason(house, {house}) == f"No stored holdings are available from {house} yet."
