import re
from html import unescape

import pytest

from app.config import settings
from app.services.notifications import templates
from app.services.notifications.templates import DEFAULT_TEMPLATES, TemplateFactsError, render_email, render_inapp


@pytest.fixture(autouse=True)
def app_origin(monkeypatch):
    monkeypatch.setattr(settings, "frontend_base_url", "https://app.example.test")
    monkeypatch.setattr(settings, "export_api_origin", "https://api.example.test")


def render(kind, facts=None, **kwargs):
    return render_email(kind, {"member_names": ["Test Alpha"], "dates": ["10 Dec 2026"], "count": 2} if facts is None else facts,
                        unsubscribe_url=kwargs.get("unsubscribe_url", "https://api.example.test/notifications/unsubscribe/test"),
                        manage_url=kwargs.get("manage_url", "https://app.example.test/profile/settings/notifications"))


def test_no_tracking_pixel_and_no_remote_images_in_any_default_template():
    for kind in DEFAULT_TEMPLATES:
        email = render(kind)
        assert "<img" not in email.html.lower() and "pixel" not in email.html.lower()
        assert "<script" not in email.html.lower() and "system-ui" in email.html
        assert email.text and email.subject in email.text


def test_every_link_is_an_app_link():
    for kind in DEFAULT_TEMPLATES:
        email = render(kind)
        links = re.findall(r'href="([^"]+)"', email.html)
        assert links
        assert all(unescape(link).startswith(("https://app.example.test/", "https://api.example.test/")) for link in links)


def test_non_required_email_has_unsubscribe_and_manage_links_required_has_neither():
    optional = render("report_ready")
    required = render("security_account", unsubscribe_url=None)
    for part in (optional.text, optional.html):
        assert "Manage notifications" in part and "Unsubscribe" in part
    for part in (required.text, required.html):
        assert "Unsubscribe" not in part and "Manage notifications" not in part


def test_emails_name_members_and_dates_but_never_amounts_or_fund_names():
    facts = {"member_names": ["Test Alpha"], "dates": ["10 Dec 2026"], "amount": "123456.78", "fund_name": "Synthetic Equity"}
    email = render("monthly_reminder", facts)
    for part in (email.text, email.html):
        assert "Test Alpha" in part and "10 Dec 2026" in part
        assert "123456" not in part and "Synthetic Equity" not in part
    title, body = render_inapp("monthly_reminder", facts)
    assert "Test Alpha" in body and "123456" not in title + body and "Synthetic Equity" not in title + body


def test_missing_required_fact_raises():
    with pytest.raises(TemplateFactsError):
        render("monthly_reminder", {})
    # Notification creation itself remains possible before the outbox validates facts.
    assert render_inapp("monthly_reminder", {})[0]


def test_facts_are_html_escaped():
    email = render("report_ready", {"member_names": ['<script>bad</script>'], "dates": []})
    assert "<script>bad" not in email.html and "&lt;script&gt;bad" in email.html


@pytest.mark.parametrize("link", ["https://outside.example/x", "//outside.example/x", "/\\outside.example/x", "/\t/outside.example"])
def test_external_fact_links_are_replaced_by_an_app_path(link):
    email = render("report_ready", {"link": link})
    assert "outside.example" not in email.html


def test_optional_email_requires_a_trusted_unsubscribe_url():
    for url in (None, "https://outside.example/unsubscribe"):
        with pytest.raises(TemplateFactsError):
            render("report_ready", unsubscribe_url=url)


def test_template_source_is_used_for_rendering(monkeypatch):
    template = templates.EmailTemplate("Custom subject", "Custom headline", ("Custom line",), "/notifications")
    monkeypatch.setattr(templates, "template_source", lambda kind: template)
    email = render("report_ready")
    assert email.subject == "Custom subject" and "Custom headline" in email.html and "Custom line" in email.text


def test_notify_uses_the_templates_inapp_renderer(db_session, monkeypatch):
    from dataclasses import asdict
    from datetime import datetime, timezone
    from app.models.notifications import NotificationKind
    from app.models.user import User
    from app.services.notifications.kinds import KIND_SEED
    from app.services.notifications.service import notify
    user = User(phone_number="+910000000003", created_at=datetime.now(timezone.utc))
    db_session.add(user)
    db_session.add_all(NotificationKind(**asdict(kind)) for kind in KIND_SEED if kind.key != "security_account")
    db_session.flush()
    monkeypatch.setattr(templates, "render_inapp", lambda kind, facts: ("Template title", "Template body"))
    row = notify(db_session, account_id=user.id, kind="report_ready", facts={}, dedupe_key="template-test")
    assert (row.title, row.body) == ("Template title", "Template body")
