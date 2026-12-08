from datetime import date
from unittest.mock import Mock

import pytest

from app.services.analytics import amfi_factsheet_client as client
from app.services.analytics import portfolio_disclosure_client as storage
from app.services.analytics.fund_manager_resolvers import ResolverEntry, ResolverKind
from app.services.explore.scheme_facts_extract import Document


@pytest.fixture
def archive(monkeypatch):
    monkeypatch.setattr(storage, "_RAW_ARCHIVE_DISABLED", False)
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "fixture-bucket")
    bucket = Mock()
    monkeypatch.setattr(storage, "build_s3_client", lambda: bucket)
    entry = ResolverEntry(ResolverKind.STATIC_LINK, "Aurora AMC")
    monkeypatch.setattr(client, "AMC_RESOLVERS", {"Aurora Mutual Fund": entry})
    return entry, bucket


@pytest.mark.parametrize("path,month,filename", [
    ("factsheet-September-2026.pdf", date(2026, 9, 1), "factsheet-September-2026.pdf"),
    ("download?id=fixture", date(2026, 10, 1), "download.pdf"),
    ("", date(2026, 10, 1), "factsheet.pdf"),
])
def test_download_saves_factsheet_under_key(archive, path, month, filename):
    entry, bucket = archive
    client._save_factsheet_pdf(entry, "https://example.test/" + path,
                              date(2026, 10, 10), b"%PDF fixture")
    key = f"scheme-docs/aurora-mutual-fund/factsheet/{month:%Y-%m}/{filename}"
    bucket.put_object.assert_called_once_with(Bucket="fixture-bucket", Key=key, Body=b"%PDF fixture")
    assert Document.from_key(key, "fixture-bucket").month == month


@pytest.mark.parametrize("failure", [False, RuntimeError("offline")])
def test_save_failure_is_best_effort(archive, monkeypatch, failure):
    entry, _ = archive
    save = Mock(return_value=failure)
    if isinstance(failure, Exception):
        save.side_effect = failure
    monkeypatch.setattr(storage, "save_scheme_document", save)
    assert client._save_factsheet_pdf(entry, "https://example.test/a.pdf",
                                      date(2026, 10, 10), b"%PDF fixture") is None
    save.assert_called_once()


def test_no_bucket_configured_skips_quietly(archive, monkeypatch, caplog):
    entry, bucket = archive
    monkeypatch.delenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET")
    client._save_factsheet_pdf(entry, "https://example.test/a.pdf",
                              date(2026, 10, 10), b"%PDF fixture")
    bucket.put_object.assert_not_called()
    assert not caplog.records


@pytest.mark.parametrize("filename", ["September-2026-20991.pdf", "January-2014.pdf",
                                      "November-2026.pdf", "January-2027.pdf"])
def test_invalid_or_future_month_uses_injected_job_month(archive, filename):
    entry, bucket = archive
    client._save_factsheet_pdf(entry, "https://example.test/" + filename,
                              date(2026, 10, 10), b"%PDF fixture")
    key = bucket.put_object.call_args.kwargs["Key"]
    assert Document.from_key(key, "fixture-bucket").month == date(2026, 10, 1)


def test_oversized_document_is_skipped_before_upload(archive, caplog):
    from app.services.explore.scheme_facts_extract import MAX_DOCUMENT_BYTES
    entry, bucket = archive
    client._save_factsheet_pdf(entry, "https://example.test/a.pdf",
                              date(2026, 10, 10), b"%PDF" + b"x" * MAX_DOCUMENT_BYTES)
    assert bucket.put_object.call_count == 0
    assert "WARNING" in caplog.text and "factsheet" in caplog.text
