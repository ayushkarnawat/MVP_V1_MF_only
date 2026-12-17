"""The print browser's address must carry what each print page reads (QA fixes, 17 Dec 2026)."""
from app.services.export.render import print_url


def test_document_page_gets_the_job_id_parameter():
    url = print_url("https://app.example", "/print/document", "tok.en", "b3B0cw", "abc123")
    assert url == "https://app.example/print/document#pass=tok.en&opts=b3B0cw&job=abc123"


def test_report_page_address_is_unchanged():
    url = print_url("https://app.example/", "/print/report", "tok.en", "b3B0cw", "abc123")
    assert url == "https://app.example/print/report#pass=tok.en&opts=b3B0cw"
