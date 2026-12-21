"""PRE-FLIGHT, read-only, no database: run the importer's own workbook checks on a folder of by-hand disclosure files.

    python scripts/preflight_disclosure_files.py <folder>

Prints per file: OK, UNREADABLE (no sheet the parser understands: wrong file or a changed header), BAD-EXT (a PDF or other
file the importer refuses), and groups of byte-identical duplicates. Run it BEFORE importing; one bad file stops a whole house."""
import sys, os, glob, io, zipfile, hashlib, collections
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.services.analytics.portfolio_disclosure_parsing import parse_workbook, sniff_workbook_format, read_index_sheet, extract_zip_members
d = sys.argv[1]
seen = collections.defaultdict(list)
for f in sorted(glob.glob(d + "/*")):
    data = open(f, "rb").read()
    name = os.path.basename(f)
    seen[hashlib.md5(data).hexdigest()].append(name)
    if not name.lower().endswith((".xls", ".xlsx", ".zip")):
        print("BAD-EXT   ", name[:70]); continue
    try:
        sniff_workbook_format(data)
        members = [(name, data)]
    except Exception as e:
        print("SNIFF-FAIL", name[:70], str(e)[:80]); continue
    try:
        sheets = parse_workbook(data)
        errs = [s.error for s in sheets if s.error]
        hold = sum(1 for s in sheets if s.holdings)
        print("%-9s %-62s sheets=%d with_holdings=%d errors=%s" % ("OK" if sheets and not errs else "UNREADABLE", name[:62], len(sheets), hold, errs[:2]))
    except Exception as e:
        print("EXC       ", name[:62], type(e).__name__, str(e)[:100])
print("--- identical-content duplicates")
for h, names in seen.items():
    if len(names) > 1: print(len(names), names)
