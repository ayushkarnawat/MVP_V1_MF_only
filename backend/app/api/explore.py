"""Explore tab router skeleton (program rule: one router, one mount).

Every Explore endpoint module is its own file `api/explore_<name>.py` that exposes a
sub-router; this file includes them. Lanes add one include line each at merge, so no two
lanes ever edit the same line of main.py. Mounted once in app/main.py.
"""
from fastapi import APIRouter
from app.api import explore_scheme_details
from app.api import explore_compare
from app.api import explore_screener
from app.api import explore_scenarios
from app.api import explore_stock_funds
from app.api import (
    explore_calc, explore_fit, explore_fit_consent, explore_home, explore_lists, explore_overview, explore_search,
    explore_watchlist,
)
from app.api import explore_home_portfolio
from app.api import explore_expenses
from app.api import explore_holdings_changes
from app.api import explore_growth
from app.api import explore_rolling_stats
from app.api import explore_risk
from app.api import explore_aum_flows
from app.api import explore_manager
from app.api import explore_updates
from app.api import explore_score
from app.api import explore_sector_history
from app.api import explore_similar

router = APIRouter(prefix="/explore", tags=["explore"])
router.include_router(explore_scheme_details.router)
router.include_router(explore_search.router)
router.include_router(explore_fit.router)
router.include_router(explore_fit_consent.router)
router.include_router(explore_overview.router)
router.include_router(explore_calc.router)
router.include_router(explore_watchlist.router)
router.include_router(explore_home.router)
router.include_router(explore_lists.router)
router.include_router(explore_screener.router)
router.include_router(explore_compare.router)
router.include_router(explore_stock_funds.router)
router.include_router(explore_scenarios.router)
router.include_router(explore_home_portfolio.router)
router.include_router(explore_expenses.router)
router.include_router(explore_holdings_changes.router)
router.include_router(explore_rolling_stats.router)
router.include_router(explore_risk.router)
router.include_router(explore_aum_flows.router)
router.include_router(explore_manager.router)
router.include_router(explore_updates.router)
router.include_router(explore_score.router)
router.include_router(explore_sector_history.router)
router.include_router(explore_similar.router)
router.include_router(explore_growth.router)
