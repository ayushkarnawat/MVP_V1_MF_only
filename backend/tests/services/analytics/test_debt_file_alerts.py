import asyncio
import logging
import uuid
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from app.models.enums import AssetType, DisclosureBatchStatus
from app.models.reference import DisclosureBatch, Scheme, SchemeHolding
from app.services.analytics.amfi_factsheet_client import build_families
from app.services.analytics.portfolio_disclosure_parsing import DebtFooter, ParsedHolding, ParsedSheet
from app.services.analytics.portfolio_disclosure_writer import write_disclosure_batch
from app.services.analytics.debt_file_alerts import debt_file_alerts, debt_house_alerts, rating_alert_state


HOUSE = "Example Mutual Fund"
SEPTEMBER = date(2026, 9, 30)
OCTOBER = date(2026, 10, 31)


def holding(rating=None, asset=AssetType.DEBT):
    return ParsedHolding("Example Bond", None, None, asset, None, Decimal(100), Decimal(100),
                         rating_raw=rating)


def seed(db, name="Example Corporate Bond Fund", plans=1, category="Debt Scheme - Corporate Bond Fund"):
    schemes = [Scheme(id=uuid.uuid4(), name=f"{name} - Plan {i}", base_name=name,
                      amc_name=HOUSE, sebi_category=category) for i in range(plans)]
    db.add_all(schemes)
    db.flush()
    return build_families(schemes)[0]


def write(db, family, period, rating=None, footer=None):
    write_disclosure_batch(db, family, period, HOUSE, f"https://example.test/{period}.xlsx",
                           [holding(rating)], "EXACT", Decimal(1), footer=footer)


def test_alert_when_rating_column_disappears():
    assert debt_file_alerts([holding("AAA")], [holding()], HOUSE) == [
        f"DEBT_FILE_NO_RATING_COLUMN house={HOUSE}"]


@pytest.mark.parametrize("previous,new", [
    ([holding("AAA")], [holding("AA")]),
    ([holding()], [holding()]),
    ([holding("Banks", AssetType.EQUITY_DOMESTIC)], [holding()]),
    ([holding("AAA")], []),
])
def test_no_alert_when_rating_still_present(previous, new):
    assert debt_file_alerts(previous, new, HOUSE) == []


@pytest.mark.parametrize("missing,expected", [(1, []), (2, []), (3, [
    f"DEBT_FOOTER_MISSING_MANY house={HOUSE} share=75"])])
def test_footer_missing_alert_threshold(db_session, missing, expected):
    for i in range(4):
        # Count funds rather than plan variants.
        family = seed(db_session, name=f"Example Bond Fund {i}", plans=3 if i == 0 else 1)
        write(db_session, family, OCTOBER, rating="AAA",
              footer=None if i < missing else DebtFooter(portfolio_ytm=Decimal(6)))
    assert debt_house_alerts(db_session, HOUSE, OCTOBER) == expected


def test_rating_alert_state_latest_written_debt_funds_and_month(db_session):
    family = seed(db_session)
    write(db_session, family, SEPTEMBER, rating="AAA")
    write(db_session, family, OCTOBER)
    # Neither another fund's ratings nor an equity batch masks the missing fund.
    other = seed(db_session, "Example Rated Bond Fund")
    write(db_session, other, OCTOBER, rating="AA")
    equity = seed(db_session, "Example Equity Fund", category="Equity Scheme - Flexi Cap Fund")
    write(db_session, equity, OCTOBER)
    db_session.add(DisclosureBatch(scheme_id=family.schemes[0].id, as_of_date=date(2026, 11, 30),
        amc_name=HOUSE, status=DisclosureBatchStatus.FAILED))
    db_session.flush()
    state = rating_alert_state(db_session)
    assert len(state) == 1
    assert (state[0].scheme_id, state[0].fund_name, state[0].house, state[0].month) == (
        family.schemes[0].id, family.schemes[0].name, HOUSE, date(2026, 10, 1))
    assert f"DEBT_FILE_NO_RATING_COLUMN house={HOUSE}" in debt_house_alerts(db_session, HOUSE, OCTOBER)
    write(db_session, family, date(2026, 11, 30), rating="AAA")
    assert rating_alert_state(db_session) == []


def test_initial_missing_ratings_queryable_without_disappearance_alert(db_session):
    write(db_session, seed(db_session), OCTOBER)
    assert len(rating_alert_state(db_session)) == 1
    assert not any("NO_RATING_COLUMN" in line for line in debt_house_alerts(db_session, HOUSE, OCTOBER))


def test_manual_import_passes_footer_and_logs_debt_lines(db_session, monkeypatch, caplog):
    from app.models.reference import SchemeReportedValuation
    from app.services.analytics import portfolio_disclosure_manual as manual
    from app.services.analytics.portfolio_disclosure_resolvers import DisclosureResolverEntry, DisclosureResolverKind
    family = seed(db_session)
    write(db_session, family, SEPTEMBER, rating="AAA")
    sheet = ParsedSheet(family.base_name, [holding()], None, Decimal(100))
    monkeypatch.setattr(manual, "AMC_DISCLOSURE_RESOLVERS", {HOUSE: DisclosureResolverEntry(
        kind=DisclosureResolverKind.MANUAL)})
    monkeypatch.setattr(manual, "sniff_workbook_format", lambda *args: "xlsx")
    monkeypatch.setattr(manual, "parse_workbook", lambda *args: [sheet])
    monkeypatch.setattr(manual, "read_index_sheet", lambda *args: {})
    monkeypatch.setattr(manual, "_plan_matches", lambda *args, **kwargs: {
        ("manual:example.xlsx", sheet.sheet_name): (family, "EXACT", Decimal(1))})
    def run():
        manual.import_manual_files(db_session, HOUSE, [("example.xlsx", b"test")],
                                   OCTOBER, date(2026, 11, 5))
    with caplog.at_level(logging.WARNING):
        run()
    assert f"DEBT_FILE_NO_RATING_COLUMN house={HOUSE}" in caplog.text
    assert f"DEBT_FOOTER_MISSING_MANY house={HOUSE} share=100" in caplog.text
    sheet = replace(sheet, footer=DebtFooter(portfolio_ytm=Decimal("6.42")))
    run()
    assert db_session.query(SchemeReportedValuation).one().value == Decimal("6.42")


def test_refresh_passes_footer_and_logs_debt_lines(db_session, monkeypatch, caplog):
    from app.services.analytics import portfolio_disclosure_client as client
    from app.services.analytics.portfolio_disclosure_resolvers import DisclosureResolverEntry, DisclosureResolverKind
    from app.models.reference import SchemeReportedValuation
    family = seed(db_session)
    write(db_session, family, SEPTEMBER, rating="AAA")
    sheet = ParsedSheet("Example Corporate Bond Fund", [holding()], None, Decimal(100))
    async def files(*args):
        yield client.LocatedFile(b"test", "https://example.test/october.xlsx", OCTOBER)
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {HOUSE: DisclosureResolverEntry(
        kind=DisclosureResolverKind.STATIC_REGEX, landing_url="https://example.test", link_pattern="xlsx")})
    monkeypatch.setattr(client, "_iter_located_files", files)
    monkeypatch.setattr(client, "_parse_file", lambda *args: [("file", [sheet], {})])
    monkeypatch.setattr(client, "_plan_matches", lambda *args, **kwargs: {
        ("file", sheet.sheet_name): (family, "EXACT", Decimal(1))})
    with caplog.at_level(logging.WARNING):
        asyncio.run(client.refresh_portfolio_disclosures(db_session, date(2026, 11, 5)))
    assert f"DEBT_FILE_NO_RATING_COLUMN house={HOUSE}" in caplog.text
    assert f"DEBT_FOOTER_MISSING_MANY house={HOUSE} share=100" in caplog.text
    sheet = replace(sheet, footer=DebtFooter(portfolio_ytm=Decimal("6.42")))
    # Use a new source URL so the refresh attempts the corrected file.
    monkeypatch.setattr(client, "_written_source_urls", lambda *args: set())
    asyncio.run(client.refresh_portfolio_disclosures(db_session, date(2026, 11, 5)))
    assert db_session.query(SchemeReportedValuation).one().value == Decimal("6.42")
