"""The finished build as it is, with the price site replaced by the local stand-in."""
import h_off  # outside sites are off
import app.services.dashboard.nav as nav
nav.MFAPI_BASE = "http://127.0.0.1:55480"
from app.main import app
import app.services.dashboard.holdings as h


@app.get("/lab/cold")
def cold():
    h._holdings_cache.clear(); return "ok"
