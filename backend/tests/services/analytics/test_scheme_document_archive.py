from datetime import date
from io import BytesIO
from unittest.mock import Mock

import pytest

from app.services.analytics import portfolio_disclosure_client as storage
from app.services.explore import scheme_facts_extract as facts


@pytest.fixture(autouse=True)
def fresh_run(monkeypatch):
    monkeypatch.setattr(storage, "_RAW_ARCHIVE_DISABLED", False)


def test_download_saves_factsheet_under_key(monkeypatch):
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "fixture-bucket")
    bucket = Mock()
    monkeypatch.setattr(storage, "build_s3_client", lambda: bucket)
    assert storage.save_scheme_document("Aurora Mutual Fund", "factsheet", date(2026, 9, 1),
                                        r"folder\../aurora.pdf", b"%PDF fixture")
    bucket.put_object.assert_called_once_with(
        Bucket="fixture-bucket", Key="scheme-docs/aurora-mutual-fund/factsheet/2026-09/aurora.pdf",
        Body=b"%PDF fixture")
    saved = bucket.put_object.call_args.kwargs
    bucket.get_paginator.return_value.paginate.return_value = [
        {"Contents": [{"Key": saved["Key"]}]}]
    bucket.get_object.return_value = {"Body": BytesIO(saved["Body"])}
    monkeypatch.setattr(facts, "build_s3_client", lambda: bucket)
    source = facts.S3DocumentSource("fixture-bucket")
    doc, = source.list_documents()
    assert (doc.amc_key, doc.kind, doc.month) == ("aurora-mutual-fund", "factsheet", date(2026, 9, 1))
    assert source.read(doc) == b"%PDF fixture"


def test_save_failure_disables_rest_of_run(monkeypatch, caplog):
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "fixture-bucket")
    bucket = Mock()
    bucket.put_object.side_effect = RuntimeError("offline")
    monkeypatch.setattr(storage, "build_s3_client", lambda: bucket)
    for _ in range(2):
        assert storage.save_scheme_document("aurora", "factsheet", date(2026, 9, 1), "a.pdf", b"raw") is False
    assert bucket.put_object.call_count == 1
    assert "offline" in caplog.text


def test_no_bucket_configured_skips_quietly(monkeypatch, caplog):
    monkeypatch.delenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", raising=False)
    factory = Mock(side_effect=AssertionError("network"))
    monkeypatch.setattr(storage, "build_s3_client", factory)
    assert storage.save_scheme_document("aurora", "factsheet", date(2026, 9, 1), "a.pdf", b"raw") is False
    factory.assert_not_called()
    assert not caplog.records


@pytest.mark.parametrize("filename,expected", [("..", "disclosure.bin"),
                                               ("x" * 300 + ".pdf", "x" * 196 + ".pdf")])
def test_filename_is_safe_and_bounded(monkeypatch, filename, expected):
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "fixture-bucket")
    bucket = Mock()
    monkeypatch.setattr(storage, "build_s3_client", lambda: bucket)
    assert storage.save_scheme_document("aurora", "factsheet", date(2026, 9, 1), filename, b"raw")
    assert bucket.put_object.call_args.kwargs["Key"].endswith("/" + expected)


@pytest.mark.parametrize("kind", ["factsheet", "raw disclosure"])
def test_archive_failure_log_names_document_kind(monkeypatch, caplog, kind):
    monkeypatch.setenv("PORTFOLIO_DISCLOSURE_ARCHIVE_BUCKET", "fixture-bucket")
    bucket = Mock()
    bucket.put_object.side_effect = RuntimeError("offline")
    monkeypatch.setattr(storage, "build_s3_client", lambda: bucket)
    if kind == "factsheet":
        storage.save_scheme_document("aurora", "factsheet", date(2026, 9, 1), "a.pdf", b"raw")
    else:
        storage.save_raw_disclosure("aurora", date(2026, 9, 1), "a.xlsx", b"raw")
    assert f"{kind} archive failed" in caplog.text
