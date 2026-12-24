import scripts.measure_release_staging as script


def _prepare(monkeypatch, *, users=("user-1",), fail=False):
    seen = {"removed": [], "args": None}
    monkeypatch.setattr(script.export_timing, "resolve_user", lambda email: list(users))
    monkeypatch.setattr(script.export_timing, "mint_session", lambda user: ("db", f"session-of-{user}", "secret-token"))
    monkeypatch.setattr(script.export_timing, "remove_minted_session", lambda db, sid: seen["removed"].append(sid))

    def measure(argv):
        import os
        assert os.environ["MEASURE_TOKEN"] == "secret-token"
        seen["args"] = argv
        if fail:
            raise RuntimeError("server gone")
        return 0

    monkeypatch.setattr(script.measure_pages, "main", measure)
    monkeypatch.setenv("QA_EMAIL", "invented@example.com")
    return seen


def test_measures_and_deletes_the_session_without_printing_it(monkeypatch, capsys):
    seen = _prepare(monkeypatch)
    assert script.main(["--repeat", "3"]) == 0
    assert seen["args"][seen["args"].index("--repeat") + 1] == "3"
    assert seen["removed"] == ["session-of-user-1"]
    out = capsys.readouterr().out
    assert "secret-token" not in out and "invented@example.com" not in out


def test_the_session_is_deleted_when_the_run_fails(monkeypatch):
    import pytest
    seen = _prepare(monkeypatch, fail=True)
    with pytest.raises(RuntimeError):
        script.main([])
    assert seen["removed"] == ["session-of-user-1"]


def test_stops_without_exactly_one_account(monkeypatch):
    seen = _prepare(monkeypatch, users=())
    assert script.main([]) == 1
    assert seen["args"] is None and seen["removed"] == []


def test_sip_rows_are_printed_without_member_names(monkeypatch, capsys):
    import httpx
    row = {"status": "stopped", "sip_date": "2026-08-05", "sip_amount": "4999.75", "series_count": 1,
           "scheme_name": "Invented Fund", "household_member_name": "ASHA"}
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"sips": [row]}))
    real = httpx.Client
    monkeypatch.setattr(script.httpx, "Client", lambda **kwargs: real(transport=transport, **kwargs))
    script.print_sips("http://test", "secret-token")
    out = capsys.readouterr().out
    assert "stopped" in out and "2026-08-05" in out and "Invented Fund" in out
    assert "ASHA" not in out and "secret-token" not in out
