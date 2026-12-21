"""PRE-FLIGHT, read-only, no database: the importer's own factsheet gate (is it this house's current factsheet, is the 'as on' date
within 45 days) for each house=file pair.

    python scripts/preflight_factsheet_files.py <folder> "HDFC Mutual Fund=hdfc.pdf" "Kotak Mahindra Mutual Fund=kotak.pdf" ...

ok=False with not_a_factsheet means the house's reader found fewer than the minimum schemes (a changed layout or the wrong file);
stale_month means the file's as-on date is more than 45 days old."""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date
from app.services.analytics.amfi_factsheet_client import FactsheetPages, extract_page_text, extract_page_words, looks_like_current_factsheet
from app.services.analytics.fund_manager_layouts import LAYOUTS
from app.services.analytics.fund_manager_resolvers import AMC_RESOLVERS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "jobs"))
import import_manual_fund_managers as imp
D = sys.argv[1] + "/"
today = date.today()
# Remaining arguments: "<exact house name>=<file name>", e.g. "Kotak Mahindra Mutual Fund=kotak.pdf"
cases = [tuple(a.split("=", 1)) for a in sys.argv[2:]]
for amc, fn in cases:
    t0 = time.time()
    try:
        entry = AMC_RESOLVERS[amc]; reader = LAYOUTS[entry.layout]
        b = open(D + fn, "rb").read()
        pages = extract_page_text(b)
        pages = FactsheetPages(pages, extract_page_words(b) if entry.needs_boxes else [[] for _ in pages], source_files=[fn]*len(pages))
        ok, reason = looks_like_current_factsheet(pages, reader, today, as_on_pattern=entry.as_on_pattern, min_schemes=entry.min_schemes)
        fd = imp._file_as_on(pages, entry, today)
        print("%-30s %-48s ok=%s as_on=%s reason=%s (%.0fs)" % (amc[:30], fn[:48], ok, fd, str(reason)[:110], time.time()-t0), flush=True)
    except Exception as e:
        print("%-30s %-48s EXC %s %s" % (amc[:30], fn[:48], type(e).__name__, str(e)[:120]), flush=True)
