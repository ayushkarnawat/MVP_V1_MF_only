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
    "DEBT_FOOTER_FIRST_SEEN"])])
def test_footer_missing_alert_threshold(db_session, missing, expected):
    for i in range(4):
        # Count funds rather than plan variants.
        family = seed(db_session, name=f"Example Bond Fund {i}", plans=3 if i == 0 else 1)
        write(db_session, family, OCTOBER, rating="AAA",
              footer=None if i < missing else DebtFooter(portfolio_ytm=Decimal(6)))
    # Example house is not in the registry: its first gap is e-mailed once (9 Dec 2026 noise fix).
    assert [line.split()[0] for line in debt_house_alerts(db_session, HOUSE, OCTOBER)] == expected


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
    # September printed a footer, so October's gap is news (a stop), e-mailed once.
    write(db_session, family, SEPTEMBER, rating="AAA", footer=DebtFooter(portfolio_ytm=Decimal("6.1")))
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
    assert f"DEBT_FOOTER_STOPPED house={HOUSE} month=2026-10 share=100" in caplog.text
    sheet = replace(sheet, footer=DebtFooter(portfolio_ytm=Decimal("6.42")))
    run()
    assert db_session.query(SchemeReportedValuation).filter_by(reference_period=OCTOBER).one().value == Decimal("6.42")


def test_refresh_passes_footer_and_logs_debt_lines(db_session, monkeypatch, caplog):
    from app.services.analytics import portfolio_disclosure_client as client
    from app.services.analytics.portfolio_disclosure_resolvers import DisclosureResolverEntry, DisclosureResolverKind
    from app.models.reference import SchemeReportedValuation
    family = seed(db_session)
    # September printed a footer, so October's gap is news (a stop), e-mailed once.
    write(db_session, family, SEPTEMBER, rating="AAA", footer=DebtFooter(portfolio_ytm=Decimal("6.1")))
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
    assert f"DEBT_FOOTER_STOPPED house={HOUSE} month=2026-10 share=100" in caplog.text
    sheet = replace(sheet, footer=DebtFooter(portfolio_ytm=Decimal("6.42")))
    # Use a new source URL so the refresh attempts the corrected file.
    monkeypatch.setattr(client, "_written_source_urls", lambda *args: set())
    asyncio.run(client.refresh_portfolio_disclosures(db_session, date(2026, 11, 5)))
    assert db_session.query(SchemeReportedValuation).filter_by(reference_period=OCTOBER).one().value == Decimal("6.42")


# --- Footer-gap noise, 9 Dec 2026 -----------------------------------------------------------------------------
# Houses that never print the footer used to e-mail DEBT_FOOTER_MISSING_MANY on every run and every month.
from datetime import datetime, timedelta, timezone

from app.services.analytics import debt_file_alerts as alerts_module
from app.services.analytics.portfolio_disclosure_resolvers import DisclosureResolverEntry, DisclosureResolverKind

NOVEMBER = date(2026, 11, 30)


def _registry(monkeypatch, prints):
    entry = DisclosureResolverEntry(kind=DisclosureResolverKind.MANUAL, prints_debt_footer=prints)
    monkeypatch.setattr(alerts_module, "AMC_DISCLOSURE_RESOLVERS", {HOUSE: entry})


def _month(db, family, period, footer):
    write(db, family, period, rating="AAA", footer=DebtFooter(portfolio_ytm=Decimal(6)) if footer else None)


def _emails(db, period, since=None):
    return debt_house_alerts(db, HOUSE, period, since=since)


def test_known_non_printer_never_emails_but_the_job_record_shows_the_gap(db_session, monkeypatch, caplog):
    _registry(monkeypatch, False)
    family = seed(db_session)
    _month(db_session, family, OCTOBER, footer=False)
    with caplog.at_level(logging.WARNING):
        assert _emails(db_session, OCTOBER) == []
    # Per-house line: recorded as a warning in the Admin job record, not an amc=ALL e-mail line.
    assert (f"PORTFOLIO_DISCLOSURE_ALERT amc={HOUSE} reason=debt_footer_gap "
            f"detail=DEBT_FOOTER_GAP house={HOUSE} month=2026-10 share=100 expected=not_printed") in caplog.text


def test_new_house_emails_once_on_first_gap_then_never_for_the_same_pattern(db_session, monkeypatch):
    _registry(monkeypatch, None)
    family = seed(db_session)
    _month(db_session, family, OCTOBER, footer=False)
    lines = _emails(db_session, OCTOBER)
    assert len(lines) == 1 and lines[0].startswith(f"DEBT_FOOTER_FIRST_SEEN house={HOUSE} month=2026-10 share=100 ")
    # The next month repeats the gap: already known, no e-mail.
    _month(db_session, family, NOVEMBER, footer=False)
    assert _emails(db_session, NOVEMBER) == []


def test_house_known_to_print_footers_emails_when_it_stops(db_session, monkeypatch):
    _registry(monkeypatch, True)
    family = seed(db_session)
    _month(db_session, family, OCTOBER, footer=False)
    lines = _emails(db_session, OCTOBER)
    assert len(lines) == 1 and lines[0].startswith(f"DEBT_FOOTER_STOPPED house={HOUSE} month=2026-10 share=100 ")


def test_a_printing_flag_beats_a_stored_gap_written_by_the_old_reader(db_session, monkeypatch):
    # Review fix (10 Dec 2026): the November batches on staging were read before this release, by a reader
    # that missed these houses' footers, so their stored "gap" is our error. A house the registry marks as
    # printing stays expected-to-print whatever earlier months stored: a gap now is a real stop and e-mails.
    _registry(monkeypatch, True)
    family = seed(db_session)
    _month(db_session, family, OCTOBER, footer=False)   # the old reader's wrong gap
    _month(db_session, family, NOVEMBER, footer=False)
    assert [line.split()[0] for line in _emails(db_session, NOVEMBER)] == ["DEBT_FOOTER_STOPPED"]


def test_printed_history_beats_a_not_printed_flag(db_session, monkeypatch):
    # Flagged as a non-printer, but it printed in October and stopped in November: that is news.
    _registry(monkeypatch, False)
    family = seed(db_session)
    _month(db_session, family, OCTOBER, footer=True)
    assert _emails(db_session, OCTOBER) == []
    _month(db_session, family, NOVEMBER, footer=False)
    assert [line.split()[0] for line in _emails(db_session, NOVEMBER)] == ["DEBT_FOOTER_STOPPED"]


def test_at_most_one_email_per_house_per_disclosure_month(db_session, monkeypatch):
    # A later run in the same month (a multi-file house writing more funds) must not repeat it.
    _registry(monkeypatch, None)
    first = seed(db_session, name="Example Bond Fund A")
    _month(db_session, first, OCTOBER, footer=False)
    assert len(_emails(db_session, OCTOBER)) == 1
    later_run = datetime.now(timezone.utc) + timedelta(seconds=1)
    second = seed(db_session, name="Example Bond Fund B")
    _month(db_session, second, OCTOBER, footer=False)
    assert _emails(db_session, OCTOBER, since=later_run) == []


def test_registry_defaults_from_the_9_dec_file_check():
    # The 9 Dec run reported these as footer-less; their own files show they print one (our reader
    # missed it), so each is seeded as a printing house: a later gap is a real stop and e-mails once.
    from app.services.analytics.portfolio_disclosure_resolvers import AMC_DISCLOSURE_RESOLVERS as registry
    for house in ("HDFC Mutual Fund", "The Wealth Company Mutual Fund", "Nippon India Mutual Fund",
                  "DSP Mutual Fund", "UTI Mutual Fund", "Aditya Birla Sun Life Mutual Fund",
                  "Kotak Mahindra Mutual Fund", "Canara Robeco Mutual Fund", "Unifi Mutual Fund"):
        assert registry[house].prints_debt_footer is True, house
    assert registry["Mirae Asset Mutual Fund"].prints_debt_footer is None  # not checked yet
