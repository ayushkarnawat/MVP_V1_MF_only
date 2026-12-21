from datetime import date
from unittest.mock import Mock

import pytest

from app.services.analytics import portfolio_disclosure_client as client


@pytest.fixture(autouse=True)
def fresh_archive_run(monkeypatch):
    monkeypatch.setattr(client, "_RAW_ARCHIVE_DISABLED", False, raising=False)


@pytest.mark.parametrize("filename,expected", [
    ("..", "disclosure.bin"),
    (".", "disclosure.bin"),
    ("", "disclosure.bin"),
    ("a/../b.xlsx", "b.xlsx"),
    ("a" * 300 + ".xlsx", "a" * 195 + ".xlsx"),
    ("मासिक-पोर्टफोलियो.xlsx", "मासिक-पोर्टफोलियो.xlsx"),
])
def test_archive_filename_is_safe_and_bounded(monkeypatch, filename, expected):
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "private-test")
    storage = Mock()
    monkeypatch.setattr(client, "build_s3_client", lambda: storage)
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), filename, b"raw") is True
    assert storage.put_object.call_args.kwargs["Key"] == f"portfolio-disclosures/alpha/2026-09/{expected}"


def test_first_archive_failure_disables_later_uploads(monkeypatch):
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "private-test")
    storage = Mock()
    storage.put_object.side_effect = RuntimeError("offline")
    factory = Mock(return_value=storage)
    monkeypatch.setattr(client, "build_s3_client", factory)
    for filename in ("first.xlsx", "second.xlsx"):
        assert client.save_raw_disclosure("alpha", date(2026, 9, 30), filename, b"raw") is False
    factory.assert_called_once_with()
    storage.put_object.assert_called_once()


def test_no_bucket_disables_later_uploads_in_run(monkeypatch):
    monkeypatch.delenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", raising=False)
    factory = Mock()
    monkeypatch.setattr(client, "build_s3_client", factory)
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), "first.xlsx", b"raw") is False
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "private-test")
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), "second.xlsx", b"raw") is False
    factory.assert_not_called()


def test_refresh_resets_archive_failure_flag(db_session, monkeypatch):
    import asyncio
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "private-test")
    factory = Mock(side_effect=RuntimeError("offline"))
    monkeypatch.setattr(client, "build_s3_client", factory)
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), "first.xlsx", b"raw") is False
    storage = Mock()
    factory.side_effect = None
    factory.return_value = storage
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), "same-run.xlsx", b"raw") is False
    assert factory.call_count == 1
    monkeypatch.setattr(client, "AMC_DISCLOSURE_RESOLVERS", {})
    asyncio.run(client.refresh_portfolio_disclosures(db_session, today=date(2026, 10, 3)))
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), "next.xlsx", b"raw") is True
    assert factory.call_count == 2
    storage.put_object.assert_called_once()


def test_client_construction_failure_never_raises(monkeypatch, caplog):
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "private-test")
    factory = Mock(side_effect=RuntimeError("construction failed"))
    monkeypatch.setattr(client, "build_s3_client", factory)
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), "file.xls", b"raw") is False
    factory.assert_called_once_with()
    assert "construction failed" in caplog.text


def test_success_file_is_saved_under_key(monkeypatch):
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "private-test")
    storage = Mock()
    monkeypatch.setattr(client, "build_s3_client", lambda: storage, raising=False)
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), "file.xls", b"raw") is True
    storage.put_object.assert_called_once_with(
        Bucket="private-test", Key="portfolio-disclosures/alpha/2026-09/file.xls", Body=b"raw")


def test_upload_failure_returns_false_and_logs_warning(monkeypatch, caplog):
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "private-test")
    storage = Mock()
    storage.put_object.side_effect = RuntimeError("offline")
    monkeypatch.setattr(client, "build_s3_client", lambda: storage, raising=False)
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), "file.xls", b"raw") is False
    assert "WARNING" in caplog.text and "offline" in caplog.text


def test_no_bucket_configured_skips_quietly(monkeypatch, caplog):
    monkeypatch.delenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", raising=False)
    storage = Mock(side_effect=AssertionError("network"))
    monkeypatch.setattr(client, "build_s3_client", storage, raising=False)
    assert client.save_raw_disclosure("alpha", date(2026, 9, 30), "file.xls", b"raw") is False
    storage.assert_not_called()
    assert not caplog.records
