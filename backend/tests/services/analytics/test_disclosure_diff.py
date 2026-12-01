from datetime import date
from decimal import Decimal

from app.models.enums import AssetType
from app.services.analytics.disclosure_diff import (
    ChangeKind, CorporateAction, MasterEntry, RawLine, StockLine, Thresholds,
    biggest_moves, clean_isin, collapse_lines, diff_funds, display_name,
    sector_deltas, sector_trends, sector_weights,
)


T = Thresholds(Decimal("0.25"), Decimal("1"), Decimal("2"))


def L(isin, name, w, sector="IT"):
    return StockLine(isin, isin, name, sector, Decimal(w))


def alpha():
    previous = {i: L(i, n, w) for i, n, w in [
        ("INE001A01010", "Infosys", "6.2"), ("INE002A01010", "Asian Paints", "1.3"),
        ("INE003A01010", "Larsen & Toubro", "2.1"), ("INE004A01010", "ICICI Bank", "5.6"),
    ]}
    current = {i: L(i, n, w) for i, n, w in [
        ("INE005A01010", "Bharti Airtel", "1.8"), ("INE003A01010", "Larsen & Toubro", "3.5"),
        ("INE006A01010", "Trent", "1.2"), ("INE001A01010", "Infosys", "5.1"),
        ("INE004A01010", "ICICI Bank", "5.9"),
    ]}
    return diff_funds(previous, current, T)


def test_alpha_known_answer():
    d = alpha()
    assert (d.new_count, d.exited_count, d.moved_count) == (2, 1, 3)
    assert [r.name for r in d.rows if r.highlighted] == [
        "Bharti Airtel", "Larsen & Toubro", "Asian Paints", "Trent", "Infosys",
    ]
    assert [r.name for r in d.rows if not r.highlighted] == ["ICICI Bank"]
    assert d.biggest_increase.name == "Larsen & Toubro"
    assert d.biggest_increase.delta == Decimal("1.4")
    assert d.unchanged_count == 0 and d.total_holdings == 5
    exited = next(r for r in d.rows if r.kind == ChangeKind.EXITED)
    assert exited.previous == Decimal("1.3") and exited.current is None


def test_exactly_at_threshold_is_included():
    moves = {"A": "0.25", "B": "0.249", "C": "1.00", "D": "0.999",
             "E": "-0.25", "F": "-0.249", "G": "-1.00", "H": "-0.999"}
    previous = {k: L(k, k, "2") for k in moves}
    current = {k: L(k, k, Decimal("2") + Decimal(w)) for k, w in moves.items()}
    d = diff_funds(previous, current, T)
    assert {r.key for r in d.rows} == {"A", "C", "D", "E", "G", "H"}
    assert {r.key for r in d.rows if r.highlighted} == {"C", "G"}
    assert d.moved_count == 6 and d.unchanged_count == 2
    assert diff_funds(previous, current, Thresholds(Decimal("2"), Decimal("3"), Decimal("4"))).rows == ()


def test_new_stock_below_change_threshold_is_still_new():
    d = diff_funds({"B": L("B", "Beta", "0.1")}, {"A": L("A", "Alpha", "0.1")}, T)
    assert (d.new_count, d.exited_count) == (1, 1)
    assert all(not r.highlighted for r in d.rows)
    row = next(r for r in d.rows if r.kind == ChangeKind.NEW)
    assert row.previous is None and row.current == row.delta == Decimal("0.1")


def test_repeated_lines_are_summed():
    lines = [RawLine(i, "Alpha Ltd", "IT", a, Decimal(w)) for i, a, w in [
        (" ine002a01018 ", AssetType.EQUITY_DOMESTIC, "1.0"),
        ("INE002A01018", AssetType.EQUITY_INTERNATIONAL, "0.5"),
    ]]
    result = collapse_lines(iter(lines), {})
    assert result == {"INE002A01018": L("INE002A01018", "Alpha", "1.5")}


def test_non_equity_lines_are_dropped():
    types = [AssetType.DEBT, AssetType.CASH_EQUIVALENT, AssetType.DERIVATIVE,
             AssetType.GOLD_SILVER, AssetType.REIT_INVIT, AssetType.OTHER]
    assert collapse_lines([RawLine(None, "Alpha", None, a, Decimal("1")) for a in types], {}) == {}


def test_clean_isin():
    assert clean_isin(" ine002a01018 ") == "INE002A01018"
    for raw in ("NA", "", None, "INE002A0101", "1NE002A01018", "INE002A0101A"):
        assert clean_isin(raw) is None


def test_display_name():
    for raw, expected in [("Larsen & Toubro Ltd.", "Larsen & Toubro"),
                          (" Bharti  Airtel Limited ", "Bharti Airtel"),
                          ("Alpha lTd", "Alpha"), ("Limited Edition", "Limited Edition")]:
        assert display_name(raw) == expected


def test_missing_isin_falls_back_to_name_key_and_sector_to_unclassified():
    result = collapse_lines([RawLine("NA", " Alpha  Ltd. ", None, AssetType.EQUITY_DOMESTIC, Decimal("1"))], {})
    assert result == {"name:alpha": StockLine("name:alpha", None, "Alpha", "Unclassified", Decimal("1"))}


def test_master_name_and_sector_win_over_the_files():
    raw = RawLine("INE002A01018", "Old Name Ltd.", "IT", AssetType.EQUITY_DOMESTIC, Decimal("1"))
    result = collapse_lines([raw], {raw.isin: MasterEntry("Alpha Limited", "Healthcare")})
    assert result[raw.isin] == L(raw.isin, "Alpha", "1", "Healthcare")
    assert collapse_lines([raw], {raw.isin: MasterEntry("Alpha", None)})[raw.isin].sector == "IT"


def test_case_only_name_change_preserves_real_increase():
    d = diff_funds({"INE002A01018": L("INE002A01018", "HDFC BANK", "5")},
                   {"INE002A01018": L("INE002A01018", "HDFC Bank", "7")}, T)
    assert len(d.rows) == 1
    assert d.rows[0].kind == ChangeKind.INCREASED
    assert d.rows[0].delta == Decimal("2")
    assert d.moved_count == 1
    assert not any(row.kind == ChangeKind.RENAMED for row in d.rows)


def test_rename_same_isin_is_one_renamed_row():
    d = diff_funds({"A": L("A", "Zenith Foods Ltd.", "1.1")},
                   {"A": L("A", "Zenith Brands Limited", "1.1")}, T)
    assert len(d.rows) == 1 and d.rows[0].kind == ChangeKind.RENAMED
    assert d.rows[0].name == "Zenith Brands" and d.rows[0].was_name == "Zenith Foods"
    assert (d.new_count, d.exited_count, d.moved_count, d.unchanged_count) == (0, 0, 0, 0)
    assert diff_funds({"A": L("A", "Alpha Ltd.", "1")}, {"A": L("A", "Alpha", "1")}, T).rows == ()


def demerger_inputs():
    return ({"A": L("A", "Orion", "2.0")},
            {"B": L("B", "Orion Consumer", "1.3"), "C": L("C", "Orion Engineering", "0.7")})


def test_demerger_is_linked_not_counted():
    previous, current = demerger_inputs()
    action = CorporateAction("demerger", "A", ("B", "C"), date(2026, 10, 1))
    d = diff_funds(previous, current, T, [action])
    assert len(d.rows) == 3 and all(r.kind == ChangeKind.DEMERGER for r in d.rows)
    assert all((r.demerger_from, r.demerger_to, r.effective) == ("A", ("B", "C"), action.effective) for r in d.rows)
    assert (d.new_count, d.exited_count, d.moved_count) == (0, 0, 0)
    assert biggest_moves(d.rows) == ()
    assert diff_funds(previous, current, T, [CorporateAction("demerger", "A", ("B", "D"), action.effective)]).new_count == 2


def test_without_the_action_a_demerger_reads_as_exit_plus_new():
    d = diff_funds(*demerger_inputs(), T)
    assert (d.new_count, d.exited_count) == (2, 1)


def test_small_moves_are_the_three_largest_unchanged():
    moves = {"HDFC Bank": "0.2", "Reliance": "-0.2", "TCS": "0.1", "Alpha": "0.0"}
    previous = {k: L(k, k, "2") for k in moves}
    current = {k: L(k, k, Decimal("2") + Decimal(w)) for k, w in moves.items()}
    d = diff_funds(previous, current, T)
    assert d.rows == () and d.unchanged_count == 4 and d.biggest_increase is None
    assert [(r.name, r.delta) for r in d.small_moves] == [(k, Decimal(moves[k])) for k in ("HDFC Bank", "Reliance", "TCS")]


def test_biggest_moves_order_and_limit():
    rows = alpha().rows
    assert [r.name for r in biggest_moves(rows)] == ["Bharti Airtel", "Larsen & Toubro", "Trent", "ICICI Bank", "Infosys", "Asian Paints"]
    assert [r.name for r in biggest_moves(rows, 3)] == ["Bharti Airtel", "Larsen & Toubro", "Asian Paints"]
    renamed = diff_funds({"A": L("A", "Old", "1")}, {"A": L("A", "New", "5")}, T)
    assert biggest_moves(renamed.rows) == ()


def test_sector_weights_and_deltas():
    assert sector_weights({"A": L("A", "Alpha", "6.2"), "B": L("B", "Beta", "5.9"), "C": L("C", "Gamma", "2", "Banks")}) == {"IT": Decimal("12.1"), "Banks": Decimal("2")}
    history = [{"IT": Decimal(w)} for w in ("14.5", "13.9", "13.5", "13.2", "12.1")]
    assert sector_deltas(history) == [{"IT": Decimal(w)} for w in ("-0.6", "-0.4", "-0.3", "-1.1")]


def test_sector_deltas_with_two_months_is_one_cell():
    assert sector_deltas([{"IT": Decimal("1")}, {"Banks": Decimal("2")}]) == [{"IT": Decimal("-1"), "Banks": Decimal("2")}]
    assert sector_deltas([]) == [] and sector_deltas([{}]) == []


def test_steady_trend_needs_three_months():
    history = [{"IT": Decimal(w)} for w in ("14.5", "13.9", "13.5", "13.2", "12.1")]
    trend = sector_trends(history, T).steady
    assert (trend.sector, trend.months, trend.direction, trend.from_weight, trend.to_weight) == ("IT", 4, "fell", Decimal("14.5"), Decimal("12.1"))
    assert sector_trends(history[-3:], T).steady is None
    tied = [{"A": Decimal(i), "B": Decimal(i * 2)} for i in range(4)]
    assert sector_trends(tied, T).steady.sector == "B"
    assert sector_trends([{"A": Decimal(w)} for w in ("1", "2", "2", "3", "4")], T).steady is None


def test_newest_sector_needs_the_sector_threshold():
    assert sector_trends([{}, {"Telecom": Decimal("1.8")}], T).newest is None
    for rise in ("2", "2.1"):
        newest = sector_trends([{}, {"Telecom": Decimal(rise)}], T).newest
        assert (newest.sector, newest.from_weight, newest.to_weight, newest.top_stock) == ("Telecom", Decimal("0"), Decimal(rise), None)
    assert sector_trends([], T).newest is None
