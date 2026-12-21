import ast
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from uuid import UUID

import pytest
from sqlalchemy import event

from app.models.app_settings import AppSetting
from app.models.enums import BenchmarkReturnType, SchemePlanType
from app.models.reference import (BenchmarkIndexHistory, ExploreFundMetrics, NavHistory, Scheme,
    SchemeFacts, SchemeFundManager, SchemeHoldingHistory, SchemeTer)
from tests.services.explore.test_risk_section import fund as risk_fund, NOW, SID, UID, CATEGORY
from app.services.explore import report_card as module
from app.services.explore.pool_monthly import month_grid


@pytest.fixture
def fund(risk_fund):
    db = risk_fund
    db.query(NavHistory).delete()
    db.query(BenchmarkIndexHistory).filter_by(index_name="nifty_500").delete()
    grid = month_grid(date(2026, 11, 30), 73)
    recipes = [("0.03", "-0.005", 0), ("0.025", "-0.008", 1), ("0.02", "-0.01", 2),
               ("0.015", "-0.012", 1), ("0.01", "-0.015", 3), ("0.035", "-0.004", 1)]
    for j in range(7):
        sid = UUID(int=101+j)
        row = db.get(ExploreFundMetrics, sid)
        if j < 6:
            row.ret_3y = Decimal(["25", "22", "18", "15", "12", "28"][j])
            row.ter = Decimal(["0.63", "0.70", "0.55", "0.90", "1.10", "0.60"][j])
        if j == 0:
            row.longest_tenure_years, row.manager_count = Decimal("7.6"), 1
        up, dn, s = recipes[j if j < 6 else 1]
        price = Decimal(100)
        for i, day in enumerate(grid):
            if i:
                rate = Decimal(up if i % 2 else dn) + Decimal((i*7) % 5-2)/Decimal(1000)*s
                price = (price*(1+rate)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
            if j < 6 or i >= 43:
                db.add(NavHistory(scheme_id=sid, date=day, nav=price))
    price = Decimal(1000)
    for i, day in enumerate(grid):
        if i:
            price = (price*(1+Decimal("0.02" if i % 2 else "-0.01"))).quantize(
                Decimal("0.000001"), rounding=ROUND_HALF_UP)
        db.add(BenchmarkIndexHistory(index_name="nifty_500", return_type=BenchmarkReturnType.TRI,
                                    date=day, value=price))
    db.flush()
    return db


def card(db, sid=SID):
    return module.report_card(db, sid, now=NOW).model_dump(mode="json")


def tags(db, sid=SID):
    return {x["key"]: x for x in card(db, sid)["tags"]}


def changed(db, month=None, sid=SID):
    return module.what_changed(db, sid, month, now=NOW).model_dump(mode="json")


@pytest.fixture
def history(fund):
    for month, stocks in [(9, [(1,"IT","2"),(2,"IT","1"),(3,"Banking","4"),(4,"Auto","3"),(5,"Banking","2")]),
                          (10, [(3,"Banking","4.5"),(4,"Auto","3"),(5,"Banking","2"),
                                (6,"Banking","2"),(7,"Auto","1.5"),(8,"IT","0.5")])]:
        for i, sector, weight in stocks:
            fund.add(SchemeHoldingHistory(scheme_id=SID, month=date(2026,month,1), isin=f"INE0EX0000{i:02d}",
                     name=f"Stock{i}", sector=sector, weight_pct=Decimal(weight), market_value=Decimal(0)))
        fund.add(SchemeFundManager(scheme_id=SID, reference_period=date(2026,month,1),
                                  manager_name="Sample Manager", match_method="EXACT"))
        fund.add(SchemeTer(scheme_id=SID, reference_period=date(2026,month,1),
                          ter_value=Decimal("0.63" if month==9 else "0.65")))
    fund.flush()
    return fund


def test_tags_from_percentile_bands(fund):
    result = card(fund)
    assert result["pool"] == {"size":7,"flag":"small_peer_group","category_key":CATEGORY,"plan":"direct"}
    t = tags(fund)
    assert list(t) == ["returns","consistency","risk","cost","fund_size","manager"]
    for key, pct, band, word, peers in [("returns","80.0","above","Above avg",6),
            ("consistency","80.0","above","Above avg",6),("risk","20.0","below","Below avg",6),
            ("cost","40.0","middle","Average",6),("fund_size","50.0","middle","Mid-sized",7)]:
        assert (t[key]["pct"],t[key]["band"],t[key]["word"],t[key]["peers"]) == (pct,band,word,peers)
        assert t[key]["small_peer_group"] is True
    assert result["bands"] == [{"code":k,"min_pct":str(v)} for k,v in module.BAND_FLOORS]


def test_report_card_rank_visible_true_when_switch_on(fund):
    fund.add(AppSetting(key="explore.rank_visible.fund_page", value=True,
        effective_from=date(2026, 1, 1), approved_by="test"))
    fund.flush()
    assert card(fund).get("rank_visible") is True


def test_report_card_rank_visible_false_when_switch_off(fund):
    fund.add(AppSetting(key="explore.rank_visible.fund_page", value=False,
        effective_from=date(2026, 1, 1), approved_by="test"))
    fund.flush()
    assert card(fund).get("rank_visible") is False


@pytest.mark.parametrize("pct,band", [("90","top"),("89.9999","above"),("65","above"),
    ("64.9999","middle"),("35","middle"),("34.9999","below"),("10","below"),
    ("9.9999","bottom"),("0","bottom"),("100","top")])
def test_band_boundaries(pct, band):
    assert module.band_for(Decimal(pct)) == band


def test_words_are_from_fixed_list(fund):
    words = set(module.LEVEL_WORDS.values()) | set(module.SIZE_WORDS.values()) | set(module.RISKOMETER_WORDS)
    assert all(t["word"] in words for t in card(fund)["tags"] if "word" in t)
    assert not any(b in w.lower() for w in words for b in ["best","worst","buy","sell","avoid","recommend","good","bad"])


def test_no_card_when_pool_under_six(fund):
    fund.query(ExploreFundMetrics).filter(ExploreFundMetrics.scheme_id.in_([UUID(int=i) for i in (105,106,107)])).delete()
    for fn in (module.report_card,module.numbers_with_context):
        assert fn(fund,SID,now=NOW).model_dump() == {"status":"unavailable","reason":"pool_under_minimum"}


def test_consistency_counts_wins_and_total(fund):
    for i,wins in [(101,37),(102,37),(103,19),(104,0),(105,0),(106,37)]:
        t = tags(fund,UUID(int=i))["consistency"]
        assert (t["wins"],t["total"],t["window_months"]) == (wins,37,36)


def test_consistency_needs_12_windows(fund):
    days = month_grid(date(2026,11,30),40)
    fund.query(NavHistory).filter(NavHistory.scheme_id==SID,NavHistory.date<days[0]).delete()
    assert tags(fund)["consistency"] == {"key":"consistency","status":"unavailable","reason":"history_under_48_months"}


def test_consistency_peer_with_short_history_not_ranked(fund):
    assert tags(fund)["consistency"]["peers"] == 6
    assert tags(fund,UUID(int=107))["consistency"]["reason"] == "history_under_48_months"


def test_consistency_uses_library_hit_rate(fund,monkeypatch):
    calls=[]
    original=module.library.hit_rate
    def spy(f,b,weights=None):
        calls.append(weights)
        return original(f,b,weights=weights)
    monkeypatch.setattr(module.library,"hit_rate",spy)
    card(fund)
    assert len(calls)==6 and all(len(w)==37 and len(set(w))==1 for w in calls)


def test_risk_prefers_riskometer(fund):
    fund.add(SchemeFacts(scheme_id=SID,riskometer="very high",extraction_status="extracted"))
    fund.flush()
    t=tags(fund)["risk"]
    assert (t["word"],t["band"],t["pct"],t["peers"],t["basis"]) == ("Very High",None,None,None,"riskometer")


def test_risk_falls_back_to_volatility(fund):
    assert tags(fund)["risk"]["basis"] == "volatility_3y"


def test_riskometer_unknown_word_falls_back(fund):
    fund.add(SchemeFacts(scheme_id=SID,riskometer="unknown",extraction_status="extracted"))
    fund.flush()
    assert tags(fund)["risk"]["basis"] == "volatility_3y"


def test_cost_tag_describes_level_not_quality(fund):
    assert tags(fund,UUID(int=105))["cost"]["word"] == "High"


def test_manager_tag_is_tenure_only(fund):
    assert tags(fund)["manager"] == {"key":"manager","status":"ready","tenure_years":"7.6","manager_count":1,"basis":"tenure"}


def test_numbers_with_context_directions(fund):
    items=module.numbers_with_context(fund,SID,now=NOW).model_dump()["items"]
    for item,key,value,pct,better in zip(items,["ret_3y","sharpe_3y","volatility_3y","max_drawdown_3y","ter"],
            ["25.0000","1.1200","13.2000","-24.8000","0.6300"],
            ["80.0","60.0","80.0","80.0","60.0"],["higher","higher","lower","higher","lower"]):
        assert (item["key"],item["value"],item["better"],item["placement"],item["placement_reason"]) == (key,value,better,{"pct":pct,"peers":6},None)


def test_not_computed_yet_without_metrics_row(fund):
    fund.query(ExploreFundMetrics).delete()
    for fn in (module.report_card,module.numbers_with_context):
        assert fn(fund,SID,now=NOW).reason == "not_computed_yet"


def test_idcw_page_reads_growth_twin(history):
    twin=UUID(int=501)
    history.add(Scheme(id=twin,name="F1 IDCW",amc_name="Fiction AMC",sebi_category=CATEGORY,
        family_key="family0",plan_type=SchemePlanType.DIRECT,option_kind="idcw_payout"))
    history.flush()
    assert card(history,twin)["idcw_growth_twin"] is True
    def strip(t):  # the expense-ratio value belongs to the page's own scheme, not the growth twin
        return {k: {f: v for f, v in x.items() if not f.startswith('expense_ratio_')} for k, x in t.items()}
    assert strip(tags(history,twin))==strip(tags(history))
    assert changed(history,sid=twin)==changed(history)


def test_what_changed_holdings_lines(history):
    assert changed(history)["lines"][:4] == [
        {"key":"new_stocks","direction":"up","count":3},
        {"key":"exited_stocks","direction":"down","count":2},
        {"key":"sector","direction":"up","sector":"Banking","delta_pct":"2.50"},
        {"key":"sector","direction":"down","sector":"IT","delta_pct":"-2.50"}]
    assert changed(history)["previous_month"]=="2026-09-01"
    assert changed(history)["lines"][-1] == {"key":"cost","direction":"up","from":"0.63","to":"0.65"}


def test_what_changed_lists_manager_change(history):
    history.query(SchemeFundManager).filter_by(reference_period=date(2026,10,1)).update({"manager_name":"New Manager"})
    assert changed(history)["lines"][-2] == {"key":"manager","direction":"changed",
        "names_added":["New Manager"],"names_removed":["Sample Manager"]}


def test_what_changed_no_previous_month(fund):
    fund.add(SchemeHoldingHistory(scheme_id=SID,month=date(2026,10,1),isin="INE0EX000001",name="Stock",
                                 weight_pct=Decimal(1),market_value=Decimal(0)))
    fund.flush()
    assert changed(fund)=={"status":"unavailable","reason":"no_previous_month"}


def test_what_changed_cost_and_manager_same(history):
    history.query(SchemeTer).update({"ter_value":Decimal("0.63")})
    history.add(SchemeTer(scheme_id=SID,reference_period=date(2026,11,1),ter_value=None))
    history.flush()
    assert changed(history)["lines"][-2:]==[{"key":"manager","direction":"same"},
        {"key":"cost","direction":"same","from":"0.63","to":"0.63"}]


def test_what_changed_unavailable_when_nothing(fund):
    assert changed(fund)=={"status":"unavailable","reason":"not_computed_yet"}


def test_what_changed_does_not_write_sector_map(history):
    from sqlalchemy import text
    before=history.scalar(text("select count(*) from sector_map"))
    calls=[]
    def flush(*args): calls.append(True)
    event.listen(history,"before_flush",flush)
    try:
        changed(history)
        assert history.scalar(text("select count(*) from sector_map"))==before
        assert not calls and not history.new and not history.dirty and not history.deleted
    finally:
        event.remove(history,"before_flush",flush)


def test_no_float_and_no_write(history):
    def walk(x):
        assert not isinstance(x,float)
        if isinstance(x,dict):
            for v in x.values(): walk(v)
        if isinstance(x,list):
            for v in x: walk(v)
    calls=[]
    def flush(*args): calls.append(True)
    event.listen(history,"before_flush",flush)
    try:
        walk(card(history))
        walk(module.numbers_with_context(history,SID,now=NOW).model_dump(mode="json"))
        walk(changed(history))
        assert not calls and not history.new and not history.dirty and not history.deleted
    finally:
        event.remove(history,"before_flush",flush)
    tree=ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    assert not any(isinstance(n,ast.Constant) and isinstance(n.value,float) or
                   isinstance(n,ast.Name) and n.id=="float" for n in ast.walk(tree))


def test_overview_carries_the_three_sections(history):
    from app.services.explore.overview import overview
    result=overview(history,UID,SID,now=NOW).model_dump(mode="json")
    assert all(result[k]["status"]=="ready" for k in ["report_card","numbers_with_context","what_changed"])


def test_overview_preserves_cost_line_contract(history):
    from app.services.explore.overview import overview
    result=overview(history,UID,SID,now=NOW).model_dump(mode="json")
    assert result["what_changed"] == changed(history)


def test_no_benchmark_only_affects_consistency(fund):
    fund.get(ExploreFundMetrics,SID).benchmark_key=None
    fund.get(Scheme,SID).sebi_category="Unknown category"
    fund.flush()
    t=tags(fund)
    assert t["consistency"] == {"key":"consistency","status":"unavailable","reason":"no_category_benchmark"}
    assert all(t[k]["status"]=="ready" for k in ["returns","risk","cost","fund_size","manager"])
    assert module.numbers_with_context(fund,SID,now=NOW).status=="ready"


def test_item_specific_missing_values_and_peer_minimum(fund):
    fund.get(ExploreFundMetrics,UUID(int=106)).ter=None
    fund.flush()
    assert tags(fund)["cost"]["reason"]=="pool_under_minimum"
    items=module.numbers_with_context(fund,SID,now=NOW).items
    assert items[-1].value=="0.6300" and items[-1].placement_reason=="pool_under_minimum"
    fund.get(ExploreFundMetrics,SID).ter=None
    fund.flush()
    assert tags(fund)["cost"]["reason"]=="no_cost_data"
    assert module.numbers_with_context(fund,SID,now=NOW).items[-1].placement_reason=="no_value"


def test_facts_lines_without_holdings_or_metrics(history):
    history.query(SchemeHoldingHistory).delete()
    history.query(ExploreFundMetrics).delete()
    result=changed(history)
    assert result["month"] is None and result["previous_month"] is None
    assert result["lines"]==[{"key":"manager","direction":"same"},
        {"key":"cost","direction":"up","from":"0.63","to":"0.65"}]


def test_holdings_gap_does_not_compare_nonconsecutive_months(history):
    history.query(SchemeHoldingHistory).filter_by(month=date(2026,9,1)).update({"month":date(2026,8,1)})
    result=changed(history)
    assert result["previous_month"] is None
    assert [x["key"] for x in result["lines"]]==["manager","cost"]


def test_published_ter_missing_from_peer_list_skips_only_its_placement(fund):
    # 21 Dec QA: a fund with a published expense ratio but no stored one used to raise "x must belong to the
    # peer set" and blank the whole Overview card. Now only the expense-ratio placement is dropped.
    fund.get(ExploreFundMetrics, SID).ter = None
    fund.get(ExploreFundMetrics, UUID(int=107)).ter = Decimal("0.80")  # keeps six peers with a stored figure
    fund.flush()
    result = module.numbers_with_context_for(fund, module.resolve(fund, SID), now=NOW,
                                             expense_ratio=(Decimal("0.77"), date(2026, 11, 1)))
    assert result.status == "ready"
    ter = result.items[-1]
    assert (ter.key, ter.value, ter.placement, ter.placement_reason) == ("ter", "0.7700", None, "no_value")
    assert all(item.placement is not None for item in result.items[:-1])
