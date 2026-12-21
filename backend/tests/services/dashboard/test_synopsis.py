from datetime import date
from decimal import Decimal

from app.models.app_settings import AppSetting
from app.models.enums import PlanType
from app.services.dashboard.schemas import FolioSlice, HoldingRow
from app.services.dashboard.synopsis import (
    build_funds, count_figures, fund_key, largest_fund, member_shares,
    mix_for_band, small_holding_line, small_holdings, top_amcs,
)
from app.services.settings import clear_settings_cache

D = Decimal
AS_OF = date(2026, 11, 25)


def _seam_mix():
    from app.services.analytics.schemas import AssetAllocationClass, AssetAllocationSummary, AssetAllocationVariant
    return AssetAllocationSummary.model_construct(
        as_disclosed=AssetAllocationVariant.model_construct(classes=[
            AssetAllocationClass(key=key, value=D(value), percentage=D(value))
            for key, value in [("equity", "60"), ("debt", "20"), ("gold", "10"), ("others", "10")]
        ]),
        arbitrage_as_cash=AssetAllocationVariant.model_construct(classes=[
            AssetAllocationClass.model_construct(key="arbitrage", value=D("100"), percentage=D("100"))
        ]),
        holdings_as_of=AS_OF,
    )


def test_mix_for_band_unchanged_arbitrage_stays_in_equity():
    mix = mix_for_band(_seam_mix())
    assert [(item.key, item.value, item.pct) for item in mix.items] == [
        ("equity", D("60.00"), D("60.0000")), ("debt", D("20.00"), D("20.0000")),
        ("gold", D("10.00"), D("10.0000")), ("others", D("10.00"), D("10.0000")),
    ]


def test_mix_has_four_slices():
    assert [item.key for item in mix_for_band(_seam_mix()).items] == ["equity", "debt", "gold", "others"]


def row(scheme="s1", value="100", *, member="m1", name=None, amc="Alpha MF", folios=None, no_nav=False, units="10"):
    return HoldingRow(
        scheme_id=scheme, scheme_name=name or scheme, amc_name=amc,
        household_member_id=member, household_member_name=member, plan_type=PlanType.DIRECT,
        units_held=units, average_nav="10", current_nav=None if no_nav else "10",
        current_nav_date=None if no_nav else AS_OF, amount_invested="100",
        current_value=None if no_nav else value, current_profit_total=None,
        realized_gain="0", unrealized_gain=None, today_gain=None, nav_unavailable=no_nav,
        folios=[FolioSlice(folio_id=f, folio_masked="***123", folio_number="123", units=u, invested="0", value=None)
                for f, u in (folios or [(f"{member}-{scheme}", units)])],
    )


def funds_for(rows, isins=None):
    return build_funds(rows, [D(r.current_value or "0") for r in rows], isins or {})


def test_one_scheme_in_three_folios_counts_as_one_fund_and_three_folios():
    rows = [row(folios=[("f1", "1"), ("f2", "1"), ("f3", "1"), ("sold", "0")])]
    c = count_figures(rows, funds_for(rows))
    assert (c.unique_funds.value, c.folio_count.value) == (1, 3)


def test_two_scheme_rows_with_one_isin_count_once_and_null_isins_count_by_scheme():
    rows = [row("s1", "40"), row("s2", "60"), row("s3", "20"), row("s4", "30")]
    funds = funds_for(rows, {"s1": "INF000000001", "s2": "INF000000001", "s3": None})
    assert len(funds) == 3
    assert sorted(f.value for f in funds) == [D("20.00"), D("30.00"), D("100.00")]
    assert fund_key("s3", {"s3": None}) == "scheme:s3"
    assert fund_key("s4", {}) == "scheme:s4"


def test_a_fund_held_by_two_members_is_one_fund_but_both_members_hold_folios():
    rows = [row("s1", member="m1"), row("s1", member="m2")]
    funds = funds_for(rows)
    c = count_figures(rows, funds)
    assert (c.unique_funds.value, c.folio_count.value, c.member_count.value) == (1, 2, 2)
    largest = largest_fund(funds, D("200"), {"m1": "Rahul", "m2": "Priya"})
    assert largest.member_names == ["Rahul", "Priya"]
    assert largest.folio_count == 2


def test_family_money_and_folios_equal_the_sum_of_the_members():
    rows = [row("s1", "10.005", member="m1"), row("s1", "20.005", member="m2"), row("s2", "30.005", member="m2")]
    family = funds_for(rows)
    groups = [[r for r in rows if r.household_member_id == m] for m in ["m1", "m2"]]
    assert sum((f.value for f in family), D(0)) == D("60.03")
    assert sum((f.value for g in groups for f in funds_for(g)), D(0)) == D("60.03")
    assert count_figures(rows, family).folio_count.value == sum(count_figures(g, funds_for(g)).folio_count.value for g in groups)
    assert count_figures(rows, family).unique_funds.value == 2


def test_joint_folio_belongs_to_one_member_and_is_not_counted_twice():
    rows = [row("s1", "40", folios=[("joint", "1")]), row("s2", "60", folios=[("joint", "2")])]
    c = count_figures(rows, funds_for(rows))
    assert (c.folio_count.value, c.member_count.value) == (1, 1)


def test_small_line_exactly_two_percent_is_not_under():
    funds = funds_for([row("exact", "20000"), row("under", "19999"), row("rest", "960001")])
    result = small_holdings(funds, D("1000000"), D("2"))
    assert [(f.scheme_id, f.pct) for f in result.items] == [("under", D("1.9999"))]
    assert result.total_value == D("19999.00") and result.total_pct == D("1.9999")


def test_small_line_comes_from_the_setting_not_code(db_session):
    clear_settings_cache()
    try:
        assert small_holding_line(db_session) == D("2")
        db_session.add(AppSetting(key="overview.small_holding_pct", value="3", effective_from=date(2026, 1, 1), approved_by="test-approver"))
        db_session.flush()
        clear_settings_cache()
        line = small_holding_line(db_session)
        assert isinstance(line, Decimal) and line == D("3")
        result = small_holdings(funds_for([row("small", "25"), row("big", "975")]), D("1000"), line)
        assert [f.scheme_id for f in result.items] == ["small"]
        assert result.line_pct == D("3.0000")
    finally:
        clear_settings_cache()


def test_one_fund_portfolio_has_nothing_under_the_line_and_is_only_fund():
    funds = funds_for([row()])
    assert largest_fund(funds, D("100"), {}).is_only_fund is True
    assert small_holdings(funds, D("100"), D("2")).items == []


def test_all_funds_below_line_is_listed_largest_first_and_totals_add_up():
    result = small_holdings(funds_for([row("a", "1"), row("b", "3"), row("c", "2")]), D("6"), D("60"))
    assert [f.scheme_id for f in result.items] == ["b", "c", "a"]
    assert result.total_value == D("6.00") and result.total_pct == D("100.0000")


def test_weights_are_all_funds_descending_and_smallest_is_the_last():
    result = small_holdings(funds_for([row("a", "1"), row("b", "97"), row("c", "2")]), D("100"), D("2"))
    assert [f.pct for f in result.weights] == [D("97.0000"), D("2.0000"), D("1.0000")]
    assert result.smallest == result.weights[-1]


def test_fund_weights_name_only_current_holders_in_household_order():
    household = {"m3": "Asha", "m2": "Priya", "m1": "Rahul", "m4": "Arjun"}
    rows = [row("shared", "1", member="m1"), row("big", "97", member="m1"),
            row("shared", "1", member="m2"), row("shared", "1", member="m1")]
    funds = build_funds(rows, [D(r.current_value) for r in rows], {}, held_members=household)
    result = small_holdings(funds, D("100"), D("4"))
    assert result.weights[0].member_names == ["Rahul"]
    assert result.weights[1].member_names == ["Priya", "Rahul"]
    assert result.items[0].member_names == ["Priya", "Rahul"]
    assert result.smallest.member_names == ["Priya", "Rahul"]
    assert result.model_dump(mode="json")["items"][0]["member_names"] == ["Priya", "Rahul"]
    assert largest_fund(funds, D("100"), household).member_names == ["Rahul"]
    member_rows = [r for r in rows if r.household_member_id == "m1"]
    scoped = build_funds(member_rows, [D(r.current_value) for r in member_rows], {}, held_members=household)
    assert all(w.member_names == ["Rahul"] for w in small_holdings(scoped, D("99"), D("4")).weights)


def test_no_nav_fund_is_left_out_of_every_count():
    rows = [row("good", "100"), row("missing", no_nav=True, member="m2", amc="Beacon MF"), row("sold", "0", units="0")]
    funds = funds_for(rows)
    c = count_figures(rows, funds)
    assert [f.scheme_id for f in funds] == ["good"]
    assert (c.unique_funds.value, c.folio_count.value, c.fund_house_count.value, c.member_count.value) == (1, 1, 1, 1)
    assert largest_fund(funds, D("100"), {}).pct == D("100.0000")
    assert [a.name for a in top_amcs(funds, D("100"))] == ["Alpha MF"]
    assert small_holdings(funds, D("100"), D("2")).items == []


def test_ties_break_by_name_then_scheme_id():
    rows = [row("s3", "50", name="Zulu"), row("s2", "50", name="Alpha"), row("s1", "50", name="Alpha")]
    assert largest_fund(funds_for(rows), D("150"), {}).scheme_id == "s1"
    isins = {r.scheme_id: "INF000000001" for r in rows}
    grouped = funds_for(rows, isins)
    assert (grouped[0].fund_name, grouped[0].scheme_id) == ("Alpha", "s1")
    assert funds_for(list(reversed(rows)), isins) == grouped
    rows[0].current_value = "51"
    assert funds_for(rows, isins)[0].fund_name == "Zulu"


def test_top_amcs_bar_pct_is_100_for_the_first_and_proportional_after():
    funds = funds_for([row("a", "34", amc="Alpha MF"), row("b", "22", amc="Beacon MF"), row("c", "15", amc="Crest MF")])
    result = top_amcs(funds, D("71"))
    assert [a.bar_pct for a in result] == [D("100.0000"), D("64.7059"), D("44.1176")]
    assert [a.value for a in result] == [D("34.00"), D("22.00"), D("15.00")]


def test_member_shares_sum_to_100_within_rounding_and_mark_the_selected_member():
    shares = member_shares({"m1": ("Rahul", D("1")), "m2": ("Priya", D("1")), "m3": ("Asha", D("1"))}, "m2")
    assert abs(sum((s.pct for s in shares), D(0)) - D(100)) <= D("0.0001")
    assert [s.member_id for s in shares if s.selected] == ["m2"]
    assert all(isinstance(s.value, Decimal) and isinstance(s.pct, Decimal) for s in shares)


def test_every_figure_carries_method_source_and_as_of():
    rows = [row()]
    funds = funds_for(rows)
    figures = count_figures(rows, funds)
    small = small_holdings(funds, D("100"), D("2"))
    outputs = [*figures.__dict__.values(), *top_amcs(funds, D("100")), largest_fund(funds, D("100"), {}), small, *small.weights, *member_shares({"m1": ("Rahul", D("100"))}, None, as_of=AS_OF)]
    for figure in outputs:
        assert figure.method and figure.source == "holdings" and figure.as_of == AS_OF
    assert small.model_dump(mode="json")["weights"][0]["pct"] == "100.0000"


def test_member_with_no_priced_funds_is_not_listed_in_member_shares():
    shares = member_shares({"m1": ("Rahul", D("100")), "empty": ("Arjun", D("0"))}, None)
    assert [s.member_id for s in shares] == ["m1"]
    assert member_shares({}, None) == []


def test_empty_and_zero_value_portfolios_do_not_divide_by_zero():
    assert largest_fund([], D(0), {}) is None
    assert top_amcs([], D(0)) == []
    result = small_holdings([], D(0), D("2"))
    assert result.smallest is None and result.weights == [] and result.total_pct == D("0.0000")
    assert count_figures([], []).unique_funds.value == 0
    assert small_holdings(funds_for([row(value="0")]), D(0), D("2")).items == []


def test_mix_for_band_uses_disclosed_classes_and_folds_real_estate():
    from app.services.analytics.schemas import AssetAllocationClass, AssetAllocationSummary, AssetAllocationVariant
    summary = AssetAllocationSummary.model_construct(
        as_disclosed=AssetAllocationVariant.model_construct(classes=[AssetAllocationClass(key=k, value=D(v), percentage=D(v))
            for k, v in [("equity", "60"), ("debt", "20"), ("gold", "0"), ("real_estate", "5"), ("others", "15")]]),
        holdings_as_of=AS_OF,
    )
    mix = mix_for_band(summary)
    assert [(item.key, item.pct) for item in mix.items] == [("equity", D("60.0000")), ("debt", D("20.0000")), ("others", D("20.0000"))]
    assert mix.source == "disclosures" and mix.as_of == AS_OF and mix.method
