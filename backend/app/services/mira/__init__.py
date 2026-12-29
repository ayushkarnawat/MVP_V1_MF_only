"""Mira's deterministic services."""
from collections.abc import Callable
from uuid import UUID

from fastapi import HTTPException

from app.services.dashboard.member_details import require_member
from app.services.mira.errors import MiraError
from app.services.mira.schemas import Sheet, WideSheet

_sheets: dict[str, Callable[..., WideSheet]] = {}


def sheet(name: Sheet):
    def register(handler):
        if name in _sheets:
            raise ValueError('Duplicate sheet')
        _sheets[name] = handler
        return handler
    return register


def load_sheet(db, user, name: Sheet, **params) -> WideSheet:
    if params.get('member_id') is not None:
        try:
            require_member(db, user.id, UUID(str(params['member_id'])))
        except (ValueError, HTTPException):
            raise MiraError('not_found') from None
    if name not in _sheets:
        raise MiraError('not_found')
    return WideSheet.model_validate(_sheets[name](db, user, **params))
