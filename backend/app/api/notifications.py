"""Notification router; preference and unsubscribe endpoints land in Task 12."""

from fastapi import APIRouter

router = APIRouter(prefix="/notifications", tags=["notifications"])
