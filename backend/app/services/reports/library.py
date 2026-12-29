from copy import deepcopy
from typing import Any, cast

from app.models.vault import VaultDocument
from app.services.reports.document import ReportKind
from app.services.stored_objects.store import ObjectNotFound
from app.services.vault.documents import _no_pan, _owned


def _report(db, user_id, document_id) -> VaultDocument:
    doc = _owned(db, user_id, document_id)
    if doc.kind != 'report' or doc.report_kind not in ('tax', 'journal', 'what_if', 'mira_receipt'):
        raise ObjectNotFound('Report not found')
    return doc


def rename_report(db, *, user_id, document_id, title: str) -> VaultDocument:
    doc = _report(db, user_id, document_id)
    title = title.strip()
    if not 1 <= len(title) <= 120 or any(ord(c) < 32 or ord(c) == 127 for c in title):
        raise ValueError('Invalid title')
    _no_pan(title)
    doc.title = title
    db.flush()
    return doc


def again_params(db, *, user_id, document_id) -> tuple[ReportKind, dict[str, Any]]:
    doc = _report(db, user_id, document_id)
    return cast(ReportKind, doc.report_kind), deepcopy(doc.report_params or {})
