"""Importing this module registers every model on Base.metadata."""

from app.models import (  # noqa: F401
    account_deletion,
    analytics,
    auth,
    consent,
    contacts,
    folio,
    folio_fact,
    imports,
    member_coverage,
    member_history,
    mfc_hit,
    news,
    reference,
    snapshot,
    source_difference,
    transaction,
    transaction_import,
    user,
)
