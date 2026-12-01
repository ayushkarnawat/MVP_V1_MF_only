"""Importing this module registers every model on Base.metadata."""

from app.models import (  # noqa: F401
    account_deletion,
    analytics,
    auth,
    consent,
    contacts,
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
