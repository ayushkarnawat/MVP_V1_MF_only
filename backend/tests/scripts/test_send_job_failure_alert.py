import io

from scripts import send_job_failure_alert as alert


def test_failure_message_is_unchanged():
    assert alert.build_message("nav-daily", "1", "boom") == (
        "[LeapSwitch staging] nav-daily failed (exit 1)",
        "nav-daily exited 1 on LeapSwitch staging.\n\nLast output:\nboom",
    )


def test_attention_message_lists_the_lines_and_says_exit_was_zero():
    line = "FILINGS_BOOK_VALUE_ALERT many_stocks_skipped skipped=9 considered=20"
    subject, body = alert.build_message("filings-book-value", "ATTENTION", line)
    assert subject == "[LeapSwitch staging] filings-book-value needs attention"
    assert line in body and "finished with exit 0" in body


def test_attention_body_is_capped_at_8000_characters():
    _, body = alert.build_message("job", "ATTENTION", "A_ALERT " + "x" * 20000)
    assert len(body) == 8000 and "A_ALERT" in body


def test_main_attention_mode_needs_no_exit_code_number(monkeypatch):
    sent = []

    class Provider:
        def send_email(self, **message):
            sent.append(message)

    monkeypatch.setattr(alert, "SesEmailProvider", Provider)
    monkeypatch.setattr(alert.settings, "email_delivery_mode", "ses")
    monkeypatch.setenv("OPS_ALERT_EMAIL", "ops@example.test")
    monkeypatch.setattr(alert.sys, "argv", ["send_job_failure_alert.py", "job", "ATTENTION"])
    monkeypatch.setattr(alert.sys, "stdin", io.StringIO("SOURCE_MOVED source=nse from=a to=b"))
    assert alert.main() == 0
    assert len(sent) == 1 and sent[0]["subject"] == "[LeapSwitch staging] job needs attention"
    assert "SOURCE_MOVED" in sent[0]["body"]


def test_host_label_is_used_in_both_message_modes():
    for code in ("1", "ATTENTION"):
        subject, body = alert.build_message("job", code, "line", host_label="test host")
        assert subject.startswith("[test host]") and "on test host." in body
