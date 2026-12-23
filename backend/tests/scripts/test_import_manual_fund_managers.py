# backend/tests/scripts/test_import_manual_fund_managers.py
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import patch

import pytest


@pytest.mark.parametrize('equity', [False, True])
def test_axis_manual_intake_writes_debt_metrics(db_session, equity):
    import uuid
    from decimal import Decimal
    from pathlib import Path
    from app.models.reference import Scheme, SchemeReportedValuation
    from unittest.mock import Mock
    downloaded_pdf = Mock(name='axis.pdf')
    downloaded_pdf.name = 'axis.pdf'
    downloaded_pdf.read_bytes.return_value = b'%PDF-fake'
    text = (Path(__file__).parents[1] / 'fixtures/factsheets/axis_snapshot.txt').read_text(encoding='utf-8')
    if equity:
        text = 'AXIS LARGE CAP FUND\nAs on September 30, 2026\n'
    db_session.add(Scheme(id=uuid.uuid4(), name='Axis Long Term Fund - Direct Plan - Growth',
        base_name='Axis Long Term Fund', amc_name='Axis Mutual Fund', sebi_category='Debt Scheme - Long Duration Fund'))
    db_session.flush()
    with patch.object(cli, 'extract_page_text', return_value=text.split('\f')), \
         patch.object(cli, 'extract_page_words', return_value=[[] for _ in text.split('\f')]), \
         patch.object(cli, 'looks_like_current_factsheet', return_value=(True, 'ok')), \
         patch.object(cli, 'import_pages', return_value=(1, 0)):
        cli.run(db_session, 'Axis Mutual Fund', [downloaded_pdf], date(2026, 10, 5), this_month_only=True)
    rows = {r.metric: r for r in db_session.query(SchemeReportedValuation) if r.method == 'factsheet'}
    if equity:
        assert rows == {}
    else:
        assert rows['portfolio_ytm'].value == Decimal('7.42')
        assert rows['modified_duration'].value == Decimal('10.26')
        assert all(r.reference_period == date(2026, 8, 31) for r in rows.values())


def test_september_factsheet_keeps_footer_priority_in_october(db_session):
    import uuid
    from decimal import Decimal
    from app.models.reference import Scheme
    from app.services.analytics.portfolio_disclosure_writer import upsert_debt_metric
    from app.services.fund_page.debt_composition import build_debt_profile
    from unittest.mock import Mock
    downloaded_pdf = Mock(name='axis.pdf')
    downloaded_pdf.name = 'axis.pdf'
    downloaded_pdf.read_bytes.return_value = b'%PDF-fake'
    scheme = Scheme(id=uuid.uuid4(), name='Axis Long Term Fund - Direct Plan - Growth',
        base_name='Axis Long Term Fund', amc_name='Axis Mutual Fund', sebi_category='Debt Scheme - Long Duration Fund')
    db_session.add(scheme)
    db_session.flush()
    upsert_debt_metric(db_session, scheme.id, date(2026, 9, 30), 'portfolio_ytm',
                      Decimal('6.42'), 'file_footer', 'disclosure.xlsx')
    db_session.flush()
    text = 'AXIS LONG TERM FUND\nAs on September 30, 2026\nAnnualised Portfolio YTM\n7%\n'
    with patch.object(cli, 'extract_page_text', return_value=[text]), \
         patch.object(cli, 'extract_page_words', return_value=[[]]), \
         patch.object(cli, 'looks_like_current_factsheet', return_value=(True, 'ok')), \
         patch.object(cli, 'import_pages', return_value=(1, 0)):
        cli.run(db_session, 'Axis Mutual Fund', [downloaded_pdf], date(2026, 10, 5), this_month_only=True)
    profile = build_debt_profile(db_session, scheme, date(2026, 10, 5))
    assert profile.ytm == Decimal('6.42')
    assert profile.as_of['ytm'] == date(2026, 9, 30)

from scripts.jobs import import_manual_fund_managers as cli


def test_detailed_factsheets_bad_file_does_not_stop_good_file(db_session, monkeypatch):
    from app.models.reference import SchemeFundManager, Scheme
    from app.services.analytics.fund_manager_layouts import SchemePage
    scheme = Scheme(name='HDFC Synthetic Fund - Direct Growth', base_name='HDFC Synthetic Fund',
                    amc_name='HDFC Mutual Fund', sebi_category='Equity')
    db_session.add(scheme)
    db_session.commit()
    def extract(data):
        if data == b'bad':
            raise ValueError('private error')
        return ['As on November 30, 2026\nHDFC Synthetic Fund']
    monkeypatch.setattr(cli, 'extract_page_text', extract)
    monkeypatch.setattr(cli, 'extract_page_words', lambda data: [[]])
    monkeypatch.setitem(cli.LAYOUTS, 'hdfc', lambda page: SchemePage('HDFC Synthetic Fund', [{'name': 'Invented Manager'}]))
    result = cli.import_factsheets(db_session, 'HDFC Mutual Fund', [('bad.pdf', b'bad'), ('good.pdf', b'%PDF')],
        period=date(2026, 11, 30), today=date(2027, 2, 1), quiet=True)
    assert [o.result for o in result.outcomes] == ['unreadable', 'ok']
    assert result.outcomes[0].reason == 'unreadable'
    assert result.matched == 1
    assert db_session.query(SchemeFundManager).one().reference_period == date(2026, 12, 1)
    db_session.rollback()
    assert db_session.query(SchemeFundManager).count() == 0


def test_detailed_quiet_does_not_send_missing_valuation_alert(db_session, monkeypatch):
    from app.models.reference import Scheme, SchemeReportedValuation
    from app.services.analytics import amfi_factsheet_client as client
    from app.services.analytics.fund_manager_layouts import SchemePage
    from decimal import Decimal
    scheme = Scheme(name='HDFC Synthetic Fund', base_name='HDFC Synthetic Fund', amc_name='HDFC Mutual Fund', sebi_category='Equity')
    db_session.add(scheme)
    db_session.flush()
    db_session.add(SchemeReportedValuation(scheme_id=scheme.id, reference_period=date(2026, 11, 1),
        metric='pe', value=Decimal('20'), basis='not_stated', method='factsheet', source_file='old.pdf', page=1))
    db_session.commit()
    monkeypatch.setattr(cli, 'extract_page_text', lambda data: ['As on November 30, 2026'])
    monkeypatch.setattr(cli, 'extract_page_words', lambda data: [[]])
    monkeypatch.setitem(cli.LAYOUTS, 'hdfc', lambda page: SchemePage('HDFC Synthetic Fund', [{'name': 'Invented Manager'}]))
    alerts = []
    monkeypatch.setattr(client, '_alert', lambda *a: alerts.append(a))
    cli.import_factsheets(db_session, 'HDFC Mutual Fund', [('good.pdf', b'%PDF')],
        period=date(2026, 11, 30), today=date(2026, 12, 3), quiet=True)
    assert alerts == []


def test_without_the_flag_an_automatic_house_is_still_refused():
    with pytest.raises(SystemExit):
        cli.run(db=None, amc_name="Nippon India Mutual Fund", pdfs=[], today=date(2026, 10, 12))


def test_imports_every_given_file_and_reports_matched_count(tmp_path, db_session):
    files = [tmp_path / "hdfc_active.pdf", tmp_path / "hdfc_passive.pdf"]
    for f in files:
        f.write_bytes(b"%PDF-fake")
    with patch.object(cli, "extract_page_text", return_value=["page"] * 5), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(True, "ok")), \
         patch.object(cli, "import_pages", return_value=(103, 2)) as imported:
        result = cli.run(db_session, "HDFC Mutual Fund", files, today=date(2026, 10, 12))
    assert result == {"matched": 103, "unmatched": 2}
    assert imported.call_count == 1 and imported.call_args.kwargs["manual"] is True


def test_a_stale_file_is_refused_before_anything_is_written(tmp_path, db_session):
    f = tmp_path / "kotak.pdf"
    f.write_bytes(b"%PDF-fake")
    with patch.object(cli, "extract_page_text", return_value=["page"] * 5), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(False, "stale_month")), \
         patch.object(cli, "import_pages") as imported, pytest.raises(SystemExit):
        cli.run(db_session, "Kotak Mahindra Mutual Fund", [f], today=date(2026, 10, 12))
    imported.assert_not_called()


def test_second_file_is_checked_before_first_file_writes(tmp_path, db_session):
    files = [tmp_path / "active.pdf", tmp_path / "passive.pdf"]
    for pdf in files:
        pdf.write_bytes(b"%PDF-fake")
    with patch.object(cli, "extract_page_text", return_value=["page"] * 5), \
         patch.object(cli, "looks_like_current_factsheet", side_effect=[(True, "ok"), (False, "stale_month")]), \
         patch.object(cli, "import_pages") as imported, pytest.raises(SystemExit):
        cli.run(db_session, "HDFC Mutual Fund", files, today=date(2026, 10, 12))
    imported.assert_not_called()


def test_both_files_are_imported_together(tmp_path, db_session):
    """Run 5 review: one import over all files, so a fund in both files keeps both files' managers."""
    files = [tmp_path / "a.pdf", tmp_path / "b.pdf"]
    for f in files:
        f.write_bytes(b"%PDF-fake")
    with patch.object(cli, "extract_page_text", side_effect=[["page a"] * 3, ["page b"] * 3]), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(True, "ok")), \
         patch.object(cli, "import_pages", return_value=(10, 0)) as imported:
        cli.run(db_session, "HDFC Mutual Fund", files, today=date(2026, 10, 12))
    assert imported.call_count == 1
    assert list(imported.call_args.args[2]) == ["page a"] * 3 + ["page b"] * 3


def test_manual_import_preserves_word_boxes_through_validation_and_file_union(tmp_path, db_session, monkeypatch):
    from app.services.analytics.amfi_factsheet_client import FactsheetPages
    from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind
    monkeypatch.setitem(cli.AMC_RESOLVERS, "Box AMC", ResolverEntry(ResolverKind.MANUAL, "Box Company", layout="icici", needs_boxes=True))
    files = [tmp_path / "active.pdf", tmp_path / "passive.pdf"]
    for pdf in files:
        pdf.write_bytes(b"%PDF-fake")
    words = [[(1, 2, 3, 4, "one")], [(5, 6, 7, 8, "two")]]
    with patch.object(cli, "extract_page_text", side_effect=[["a"], ["b"]]), \
         patch.object(cli, "extract_page_words", side_effect=[[words[0]], [words[1]]]), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(True, "ok")) as checked, \
         patch.object(cli, "import_pages", return_value=(2, 0)) as imported:
        cli.run(db_session, "Box AMC", files, today=date(2026, 10, 10))
    assert all(isinstance(call.args[0], FactsheetPages) for call in checked.call_args_list)
    pages = imported.call_args.args[2]
    assert isinstance(pages, FactsheetPages) and list(pages) == ["a", "b"]
    assert pages.words == words


def test_manual_month_check_uses_the_amcs_own_date_pattern(tmp_path, db_session):
    """The monthly job passes entry.as_on_pattern; the manual path must too (Run 6 review)."""
    from dataclasses import replace
    pdf = tmp_path / "hdfc.pdf"
    pdf.write_bytes(b"%PDF-fake")
    entry = replace(cli.AMC_RESOLVERS["HDFC Mutual Fund"], as_on_pattern=r"AUM \((\d{1,2} \w+ \d{4})\)")
    with patch.dict(cli.AMC_RESOLVERS, {"HDFC Mutual Fund": entry}), \
         patch.object(cli, "extract_page_text", return_value=["page"] * 5), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(True, "ok")) as checked, \
         patch.object(cli, "import_pages", return_value=(1, 0)):
        cli.run(db_session, "HDFC Mutual Fund", [pdf], today=date(2026, 10, 12))
    assert checked.call_args.kwargs["as_on_pattern"] == entry.as_on_pattern


@pytest.fixture
def downloaded_pdf(tmp_path):
    pdf = tmp_path / "factsheet.pdf"
    pdf.write_bytes(b"%PDF-fake")
    return pdf


def test_this_month_only_accepts_an_automatic_house_with_a_reader(downloaded_pdf, db_session, capsys):
    with patch.object(cli, "extract_page_text", return_value=["As on September 30, 2026"] * 3), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(True, "ok")), \
         patch.object(cli, "import_pages", return_value=(3, 1)) as imported:
        result = cli.run(db_session, "Nippon India Mutual Fund", [downloaded_pdf], date(2026, 10, 31), this_month_only=True)
    assert result == {"matched": 3, "unmatched": 1}
    assert imported.call_args.kwargs["manual"] is True
    assert imported.call_args.args[4] == date(2026, 10, 1)
    output = capsys.readouterr().out
    assert "as on 2026-09-30" in output
    assert "this-month-only import: Nippon India Mutual Fund stays automatic in the registry; the monthly job will be tried again next month" in output
    assert "warning" not in output.lower()


def test_this_month_only_refuses_a_house_with_no_layout(monkeypatch):
    from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind
    monkeypatch.setitem(cli.AMC_RESOLVERS, "No reader", ResolverEntry(ResolverKind.STATIC_LINK, "No reader"))
    with pytest.raises(SystemExit, match="reader"):
        cli.run(None, "No reader", [], date(2026, 10, 31), this_month_only=True)


def test_this_month_only_never_changes_the_registry_entry(downloaded_pdf, db_session):
    before = dict(cli.AMC_RESOLVERS)
    houses = ["Angel One Mutual Fund", "SBI Mutual Fund", "Sundaram Mutual Fund", "Mahindra Manulife Mutual Fund"]
    with patch.object(cli, "extract_page_text", return_value=["page"] * 3), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(True, "ok")), \
         patch.object(cli, "import_pages", return_value=(3, 0)):
        for house in houses:
            cli.run(db_session, house, [downloaded_pdf], date(2026, 10, 31), this_month_only=True)
    assert cli.AMC_RESOLVERS == before
    assert all(cli.AMC_RESOLVERS[house] is before[house] for house in houses)


def test_stale_file_is_refused_without_as_of_and_accepted_with_it_with_a_warning(downloaded_pdf, db_session, capsys):
    from app.services.analytics.fund_manager_layouts import SchemePage
    pages = ["As on September 30, 2026"] * 3
    with patch.object(cli, "extract_page_text", return_value=pages), \
         patch.dict(cli.LAYOUTS, {"nippon": lambda text: SchemePage("Test Fund", [{"name": "Test Manager"}])}), \
         patch.object(cli, "import_pages", return_value=(3, 0)) as imported:
        with pytest.raises(SystemExit):
            cli.run(db_session, "Nippon India Mutual Fund", [downloaded_pdf], date(2026, 11, 20), this_month_only=True)
        imported.assert_not_called()
        capsys.readouterr()
        cli.run(db_session, "Nippon India Mutual Fund", [downloaded_pdf], date(2026, 11, 20), this_month_only=True, as_of=date(2026, 10, 31))
    assert imported.call_args.args[4] == date(2026, 11, 1)
    output = capsys.readouterr().out
    assert "as on 2026-09-30" in output
    assert sum("warning" in line.lower() for line in output.splitlines()) == 1
    assert "2026-10-31" in output and "2026-11-20" in output


def test_a_wrong_file_is_still_refused_before_anything_is_written(downloaded_pdf, tmp_path):
    from unittest.mock import Mock
    from app.services.analytics.fund_manager_layouts import SchemePage
    wrong = tmp_path / "wrong.pdf"
    wrong.write_bytes(b"%PDF-wrong")
    db = Mock()
    with patch.object(cli, "extract_page_text", side_effect=[["As on September 30, 2026"] * 3, ["unrelated file"]]), \
         patch.dict(cli.LAYOUTS, {"nippon": lambda text: SchemePage("Test Fund", []) if "As on" in text else None}), \
         patch.object(cli, "import_pages") as imported, pytest.raises(SystemExit):
        cli.run(db, "Nippon India Mutual Fund", [downloaded_pdf, wrong], date(2026, 11, 20), this_month_only=True, as_of=date(2026, 10, 31))
    imported.assert_not_called()
    db.commit.assert_not_called()
    db.add.assert_not_called()


def test_sbi_takes_both_files(tmp_path, db_session):
    files = [tmp_path / "active.pdf", tmp_path / "passive.pdf"]
    for pdf in files:
        pdf.write_bytes(b"%PDF-fake")
    with patch.object(cli, "extract_page_text", side_effect=[["active"] * 3, ["passive"] * 3]), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(True, "ok")) as checked, \
         patch.object(cli, "import_pages", return_value=(92, 0)) as imported:
        cli.run(db_session, "SBI Mutual Fund", files, date(2026, 10, 31), this_month_only=True)
    assert checked.call_count == 2
    assert imported.call_count == 1
    assert imported.call_args.args[2] == ["active"] * 3 + ["passive"] * 3
    assert imported.call_args.kwargs["manual"] is True


def test_cli_passes_both_options_and_prints_counts(downloaded_pdf, db_session, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["import", "--amc", "Nippon India Mutual Fund", "--pdf", str(downloaded_pdf), "--this-month-only", "--as-of", "2026-10-31"])
    with patch.object(cli, "SessionLocal") as session, \
         patch.object(cli, "run", return_value={"matched": 3, "unmatched": 1}) as imported:
        session.return_value.__enter__.return_value = db_session
        cli.main()
    assert imported.call_args.kwargs == {"this_month_only": True, "as_of": date(2026, 10, 31)}
    assert "matched=3 unmatched=1" in capsys.readouterr().out


@pytest.mark.parametrize("today, warns", [(date(2026, 11, 14), False), (date(2026, 11, 15), True)])
def test_as_of_warning_only_when_needed_and_once_for_all_files(tmp_path, db_session, capsys, today, warns):
    from app.services.analytics.fund_manager_layouts import SchemePage
    files = [tmp_path / "active.pdf", tmp_path / "passive.pdf"]
    for pdf in files:
        pdf.write_bytes(b"%PDF-fake")
    with patch.object(cli, "extract_page_text", return_value=["As on September 30, 2026"] * 3), \
         patch.dict(cli.LAYOUTS, {"sbi": lambda text: SchemePage("Test Fund", [])}), \
         patch.object(cli, "import_pages", return_value=(3, 0)) as imported:
        cli.run(db_session, "SBI Mutual Fund", files, today, this_month_only=True, as_of=date(2026, 10, 31))
    output = capsys.readouterr().out
    assert output.count("as on 2026-09-30") == 2
    assert sum("warning" in line.lower() for line in output.splitlines()) == int(warns)
    assert imported.call_args.args[4] == date(2026, 11, 1)


def test_printed_date_uses_the_houses_own_caption(downloaded_pdf, db_session, capsys):
    from dataclasses import replace
    from app.services.analytics.fund_manager_layouts import SchemePage
    house = "Nippon India Mutual Fund"
    entry = replace(cli.AMC_RESOLVERS[house], as_on_pattern=r"AUM \((\d{1,2} \w+ \d{4})\)")
    with patch.dict(cli.AMC_RESOLVERS, {house: entry}), \
         patch.dict(cli.LAYOUTS, {"nippon": lambda text: SchemePage("Test Fund", [])}), \
         patch.object(cli, "extract_page_text", return_value=["AUM (30 September 2026) As on October 31, 2026"] * 3), \
         patch.object(cli, "import_pages", return_value=(3, 0)):
        cli.run(db_session, house, [downloaded_pdf], date(2026, 11, 20), this_month_only=True, as_of=date(2026, 10, 31))
    output = capsys.readouterr().out
    assert "as on 2026-09-30" in output
    assert "Warning:" in output


def test_as_of_never_accepts_a_file_dated_after_the_real_today(downloaded_pdf, db_session):
    # Review finding (Run 1): --as-of may relax only the 45-day age limit, not the future-date guard.
    from app.services.analytics.fund_manager_layouts import SchemePage
    with patch.object(cli, "extract_page_text", return_value=["As on December 10, 2026"] * 3), \
         patch.dict(cli.LAYOUTS, {"nippon": lambda text: SchemePage("Test Fund", [])}), \
         patch.object(cli, "import_pages", return_value=(3, 0)) as imported, pytest.raises(SystemExit, match="no usable 'as on' date"):
        cli.run(db_session, "Nippon India Mutual Fund", [downloaded_pdf], date(2026, 10, 31), this_month_only=True, as_of=date(2026, 12, 10))
    imported.assert_not_called()


def test_as_of_with_an_old_caption_and_a_future_caption_is_refused(downloaded_pdf, db_session):
    # Review round 2: a stray future caption must not make a July file look current under --as-of.
    from app.services.analytics.fund_manager_layouts import SchemePage
    pages = ["As on July 31, 2026", "As on December 10, 2026", "page"]
    with patch.object(cli, "extract_page_text", return_value=pages), \
         patch.dict(cli.LAYOUTS, {"nippon": lambda text: SchemePage("Test Fund", [])}), \
         patch.object(cli, "import_pages", return_value=(3, 0)) as imported, pytest.raises(SystemExit, match="stale_month"):
        cli.run(db_session, "Nippon India Mutual Fund", [downloaded_pdf], date(2026, 10, 31), this_month_only=True, as_of=date(2026, 12, 10))
    imported.assert_not_called()


@pytest.mark.parametrize("as_of, expected", [(date(2026, 10, 31), date(2026, 9, 1)), (None, date(2026, 10, 1))])
def test_valuation_reference_month_follows_the_files_own_date_when_overridden(downloaded_pdf, db_session, as_of, expected):
    from app.services.analytics.fund_manager_layouts import SchemePage
    # Old file (as on 30 Sep, imported 20 Nov with --as-of): its ratios keep September so they go stale.
    # A current file (as on 30 Sep, imported 10 Oct): stored under the import month, as before.
    today = date(2026, 11, 20) if as_of else date(2026, 10, 10)
    with patch.object(cli, "extract_page_text", return_value=["As on September 30, 2026"] * 3), \
         patch.dict(cli.LAYOUTS, {"nippon": lambda text: SchemePage("Test Fund", [])}), \
         patch.object(cli, "import_pages", return_value=(3, 0)), \
         patch.object(cli, "import_reported_valuation") as stored:
        cli.run(db_session, "Nippon India Mutual Fund", [downloaded_pdf], today, this_month_only=True, as_of=as_of)
    assert stored.call_args.args[3] == (expected if as_of else today.replace(day=1))


def test_old_zerodha_name_imports_under_amfi_house_name(tmp_path, db_session):
    """The registry key follows AMFI's rename to "Zerodha CASE Mutual Fund"; the old name still works here."""
    f = tmp_path / "zerodha.pdf"
    f.write_bytes(b"%PDF-fake")
    with patch.object(cli, "extract_page_text", return_value=["page"] * 5), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(True, "ok")), \
         patch.object(cli, "import_pages", return_value=(1, 0)) as imported:
        cli.run(db_session, "Zerodha Mutual Fund", [f], today=date(2026, 10, 12), this_month_only=True)
    assert imported.call_args.args[1] == "Zerodha CASE Mutual Fund"


def test_a_rejected_file_is_recorded_as_a_quietly_failing_part(tmp_path, db_session):
    # 21 Dec 2026: seven houses were rejected as not_a_factsheet and nobody was told.
    f = tmp_path / "kotak.pdf"
    f.write_bytes(b"%PDF-fake")
    with patch.object(cli, "extract_page_text", return_value=["page"] * 5), \
         patch.object(cli, "looks_like_current_factsheet", return_value=(False, "not_a_factsheet")), \
         patch("app.services.admin.degraded.record_degraded") as record, pytest.raises(SystemExit):
        cli.run(db_session, "Kotak Mahindra Mutual Fund", [f], today=date(2026, 10, 12))
    record.assert_called_once_with("By-hand factsheet import", "not_a_factsheet", "Kotak Mahindra Mutual Fund", "kotak.pdf")


def _hdfc(db, monkeypatch, text, period, today):
    from app.models.reference import Scheme
    from app.services.analytics.fund_debt_layouts import DebtReading
    from app.services.analytics.fund_manager_layouts import SchemePage
    if db.query(Scheme).count() == 0:
        db.add(Scheme(name='HDFC Synthetic Fund', base_name='HDFC Synthetic Fund', amc_name='HDFC Mutual Fund', sebi_category='Debt'))
        db.commit()
    monkeypatch.setattr(cli, 'extract_page_text', lambda data: [text])
    monkeypatch.setattr(cli, 'extract_page_words', lambda data: [[]])
    monkeypatch.setitem(cli.LAYOUTS, 'hdfc', lambda page: SchemePage('HDFC Synthetic Fund', [{'name': 'Invented Manager'}]))
    monkeypatch.setattr(cli, 'read_debt_numbers', lambda *a: [SimpleNamespace(heading='HDFC Synthetic Fund', ytm=Decimal('7.00'),
        modified_duration=None, macaulay_duration=None, average_maturity=None, source_file='good.pdf', page=1)])
    benchmarks = []
    monkeypatch.setattr(cli, 'import_benchmarks', lambda *a: benchmarks.append(a))
    result = cli.import_factsheets(db, 'HDFC Mutual Fund', [('good.pdf', b'%PDF')], period=period, today=today, quiet=True)
    db.flush()
    return result, benchmarks


@pytest.mark.parametrize('text,want', [
    ('Data as on October 31, 2026. NAV as on November 3, 2026', 'wrong_month'),
    ('Data as on November 30, 2026. NAV as on December 3, 2026', 'ok'),
    ('Data as on November 30, 2026', 'ok'),
    ('Data as on November 27, 2026', 'ok'),
    ('Data as on December 31, 2026', 'wrong_month')])
def test_factsheet_month_allows_a_later_nav_date(db_session, monkeypatch, text, want):
    result, _ = _hdfc(db_session, monkeypatch, text, date(2026, 11, 30), date(2027, 1, 5))
    assert result.outcomes[0].result == want
    if want == 'ok':
        assert result.outcomes[0].date_found == date(2026, 11, 30)


def test_uploaded_debt_numbers_carry_the_month_of_the_factsheet(db_session, monkeypatch):
    from app.models.reference import SchemeReportedValuation
    _hdfc(db_session, monkeypatch, 'Data as on November 30, 2026', date(2026, 11, 30), date(2026, 12, 9))
    assert db_session.query(SchemeReportedValuation).one().reference_period == date(2026, 11, 30)


def test_an_older_factsheet_leaves_the_benchmarks_alone(db_session, monkeypatch):
    _, first = _hdfc(db_session, monkeypatch, 'Data as on November 30, 2026', date(2026, 11, 30), date(2026, 12, 9))
    _, older = _hdfc(db_session, monkeypatch, 'Data as on October 31, 2026', date(2026, 10, 31), date(2026, 12, 9))
    assert len(first) == 1 and older == []
