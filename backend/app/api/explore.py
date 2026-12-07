"""Explore tab router skeleton (program rule: one router, one mount).

Every Explore endpoint module is its own file `api/explore_<name>.py` that exposes a
sub-router; this file includes them. Lanes add one include line each at merge, so no two
lanes ever edit the same line of main.py. Mounted once in app/main.py.
"""
from fastapi import APIRouter

router = APIRouter(prefix="/explore", tags=["explore"])

from app.api.explore_fit import router as fit_router

router.include_router(fit_router)

from app.api.explore_fit_consent import router as fit_consent_router

router.include_router(fit_consent_router)
