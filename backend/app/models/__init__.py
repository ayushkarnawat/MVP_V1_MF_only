"""Importing this module registers every model on Base.metadata."""

from app.models import (  # noqa: F401
    account_deletion,
    admin,
    app_settings,
    analytics,
    auth,
    consent,
    folio,
    imports,
    member_history,
    news,
    notifications,
    reference,
    snapshot,
    source_checks,
    transaction,
    transaction_import,
    user,
)
