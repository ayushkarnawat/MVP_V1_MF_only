"""CAS extraction only supplies facts the statement actually contains."""

from datetime import date

from app.services.import_.cas_facts import extract_cas_facts


def test_extracts_kyc_nominee_registrar_email_mobile_and_arn():
    drafts = extract_cas_facts({"KYC": "OK", "PANKYC": "NOT OK"},
        {"nominees": ["Priya"], "rta": "CAMS", "advisor": "ARN-100001"},
        {"email": "rahul@example.com", "mobile": "+919000000105"}, statement_to=date(2026, 11, 30))
    values = {draft.fact: draft.value for draft in drafts}
    assert values == {"kyc": "ok", "pan_kyc": "not_ok", "nominee": {"registered": True, "names": ["Priya"]},
                      "registrar": "cams", "arn": "ARN-100001", "email": "rahul@example.com", "mobile": "+919000000105"}


def test_empty_nominees_is_unknown_blank_in_statement():
    draft, = extract_cas_facts({}, {"nominees": []}, {}, statement_to=None)
    assert (draft.fact, draft.state, draft.reason, draft.value) == ("nominee", "unknown", "blank_in_statement", None)


def test_missing_field_gives_no_draft():
    assert extract_cas_facts({}, {}, {}, statement_to=None) == []
    assert extract_cas_facts({}, {"advisor": "DIRECT"}, {}, statement_to=None) == []


def test_parser_fills_scheme_facts_and_investor_mobile():
    from casparser.types import CASData
    from app.services.import_.parser import _normalize_cas_data

    data = CASData.model_validate({
        "cas_type": "DETAILED", "file_type": "CAMS", "statement_period": {"from": "2026-04-01", "to": "2026-11-30"},
        "investor_info": {"name": "Rahul", "email": "rahul@example.com", "address": "Invented address", "mobile": "+919000000105"},
        "folios": [{"folio": "1001/1", "amc": "Alpha Mutual Fund", "KYC": "OK", "schemes": [{
            "scheme": "Alpha Flexi Cap Fund - Direct Plan - Growth", "rta": "CAMS", "rta_code": "ALPHA",
            "type": "EQUITY", "isin": "INF900A01010", "amfi": "900001", "nominees": ["Priya"],
            "open": "10", "close": "10", "close_calculated": "10", "valuation": {"date": "2026-11-30", "nav": "50", "value": "500"},
            "transactions": [],
        }]}],
    })
    result = _normalize_cas_data(data)
    assert result.investor.mobile == "+919000000105"
    assert result.schemes[0].facts["kyc"].value == "ok"
    assert result.schemes[0].facts["nominee"].value == {"registered": True, "names": ["Priya"]}
