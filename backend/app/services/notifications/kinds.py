from dataclasses import dataclass
from typing import Literal

Channel = Literal["in_app", "email"]
EmailMode = Literal["immediate", "digest", "weekly_capped", "none"]


@dataclass(frozen=True)
class KindDef:
    key: str
    label: str
    channels: list[Channel]
    default_on: dict[Channel, bool]
    can_turn_off: bool
    email_mode: EmailMode
    template_key: str
    sort_order: int


def _kind(order: int, key: str, label: str, *, in_app: bool = True, email: bool = True,
          default_email: bool = True, can_turn_off: bool = True, mode: EmailMode = "weekly_capped") -> KindDef:
    channels: list[Channel] = []
    if in_app:
        channels.append("in_app")
    if email:
        channels.append("email")
    return KindDef(key, label, channels, {"in_app": in_app, "email": email and default_email}, can_turn_off, mode, key, order)


KIND_SEED: tuple[KindDef, ...] = (
    _kind(1, "monthly_reminder", "Monthly update reminder", mode="immediate"),
    _kind(2, "statement_imported", "Statement imported", mode="immediate"),
    _kind(3, "import_needs_you", "Import needs you", can_turn_off=False, mode="immediate"),
    _kind(4, "cas_forwarded", "A CAS was forwarded to the Vault", can_turn_off=False, mode="immediate"),
    _kind(5, "registrar_request_update", "Registrar request overdue / statement arrived"),
    _kind(6, "report_ready", "Report ready", mode="immediate"),
    _kind(7, "journal_review_due", "Journal review date reached"),
    _kind(8, "folio_health_change", "Folio health issue found or fixed", mode="digest"),
    _kind(9, "tax_lot_turning_long_term", "Tax reminders", default_email=False),
    _kind(10, "xray_changes", "Top-3 fund changes published", mode="digest"),
    _kind(11, "vault_storage_full", "Vault storage nearly full", can_turn_off=False, mode="immediate"),
    _kind(12, "product_notice", "Product notices", email=False, can_turn_off=False, mode="none"),
    _kind(13, "security_account", "Security and account", in_app=False, can_turn_off=False, mode="immediate"),
    _kind(14, "no_statement_member", "Members with no statement yet", mode="digest"),
    _kind(15, "watchlist_manager_change", "Watchlist fund manager changed", default_email=False, mode="digest"),
    _kind(16, "watchlist_cost_change", "Watchlist fund cost changed", default_email=False, mode="digest"),
    _kind(17, "watchlist_exit_load_change", "Watchlist exit load changed", default_email=False, mode="digest"),
    _kind(18, "watchlist_big_portfolio_change", "Watchlist fund portfolio changed", default_email=False, mode="digest"),
    _kind(19, "watchlist_month_published", "Watchlist fund month published", default_email=False, mode="digest"),
    _kind(20, "sgb_maturity", "SGB redemption reminder", default_email=False),
    _kind(21, "asset_value_stale", "Property value update reminder"),
    _kind(22, "rent_renewal", "Rent renewal reminder"),
    _kind(23, "loan_balance_stale", "Loan balance update reminder"),
    _kind(24, "mira_watch", "Something you asked Mira to watch", default_email=False, mode="digest"),
    _kind(25, "personal_reminder", "Reminders you set", mode="immediate"),
)
