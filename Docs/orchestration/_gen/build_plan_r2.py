# -*- coding: utf-8 -*-
import sys, html, re
sys.path.insert(0, r"C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\_gen")
from plan_data_r2 import W, OPS
e = html.escape
_src = open(r"C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\_gen\build_plan.py", encoding="utf-8").read()
exec(_src[_src.index('CSS = """'):_src.index("def sev(s):")])

def sev(s):
    m = {"H": ("High", "r"), "M": ("Medium", "w"), "L": ("Low", "g")}[s]
    return f'<span class="pill {m[1]}">{m[0]}</span>'
def lanes(s): return "".join(f'<span class="pill {"b" if l.startswith("A") else "w" if l.startswith("C") else ""}">{l}</span>' for l in s.split())
def item(x):
    link = f' <a href="#mk-{x["mock"]}"><span class="pill b">mockup {x["mock"]}</span></a>' if x["mock"] else ""
    rows = [("Issue", x["issue"]), ("Fix", x["fix"]), ("Before / after", x["flow"]), ("Front end", x["fe"]), ("Back end", x["be"]), ("Database", x["db"]), ("Tests", x["test"]), ("Risk", x["risk"])]
    kv = "".join(f"<dt>{a}</dt><dd>{e(b)}</dd>" for a, b in rows)
    return f'<article class="item" id="{x["id"]}"><header><span class="pill">{x["id"]}</span>{sev(x["sev"])}<b>{e(x["title"])}</b>{lanes(x["lanes"])}{link}</header><dl class="kv">{kv}</dl></article>'
def ws(w): return f'<section id="{w["code"]}"><h2>{w["code"]} · {e(w["title"])}</h2><p class="sub">{e(w["intro"])}</p>' + "".join(item(i) for i in w["items"]) + "</section>"
def mk(n, title, ref, body): return f'<section class="mk" id="mk-{n}"><h2>Mockup {n} · {title}</h2><div class="ref">{ref}</div>{body}</section>'
def ba(b, a, bl="Before", al="After"): return f'<div class="row"><div class="before"><div class="lbl">{bl}</div>{b}</div><div class="after"><div class="lbl">{al}</div>{a}</div></div>'
def tbl(head, rows): return '<table class="t"><thead><tr>' + "".join(f"<th>{e(h)}</th>" for h in head) + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</tbody></table>"

ITEMS = [i for w in W for i in w["items"]]
M = []
M.append(mk(1, "Add data and Add Investment: pop-up to choose, then the whole page", "R2-4 / G1. Round 1 kept the whole flow in a pop-up; this restores the whole page.", ba(
 '<div class="box b"><b>Add data</b> <span class="chip gd">Importing for ROHAN</span><div class="bar" style="margin:10px 0"><i style="width:0"></i></div><div class="mut">0 of 5 done</div><p><b>How would you like to bring in your statement?</b></p><div class="li"><span>Request from CAMS</span><span class="mut">›</span></div><div class="li"><span>Upload a statement</span><span class="mut">›</span></div><div class="note">Everything above sits inside a pop-up.</div></div>',
 '<div class="ov"><div class="box"><b>Who is this for?</b><div class="li"><span>Rohan Vijay Kulkarni</span><span class="chip ex">Selected</span></div><div class="li"><span>Priya Rohan Kulkarni</span><span></span></div><div class="li"><span>+ Add a family member</span><span></span></div><p style="text-align:right;margin:10px 0 0"><span class="btn">Continue</span></p></div><div class="note">Step 1: small pop-up over the page you were on (Home, Portfolio...).</div></div><div class="box" style="margin-top:10px"><div class="mut">‹ Back</div><b style="font-size:16px">Add data</b> <span class="chip gd">Importing for ROHAN</span><p><b>How would you like to bring in your statement?</b></p><div class="li"><span>Request from CAMS</span><span class="mut">›</span></div><div class="note">Step 2: the whole page, as before. Add Investment is the same after its kind is chosen.</div></div>')))
M.append(mk(2, "Tax report wording and the unrealised total", "R2-2 / G3 (wording approved by the owner, 17 Dec).", ba(
 '<div class="box b"><div class="mut">Screen</div><b>FY 2026-27</b> <span class="mut">Rules v2026.1 · CA reviewed</span><div class="mut" style="margin-top:10px">PDF, page 21</div><code>approved by the CA, 1 Dec 2026; CA PLACEHOLDERS pending confirmation: stt_rate, stamp_duty_rate, elss_lock_in_years ...</code></div>',
 '<div class="box"><div class="mut">Screen</div><b>FY 2026-27</b> <span class="mut">Rules v2026.1. Estimates only, not tax advice.</span><div class="mut" style="margin-top:10px">PDF, last page</div><p>These figures use tax rules version 2026.1. A few inputs are still being confirmed, so treat them as estimates and check with your tax adviser.</p><div class="li"><b>Unrealised total</b><b>22,54,878</b></div><div class="note">Long-term 22,12,129 · short-term 42,748. Figures illustrative.</div></div>')))
M.append(mk(3, "The report dialog and the background chip", "R2-3 / G5. Recommended: A. Fallback: B.", '<div class="row3"><div class="box b"><div class="lbl">Before</div>Dialog says you can keep working, but it blocks the page until cancelled.</div><div class="box"><div class="lbl" style="color:#166534">A. Recommended</div><div class="li"><span class="mut">Top bar</span><span class="chip ex">Preparing your report... 62%</span></div><div class="note">Run in background closes the dialog. When ready: a message "Your report is ready. Open".</div></div><div class="box"><div class="lbl">B. Fallback</div>Keep the dialog, change the wording to "We are preparing your report. This takes about a minute." and remove the promise.</div></div>'))
M.append(mk(4, "Held-fund page: no empty block on the left", "R2-5 / G2.", ba(
 '<div class="row"><div class="box b" style="min-height:150px"><div class="mut">Current value / invested / gain / XIRR</div><div class="note">(large empty white area under the numbers)</div></div><div class="box"><div class="big">88.0</div><span class="chip ex">Excellent</span><div class="bar" style="margin-top:8px"><i style="width:86%"></i></div></div></div>',
 '<div class="box"><div class="grid2"><div><div class="mut">Current value</div><b>₹3,46,491</b></div><div><div class="mut">Total gain</div><b>+₹93,890</b></div></div></div><div class="box" style="margin-top:10px"><div class="row"><div><b>Unifolio score 88.0</b> <span class="chip ex">Excellent</span></div><div class="bar" style="margin-top:8px"><i style="width:86%"></i></div></div></div><div class="note">Stat band across the full width; the score card sits under it.</div>')))
M.append(mk(5, "Fund scores table: plain flags, and a rank or a reason", "R2-7 / G6. Flag wording to be approved.", ba(
 '<div class="box b"><div class="li"><span>Parag Parikh Flexi Cap</span><span>88.0 · rank <b>-</b></span></div><span class="chip gd">DATA INCOMPLETE: TER</span> <span class="chip gd">DATA INCOMPLETE: PE</span></div>',
 '<div class="box"><div class="li"><span>Parag Parikh Flexi Cap</span><span>88.0 · rank <b>3 of 24</b></span></div><span class="chip gd">Expense ratio missing for now</span> <span class="chip gd">P/E missing for now</span><div class="note">If a fund truly cannot be ranked: "Not ranked yet: too few funds in its group".</div></div>')))
M.append(mk(6, "One expense ratio everywhere on the fund page", "R2-8 / G7.", ba(
 '<div class="row3"><div class="box b"><div class="mut">Fund at a glance</div><b>0.38%</b></div><div class="box b"><div class="mut">Key numbers</div><b>-</b></div><div class="box b"><div class="mut">Report card</div>Expense ratio not available</div></div>',
 '<div class="row3"><div class="box"><div class="mut">Fund at a glance</div><b>0.38%</b><div class="note">as of Oct 2026</div></div><div class="box"><div class="mut">Key numbers</div><b>0.38%</b><div class="note">as of Oct 2026</div></div><div class="box"><div class="mut">Report card</div>Cost: 0.38%, better than 60% of similar funds</div></div>')))
M.append(mk(7, "News rows: an arrow always means a site opens", "R2-17 / G11.", ba(
 '<div class="box b"><div class="li"><span>Fund manager change at XYZ ↗</span><span class="mut">opens Portfolio tab</span></div><div class="li"><span>Scheme update ↗</span><span class="mut">nothing happens</span></div></div>',
 '<div class="box"><div class="li"><span>Fund manager change at XYZ</span><span>moneycontrol.com ↗</span></div><div class="li"><span>Scheme update</span><span class="mut">no link, not clickable</span></div><div class="li"><span>What changed this month</span><span>Open Portfolio tab ›</span></div></div>')))
M.append(mk(8, "Watchlist: tick two funds to compare", "R2-18 / G12.", ba(
 '<div class="box b"><div class="li"><span>ICICI Prudential Focused</span><span class="chip gd">Off</span> Remove</div><div class="li"><span>Invesco India Contra</span><span class="chip gd">Off</span> Remove</div><div class="note">Compare side by side (greyed): add at least two funds. No way to add.</div></div>',
 '<div class="box"><div class="li"><span>☑ ICICI Prudential Focused</span><span class="chip gd">Off</span> Remove</div><div class="li"><span>☑ Invesco India Contra</span><span class="chip gd">Off</span> Remove</div><p style="text-align:right;margin:10px 0 0"><span class="btn">Compare side by side →</span></p><div class="note">2 of 3 chosen. One more allowed.</div></div>')))
M.append(mk(9, "Profile menu with Data sources", "R2-16 / G14.", ba(
 '<div class="box b"><div class="li"><span>Folio health</span></div><div class="li"><span>Documents</span></div><div class="li"><span>Settings</span></div><div class="li"><span>Tax Information</span></div><div class="li"><span>Data & Privacy</span></div></div>',
 '<div class="box"><div class="li"><span>Folio health</span></div><div class="li"><span>Documents</span></div><div class="li"><span><b>Data sources</b></span><span class="chip ex">new item</span></div><div class="li"><span>Settings</span></div><div class="li"><span>Tax Information</span></div><div class="li"><span>Data & Privacy</span></div></div>')))
M.append(mk(10, "Add property: the PIN fills the locality", "R2-10 / G9. Works once the PIN file is loaded on staging.", ba(
 '<div class="box b"><div class="mut">PIN code *</div><input class="f" value="400001"><div class="mut" style="margin-top:8px">Locality</div><input class="f" value=""></div>',
 '<div class="box"><div class="mut">PIN code *</div><input class="f" value="400001"><div class="mut" style="margin-top:8px">Locality (you can edit it)</div><input class="f" value="Bazargate"><div class="li"><span>Other post offices on this PIN</span><span class="mut">Tajmahal, MPT, Mumbai GPO</span></div><span class="chip gd">MUMBAI</span> <span class="chip gd">MAHARASHTRA</span></div>')))
M.append(mk(11, "Gold page: one price date, a sentence when empty", "R2-15 / G16, G17.", ba(
 '<div class="box b"><b>Gold</b><div class="mut">Prices as on 16 Dec 2026</div><div class="mut">Total gold value ... 17 Dec 2026</div><b style="display:block;margin-top:10px">Past holdings</b><div class="mut">HOLDING OWNER SOLD ON ...</div></div>',
 '<div class="box"><b>Gold</b><div class="mut">Prices as on 16 Dec 2026</div><div class="mut">Total gold value as on 16 Dec 2026</div><b style="display:block;margin-top:10px">Past holdings</b><p class="mut">No past holdings yet.</p></div>')))
M.append(mk(12, "Every date field uses the calendar", "R2-11 / F3.", ba(
 '<div class="box b"><div class="mut">Rent starts</div><input class="f" value="dd/mm/yyyy"><div class="note">You can type any date, including a wrong one.</div></div>',
 '<div class="box"><div class="mut">Rent starts</div><input class="f" value="01 Jan 2026"><div class="box" style="margin-top:6px"><div class="li"><span>‹ January 2026 ›</span></div><div class="mut">Mo Tu We Th Fr Sa Su<br>.. .. .. 1 2 3 4</div></div><div class="note">Pick from the calendar. Typing is off.</div></div>')))

lane_rows = {}
for i in ITEMS:
    for l in i["lanes"].split(): lane_rows.setdefault(l, []).append(i["id"])
LANE_TXT = {"C1": "Codex: export diag and fix, tax report notes and total, gold and real-estate backend", "C2": "Codex: scorer data and job, fund-page payload, news links, insights clamp",
 "A1": "Antigravity: Add data flow, nav item, badges, contacts, report dialog, print page gate", "A2": "Antigravity: fund page and scorer UI, gold and real-estate screens, dates, news, watchlist",
 "Manager": "Manager on staging: PIN load, rankings rebuild, header config, read-only checks"}
lane_t = tbl(["Lane", "Work", "Items"], [[f"<b>{k}</b>", LANE_TXT[k], ", ".join(v)] for k, v in sorted(lane_rows.items())])
glance = tbl(["ID", "Title", "Severity", "Lanes"], [[f'<a href="#{i["id"]}">{i["id"]}</a>', e(i["title"]), sev(i["sev"]), lanes(i["lanes"])] for i in ITEMS])
ops = tbl(["Not code", "Status"], [[e(a), e(b)] for a, b in OPS])
risks = tbl(["Risk", "What we do"], [
 ["R2-1 may still fail once: the stuck section is not named yet", "The first build makes the failure name its section; the fix is then one step. Budget a small second run."],
 ["Rebuilding November scores moves published numbers", "Rebuild once, after the TER reload; spot-check three funds; tell the owner the movement is expected."],
 ["R2-4 reverses part of round 1 (background page)", "Keep the page behind the chooser; the full page after. Test Back and refresh."],
 ["PIN file is third-party data", "GODL-India; attribution already on the screen; read the licence text once; 100 PINs keep manual locality."],
 ["Two lanes touch the fund page", "A2 owns the fund page; C2 changes only the payload fields, behind the frozen contract."]])
PROMPT = '''READ-ONLY on the VM, change nothing, one report. (1) Chain gold holding of the test family: show purchase date, purity, price precision (day/month/year), the rate and rate date used, making charge percent, stored invested and value. (2) Family gold "this month" for 1 Dec to 17 Dec 2026: month-opening value, closing value, net money added, income (SGB interest) in the month, and the resulting gain. (3) For the fund Parag Parikh Flexi Cap Direct Growth, show its row in the November fund_score_v2 table: pool or group key, rank fields and score_as_of, and how many funds share that pool.'''
STAGING = '''<ol><li><b>Load the PIN file.</b> The file is in the build (<code>backend/data/pin_directory.csv.gz</code>). After the deploy run <code>docker compose run --rm backend python scripts/jobs/refresh_pin_directory_monthly.py</code>. Expect the line "loaded 164890 offices, left out 715 ... blanked 251 impossible coordinates". Check: <code>select count(*), count(distinct pin) from pin_directory;</code> gives 164,890 and 19,486; PIN 400001 gives MUMBAI, MH.</li>
<li><b>Rebuild the rankings</b> (manager's item) after the build is live and the expense ratios are reloaded; spot-check Parag Parikh (cost 0.69), HDFC Flexi Cap and Nippon Small Cap.</li>
<li><b>Add the report-only Content-Security-Policy</b> header in the web server config (R2-22).</li>
<li><b>Retest on staging:</b> RT-03 (Analytics PDF, family), RT-11 and RT-12, RT-21, RT-25, RT-31, RT-33, RT-34 and RT-36, plus a full numbers pass on Home, Investments and Real estate.</li></ol>'''

body = f'''<section><span class="pill w">Planning only: nothing in this patch is built yet</span> <span class="pill b">17 Dec 2026</span>
<h1>QA round 2: plan for the fixes</h1>
<p class="sub">The 17 Dec retest of the qa-fixes build (tag qa-fixes-rc1) passed most rows. This is the plan for what failed or is left, in the same form as round 1: the issue with its evidence, the fix, what the user sees before and after, what changes in the front end, back end and database, the tests, the risk, and mockups. The owner's decisions of 17 Dec are built in: whole page after the pop-up for Add data and Add Investment, the plain tax wording, the India Post file for PIN lookup, and the old link kept as it is.</p>
<p class="nav"><a href="#s1">Scope</a><a href="#s2">Not in this plan</a><a href="#s3">At a glance</a><a href="#s4">Lanes</a><a href="#W1">Exports</a><a href="#W2">Add data</a><a href="#W3">Scorer</a><a href="#W4">Gold and property</a><a href="#W5">Explore and clean-up</a><a href="#s7">Diagnose first</a><a href="#s8">Before staging</a><a href="#s9">Risks</a><a href="#mocks">Mockups</a></p></section>
<section id="s1"><h2>1 · Scope: {len(ITEMS)} items in {len(W)} workstreams</h2><p>Sources: the round-2 report (Section A, B1 to B7) and the manager's server log. The branch for this patch is <code>release/qa-fixes-2</code>, cut from the tag qa-fixes-rc1; the PIN file and loader are already on it (commit 940c5f56).</p></section>
<section id="s2"><h2>2 · Not in this plan</h2><p>Manager-owned and outside the patch: holdings-history backfill, the rankings rebuild (only its timing appears here), Tax rules admin page and partial totals, Vault consent withdrawal. The tax engine waits for the CA. The old link stays as it is.</p>{ops}</section>
<section id="s3"><h2>3 · At a glance</h2>{glance}</section>
<section id="s4"><h2>4 · Execution: 4 lanes (2 Codex, 2 Antigravity), one run each, then a fix run and an integration pass</h2><p>A lighter patch than round 1: four lanes instead of seven. Antigravity packets carry exact copy, layout and the mockup number so the build matches this page.</p>{lane_t}</section>
{"".join(ws(w) for w in W)}
<section id="s7"><h2>7 · Diagnose first (manager, read-only)</h2><p>These settle R2-7 and R2-14 without a code change. One prompt, one report:</p><pre>{e(PROMPT)}</pre></section>
<section id="s8"><h2>8 · Before staging: steps for the staging guide</h2>{STAGING}</section>
<section id="s9"><h2>9 · Risks</h2>{risks}</section>
<section id="mocks"><h2>10 · Mockups</h2><p class="sub">Sketches of intent, not final design. The copy inside is illustrative except where marked approved.</p></section>
{"".join(M)}'''
doc = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>QA round 2: plan for the fixes</title><style>{CSS}</style></head><body><main>{body}</main></body></html>'
open(r"C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\2026-12-17-qa-round2-fixes-plan.html", "w", encoding="utf-8", newline="\n").write(doc)
print(len(doc), len(ITEMS), len(M))
