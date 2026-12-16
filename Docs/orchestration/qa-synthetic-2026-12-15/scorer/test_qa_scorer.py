"""Synthetic QA probes for Scorer V2 (invented data). Copied into backend/tests/qa_probe/ of a throw-away worktree and run there."""
import asyncio
from datetime import date, datetime, timezone
from decimal import Decimal

import pytest

from app.models.app_settings import AppSetting
from app.models.enums import SchemePlanType
from app.models.reference import ExploreFundMetrics, FundScoreV2, NavHistory, SchemeTer, FundPeMonthly, IndexPeMonthly
from app.services.analytics.scorer_v2.held_funds import ScopeRef, held_fund_scores
from app.services.analytics.scorer_v2.qa_hold import decide_status
from app.services.explore.score_card import score_card
from app.services.explore.score_math import rank_scores
from app.services.fund_page.insights import engine
from app.services.fund_page.scope import ScopeContext
from app.services.admin.scorer_v2_admin import held_scores
from app.services.settings import clear_settings_cache
from tests.services.fund_page.factories import add_folio, add_purchase, add_scheme, add_user_household

NOW = datetime(2026, 12, 16, 6, tzinfo=timezone.utc)
TODAY = NOW.date()
OCT, NOV = date(2026, 10, 31), date(2026, 11, 30)
LC = "Equity Scheme - Large Cap Fund"
COLS = ("p_median", "p_hit", "p_capture", "p_ir", "p_sortino", "s_pe", "p_ter")


def flag_on(db, value=True):
    db.query(AppSetting).filter(AppSetting.key == "explore.score_visible").delete()
    db.add(AppSetting(key="explore.score_visible", value=value, effective_from=date(2026, 1, 1), approved_by="QA"))
    db.flush(); clear_settings_cache()


def rec(db, s, month, score, band, status="PUBLISHED", held_reason=None, tier="FULL", plan="DIRECT", **kw):
    row = FundScoreV2(scheme_id=s.id, as_of=month, amfi_code=s.amfi_code, plan_type=plan,  # UPPER like the real writer (persist.py:72)
                      sebi_category="Large Cap Fund", tier=tier, status=status, held_reason=held_reason,
                      score=Decimal(str(score)) if score is not None else None, band=band, peer_count=25,
                      methodology_version="2.0", computed_at=NOW, **{**{c: Decimal("60") for c in COLS}, **kw})
    db.add(row); db.flush(); return row


def pool(db, n=12, category=LC):
    for i in range(n):
        f = add_scheme(db, f"filler-{category[:8]}-{i}", category, SchemePlanType.DIRECT, f"8{i:05d}")
        f.option_kind, f.family_key = "growth", f"fil-{category[:8]}-{i}"
        db.add(ExploreFundMetrics(scheme_id=f.id, name=f.name, amc_name="x", category_key=category, plan_type="direct",
            is_live=True, eligibility="ok", option_kind="growth", nav_date=date(2026, 12, 15), computed_at=NOW,
            formula_version="explore-v1"))
    db.flush()


_n=[0]


def held(db, hh, key, category=LC, plan=SchemePlanType.DIRECT, kind="growth", family=None, amfi="700000", name=None):
    s = add_scheme(db, key, category, plan, amfi, name=name)
    s.option_kind, s.family_key = kind, family or f"fam-{key}"
    folio = add_folio(db, s, hh.asha_id, f"F-{key}")
    _n[0]+=1; add_purchase(db, folio, date(2026, 1, 1+_n[0]%27), Decimal("10"), Decimal("10") + _n[0])
    db.flush(); return s


@pytest.fixture
def world(db_session):
    db = db_session; clear_settings_cache(); flag_on(db)
    hh = add_user_household(db)
    pool(db)
    A = held(db, hh, "a", amfi="710001", name="Alpha Large Cap")     # Good -> Average
    B = held(db, hh, "b", amfi="710002", name="Bravo Large Cap")     # Average -> Good
    C = held(db, hh, "c", amfi="710003", name="Charlie Large Cap")   # Good -> >15 pt move, HELD
    D = held(db, hh, "d", amfi="710004", name="Delta Large Cap")     # one month only
    rec(db, A, OCT, 68.0, "Good", p_capture=Decimal("80")); rec(db, A, NOV, 61.0, "Average", p_capture=Decimal("30"))
    rec(db, B, OCT, 58.0, "Average", p_ir=Decimal("30")); rec(db, B, NOV, 66.0, "Good", p_ir=Decimal("90"))
    status, reason = decide_status(Decimal("70.0"), Decimal("52.0"))
    rec(db, C, OCT, 70.0, "Good"); rec(db, C, NOV, 52.0, "Average", status=status, held_reason=reason)
    rec(db, D, NOV, 72.0, "Good")
    ctx = ScopeContext([hh.asha_id], str(hh.asha_id), False)
    return db, hh, (A, B, C, D), ctx, (status, reason)


def test_sc08_insight_line(world):
    db, hh, (A, B, C, D), ctx, hold = world
    f = lambda s: engine._band_change_insight(db, s, ctx, TODAY)
    print("INSIGHT A:", f(A).text if f(A) else None)
    print("INSIGHT B:", f(B).text if f(B) else None)
    print("INSIGHT C (held, not published):", f(C))
    print("INSIGHT D (one month):", f(D))
    assert f(A).text.startswith("Score fell from Good to Average this month")
    assert f(B).text.startswith("Score rose from Average to Good this month")
    assert f(C) is None and f(D) is None


def test_sc08_fund_scores_change_column(world):
    db, hh, (A, B, C, D), ctx, hold = world
    out = held_fund_scores(db, ScopeRef(hh.user_id, None), TODAY)
    for r in out.rows:
        print("ROW", r.fund_name, r.state, r.score, r.band, "change=", r.change)
    by = {r.fund_name: r for r in out.rows}
    assert by["Alpha Large Cap"].change == "-7.0" and by["Bravo Large Cap"].change == "+8.0"
    assert by["Delta Large Cap"].change is None
    print("HELD decision:", hold, "| Charlie state:", by["Charlie Large Cap"].state, by["Charlie Large Cap"].score)


def test_sc08_admin_review(world):
    db, hh, *_ , hold = world
    res = held_scores(db, TODAY)
    print(("ADMIN as_of %s %s" % (res.as_of, [(r.fund_name, r.old_score, r.old_band, r.new_score, r.new_band, r.move, r.why, r.plan) for r in res.rows])).encode('ascii','replace').decode())
    assert [r.fund_name for r in res.rows] == ["Charlie Large Cap"]


def test_sc08_card_plan_case(world):
    db, hh, (A, *_), ctx, hold = world
    card = score_card(db, A.id, now=NOW)
    print("SCA backend plan sent:", repr(card.plan), "-> frontend ScoreCard.tsx:220 tests === 'direct' ->", card.plan == "direct")
    assert card.plan == "DIRECT"   # never equals "direct": label bug confirmed


def test_sc08_home_worth_band_drop(db_session, monkeypatch):
    from app.services.home import worth
    from tests.services.home.test_worth import _household, _scheme, _holding
    db = db_session
    monkeypatch.setattr("app.services.analytics.scorer_v2.visibility.get_setting", lambda *a, **kw: True)
    user, member = _household(db)
    A = _scheme(db, "Wa Good->Avg"); B = _scheme(db, "Wb Avg->Good"); D = _scheme(db, "Wd one month")
    def r(s, m, sc, band):
        db.add(FundScoreV2(scheme_id=s.id, as_of=m, amfi_code=s.amfi_code, plan_type="DIRECT", sebi_category=s.sebi_category,
            tier="FULL", score=Decimal(str(sc)), band=band, status="PUBLISHED", methodology_version="2.0",
            **{c: Decimal("60") for c in COLS})); db.flush()
    r(A, OCT, 68, "Good"); r(A, NOV, 61, "Average"); r(B, OCT, 58, "Average"); r(B, NOV, 66, "Good"); r(D, NOV, 72, "Good")
    facts = worth.load_worth_facts(db, user.id, scope="aggregate", household_member_ids=[member.id],
                                   holdings=[_holding(member, s) for s in (A, B, D)], on=date(2026, 12, 9))
    cards = worth.build_worth_cards(facts.funds, facts.concentration)
    for c in cards:
        print("WORTH CARD", c.kind, c.scheme_name, c.evidence.get("drop_line"))
    drops = [c for c in cards if c.kind == "band_drop"]
    assert len(drops) == 1 and drops[0].evidence["drop_line"] == "Moved from Good to Average this month"


def test_sc08_single_month_nothing(db_session, monkeypatch):
    db = db_session; clear_settings_cache(); flag_on(db)
    hh = add_user_household(db); pool(db)
    D = held(db, hh, "d1", amfi="720001", name="Only One Month")
    rec(db, D, NOV, 72.0, "Good")
    ctx = ScopeContext([hh.asha_id], str(hh.asha_id), False)
    assert engine._band_change_insight(db, D, ctx, TODAY) is None
    card = score_card(db, D.id, now=NOW)
    print("single month: previous=", card.previous, "change=", card.change)
    assert card.previous is None and card.change is None


# ---- SC-05 reasons ----
def test_sc05_reasons(db_session):
    db = db_session; clear_settings_cache(); flag_on(db)
    hh = add_user_household(db); pool(db)
    anchor = held(db, hh, "anchor", amfi="730000"); rec(db, anchor, NOV, 70, "Good")   # keeps visibility rule satisfied
    out = {}
    out["liquid"] = held(db, hh, "liq", category="Debt Scheme - Liquid Fund", amfi="730001")
    out["arbitrage"] = held(db, hh, "arb", category="Hybrid Scheme - Arbitrage Fund", amfi="730002")
    out["index_other_cat"] = held(db, hh, "idx", category="Other Scheme - Index Funds", amfi="730003")
    out["debt"] = held(db, hh, "debt", category="Debt Scheme - Corporate Bond Fund", amfi="730004")
    ix = held(db, hh, "ixlc", amfi="730005", name="Index in Large Cap")   # an index fund filed under Large Cap
    out["index_in_equity_cat"] = ix
    new = held(db, hh, "new", amfi="730006"); db.add(NavHistory(scheme_id=new.id, date=date(2025, 6, 2), nav=Decimal("10"))); out["history_lt_3y"] = new
    nolp = held(db, hh, "unp", amfi="730007"); db.add(NavHistory(scheme_id=nolp.id, date=date(2015, 6, 2), nav=Decimal("10"))); out["mature_no_score"] = nolp
    db.add(NavHistory(scheme_id=ix.id, date=date(2015, 6, 2), nav=Decimal("10")))
    db.flush()
    for k, s in out.items():
        c = score_card(db, s.id, now=NOW)
        print("SC05", k, "state=", c.state, "reason=", c.reason, "text_key=", c.text_key)
    # growth twin + provisional
    g = held(db, hh, "tw-g", amfi="730010", family="twin"); rec(db, g, NOV, 66, "Good")
    i = held(db, hh, "tw-i", amfi="730011", kind="idcw_payout", family="twin")
    c = score_card(db, i.id, now=NOW); print("SC05 idcw: state=", c.state, "twin=", c.idcw_growth_twin, "score=", c.score, "basis==growth:", c.basis_scheme_id == g.id)
    p = held(db, hh, "prov", amfi="730012"); rec(db, p, NOV, 60, "Average", tier="PROVISIONAL")
    c = score_card(db, p.id, now=NOW); print("SC05 provisional: state=", c.state, "flags=", c.flags, "rank=", c.rank)
    # small group
    sg = held(db, hh, "sg", category="Equity Scheme - Contra Fund", amfi="730013")
    c = score_card(db, sg.id, now=NOW); print("SC05 small group (no peers): state=", c.state, "reason=", c.reason)


# ---- S4 tie-break ----
def test_s4_tiebreak():
    r = rank_scores({"X": Decimal("73.04"), "Y": Decimal("73.01"), "Z": Decimal("72.94")})
    print("S4 ranks:", r)
    assert r["X"] == r["Y"] == 1 and r["Z"] == 3   # 73.04 and 73.01 both quantise to 73.0 => tied, not 1 and 2


# ---- SCB / SCC ----
from tests.services.analytics.scorer_v2.test_inputs import group, AS_OF   # noqa: E402
from app.services.analytics.scorer_v2.inputs import load_inputs           # noqa: E402
from app.services.explore.valuation import fund_pe                        # noqa: E402


@pytest.fixture
def db():
    from tests.services.fund_page.factories import make_session
    with make_session() as s:
        yield s


def test_scb_ter_exact_period(db):
    g = group(db); sid = g.full[0].scheme_id
    db.add(SchemeTer(scheme_id=sid, reference_period=date(2026, 10, 1), ter_value=Decimal("0.69"))); db.flush()
    print("SCB only Oct TER row -> bundle.ter:", load_inputs(db, g, AS_OF).ter[sid])
    db.add(SchemeTer(scheme_id=sid, reference_period=date(2026, 11, 1), ter_value=None)); db.flush()
    print("SCB Nov row NULL (checked, none) -> bundle.ter:", load_inputs(db, g, AS_OF).ter[sid])
    db.query(SchemeTer).filter(SchemeTer.reference_period == date(2026, 11, 1)).update({"ter_value": Decimal("0.69")}); db.flush()
    print("SCB Nov row 0.69 -> bundle.ter:", load_inputs(db, g, AS_OF).ter[sid])


def test_scc_pe_conditions(db):
    g = group(db); sid = g.full[0].scheme_id
    months = [date(2026, 9, 1), date(2026, 10, 1), date(2026, 11, 1)]
    def fill(fund_months, index_months, key="nifty_100", fund_pe_val=Decimal("22")):
        db.query(FundPeMonthly).delete(); db.query(IndexPeMonthly).delete(); db.flush()
        for m in fund_months: db.add(FundPeMonthly(scheme_id=sid, month=m, pe=fund_pe_val, coverage_pct=Decimal(100), basis="computed"))
        for m in index_months: db.add(IndexPeMonthly(index_key=key, month=m, pe=Decimal("25"), source="t"))
        db.flush(); b = load_inputs(db, g, AS_OF); return b.pe_fund_3m[sid], b.pe_bench_3m
    print("SCC all present:", fill(months, months))
    print("SCC fund missing Nov:", fill(months[:2], months))
    print("SCC fund NULL pe in Oct:", fill([months[0], months[2]], months))
    print("SCC index missing Oct:", fill(months, [months[0], months[2]]))
    print("SCC wrong index key (nifty_500 loaded for Large Cap):", fill(months, months, key="nifty_500"))
    class H:  # holding rows
        def __init__(s, isin, w): s.isin, s.weight_pct = isin, Decimal(w)
    stock = {"A": Decimal("20"), "B": Decimal("30")}
    print("SCC coverage 59% ->", fund_pe([H("A", "59"), H("X", "41")], stock), "| 60% ->", fund_pe([H("A", "60"), H("X", "40")], stock))


# ---- S1 ----
def test_s1_v1_served_with_flag_off(db_session):
    from app.services.fund_page.score import build_score
    from app.services.analytics.scorer import compute_fund_score
    from app.services.fund_page.sections import stored_section  # noqa
    from tests.services.fund_page.factories import put_section
    from tests.services.fund_page.test_fund_page_score import _row
    db = db_session; clear_settings_cache(); flag_on(db, False)
    hh = add_user_household(db); s = held(db, hh, "s1", amfi="740001", name="S1 Equity")
    ctx = ScopeContext([hh.asha_id], str(hh.asha_id), False)
    put_section(db, hh.user_id, ctx.scope_key, "score", {"funds": [_row(s).model_dump(mode="json")]}, NOW, household_member_id=ctx.member_ids[0])
    r = asyncio.run(build_score(db, s, ctx, hh.user_id, TODAY, NOW))
    print("S1 /funds/{id}/score flag OFF ->", type(r).__name__, "final_score=", getattr(r, "final_score", None), "source=", getattr(r, "source", None))
    r2 = asyncio.run(compute_fund_score(db, s, today=TODAY))
    print("S1 /analytics/funds/{id}/score flag OFF (route calls compute_fund_score, no flag check) ->", type(r2).__name__, r2.final_score, r2.not_scored_reason if hasattr(r2, "not_scored_reason") else "")
    assert type(r).__name__ == "ScoreResponse" and r.final_score == "72.00"
