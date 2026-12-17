"""The print browser's address must carry what each print page reads (QA fixes, 17 Dec 2026)."""
from app.services.export.render import print_url


def test_document_page_gets_the_job_id_parameter():
    url = print_url("https://app.example", "/print/document", "tok.en", "b3B0cw", "abc123")
    assert url == "https://app.example/print/document#pass=tok.en&opts=b3B0cw&job=abc123"


def test_report_page_address_is_unchanged():
    url = print_url("https://app.example/", "/print/report", "tok.en", "b3B0cw", "abc123")
    assert url == "https://app.example/print/report#pass=tok.en&opts=b3B0cw"


def test_failure_log_path_holds_no_host_query_or_ids():
    from app.services.export.render import diag_path
    url = "https://api.example/reports/jobs/0123456789abcdef0123456789abcdef/document?x=secret#frag"
    assert diag_path(url) == "/reports/jobs/{id}/document"
    assert diag_path("https://a.b/household-members/123e4567-e89b-12d3-a456-426614174000/tax-gains") == "/household-members/{id}/tax-gains"


def test_guard_notes_blocked_and_refused_requests_without_secrets():
    import asyncio
    from types import SimpleNamespace
    from app.services.export.render import network_guard
    diag: list[str] = []
    handler, blocked = network_guard("https://fe.example", "https://api.example", "proof", diag)

    class Route:
        def __init__(self, url, status=None):
            self.request = SimpleNamespace(url=url, headers={}, is_navigation_request=lambda: False)
            self.status = status
            self.aborted = False
        async def abort(self): self.aborted = True
        async def continue_(self, **k): pass
        async def fetch(self, **k): return SimpleNamespace(status=self.status)
        async def fulfill(self, **k): pass

    asyncio.run(handler(Route("https://elsewhere.example/x?t=1")))
    asyncio.run(handler(Route("https://api.example/holdings?token=abc", status=403)))
    assert diag == ["blocked /x", "403 /holdings"] and blocked[0] == 1
