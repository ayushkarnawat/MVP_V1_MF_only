"""Layout pinned from p7_FY.pdf, kfin_p10_FY.pdf and family_cas_1.pdf.

Both issuers print numbered colon labels, with no printed share column.
Names below are fictitious replacements; no speculative percentage syntax.
"""
from app.services.import_.people import extract_folio_holders

AMC = "HDFC Mutual Fund"
FID = (AMC, "6612001/22")
LINES_CAMS = [AMC, "Folio No: 6612001 / 22 PAN: CCNPN2047M KYC: OK PAN: NOT OK",
              " Nominee 1: PRIYA SHARMA  Nominee 2: DEV SHARMA  Nominee 3:", "ASHA SHARMA"]
LINES_KFINTECH = [AMC, "Folio No: 6612001 / 22 PAN: CCNPN2047M KYC: NOT OK PAN: OK",
                  " Nominee 1:  Nominee 2:  Nominee 3:", "ASHA SHARMA"]


def test_kyc_ok_and_not_ok_per_folio():
    first = extract_folio_holders(LINES_CAMS)[FID].facts
    second = extract_folio_holders(LINES_KFINTECH)[FID].facts
    assert (first.kyc, first.pan_kyc) == ("OK", "NOT OK")
    assert (second.kyc, second.pan_kyc) == ("NOT OK", "OK")


def test_nominee_names_and_unprinted_shares_read():
    facts = extract_folio_holders(LINES_CAMS)[FID].facts
    assert [(n.name, n.share_pct) for n in facts.nominees] == [("PRIYA SHARMA", None), ("DEV SHARMA", None)]
    assert facts.printed


def test_empty_nominee_lines_mean_no_nominee():
    facts = extract_folio_holders(LINES_KFINTECH)[FID].facts
    assert facts.nominees == [] and facts.printed


def test_no_nominee_block_means_unknown():
    facts = extract_folio_holders([AMC, LINES_CAMS[1], "ASHA SHARMA"])[FID].facts
    assert facts.nominees is None and not facts.printed


def test_holder_name_unchanged():
    assert extract_folio_holders(LINES_CAMS)[FID].holder_name == "ASHA SHARMA"


def test_next_folio_nominees_are_not_borrowed():
    rows = extract_folio_holders([AMC, LINES_CAMS[1], "ASHA SHARMA", "Folio No: 2", LINES_CAMS[2]])
    assert rows[FID].facts.nominees is None
    assert len(rows[(AMC, "2")].facts.nominees) == 2


def test_preview_state_round_trip():
    from app.services.import_.parser import ParseResult, ParsedInvestor
    from app.services.import_.preview_store import serialize, deserialize

    facts = extract_folio_holders(LINES_CAMS)[FID].facts
    result = ParseResult(ParsedInvestor(name="ASHA SHARMA", email=None, pan_masked=None), [], [], "{}",
                         folio_facts={FID: facts})
    restored = deserialize(serialize({"parse_result": result}))["parse_result"]
    assert restored == result


def test_parser_carries_folio_facts():
    from casparser.types import CASData
    from app.services.import_.parser import _normalize_cas_data

    data = CASData.model_validate({
        "cas_type": "DETAILED", "file_type": "CAMS",
        "statement_period": {"from": "2026-04-01", "to": "2026-11-30"},
        "investor_info": {"name": "ASHA SHARMA", "email": "asha@example.com", "address": "Invented", "mobile": ""},
        "folios": [],
    })
    result = _normalize_cas_data(data, LINES_CAMS)
    assert result.folio_facts == {FID: extract_folio_holders(LINES_CAMS)[FID].facts}


def test_nominee_names_not_in_log_or_repr(caplog):
    facts = extract_folio_holders(LINES_CAMS)[FID].facts
    for value in [facts, *facts.nominees]:
        assert "PRIYA" not in repr(value) and "DEV" not in repr(value)
    assert not caplog.records
