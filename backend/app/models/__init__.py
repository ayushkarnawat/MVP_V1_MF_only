"""Importing this module registers every model on Base.metadata."""

from app.models import (  # noqa: F401
    account_deletion,
    admin,
    analytics,
    auth,
    consent,
    folio,
    imports,
    member_history,
    news,
    reference,
    snapshot,
    transaction,
    transaction_import,
    user,
)
