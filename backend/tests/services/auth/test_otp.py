from datetime import datetime, timedelta, timezone
from inspect import signature
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.auth import OtpRequest
from app.services.auth.otp import (
    MAX_ATTEMPTS,
    OtpVerificationError,
    create_otp_request,
    delete_otp_requests_for_identifiers,
    verify_otp,
)


def _session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    from tests.conftest import seed_security_kind
    seed_security_kind(engine)
    return sessionmaker(autoflush=False, bind=engine)()


def test_head_change_code_cannot_sign_anyone_in():
    db = _session()
    _, raw_otp = create_otp_request(
        db, "+919999999999", purpose="head_change", ttl_minutes=10
    )

    with pytest.raises(OtpVerificationError, match="No pending"):
        verify_otp(db, "+919999999999", raw_otp, purpose="login")


def test_login_code_cannot_confirm_a_head_change():
    db = _session()
    _, raw_otp = create_otp_request(db, "+919999999999")

    with pytest.raises(OtpVerificationError, match="No pending"):
        verify_otp(db, "+919999999999", raw_otp, purpose="head_change")


def test_null_purpose_on_an_old_row_means_sign_in():
    db = _session()
    request, raw_otp = create_otp_request(db, "+919999999999")
    request.purpose = None
    db.commit()

    verified = verify_otp(db, "+919999999999", raw_otp)

    assert verified.verified_at is not None


def test_ttl_is_10_minutes_for_head_change_and_5_for_login():
    db = _session()
    login, _ = create_otp_request(db, "+919999999999")
    head_change, _ = create_otp_request(
        db, "+918888888888", purpose="head_change", ttl_minutes=10
    )

    assert login.expires_at - login.created_at == timedelta(minutes=5)
    assert head_change.expires_at - head_change.created_at == timedelta(minutes=10)


def test_stub_mode_returns_the_code_for_sms_and_email_and_ses_mode_does_not_return_it(monkeypatch):
    import app.services.auth.otp as otp_module

    db = _session()
    monkeypatch.setattr(otp_module.settings, "otp_delivery_mode", "stub")
    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "stub")
    _, sms_code = create_otp_request(db, "+919999999999", purpose="login")
    _, email_code = create_otp_request(
        db, "stub@example.com", channel="email", purpose="login"
    )

    class FakeProvider:
        def send_email(self, to, subject, body, html_body=None):
            pass

    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "ses")
    monkeypatch.setattr(otp_module, "get_email_provider", lambda: FakeProvider())
    _, ses_code = create_otp_request(
        db, "ses@example.com", channel="email", purpose="login"
    )

    assert sms_code is not None
    assert email_code is not None
    assert ses_code is None


def test_purpose_and_commit_are_keyword_only_without_renaming_existing_parameters():
    create_parameters = list(signature(create_otp_request).parameters.values())
    verify_parameters = list(signature(verify_otp).parameters.values())

    assert [parameter.name for parameter in create_parameters[:5]] == [
        "db", "identifier", "channel", "metadata", "consent_snapshot"
    ]
    assert [parameter.name for parameter in verify_parameters[:4]] == [
        "db", "identifier", "otp", "channel"
    ]
    for parameters in (create_parameters, verify_parameters):
        purpose = next(parameter for parameter in parameters if parameter.name == "purpose")
        commit = next(parameter for parameter in parameters if parameter.name == "commit")
        assert purpose.kind.name == "KEYWORD_ONLY" and purpose.default == "login"
        assert commit.kind.name == "KEYWORD_ONLY" and commit.default is True
    email_content = next(
        parameter for parameter in create_parameters if parameter.name == "email_content"
    )
    assert email_content.kind.name == "KEYWORD_ONLY"
    assert email_content.default is None


def test_commit_can_be_deferred_for_create_and_verify(monkeypatch):
    db = _session()
    real_commit = db.commit
    commits = []
    monkeypatch.setattr(db, "commit", lambda: commits.append(True))

    _, raw_otp = create_otp_request(db, "+919999999999", commit=False)
    assert commits == []
    real_commit()

    verify_otp(db, "+919999999999", raw_otp, commit=False)
    assert commits == []


def test_create_otp_request_returns_raw_otp_in_stub_mode(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "otp_delivery_mode", "stub")
    db = _session()
    request, raw_otp = create_otp_request(db, "+919999999999")

    assert raw_otp is not None
    assert len(raw_otp) == 6
    assert raw_otp.isdigit()
    assert request.phone_number == "+919999999999"
    assert request.otp_hash != raw_otp


def test_create_otp_request_hides_otp_outside_stub_mode(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "otp_delivery_mode", "sms")
    db = _session()
    _, raw_otp = create_otp_request(db, "+919999999999")

    assert raw_otp is None


def test_verify_otp_succeeds_with_correct_code():
    db = _session()
    _, raw_otp = create_otp_request(db, "+919999999999")

    verified = verify_otp(db, "+919999999999", raw_otp)

    assert verified.verified_at is not None


def test_verify_otp_rejects_wrong_code_and_increments_attempts():
    db = _session()
    create_otp_request(db, "+919999999999")

    with pytest.raises(OtpVerificationError, match="Incorrect OTP"):
        verify_otp(db, "+919999999999", "000000")

    request = db.query(OtpRequest).filter_by(phone_number="+919999999999").one()
    assert request.attempt_count == 1


def test_verify_otp_locks_out_after_max_attempts():
    db = _session()
    create_otp_request(db, "+919999999999")

    for _ in range(MAX_ATTEMPTS):
        with pytest.raises(OtpVerificationError):
            verify_otp(db, "+919999999999", "000000")

    with pytest.raises(OtpVerificationError, match="Too many"):
        verify_otp(db, "+919999999999", "000000")


def test_verify_otp_rejects_expired_request():
    db = _session()
    request, raw_otp = create_otp_request(db, "+919999999999")
    request.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()

    with pytest.raises(OtpVerificationError, match="expired"):
        verify_otp(db, "+919999999999", raw_otp)


def test_verify_otp_rejects_unknown_phone_number():
    db = _session()

    with pytest.raises(OtpVerificationError, match="No pending"):
        verify_otp(db, "+910000000000", "123456")


def test_create_otp_request_allows_stub_mode_on_staging_postgres(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "otp_delivery_mode", "stub")
    monkeypatch.setattr(otp_module.settings, "database_url", "postgresql+psycopg2://x")
    monkeypatch.setattr(otp_module.settings, "environment", "staging")
    db = _session()

    _, raw_otp = create_otp_request(db, "+919999999999")

    assert raw_otp is not None


def test_create_otp_request_refuses_stub_mode_in_production_even_with_sqlite(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "otp_delivery_mode", "stub")
    monkeypatch.setattr(otp_module.settings, "database_url", "sqlite:///:memory:")
    monkeypatch.setattr(otp_module.settings, "environment", "production")
    db = _session()

    with pytest.raises(RuntimeError, match="not allowed in production"):
        create_otp_request(db, "+919999999999")


def test_verify_otp_uses_latest_request_when_multiple_exist():
    db = _session()
    first, _ = create_otp_request(db, "+919999999999")
    first.created_at = datetime.now(timezone.utc) - timedelta(seconds=61)
    db.commit()
    _, second_otp = create_otp_request(db, "+919999999999")

    verified = verify_otp(db, "+919999999999", second_otp)

    assert verified.verified_at is not None


def test_create_otp_request_throttles_rapid_repeat_requests(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "otp_delivery_mode", "stub")
    db = _session()
    create_otp_request(db, "+919999999999")

    with pytest.raises(otp_module.OtpRequestThrottledError, match="wait"):
        create_otp_request(db, "+919999999999")


@pytest.mark.parametrize(
    ("elapsed", "message_seconds", "retry_seconds"),
    [(timedelta(0), 60, 60), (timedelta(seconds=18), 42, 42),
     (timedelta(seconds=59, milliseconds=500), 0, 1),
     # 41.75 s are left: the old sentence keeps its own rounding down (41s) but the number must not unlock the button early.
     (timedelta(seconds=18, milliseconds=250), 41, 42)],
)
def test_throttle_error_carries_seconds_left(elapsed, message_seconds, retry_seconds):
    import app.services.auth.otp as otp_module

    now = datetime(2026, 11, 17, tzinfo=timezone.utc)
    db = _session()
    with patch.object(otp_module, "datetime", wraps=datetime) as clock:
        clock.now.side_effect = [now, now + elapsed]
        create_otp_request(db, "+919999999999")
        with pytest.raises(otp_module.OtpRequestThrottledError) as caught:
            create_otp_request(db, "+919999999999")

    assert str(caught.value) == f"Please wait {message_seconds}s before requesting another code."
    assert type(caught.value.retry_after_seconds) is int
    assert caught.value.retry_after_seconds == retry_seconds


def test_create_otp_request_allows_repeat_after_throttle_window_passes(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "otp_delivery_mode", "stub")
    db = _session()
    first, _ = create_otp_request(db, "+919999999999")
    first.created_at = datetime.now(timezone.utc) - timedelta(seconds=61)
    db.commit()

    request, raw_otp = create_otp_request(db, "+919999999999")

    assert raw_otp is not None  # did not raise


def test_create_otp_request_throttle_is_per_identifier():
    db = _session()
    create_otp_request(db, "+919999999999")

    request, raw_otp = create_otp_request(db, "+918888888888")  # different number, not throttled

    assert raw_otp is not None


# --- Email channel: mirrors every phone-channel case above (handoff spec §2) ---


def test_create_otp_request_email_channel_returns_raw_otp_in_stub_mode(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "stub")
    db = _session()
    request, raw_otp = create_otp_request(db, "person@example.com", channel="email")

    assert raw_otp is not None
    assert len(raw_otp) == 6
    assert raw_otp.isdigit()
    assert request.email == "person@example.com"
    assert request.phone_number is None
    assert request.otp_hash != raw_otp


def test_create_otp_request_email_channel_hides_otp_and_dispatches_outside_stub_mode(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "ses")
    monkeypatch.setattr(otp_module.settings, "database_url", "sqlite:///:memory:")

    sent = {}

    class FakeProvider:
        def send_email(self, to, subject, body, html_body=None):
            sent["to"] = to
            sent["subject"] = subject
            sent["body"] = body

    monkeypatch.setattr(otp_module, "get_email_provider", lambda: FakeProvider())
    db = _session()

    request, raw_otp = create_otp_request(db, "person@example.com", channel="email")

    assert raw_otp is None
    assert sent["to"] == "person@example.com"
    assert request.otp_hash != sent["body"]  # sanity: body isn't the raw hash


def test_create_otp_request_email_channel_passes_html_body_containing_the_otp(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "ses")
    monkeypatch.setattr(otp_module.settings, "database_url", "sqlite:///:memory:")
    monkeypatch.setattr(otp_module, "generate_otp", lambda: "555555")

    sent = {}

    class FakeProvider:
        def send_email(self, to, subject, body, html_body=None):
            sent["html_body"] = html_body

    monkeypatch.setattr(otp_module, "get_email_provider", lambda: FakeProvider())
    db = _session()

    create_otp_request(db, "person@example.com", channel="email")

    assert sent["html_body"] is not None
    assert "555555" in sent["html_body"]


def test_create_otp_request_accepts_custom_email_content(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "ses")
    monkeypatch.setattr(otp_module, "generate_otp", lambda: "555555")
    sent = {}

    class FakeProvider:
        def send_email(self, to, subject, body, html_body=None):
            sent.update(to=to, subject=subject, body=body, html_body=html_body)

    monkeypatch.setattr(otp_module, "get_email_provider", lambda: FakeProvider())
    content = otp_module.EmailContent(
        subject="Confirm this change.",
        text="Use {otp} to confirm this change.",
        headline="Your confirmation code is below.",
        note="This code expires in 10 minutes.",
    )

    create_otp_request(
        _session(),
        "person@example.com",
        channel="email",
        purpose="head_change",
        ttl_minutes=10,
        email_content=content,
    )

    assert sent["subject"] == "Confirm this change."
    assert sent["body"] == "Use 555555 to confirm this change."
    assert "Your confirmation code is below." in sent["html_body"]
    assert "This code expires in 10 minutes." in sent["html_body"]


def test_default_sign_in_email_payload_is_unchanged(monkeypatch):
    import app.services.auth.otp as otp_module
    from app.services.auth.email_templates import SUPPORT_EMAIL, otp_email_html

    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "ses")
    monkeypatch.setattr(otp_module, "generate_otp", lambda: "555555")
    sent = {}

    class FakeProvider:
        def send_email(self, to, subject, body, html_body=None):
            sent.update(to=to, subject=subject, body=body, html_body=html_body)

    monkeypatch.setattr(otp_module, "get_email_provider", lambda: FakeProvider())

    create_otp_request(_session(), "person@example.com", channel="email")

    assert sent == {
        "to": "person@example.com",
        "subject": "Your Unifolio verification code",
        "body": (
            "Your Unifolio verification code is 555555. It expires in 5 minutes. "
            f"If you didn't request it, contact us at {SUPPORT_EMAIL}."
        ),
        "html_body": otp_email_html("555555", 5),
    }


def test_create_otp_request_email_channel_raises_when_no_real_provider_configured(monkeypatch):
    import app.services.auth.otp as otp_module

    # "sms" isn't a real email-provider mode either (same placeholder the
    # phone-channel tests above use) -- anything other than "stub" or
    # "ses" has no EmailProvider behind it (email_provider.py).
    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "sms")
    monkeypatch.setattr(otp_module.settings, "database_url", "sqlite:///:memory:")
    db = _session()

    from app.services.auth.email_provider import NoEmailProviderConfiguredError

    with pytest.raises(NoEmailProviderConfiguredError):
        create_otp_request(db, "person@example.com", channel="email")


def test_create_otp_request_email_channel_does_not_dispatch_in_stub_mode(monkeypatch, caplog):
    import app.services.auth.otp as otp_module

    # Stub mode's "delivery" is the raw_otp echoed in the response, not a
    # second side channel -- mirrors how phone stub mode never dispatches
    # an SMS.
    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "stub")
    db = _session()
    with caplog.at_level("INFO"):
        create_otp_request(db, "person@example.com", channel="email")
    assert not any("StubEmailProvider" in record.message for record in caplog.records)


def test_verify_otp_email_channel_succeeds_with_correct_code():
    db = _session()
    _, raw_otp = create_otp_request(db, "person@example.com", channel="email")

    verified = verify_otp(db, "person@example.com", raw_otp, channel="email")

    assert verified.verified_at is not None


def test_verify_otp_email_channel_rejects_wrong_code_and_increments_attempts():
    db = _session()
    create_otp_request(db, "person@example.com", channel="email")

    with pytest.raises(OtpVerificationError, match="Incorrect OTP"):
        verify_otp(db, "person@example.com", "000000", channel="email")

    request = db.query(OtpRequest).filter_by(email="person@example.com").one()
    assert request.attempt_count == 1


def test_verify_otp_email_channel_locks_out_after_max_attempts():
    db = _session()
    create_otp_request(db, "person@example.com", channel="email")

    for _ in range(MAX_ATTEMPTS):
        with pytest.raises(OtpVerificationError):
            verify_otp(db, "person@example.com", "000000", channel="email")

    with pytest.raises(OtpVerificationError, match="Too many"):
        verify_otp(db, "person@example.com", "000000", channel="email")


def test_verify_otp_email_channel_rejects_expired_request():
    db = _session()
    request, raw_otp = create_otp_request(db, "person@example.com", channel="email")
    request.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()

    with pytest.raises(OtpVerificationError, match="expired"):
        verify_otp(db, "person@example.com", raw_otp, channel="email")


def test_verify_otp_email_channel_rejects_unknown_email():
    db = _session()

    with pytest.raises(OtpVerificationError, match="No pending"):
        verify_otp(db, "nobody@example.com", "123456", channel="email")


def test_create_otp_request_email_channel_throttles_rapid_repeat_requests(monkeypatch):
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "stub")
    db = _session()
    create_otp_request(db, "person@example.com", channel="email")

    with pytest.raises(otp_module.OtpRequestThrottledError, match="wait"):
        create_otp_request(db, "person@example.com", channel="email")


def test_create_otp_request_email_and_phone_channels_do_not_share_throttle_state():
    db = _session()
    create_otp_request(db, "+919999999999")  # phone

    # Same 60s window, but a different identifier/channel entirely -- not throttled.
    request, raw_otp = create_otp_request(db, "person@example.com", channel="email")

    assert raw_otp is not None


def test_verify_otp_email_and_phone_channels_do_not_cross_match_the_same_string():
    """A phone-channel OTP request for a string must not be verifiable via
    the email channel query path, and vice versa -- the two channels filter
    on different columns (handoff spec §2)."""
    db = _session()
    _, raw_otp = create_otp_request(db, "+919999999999")  # phone channel

    with pytest.raises(OtpVerificationError, match="No pending"):
        verify_otp(db, "+919999999999", raw_otp, channel="email")


def test_create_otp_request_refuses_stub_mode_in_production_for_email_channel(monkeypatch):
    import app.services.auth.otp as otp_module

    # Mirrors test_create_otp_request_refuses_stub_mode_in_production_even_with_sqlite
    # above, but for the email channel's own (now-independent) setting.
    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "stub")
    monkeypatch.setattr(otp_module.settings, "database_url", "sqlite:///:memory:")
    monkeypatch.setattr(otp_module.settings, "environment", "production")
    db = _session()

    with pytest.raises(RuntimeError, match="not allowed in production"):
        create_otp_request(db, "person@example.com", channel="email")


def test_phone_and_email_channels_use_independent_delivery_modes(monkeypatch):
    """The actual point of this plan: OTP_DELIVERY_MODE (phone) and
    EMAIL_DELIVERY_MODE (email) must not affect each other -- e.g. email can
    be switched to a real provider while phone stays in dev-stub mode (until
    a real SMS provider is added later), and vice versa."""
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "otp_delivery_mode", "stub")
    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "ses")
    monkeypatch.setattr(otp_module.settings, "database_url", "sqlite:///:memory:")

    sent = {}

    class FakeProvider:
        def send_email(self, to, subject, body, html_body=None):
            sent["to"] = to

    monkeypatch.setattr(otp_module, "get_email_provider", lambda: FakeProvider())
    db = _session()

    _, phone_raw_otp = create_otp_request(db, "+919999999999")
    _, email_raw_otp = create_otp_request(db, "person@example.com", channel="email")

    assert phone_raw_otp is not None  # phone stays in dev-echo stub mode
    assert email_raw_otp is None  # email is "live" -- no echo
    assert sent["to"] == "person@example.com"  # and actually dispatched via the real-provider path


def test_create_otp_request_does_not_persist_when_email_send_fails(monkeypatch):
    import app.services.auth.otp as otp_module
    from app.services.auth.email_provider import EmailSendError

    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "ses")

    class FailingProvider:
        def send_email(self, to, subject, body, html_body=None):
            raise EmailSendError("boom")

    monkeypatch.setattr(otp_module, "get_email_provider", lambda: FailingProvider())
    db = _session()

    with pytest.raises(EmailSendError):
        create_otp_request(db, "failed-send@example.com", channel="email")

    assert db.query(OtpRequest).filter_by(email="failed-send@example.com").first() is None


def test_create_otp_request_allows_immediate_retry_after_a_failed_send(monkeypatch):
    import app.services.auth.otp as otp_module
    from app.services.auth.email_provider import EmailSendError

    monkeypatch.setattr(otp_module.settings, "email_delivery_mode", "ses")

    attempt = {"count": 0}

    class FlakyThenWorkingProvider:
        def send_email(self, to, subject, body, html_body=None):
            attempt["count"] += 1
            if attempt["count"] == 1:
                raise EmailSendError("boom")

    monkeypatch.setattr(otp_module, "get_email_provider", lambda: FlakyThenWorkingProvider())
    db = _session()

    with pytest.raises(EmailSendError):
        create_otp_request(db, "retry@example.com", channel="email")

    # Immediately retrying (no 60s wait) must succeed, not raise
    # OtpRequestThrottledError -- the failed first attempt persisted nothing.
    request, raw_otp = create_otp_request(db, "retry@example.com", channel="email")
    assert request is not None


def test_conftest_forces_stub_delivery_modes_by_default():
    """Proves the autouse fixture in conftest.py is active: even though this
    test does zero monkeypatching itself, both delivery-mode settings must
    read "stub" -- this is what protects every other test from a local
    .env that has EMAIL_DELIVERY_MODE=ses set permanently."""
    from app.config import settings

    assert settings.otp_delivery_mode == "stub"
    assert settings.email_delivery_mode == "stub"


# --- FR-9 (auth-flow-redesign, 2026-09-28): retention -- upsert on resend,
# 30-day sweep, delete-by-value helper ---

from app.services.auth.device_info import RequestMetadata


def test_create_otp_request_stores_provided_metadata():
    db = _session()
    meta = RequestMetadata(ip_address="203.0.113.5", user_agent="ua-string", device_type="mobile")

    request, _ = create_otp_request(db, "+919999999999", metadata=meta)

    assert request.ip_address == "203.0.113.5"
    assert request.user_agent == "ua-string"
    assert request.device_type == "mobile"


def test_create_otp_request_defaults_metadata_to_none_when_omitted():
    db = _session()

    request, _ = create_otp_request(db, "+919999999999")

    assert request.ip_address is None
    assert request.device_id is None


def test_create_otp_request_resend_updates_existing_row_instead_of_inserting(monkeypatch):
    """FR-9 part 1: a resend after the throttle window must UPDATE the
    existing unverified row, not insert a second one -- bounds repeat
    attempts (typo, resend, ten retries) to one row per identifier."""
    db = _session()
    first, _ = create_otp_request(db, "+919999999999")
    first_id = first.id
    first.created_at = datetime.now(timezone.utc) - timedelta(seconds=61)
    db.commit()

    second, second_otp = create_otp_request(db, "+919999999999")

    assert second.id == first_id  # same row, not a new insert
    assert db.query(OtpRequest).filter_by(phone_number="+919999999999").count() == 1
    verified = verify_otp(db, "+919999999999", second_otp)
    assert verified.id == first_id


def test_create_otp_request_resend_reengages_throttle_for_the_next_resend(monkeypatch):
    """C1 fix (final review, 2026-09-28): upsert-on-resend must reset
    created_at, or the throttle -- measured from created_at -- never
    engages again once the first 60s window has passed, letting every
    later resend through immediately (a resend-flood / OTP-guessing
    regression on the live SES email channel)."""
    import app.services.auth.otp as otp_module

    monkeypatch.setattr(otp_module.settings, "otp_delivery_mode", "stub")
    db = _session()
    first, _ = create_otp_request(db, "+919999999999")
    first.created_at = datetime.now(timezone.utc) - timedelta(seconds=61)
    db.commit()

    create_otp_request(db, "+919999999999")  # accepted: past the throttle window

    with pytest.raises(otp_module.OtpRequestThrottledError, match="wait"):
        create_otp_request(db, "+919999999999")  # immediate resend -- must throttle again


def test_create_otp_request_resend_resets_attempt_count():
    db = _session()
    request, _ = create_otp_request(db, "+919999999999")
    with pytest.raises(OtpVerificationError):
        verify_otp(db, "+919999999999", "000000")
    assert request.attempt_count == 1
    request.created_at = datetime.now(timezone.utc) - timedelta(seconds=61)
    db.commit()

    resent, _ = create_otp_request(db, "+919999999999")

    assert resent.attempt_count == 0


def test_create_otp_request_resend_overwrites_metadata():
    db = _session()
    old_meta = RequestMetadata(device_type="mobile")
    request, _ = create_otp_request(db, "+919999999999", metadata=old_meta)
    request.created_at = datetime.now(timezone.utc) - timedelta(seconds=61)
    db.commit()

    new_meta = RequestMetadata(device_type="desktop")
    resent, _ = create_otp_request(db, "+919999999999", metadata=new_meta)

    assert resent.device_type == "desktop"


def test_create_otp_request_sweeps_unverified_rows_older_than_30_days():
    """FR-9 part 3: ordinary OTP-request traffic is the trigger -- no
    scheduled job. A stale, never-verified row from a different identifier
    is swept as a side effect of any otp_requests write."""
    db = _session()
    stale, _ = create_otp_request(db, "+918888888888")
    stale.expires_at = datetime.now(timezone.utc) - timedelta(days=31)
    db.commit()

    create_otp_request(db, "+919999999999")  # unrelated call triggers the sweep

    assert db.query(OtpRequest).filter_by(phone_number="+918888888888").first() is None


def test_create_otp_request_sweep_does_not_touch_verified_rows():
    db = _session()
    old, raw_otp = create_otp_request(db, "+918888888888")
    # NOTE (deviation from task-3-brief.md's literal test text): the brief
    # also set old.expires_at to 31-days-stale HERE, before verify_otp --
    # but verify_otp unconditionally rejects an already-expired OTP
    # (test_verify_otp_rejects_expired_request, pre-existing/unchanged by
    # this task), so that line made this test fail at verify_otp itself,
    # never reaching the sweep assertion below. Removed as an evident
    # copy/paste duplication of the next line (which is what the "re-set"
    # comment already implies): expires_at must stay valid until after
    # verification succeeds, and only then move 31 days into the past to
    # set up the sweep check.
    verify_otp(db, "+918888888888", raw_otp)
    old.expires_at = datetime.now(timezone.utc) - timedelta(days=31)  # re-set after verify_otp's own commit
    db.commit()

    create_otp_request(db, "+919999999999")

    assert db.query(OtpRequest).filter_by(phone_number="+918888888888").first() is not None


def test_create_otp_request_sweep_does_not_touch_recent_unverified_rows():
    db = _session()
    recent, _ = create_otp_request(db, "+918888888888")

    create_otp_request(db, "+919999999999")

    assert db.query(OtpRequest).filter_by(phone_number="+918888888888").first() is not None


def test_delete_otp_requests_for_identifiers_removes_matching_rows_by_value():
    """FR-9 part 2: value match, not a foreign key -- otp_requests has
    never had a user_id column."""
    db = _session()
    create_otp_request(db, "+919999999999")
    create_otp_request(db, "person@example.com", channel="email")
    create_otp_request(db, "+918888888888")  # a different identifier, must survive

    delete_otp_requests_for_identifiers(db, phone_number="+919999999999", email="person@example.com")

    assert db.query(OtpRequest).filter_by(phone_number="+919999999999").first() is None
    assert db.query(OtpRequest).filter_by(email="person@example.com").first() is None
    assert db.query(OtpRequest).filter_by(phone_number="+918888888888").first() is not None


def test_delete_otp_requests_for_identifiers_handles_none_email():
    db = _session()
    create_otp_request(db, "+919999999999")

    delete_otp_requests_for_identifiers(db, phone_number="+919999999999", email=None)

    assert db.query(OtpRequest).filter_by(phone_number="+919999999999").first() is None
