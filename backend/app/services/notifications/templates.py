from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from html import escape
from typing import Any
from urllib.parse import urlsplit

from app.config import settings
from app.services.notifications.kinds import KIND_SEED


class TemplateFactsError(ValueError):
    pass


@dataclass(frozen=True)
class EmailTemplate:
    subject: str
    headline: str
    lines: tuple[str, ...]
    link_path: str
    required_facts: tuple[str, ...] = ()


@dataclass(frozen=True)
class RenderedEmail:
    subject: str
    text: str
    html: str


_LINES = {
    "monthly_reminder": "Your monthly portfolio update is ready.",
    "no_statement_member": "A family member has no statement yet.",
    "statement_imported": "Your statement import has finished.",
    "import_needs_you": "Your import needs a response from you.",
    "cas_forwarded": "A statement was forwarded to your Vault.",
    "registrar_request_update": "Your statement request has an update.",
    "report_ready": "Your report is ready.",
    "journal_review_due": "It is time to review your journal note.",
    "folio_health_change": "Your folio health details have changed.",
    "tax_lot_turning_long_term": "Your tax reminders have an update.",
    "xray_changes": "Your top three fund holdings have an update.",
    "vault_storage_full": "Your Vault storage is nearly full.",
    "product_notice": "An update from Unifolio is available.",
    "security_account": "Your account has an update.",
    "watchlist_manager_change": "A fund on your watchlist has a manager change.",
    "watchlist_cost_change": "A fund on your watchlist has a cost change.",
    "watchlist_exit_load_change": "A fund on your watchlist has an exit load change.",
    "watchlist_big_portfolio_change": "A fund on your watchlist has a portfolio change.",
    "watchlist_month_published": "A new month is available for a fund on your watchlist.",
    "sgb_maturity": "An SGB redemption date is approaching.",
    "asset_value_stale": "We are estimating your flat from the city index. Update it for a more accurate net worth.",
    "rent_renewal": "A rent renewal date is approaching.",
    "loan_balance_stale": "Your loan balance is due for an update.",
    "mira_watch": "Something you asked Mira to watch has happened.",
    "personal_reminder": "You asked to be reminded today.",
}
DEFAULT_TEMPLATES: dict[str, EmailTemplate] = {
    kind.key: EmailTemplate(kind.label, kind.label, (_LINES[kind.key],), "/notifications",
                            ("member_names", "dates") if kind.key == "monthly_reminder" else ())
    for kind in KIND_SEED
}
_OPTIONAL = frozenset(kind.key for kind in KIND_SEED if kind.can_turn_off)


def template_source(kind: str, *, db=None) -> EmailTemplate:
    from app.services.admin.content import current, template
    def lookup(session):
        row = current(session, "email_template", kind, on=date.today())
        if row is None:
            return DEFAULT_TEMPLATES[kind]
        value = template(row.body)
        # Published content cannot remove required operational facts.
        return EmailTemplate(value.subject, value.headline, value.lines, value.link_path,
                             DEFAULT_TEMPLATES[kind].required_facts)
    if db is not None:
        return lookup(db)
    return DEFAULT_TEMPLATES[kind]


def _details(facts: Mapping[str, Any]) -> tuple[str, ...]:
    lines = []
    for key, label in (("member_names", "Members"), ("dates", "Dates")):
        values = facts.get(key)
        if isinstance(values, (list, tuple)):
            text = ", ".join(str(value) for value in values if isinstance(value, (str, date)))
            if text:
                lines.append(f"{label}: {text}.")
    count = facts.get("count")
    if isinstance(count, int) and not isinstance(count, bool):
        lines.append(f"Count: {count}.")
    return tuple(lines)


def render_inapp(kind: str, facts: Mapping[str, Any]) -> tuple[str, str]:
    template = template_source(kind)
    # The person's own words show in the app only. An email never carries them.
    text = facts.get("text") if kind in ("mira_watch", "personal_reminder") else None
    lines = (text,) if isinstance(text, str) and text.strip() else template.lines
    return template.headline, " ".join((*lines, *_details(facts)))


def _path(value: object, default: str) -> str:
    if isinstance(value, str) and value.startswith("/") and not value.startswith("//") and "\\" not in value and not any(ord(char) < 32 or ord(char) == 127 for char in value):
        return value
    return default


def _trusted_url(value: str) -> bool:
    try:
        parts = urlsplit(value)
        trusted = [urlsplit(settings.frontend_base_url)]
        if settings.export_api_origin:
            trusted.append(urlsplit(settings.export_api_origin))
        return (parts.scheme in ("http", "https") and parts.username is None and parts.password is None
                and not any(ord(char) < 32 or ord(char) == 127 for char in value)
                and "\\" not in value
                and any((parts.scheme, parts.netloc) == (item.scheme, item.netloc) for item in trusted))
    except ValueError:
        return False


def render_email(kind: str, facts: Mapping[str, Any], *, unsubscribe_url: str | None, manage_url: str, db=None) -> RenderedEmail:
    template = template_source(kind) if db is None else template_source(kind, db=db)
    for key in template.required_facts:
        if not isinstance(facts.get(key), (list, tuple)) or not facts[key]:
            raise TemplateFactsError(f"Missing required fact: {key}")
    url = settings.frontend_base_url.rstrip("/") + _path(facts.get("link"), _path(template.link_path, "/notifications"))
    paragraphs = [template.headline, *template.lines, *_details(facts)]
    text = "\n\n".join([template.subject, *paragraphs, f"View update: {url}"])
    content = f"<h1>{escape(template.headline)}</h1>" + "".join(f"<p>{escape(line)}</p>" for line in paragraphs[1:])
    content += f'<p><a href="{escape(url, quote=True)}">View update</a></p>'
    if kind in _OPTIONAL:
        if not unsubscribe_url or not _trusted_url(unsubscribe_url):
            raise TemplateFactsError("A trusted unsubscribe URL is required")
        if not _trusted_url(manage_url):
            raise TemplateFactsError("A trusted manage notifications URL is required")
        text += f"\n\nManage notifications: {manage_url}\nUnsubscribe: {unsubscribe_url}"
        content += f'<footer><p><a href="{escape(manage_url, quote=True)}">Manage notifications</a></p><p><a href="{escape(unsubscribe_url, quote=True)}">Unsubscribe</a></p></footer>'
    html = '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"></head><body style="margin:0;padding:20px;font-family:system-ui,sans-serif;line-height:1.5"><main style="max-width:600px;margin:auto">' + content + "</main></body></html>"
    return RenderedEmail(template.subject, text, html)
