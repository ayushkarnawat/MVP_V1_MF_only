# backend/tests/services/analytics/test_portfolio_disclosure_matcher_nov2026.py
"""November 2026 holdings-match fixes: whitespace twins, live-family tie break, Invesco scrip
codes, Edelweiss index short forms."""
import uuid
from datetime import date

from app.models.reference import Scheme
from app.services.analytics import portfolio_disclosure_client as client
from app.services.analytics.amfi_factsheet_client import build_families
from app.services.analytics.portfolio_disclosure_matching import (
    MATCH_METHOD_EXACT, disclosure_families, match_scheme_name,
)
from app.services.analytics.portfolio_disclosure_parsing import ParsedSheet


def _scheme(amc, base_name, plan="Direct", scheme_id=None):
    return Scheme(id=scheme_id or uuid.uuid4(), name=f"{base_name} - {plan} - Growth", amc_name=amc,
                  base_name=base_name, sebi_category="Debt Scheme - Money Market Fund")


def test_bandhan_whitespace_twins_merge_into_one_family():
    amc = "Bandhan Mutual Fund"
    families = build_families([_scheme(amc, "Bandhan Money  Market Fund", "Regular"),
                               _scheme(amc, "Bandhan Money Market Fund")])
    assert match_scheme_name("Bandhan Money Market Fund", families) is None
    merged = disclosure_families(families)
    result = match_scheme_name("Bandhan Money Market Fund", merged)
    assert result is not None and result[1] == MATCH_METHOD_EXACT
    assert result[0].base_name == "Bandhan Money Market Fund"
    assert len(result[0].schemes) == 2


def test_name_tie_resolves_to_the_only_live_family():
    amc = "JM Financial Mutual Fund"
    a, b = uuid.uuid4(), uuid.uuid4()
    families = build_families([_scheme(amc, "JM Short Term Fund", scheme_id=a),
                               _scheme(amc, "JM Short Term Fund..", scheme_id=b)])
    assert match_scheme_name("JM Short Term Fund", families) is None
    result = match_scheme_name("JM Short Term Fund", disclosure_families(families, {a}))
    assert result is not None and result[1] == MATCH_METHOD_EXACT
    assert result[0].base_name == "JM Short Term Fund"
    # Both live: still a genuine tie, still no match.
    assert match_scheme_name("JM Short Term Fund", disclosure_families(families, {a, b})) is None
    # Neither live: nothing is dropped.
    assert len(disclosure_families(families, set())) == 2


def test_icici_liquid_and_short_term_ties_resolve_to_the_live_family():
    # AMFI lists dead "ICICI Prudential Liquid Fund" plans (last NAV 2020/2022) beside the live
    # "ICICI Prudential Liquid Fund -" ones; both canonicalize to the same key.
    amc = "ICICI Prudential Mutual Fund"
    dead_liquid, live_liquid, dead_st, live_st = (uuid.uuid4() for _ in range(4))
    families = build_families([
        _scheme(amc, "ICICI Prudential Liquid Fund", scheme_id=dead_liquid),
        _scheme(amc, "ICICI Prudential Liquid Fund -", scheme_id=live_liquid),
        _scheme(amc, "ICICI Prudential Short Term Fund", scheme_id=dead_st),
        _scheme(amc, "ICICI Prudential Short Term Fund -", scheme_id=live_st),
    ])
    assert match_scheme_name("ICICI Prudential Liquid Fund", families) is None
    assert match_scheme_name("ICICI Prudential Short Term Fund", families) is None
    live = disclosure_families(families, {live_liquid, live_st})
    liquid = match_scheme_name("ICICI Prudential Liquid Fund", live)
    short = match_scheme_name("ICICI Prudential Short Term Fund", live)
    assert liquid is not None and liquid[1] == MATCH_METHOD_EXACT and liquid[0].schemes[0].id == live_liquid
    assert short is not None and short[1] == MATCH_METHOD_EXACT and short[0].schemes[0].id == live_st


def test_invesco_scrip_code_note_is_not_identity():
    amc = "Invesco Mutual Fund"
    families = build_families([_scheme(amc, "Invesco India BSE Sensex ETF"),
                               _scheme(amc, "Invesco India BSE Sensex Index Fund")])
    result = match_scheme_name("Invesco India BSE Sensex ETF (Scrip Code: NSE - IVZSENSEX; BSE - 544878)", families)
    assert result is not None and result[1] == MATCH_METHOD_EXACT
    assert result[0].base_name == "Invesco India BSE Sensex ETF"


def test_edelweiss_bharat_bond_fof_short_form_matches_the_fof_2033():
    amc = "Edelweiss Mutual Fund"
    families = build_families([_scheme(amc, n) for n in (
        "BHARAT Bond ETF FOF - April 2033", "BHARAT Bond ETF FOF - April 2032", "BHARAT Bond ETF - April 2033",
        "BHARAT Bond ETF FOF - April 2030")])
    file = client.LocatedFile(None, "https://example.test/edel.xlsx", date(2026, 11, 30))
    index = {"EBF33": "BHARAT Bond FOF - April 2033", "EBF30": "BHARAT Bond ETF FOF - April 2030"}
    match = client._match_sheet(ParsedSheet("EBF33", [], None), file, file.source_url, index, families, amc)
    assert match is not None and match[1] == MATCH_METHOD_EXACT
    assert match[0].base_name == "BHARAT Bond ETF FOF - April 2033"
    # The full name already in the index still matches as before.
    match = client._match_sheet(ParsedSheet("EBF30", [], None), file, file.source_url, index, families, amc)
    assert match is not None and match[0].base_name == "BHARAT Bond ETF FOF - April 2030"


def test_edelweiss_index_fund_short_forms_expand():
    amc = "Edelweiss Mutual Fund"
    names = ("Edelweiss MSCI India Domestic & World Healthcare 45 Index Fund",
             "Edelweiss Nifty LargeMidcap250 Plus 8-13yr G-Sec 70:30 Index Fund")
    families = build_families([_scheme(amc, n) for n in names])
    file = client.LocatedFile(None, "https://example.test/edel.xlsx", date(2026, 11, 30))
    index = {"HC45": "Edelweiss MSCI (I) DM & WD HC 45 ID Fund", "LM250": "Edel NY LMcap250 Pl 8 13 yr GS 70 30 IDX"}
    for code, name in zip(("HC45", "LM250"), names):
        match = client._match_sheet(ParsedSheet(code, [], None), file, file.source_url, index, families, amc)
        assert match is not None and match[1] == MATCH_METHOD_EXACT and match[0].base_name == name
