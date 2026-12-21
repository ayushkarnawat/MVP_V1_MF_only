from datetime import date
from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader, PdfWriter

from app.services.vault.reading import WrongPassword, is_cas_text, read_document, safety_check, unlock

FIXTURES = Path(__file__).resolve().parents[2] / "fixtures/vault"
REALISTIC = Path(__file__).resolve().parents[4] / "Docs/CAS Files/synthetic/pdfs/realistic"


def test_cas_and_ecas_classified_cas_whatever_the_name():
    paths = sorted(REALISTIC.glob("*.pdf"))
    assert len(paths) == 5
    for path in paths:
        data = path.read_bytes()
        # Classification consumes content only; the caller may name every file SOA_2210.pdf.
        assert read_document(data, "application/pdf", password="MF@123").doc_class == "cas"
    for text in ("NSDL Consolidated Account Statement", "CDSL e-CAS\nConsolidated Account Statement", "Consolidated Mutual Fund Account Statement"):
        assert is_cas_text(text)
    assert not is_cas_text("CAMS Statement of Account\nFolio No: 2210")


def test_soa_reads_issuer_folio_period():
    r = read_document((FIXTURES / "invented_soa.pdf").read_bytes(), "application/pdf")
    assert (r.doc_class, r.issuer, r.folio_numbers, r.period_from, r.period_to) == ("soa", "CAMS", ("2210",), date(2026, 10, 1), date(2026, 10, 31))
    assert r.pages == 1 and not r.locked
    assert r.pan_hash and r.pan_masked == "AB******4F"
    assert r.investor_name == "Invented Investor"
    assert r.scheme_hint == "Alpha Flexi Cap"
    assert read_document((FIXTURES / "invented_gains.pdf").read_bytes(), "application/pdf").doc_class == "gains"


def test_locked_unlock_round_trip_and_wrong_password():
    writer = PdfWriter(clone_from=BytesIO((FIXTURES / "invented_soa.pdf").read_bytes()))
    writer.encrypt("invented-password")
    out = BytesIO()
    writer.write(out)
    data = out.getvalue()
    assert read_document(data, "application/pdf").locked
    assert read_document(data, "application/pdf", password="invented-password").doc_class == "soa"
    plain = unlock(data, "invented-password")
    assert not PdfReader(BytesIO(plain)).is_encrypted
    assert read_document(plain, "application/pdf").folio_numbers == ("2210",)
    with pytest.raises(WrongPassword, match="Wrong PDF password"):
        unlock(data, "wrong")


def test_active_content_and_exe_refused():
    data = (FIXTURES / "invented_soa.pdf").read_bytes()
    assert safety_check(data, "statement.pdf.exe", "application/pdf", max_bytes=10**6) == "not_pdf_or_image"
    assert safety_check(data, "statement.pdf", "application/pdf", max_bytes=1) == "too_large"
    assert safety_check(data, "statement.pdf", "application/pdf", max_bytes=10**6) is None
    writer = PdfWriter(clone_from=BytesIO(data))
    writer.add_js("app.alert('invented')")
    out = BytesIO()
    writer.write(out)
    assert safety_check(out.getvalue(), "statement.pdf", "application/pdf", max_bytes=10**6) == "active_content"
    writer = PdfWriter(clone_from=BytesIO(data))
    writer.add_attachment("invented.txt", b"payload")
    out = BytesIO()
    writer.write(out)
    assert safety_check(out.getvalue(), "statement.pdf", "application/pdf", max_bytes=10**6) == "active_content"
    writer = PdfWriter()
    for _ in range(201):
        writer.add_blank_page(100, 100)
    out = BytesIO()
    writer.write(out)
    assert safety_check(out.getvalue(), "statement.pdf", "application/pdf", max_bytes=10**6) == "too_many_pages"


def test_photo_is_unreadable():
    assert read_document(b"invented image", "image/png").doc_class == "unreadable"
    assert safety_check(b"MZ", "photo.png", "image/png", max_bytes=100) == "not_pdf_or_image"


def test_no_pan_or_name_in_logs(caplog):
    read_document((FIXTURES / "invented_soa.pdf").read_bytes(), "application/pdf")
    assert "ABCDE1234F" not in caplog.text
    assert "Invented Investor" not in caplog.text
