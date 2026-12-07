"""Explore tab router skeleton (program rule: one router, one mount).

Every Explore endpoint module is its own file `api/explore_<name>.py` that exposes a
sub-router; this file includes them. Lanes add one include line each at merge, so no two
lanes ever edit the same line of main.py. Mounted once in app/main.py.
"""
from fastapi import APIRouter
from app.api import explore_overview
from app.api import explore_calc

router = APIRouter(prefix="/explore", tags=["explore"])
router.include_router(explore_overview.router)
router.include_router(explore_calc.router)
