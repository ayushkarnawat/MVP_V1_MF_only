import asyncio
from dataclasses import replace

import httpx
import pytest

from app.services.source_watch.check import ProbeResult, diff, probe
from app.services.source_watch.registry import SourceEntry, SourceKind

ENTRY = SourceEntry("test", "https://old.example/private?token=hidden", "old.example", SourceKind.JSON, "Test feed", json_keys=("a", "b"))


def test_unchanged_source_is_none():
    assert diff(ENTRY, ProbeResult(200, "old.example", SourceKind.JSON, (), None)) is None


def test_404_is_a_status_change():
    assert diff(ENTRY, ProbeResult(404, "old.example", SourceKind.HTML, (), None)) == "status_404"


def test_known_blocked_source_with_its_steady_403_is_unchanged():
    entry = replace(ENTRY, expected_status=403, kind=SourceKind.HTML, json_keys=())
    assert diff(entry, ProbeResult(403, "old.example", SourceKind.HTML, (), None)) is None


def test_html_where_json_was_expected_is_kind_changed():
    assert diff(ENTRY, ProbeResult(200, "old.example", SourceKind.HTML, (), None)) == "kind_changed:html"


def test_json_key_missing_is_keys_missing():
    assert diff(ENTRY, ProbeResult(200, "old.example", SourceKind.JSON, ("a", "b"), None)) == "keys_missing:a,b"


def test_transport_error_is_unreachable_and_regional_host_matches():
    assert diff(ENTRY, ProbeResult(None, None, None, (), "unreachable")) == "unreachable"
    entry = replace(ENTRY, expected_host="sns.*.amazonaws.com")
    assert diff(entry, ProbeResult(200, "sns.ap-south-1.amazonaws.com", SourceKind.JSON, (), None)) is None


def _probe(handler, entry=ENTRY):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=True) as client:
            return await probe(entry, client)
    return asyncio.run(go())


def test_probe_does_not_follow_redirects_and_reports_the_new_host():
    calls = []
    result = _probe(lambda request: calls.append(request) or httpx.Response(301, headers={"Location": "https://new.example/private?token=hidden"}))
    assert len(calls) == 1 and (result.status, result.host) == (301, "new.example")
    assert diff(ENTRY, result) == "moved_to:new.example"


def test_relative_redirect_keeps_the_request_host():
    result = _probe(lambda request: httpx.Response(302, headers={"Location": "/next?token=hidden"}))
    assert result.host == "old.example" and diff(ENTRY, result) == "status_302"


@pytest.mark.parametrize("content_type,body,kind", [
    ("application/json", b'<html>blocked</html>', SourceKind.HTML),
    ("text/plain", b'%PDF-1.7', SourceKind.PDF),
    ("application/octet-stream", b'PK\x03\x04rest', SourceKind.ZIP),
    ("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", b'PK\x03\x04rest', SourceKind.EXCEL),
    ("text/plain", b'{"a":1,"b":2}', SourceKind.JSON),
    ("text/csv", b'a,b\n1,2', SourceKind.CSV),
    ("text/plain", b'plain text', SourceKind.TEXT),
])
def test_probe_uses_content_type_and_magic_bytes(content_type, body, kind):
    result = _probe(lambda request: httpx.Response(200, headers={"Content-Type": content_type}, content=body))
    assert result.kind == kind


@pytest.mark.parametrize("payload,missing", [
    ({"a": 1}, ("b",)), ([{"a": 1, "b": 2}], ()),
    ({"data": [{"a": 1, "b": 2}]}, ()),
    ([{"a": 1, "b": 2}, {"a": 1}], ("b",)),
])
def test_probe_checks_json_fields(payload, missing):
    result = _probe(lambda request: httpx.Response(200, json=payload))
    assert result.missing_keys == missing


def test_probe_reads_at_most_64_kib_and_closes_stream():
    class Stream(httpx.AsyncByteStream):
        read = 0
        closed = False

        async def __aiter__(self):
            for _ in range(100):
                self.read += 4096
                yield b'x' * 4096

        async def aclose(self):
            self.closed = True

    stream = Stream()
    _probe(lambda request: httpx.Response(200, stream=stream, headers={"Content-Type": "text/plain"}))
    assert stream.read <= 65536 and stream.closed


def test_timeout_keeps_exception_text_out_of_the_result():
    def handler(request):
        raise httpx.ConnectTimeout("private token=hidden", request=request)
    result = _probe(handler)
    assert result.error == "unreachable" and "hidden" not in repr(result)


# fix2-alerts: the niftyindices, Axis, BOI and Trust endpoints only answer a POST. A bare GET came
# back 302 (to an error page), 404, 500 and 405/406 and e-mailed every day.
def test_post_entry_sends_its_json_body():
    seen = []
    entry = replace(ENTRY, method="POST", body='{"cinfo": "x"}', json_keys=())

    def handler(request):
        seen.append((request.method, request.content, request.headers.get("Content-Type")))
        return httpx.Response(200, json=[{"a": 1}])

    result = _probe(handler, entry)
    assert seen == [("POST", b'{"cinfo": "x"}', "application/json")]
    assert diff(entry, result) is None


def test_get_entry_sends_no_body():
    seen = []
    _probe(lambda request: seen.append((request.method, request.content)) or httpx.Response(200, json={"a": 1, "b": 2}))
    assert seen == [("GET", b"")]


def test_entry_without_a_kind_accepts_any_body():
    # Bare-host probes (S3 bucket root, SNS host, Yahoo cookie host) only show that the host answers.
    entry = replace(ENTRY, kind=None, expected_status=403, json_keys=())
    assert diff(entry, ProbeResult(403, "old.example", None, (), None)) is None
    assert diff(entry, ProbeResult(403, "old.example", SourceKind.HTML, (), None)) is None
    assert diff(entry, ProbeResult(200, "old.example", None, (), None)) == "status_200"
