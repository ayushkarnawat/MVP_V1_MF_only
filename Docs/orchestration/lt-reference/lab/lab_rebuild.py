"""One analytics rebuild for the family, with the switches in LAB. Prints seconds and a hash of the saved result."""
import asyncio, hashlib, json, logging, re, sys, time
import h_lab
logging.disable(logging.CRITICAL)
from sqlalchemy import text
from app.db.session import SessionLocal
from app.models.user import HouseholdMember
import app.services.analytics.recompute as r
db = SessionLocal(); u = db.query(HouseholdMember).first().user_id
t = time.perf_counter(); asyncio.run(r.recompute_household_analytics(db, u)); s = time.perf_counter() - t
rows = [tuple(map(str, x)) for x in db.execute(text("select scope_key, section, payload::text from analytics_sections order by 1,2"))] if len(sys.argv) > 1 else []
if rows: json.dump(rows, open(sys.argv[1], "w"))
print(f"{s:.2f}")
