from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.user import User
from app.services.reports.document import PrintDocument, ReportKind

Progress = Callable[[str, int, int], None]
ReportBuilder = Callable[[Session, User, dict[str, Any], Progress], PrintDocument]


@dataclass(frozen=True)
class ReportRegistration:
    validate: Callable[[Session, User, dict[str, Any]], dict[str, Any]]
    build: ReportBuilder
    member_ids: Callable[[dict[str, Any]], list[UUID]]


_KINDS: dict[ReportKind, ReportRegistration] = {}


def register_report_kind(kind: ReportKind, *, validate, build: ReportBuilder, member_ids) -> None:
    if kind not in ('tax', 'journal', 'what_if', 'mira_receipt'):
        raise ValueError('Invalid report kind')
    _KINDS[kind] = ReportRegistration(validate, build, member_ids)


def report_kind(kind: ReportKind) -> ReportRegistration:
    if kind not in _KINDS:
        if kind == 'tax':
            from app.services.reports.tax_doc import tax_params, build_tax_document, report_member_ids
            register_report_kind(kind, validate=tax_params, build=build_tax_document, member_ids=report_member_ids)
        elif kind == 'journal':
            from app.services.reports.journal_doc import journal_params, build_journal_document, report_member_ids
            register_report_kind(kind, validate=journal_params, build=build_journal_document, member_ids=report_member_ids)
        elif kind == 'mira_receipt':
            from app.services.reports.mira_receipt_doc import receipt_params, build_receipt_document, report_member_ids
            register_report_kind(kind, validate=receipt_params, build=build_receipt_document, member_ids=report_member_ids)
        else:
            raise HTTPException(503, 'report_kind_unavailable')
    return _KINDS[kind]
