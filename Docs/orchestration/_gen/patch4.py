# -*- coding: utf-8 -*-
import re
p = r"C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\_gen\build_plan.py"
s = open(p, encoding="utf-8").read()

def rep(old, new, count=1):
    global s
    assert old in s, old[:70]
    s = s.replace(old, new, count)

# ---------- 1. enhanced score card (mockup 1) ----------
def band_color(v):
    return "#16a34a" if v >= 80 else "#84cc16" if v >= 65 else "#facc15" if v >= 50 else "#f97316" if v >= 35 else "#ef4444"
parts = [("Rolling returns", 20, 86.4), ("Beats benchmark", 15, 77.3), ("Market capture", 25, 100), ("Information ratio", 10, 72.7),
         ("Sortino", 15, 95.5), ("Valuation", 10, 100), ("Cost", 5, None)]
rows = ""
for n, w, v in parts:
    if v is None:
        right = '<span class="chip av">not available, counted as 50</span>'
        bar = '<div style="height:7px;border-radius:9px;background:#e5e7eb;overflow:hidden"><i style="display:block;height:100%;width:50%;background:repeating-linear-gradient(45deg,#cbd5e1 0 4px,#e2e8f0 4px 8px)"></i></div>'
    else:
        right = f'<b style="font-size:13px">{v:g}</b>'
        bar = f'<div style="height:7px;border-radius:9px;background:#eef0f2;overflow:hidden"><i style="display:block;height:100%;width:{v}%;background:{band_color(v)}"></i></div>'
    rows += f'<div style="padding:7px 0"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px"><span style="font-size:13px">{n} <span class="mut" style="font-size:11px">{w}%</span></span>{right}</div>{bar}</div>'
scale = ('<div style="margin:14px 0 4px;position:relative"><div style="display:flex;height:10px;border-radius:9px;overflow:hidden">'
         '<i style="width:35%;background:#ef4444"></i><i style="width:15%;background:#f97316"></i><i style="width:15%;background:#facc15"></i><i style="width:15%;background:#84cc16"></i><i style="width:20%;background:#16a34a"></i></div>'
         '<div style="position:absolute;left:88%;top:-5px;width:0;height:0;border-left:6px solid transparent;border-right:6px solid transparent;border-top:8px solid #111827;margin-left:-6px"></div>'
         '<div style="display:flex;position:relative;height:14px;font-size:10px;color:#6b7280;margin-top:3px"><span style="position:absolute;left:35%;transform:translateX(-50%)">35</span><span style="position:absolute;left:50%;transform:translateX(-50%)">50</span><span style="position:absolute;left:65%;transform:translateX(-50%)">65</span><span style="position:absolute;left:80%;transform:translateX(-50%)">80</span></div></div>')
after = ('<div class="box" style="padding:0;overflow:hidden;max-width:460px"><div style="height:4px;background:linear-gradient(90deg,#16a34a,#84cc16)"></div><div style="padding:16px 18px">'
         '<div style="display:flex;gap:16px;align-items:center"><div class="ring" style="width:92px;height:92px"><b style="width:68px;height:68px;font-size:24px">88</b></div>'
         '<div><span class="chip ex" style="font-size:12px;padding:3px 11px">Excellent</span><div style="font-weight:700;margin-top:6px">Rank 3 of 23 · Flexi Cap, Direct plans</div><div class="mut" style="font-size:12px">As of 30 Nov 2026 · method 2.0</div></div></div>'
         + scale +
         '<div style="border-top:1px solid #eef0f2;margin-top:8px">' + rows + '</div>'
         '<div style="display:flex;justify-content:space-between;align-items:center;margin-top:8px;font-size:12px" class="mut"><span>This is information, not advice.</span><u>How is this calculated?</u></div></div></div>')
before = ('<div class="before"><div class="lbl">Before</div><div class="box b">Unifolio score &nbsp; <b>88.0</b> Excellent<br><span class="mut">Rank 3 of 23 · Flexi Cap, Regular plans</span><br><br>Rolling returns 86.4 · Beats benchmark 77.3 · Market capture 100 · Information ratio 72.7 · Sortino 95.5 · Valuation 100 · Cost (data incomplete)</div></div>')
body = '<div class="row">' + before + '<div class="after"><div class="lbl">After</div>' + after + '</div></div><div class="note">Bar colours follow the same five bands as the score, so a weak part is visible at a glance. The marker shows where 88 sits on the band scale. Every label is the existing wording.</div>'
new1 = ('M.append(mk(1,"Score card and band (CHANGED)","UI1 / SC-10. Fund page, Parag Parikh Flexi Cap (Direct). Enhanced version: coloured bars, band scale with a marker, all seven parts with their values.",'
        + repr(body) + ',"Looks poor; the rank line wrongly says Regular plans for a Direct fund (SCA); no not-advice line (S3); the Cost part is neutral on every fund (SCB)."))\n')
a = s.index("M.append(mk(1,"); b = s.index("M.append(mk(2,")
s = s[:a] + new1 + s[b:]
rep("if _n in (1, 2, 4, 5, 6, 7, 8, 11):", "if _n in (2, 4, 5, 6, 7, 8, 11):")
rep('TAG = {3: "changed"', 'TAG = {1: "changed", 3: "changed"')
rep("unchanged (1, 2, 4 to 8 and 11); the ones you asked to change are rebuilt (3, 9, 10, 12, 13)", "unchanged (2, 4 to 8 and 11); the ones you asked to change are rebuilt (1, 3, 9, 10, 12, 13)")

# ---------- 2. lanes ----------
LANE_CODE = r'''
LANE_OF = {"SC-1":"C1 A1","SC-2":"C1","SC-3":"C1","SC-4":"C1 A1","SC-5":"A1","SC-6":"C1 A1","SC-7":"C1 A1","SC-8":"C2 A1","SC-9":"A1","SC-10":"A1",
 "HM-1":"C3 A2","HM-2":"C3 A2","HM-3":"C3 A2","HM-4":"C3","HM-5":"C3 A2","HM-6":"C3 A2",
 "GD-1":"C3 A2","GD-2":"C3 A2","GD-3":"C3 A2","GD-4":"C3","GD-5":"C3 A2","GD-6":"C3 A2","GD-7":"A2","GD-8":"C3 A2",
 "MF-1":"A3","MF-2":"A3","MF-3":"C3 A3","MF-4":"A3","MF-5":"C3 A3","MF-6":"C3","MF-7":"C3 A3","MF-8":"C3 A3",
 "NV-1":"A4","NV-2":"A4","NV-3":"A4 A3","EX-1":"C3 A4","EX-2":"C3 A4","EX-3":"C3","EX-4":"C3 A4","EX-5":"A4","EX-6":"C3 A4",
 "TX-1":"C3 A2","TX-2":"C3 A2","TX-3":"C3 A4","SE-1":"Manager"}
def lanepills(i):
    return "".join(f'<span class="pill {"b" if l.startswith("A") else "w" if l.startswith("C") else ""}">{l}</span>' for l in LANE_OF.get(i, "").split())
'''
rep("def item(x):", LANE_CODE + "\ndef item(x):")
rep('<b>{e(x["title"])}</b>{link}</header>', '<b>{e(x["title"])}</b>{lanepills(x["id"])}{link}</header>')

LANES_SEC = r'''
LANES = [
("C1","Codex","Scorer back end","batch/q-c1-scorer-be","SC-1 (API casing), SC-2, SC-3, SC-4 (routes), SC-6 (reason codes), SC-7; the Scorer insight-line reminder (admin_reminders, 5.3)","scorer_v2 inputs, ranking and persist; explore/score_card.py; the two V1 score routes; admin Scorer review; the admin_reminders migration and job","Contract A","Back-end tests green; Claude has run the API tests; adversarial review done"),
("C2","Codex","Passive score engine","batch/q-c2-passive-score","SC-8 back end: scheme_index_map, method column, engine, monthly pass, method field in the API, switch explore.score_passive_visible","a new scorer_passive package, its migration, its job registration","Contract A; the manager's check that the index registry holds total-return series","Synthetic Nifty 50 and Next 50 families give the expected scores; same gates"),
("C3","Codex","Money, Gold, MF and Explore back end","batch/q-c3-core-be","HM-1 to HM-6, GD-1 to GD-6, GD-8, MF-3, MF-5, MF-6, MF-7, MF-8 (after diagnosis), EX-1 to EX-4, EX-6, TX-1 (strip rule), TX-2, TX-3","household aggregate and home.py, gold and real-estate services, stamp-duty data, contacts services, overlap.py and insights rules, Explore services (not the scorer), admin queries","Contracts B, C, D","Same gates; two passes: pass 1 the items with no data dependency, pass 2 after the manager's checks"),
("A1","Antigravity","Scorer screens","batch/q-a1-scorer-ui","SC-1 (label), SC-4 (delete dead V1 files), SC-5 (ScoreDisclaimer and every score surface, including the PDF page), SC-6 texts, SC-7 methodology line, SC-8 PassiveScoreCard and methodology section, SC-9, SC-10 (mockups 1, 2, 13, 14)","score card, fund page layout, methodology page, Fund scores table, mobile list, PDF score page, the dead V1 components","Contract A (builds on fixtures)","Front-end check lane green in WSL; visual check light and dark; review done"),
("A2","Antigravity","Home, Investments, Gold and Real Estate screens","batch/q-a2-home-gold-ui","HM-1, HM-2, HM-3, HM-5, HM-6, GD-1 to GD-3, GD-5 (notice), GD-6, GD-7, GD-8, TX-1 (the shared consent component), TX-2 (mockups 3, 11, 12, 15)","Home wealth card and class bar, Investments donut, Gold and Real Estate pages and forms, the consent component, Data sources page","Contracts B and D (fixtures); adds the Home Worth-card disclaimer once A1's ScoreDisclaimer lands","Same as A1"),
("A3","Antigravity","Mutual Fund pages and Contacts","batch/q-a3-mf-pages-ui","MF-1 to MF-5, MF-7, MF-8 (dialog), NV-3 for profileNav only (mockups 7, 8, 9, 10)","What-If, Journal, holdings strips, Profile (profileNav and the new Documents page), Contacts, the tax report dialog","Contract C (fixtures); adds the Insights-line disclaimer once A1's component lands","Same as A1"),
("A4","Antigravity","Navigation, Explore and Admin screens","batch/q-a4-nav-explore-ui","NV-1, NV-2, NV-3 (everything except profileNav), EX-1, EX-2, EX-4, EX-5, EX-6, TX-3 (admin screens) (mockups 4, 5, 6)","ImportProvider, FocusLayout, MutualFundsFrame, Explore pages, admin screens","Uses A2's consent component for the Explore fit card","Same as A1"),
]
LANE_TBL = tbl(["Lane", "Worker", "Job", "Branch (proposed)", "Items", "Files it owns", "Needs", "Done when"],
    [[f"<b>{a}</b>", b, c, f"<code>{d}</code>", e_, f, g, h] for a, b, c, d, e_, f, g, h in LANES])
CONTRACTS = tbl(["Contract", "What is frozen before any lane starts", "Producer", "Consumer"], [
 ["A. Score card payload", "method (active or passive), plan in one case, reason-code list for not-scored, passive part list and weights, a flag for the disclaimer", "C1, C2", "A1"],
 ["B. Household aggregate", "whole-rupee integer total, per-class values (mutual funds, gold, property net of loans), shares computed on the server, which classes are tracked", "C3", "A2"],
 ["C. Contacts suggestions", "three groups (distributors, fund houses and registrars, regulators); each item has name or null, the source of the name, and the ARN", "C3", "A3"],
 ["D. Gold and stamp-duty payloads", "signed amounts, direction (up or down), days of rate history and the first date, stamp-duty request that includes the purchase date", "C3", "A2"]])
WAVES = tbl(["Wave", "Who", "What happens"], [
 ["0. Before the lanes", "Claude", "Writes contracts A to D with fixtures; writes the seven handoff documents (each names the worker, the folder to open, the branch, and new or reuse); creates the worktrees and branches from the newest tag of the staged build (to be confirmed with the manager; gre-rc5 is the nearest I could see); logs them in the delegation log"],
 ["1. Seven lanes in parallel", "C1 C2 C3, A1 A2 A3 A4", "All seven start together. Front-end lanes build against the fixtures, so none waits for a back-end lane. File ownership (the table above) means no two lanes touch the same file"],
 ["2. Integration", "Claude", "Merges the lanes in this order: C1, C2, C3, then A1, A2, A3, A4, resolving the shared files (profileNav, MutualFundsFrame, the consent component). Claude runs the API tests (Codex cannot) and the front-end check in WSL. Every Codex change goes through the adversarial review gate; Sonnet for mid reviews; Opus only at the whole-batch gate"],
 ["3. Data-dependent items", "C3 pass 2 and the matching screens", "SC-2 republish, GD-1, GD-6, GD-7 data, MF-7, MF-8, EX-1 wording, EX-4 news: start when the manager's checks in section 7 are answered"],
 ["4. Deploy and QA", "Manager, owner", "One combined staging deploy, with a deploy guide written only on your word; then a QA round on the rows these items touch"]])
RULES = tbl(["Rule", "Why"], [
 ["No two lanes edit the same file; the table's \"Files it owns\" column is the rule", "Merge conflicts in shared files were the main cost in earlier programs"],
 ["Codex cannot run the API tests; Claude runs them in integration", "Known limit of Codex's sandbox"],
 ["Front-end checks run in WSL with wave-fe-check.sh", "Standing setup from earlier waves"],
 ["If Codex hits a usage limit: Antigravity with Sonnet 5.5, then Gemini, then all-Claude", "Standing fallback order"],
 ["Nothing is deployed; the deploy guide is written only when you say so", "Standing rule for this program"],
 ["Off limits for every lane: holdings-history backfill, the rankings rebuild, Tax D3 and D4, Vault consent withdrawal", "Manager's items; Documents (MF-4) only reuses what the Vault already shows"],
 ["Every dispatch and decision is written to the delegation log and the decisions register", "Keeps the record complete for handoffs"]])
LANES_SEC = ('<section id="s4"><h2>4 · Execution: 7 lanes in parallel (3 Codex back end, 4 Antigravity front end)</h2>'
 '<p>Claude orchestrates; Codex builds the back end; Antigravity builds the front end. The earlier programs (MF new features, Explore, Gold and Real Estate) used 9 lanes (5 Codex, 4 Antigravity). This program uses 7 (3 Codex, 4 Antigravity). The cost of fewer Codex lanes is that C3 is large, so it runs in two passes (the lanes table says which).</p>'
 + LANE_TBL +
 '<h3>Contracts frozen first, so the screens never wait for the servers</h3>' + CONTRACTS +
 '<h3>Waves</h3>' + WAVES + '<h3>Standing rules</h3>' + RULES +
 '<div class="callout"><b>Each item card in section 6 now shows its lane(s)</b> (orange = Codex, blue = Antigravity). SE-1 (server config) belongs to the manager, not to a lane.</div></section>')
'''
a = s.index('PAGE = f"""<!DOCTYPE html>')
s = s[:a] + LANES_SEC + "\n" + s[a:]
rep('<section id="s5"><h2>5 · Deep dives', '<section id="s5"><h2>5 · Deep dives') if False else None
# page: insert the lanes section after the at-a-glance section
rep('<section id="s3"><h2>3 · At a glance</h2>{glance}</section>', '<section id="s3"><h2>3 · At a glance</h2>{glance}</section>\n{LANES_SEC}')
rep('<a href="#s3">3 At a glance</a>', '<a href="#s3">3 At a glance</a><a href="#s4">4 Lanes</a>')
# glance: lane column
rep('"Needs data or ops first", "Suggested order"]', '"Needs data or ops first", "Lanes"]')
for old, new in [
 ('"1 quick wins, then 4 (passive, behind its own switch)"', '"C1, C2, A1"'),
 ('"Front end, one back-end aggregate", "GN7 JSON comparison", "2"', '"Front end, one back-end aggregate", "GN7 JSON comparison", "C3, A2"'),
 ('"Gold rate rows; PIN directory; stamp-duty sources", "2 and 5"', '"Gold rate rows; PIN directory; stamp-duty sources", "C3, A2"'),
 ('"Tax report error_code; SBI debt file", "1 and 3"', '"Tax report error_code; SBI debt file", "C3, A3"'),
 ('"Front end only (routing)", "none", "3"', '"Front end only (routing)", "none", "A4 (A3 for profileNav)"'),
 ('"Consent text published; news job", "1 and 5"', '"Consent text published; news job", "C3, A4"'),
 ('"Front end, admin queries", "Two settings", "1"', '"Front end, admin queries", "Two settings", "C3, A2, A4"'),
 ('"Owner approval of headers", "5"', '"Owner approval of headers", "Manager (server config)"'),
]:
    rep(old, new)
# build section: batches and lanes rows
rep('["Batches", "B1 quick wins', '["Batches (superseded by section 4)", "B1 quick wins')
rep('["Lanes", "Claude orchestrates; Codex takes back-end lanes; the front end goes to the front-end lane; each Codex change gets the adversarial review gate; a whole-batch Opus review only at the named gates"]', '["Lanes", "Seven in parallel: three Codex back-end lanes (C1 to C3) and four Antigravity front-end lanes (A1 to A4), Claude orchestrating; the lane table, contracts and waves are in section 4. Each Codex change gets the adversarial review gate; a whole-batch Opus review only at the named gate"]')
rep('["Data-dependent items", "Cannot be proven until staging data is checked", "Section 7 first"]', '["Data-dependent items", "Cannot be proven until staging data is checked", "Section 7 first"],\n ["C3 is the heaviest lane", "Seven lanes instead of nine leaves one Codex lane with most of the back end", "Two passes; if it stalls, split pass 2 off to a fourth Codex window or fall back per the standing order"]')
rep('<p class="sub">Turns the QA report', '<p class="sub">Execution plan: 7 lanes (3 Codex back end, 4 Antigravity front end), Claude orchestrating (section 4). Turns the QA report')
open(p,'w',encoding='utf-8').write(s)
