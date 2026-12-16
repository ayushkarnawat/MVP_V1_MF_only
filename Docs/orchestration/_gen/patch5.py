# -*- coding: utf-8 -*-
import re
P = r"C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\_gen\build_plan.py"
D = r"C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\_gen\plan_data.py"
s = open(P, encoding="utf-8").read()
d = open(D, encoding="utf-8").read()

def rep(old, new, count=1, src="s"):
    global s, d
    t = s if src == "s" else d
    assert old in t, old[:80]
    t = t.replace(old, new, count)
    if src == "s": s = t
    else: d = t

# ---------------- plan_data: SC-8 closed, SC-6 and SC-10 wording ----------------
a = d.index('it("SC-8"'); b = d.index('it("SC-9"')
d = d[:a] + '''it("SC-8","Index funds and ETFs get no score (owner item 1): decided, not building a second score","L","DSP Nifty Next 50 Index (and every fund filed under Other Scheme - Index Funds or ETFs) is outside the 11 equity categories the scorer knows (benchmarks.py:16). The seven-part method does not fit a fund built to copy an index.","Owner decision 16 Dec: no passive score. These funds stay unscored. What changes is only the page: it says why in plain words (SC-6) and takes no extra space (SC-9). Section 5.1 lists which groups are unscored and what the user sees for each.","Before: a tall card of dashes saying Not scored yet. After: one line saying index funds are not scored, and no empty card.","none beyond SC-6 and SC-9","none","none","Covered by SC-6 and SC-9 tests","None (nothing to build here)"),
''' + d[b:]
rep("index (until SC-8 ships)", "index (index funds and ETFs)", src="d")
rep("Redesign per mockup 1: ring, band chip, band scale with a marker, colour-coded bars with weights and values", "Keep the current layout and wording. Improve spacing, type size and alignment, use one accent colour, and thin neutral bars (mockup 1). No new elements.", src="d")
rep('"Owner feedback.","Keep the current layout', '"Owner feedback.","Keep the current layout', src="d") if False else None
rep("Options in mockup 16", "Options in mockup 14", src="d")
rep("(mockup 16)", "(mockup 14)", src="d")
rep("Three display options in mockup 15", "Three display options in mockup 12", src="d") if "Three display options in mockup 15" in d else None
rep("Three display options in mockup 12", "Three display options in mockup 12", src="d") if False else None
rep("Score card and band look poor (UI1)", "Score card spacing and polish (UI1)", src="d")

# ---------------- build_plan: numbering, mockups ----------------
rep('"HM-2": "15"', '"HM-2": "14"')
rep('("Options in mockup 16", "Options in mockup 15")', '("Options in mockup 14", "Options in mockup 14")')
rep('("(mockup 16)", "(mockup 15)")', '("(mockup 16)", "(mockup 14)")')
# remove mockup 14 (passive), renumber 15 -> 14, 16 -> 15
a = s.index("M.append(mk(14,"); b = s.index("M.append(mk(15,")
s = s[:a] + s[b:]
rep("M.append(mk(15,", "M.append(mk(14,")
rep("M.append(mk(16,", "M.append(mk(15,")
rep('14: "new", 15: "new", 16: "new"', '14: "new", 15: "new"')
rep("Mockup 16 shows the email", "Mockup 15 shows the email")
rep("new ones are 14 to 16", "new ones are 14 and 15")
rep("(1, 2, 4 to 8 and 11); the ones you asked to change are rebuilt", "(1, 2, 4 to 8 and 11); the ones you asked to change are rebuilt") if False else None
# mockup 13: replace the passive box
rep('<div class="box" style="margin-top:10px"><div class="lbl" style="color:#6b7280">After (index fund, once the Passive score exists: see mockup 14)</div>Score card appears like any scored fund.</div>',
    '<div class="box" style="margin-top:10px"><div class="lbl" style="color:#6b7280">After (index fund or ETF: same treatment)</div><span class="chip av">Not scored: index funds are not scored</span> <span class="mut">one line in the header chips, no card</span></div>')

# ---------------- mockup 1: keep layout, better spacing, one accent ----------------
parts = [("Rolling returns", 20, 86.4), ("Beats benchmark", 15, 77.3), ("Market capture", 25, 100), ("Information ratio", 10, 72.7),
         ("Sortino", 15, 95.5), ("Valuation", 10, 100), ("Cost", 5, None)]
rows = ""
for n, w, v in parts:
    if v is None:
        right = '<span class="chip av">not available, counted as 50</span>'
        fill = '<i style="display:block;height:100%;width:50%;background:#d1d5db"></i>'
    else:
        right = f'<span style="font-size:13px;font-variant-numeric:tabular-nums">{v:g}</span>'
        fill = f'<i style="display:block;height:100%;width:{v}%;background:#166534"></i>'
    rows += (f'<div style="padding:11px 0;border-top:1px solid #f0f1f2"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px">'
             f'<span style="font-size:13px">{n} <span class="mut" style="font-size:11px;margin-left:4px">{w}%</span></span>{right}</div>'
             f'<div style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden">{fill}</div></div>')
after = ('<div class="box" style="padding:24px 26px;max-width:460px">'
         '<div style="display:flex;justify-content:space-between;align-items:flex-start"><div><div class="mut" style="font-size:12px">Unifolio score</div>'
         '<div style="display:flex;align-items:baseline;gap:10px;margin-top:2px"><span style="font-size:34px;font-weight:600;letter-spacing:-.02em">88.0</span><span class="chip ex">Excellent</span></div></div>'
         '<div class="mut" style="font-size:12px;text-align:right;line-height:1.5">As of 30 Nov 2026<br>method 2.0</div></div>'
         '<div style="margin:6px 0 16px;font-size:13px">Rank 3 of 23 · Flexi Cap, Direct plans</div>'
         + rows +
         '<div style="border-top:1px solid #f0f1f2;padding-top:14px;margin-top:2px;font-size:12px" class="mut"><div>Band scale: Weak &lt;35 · Below average 35 · Average 50 · Good 65 · Excellent 80.</div>'
         '<div style="display:flex;justify-content:space-between;margin-top:6px"><span>This is information, not advice.</span><u>How is this calculated?</u></div></div></div>')
before = ('<div class="before"><div class="lbl">Before</div><div class="box b">Unifolio score &nbsp; <b>88.0</b> Excellent<br><span class="mut">Rank 3 of 23 · Flexi Cap, Regular plans</span><br><br>Rolling returns 86.4 · Beats benchmark 77.3 · Market capture 100 · Information ratio 72.7 · Sortino 95.5 · Valuation 100 · Cost (data incomplete)</div></div>')
body = '<div class="row">' + before + '<div class="after"><div class="lbl">After</div>' + after + '</div></div><div class="note">Same content and wording as today. Only the spacing, type size and alignment change, bars are thin and one colour, and the rank line says Direct plans.</div>'
new1 = ('M.append(mk(1,"Score card and band (CHANGED)","UI1 / SC-10. Fund page, Parag Parikh Flexi Cap (Direct). The current layout, with better spacing and a calmer look.",'
        + repr(body) + ',"Looks poor; the rank line wrongly says Regular plans for a Direct fund (SCA); no not-advice line (S3); the Cost part is neutral on every fund (SCB)."))\n')
a = s.index("M.append(mk(1,"); b = s.index("M.append(mk(2,")
s = s[:a] + new1 + s[b:]

# ---------------- section 5.1 rewrite ----------------
a = s.index("PASSIVE_TABLE = tbl("); b = s.index("SEC5 = f")
s = s[:a] + '''PASSIVE_TABLE = tbl(["Group", "Examples", "Why it is not scored", "What the user sees (wording to be approved)"], [
 ["Index funds and ETFs on equity indices", "DSP Nifty Next 50 Index, UTI Nifty 50 Index, Nippon India Index Fund Nifty 50", "Filed under Other Scheme - Index Funds / ETFs, outside the 11 equity categories (benchmarks.py:16); the seven parts measure a manager beating an index, which an index fund does not try to do", "One line: \\"Not scored: index funds are not scored\\""],
 ["Sectoral and Thematic", "Banking, pharma, technology, consumption funds", "Each fund's right benchmark is its own sector index; the scorer has one benchmark per category", "One line: \\"Not scored: sector funds are not scored\\""],
 ["Aggressive Hybrid, Balanced Advantage, Multi Asset, Equity Savings", "Funds mixing equity, debt, gold", "A pure equity benchmark would mislead; the mix changes over time", "One line: \\"Not scored: hybrid funds are not scored\\""],
 ["Solution oriented, International fund of funds", "Retirement and children's funds; overseas feeders", "Lock-ins and currency effects", "One line, same pattern"],
 ["Arbitrage", "Tata Arbitrage, SBI Arbitrage", "Designed to earn cash-like returns; an equity score would punish it unfairly", "One line: \\"Not scored: arbitrage funds are not scored\\""],
 ["Debt, liquid, money market", "SBI Liquid, corporate bond funds", "Different risk measures (credit, duration)", "One line: \\"Not scored: liquid funds are not scored\\""],
 ["Equity funds that fail the rules", "History under 3 years; group under 6 funds; plan unknown; data gaps", "Already handled (reason codes exist)", "Slim card or one line naming the exact reason (SC-6)"]])

''' + s[b:]
a = s.index('<h3 id="s51">'); b = s.index('<h3 id="s52">')
s = s[:a] + '''<h3 id="s51">5.1 Item 1: index funds and other funds with no score (decided: they stay unscored)</h3>
<p><b>What I checked.</b> The scorer only scores funds in 11 equity categories (Large, Large and Mid, Mid, Small, Multi, Flexi, Focused, ELSS, Value, Contra, Dividend Yield). DSP Nifty Next 50 Index is an equity fund, but its category is Other Scheme - Index Funds, so it falls outside. That is a scope choice, not a bug in the code, and the same is true of every group in the table.</p>
<div class="callout ok"><b>Decision (16 Dec):</b> no second score for index funds, and no new scoring for the other groups. A fund with no score simply says so, in plain words, and takes no extra space on the page.</div>
{PASSIVE_TABLE}
<h3>What this means for the build</h3>
{tbl(["Layer", "Change"], [["Front end", "One line among the header chips for a permanent reason; no empty card (SC-9, mockup 13)"], ["Back end", "A reason code for each group above (SC-6); nothing else"], ["Database", "none"], ["Tests", "One test per reason code, and one that an unscored fund renders no score card"]])}
<p class="sub">Counting how many funds sit in each group is optional now. If you want the numbers, the manager can run the query in section 7.</p>

''' + s[b:]

# ---------------- lanes: C2 passive removed, back end split in three even lanes ----------------
rep('"SC-8":"C2 A1"', '"SC-8":""')
rep("def lanepills(i):", '''LANE_OF.update({"HM-1":"C2 A2","HM-2":"C2 A2","HM-3":"C2 A2","HM-4":"C2","HM-5":"C2 A2","HM-6":"C2 A2",
 "GD-1":"C2 A2","GD-2":"C2 A2","GD-3":"C2 A2","GD-4":"C2","GD-5":"C2 A2","GD-6":"C2 A2","GD-8":"C2 A2","TX-2":"C2 A2"})
def lanepills(i):''')
a = s.index('("C2","Codex","Passive score engine"'); b = s.index('("A1","Antigravity","Scorer screens"')
s = s[:a] + '''("C2","Codex","Money, Gold and Real Estate back end","batch/q-c2-money-be","HM-1 to HM-6, GD-1 to GD-6, GD-8, TX-2 (Data sources status)","household aggregate and home.py, gold and real-estate services, stamp-duty data, instrument allocation, member de-duplication","Contracts B and D","Same gates; two passes: pass 1 the items with no data dependency, pass 2 after the manager's checks"),
("C3","Codex","Mutual Fund, Explore and Admin back end","batch/q-c3-mf-explore-be","MF-3, MF-5, MF-6, MF-7, MF-8 (after diagnosis), EX-1 to EX-4, EX-6, TX-1 (strip rule), TX-3","contacts services, overlap.py and insights rules, XIRR returns base, Explore services (not the scorer), consent strip rule, admin queries","Contract C","Same gates; two passes as C2"),
''' + s[b:]
rep('"Contract A (builds on fixtures)"', '"Contract A (builds on fixtures)"')
rep('["A. Score card payload", "method (active or passive), plan in one case, reason-code list for not-scored, passive part list and weights, a flag for the disclaimer", "C1, C2", "A1"]',
    '["A. Score card payload", "plan in one case, reason-code list for not-scored, a flag for the disclaimer", "C1", "A1"]')
rep('shares computed on the server, which classes are tracked", "C3", "A2"]', 'shares computed on the server, which classes are tracked", "C2", "A2"]')
rep('stamp-duty request that includes the purchase date", "C3", "A2"]', 'stamp-duty request that includes the purchase date", "C2", "A2"]')
rep('"C1 C2 C3, A1 A2 A3 A4"', '"C1 C2 C3, A1 A2 A3 A4"')
rep('"C3 pass 2 and the matching screens"', '"C2 and C3 second passes, and the matching screens"')
rep("The cost of fewer Codex lanes is that C3 is large, so it runs in two passes (the lanes table says which).", "With nine lanes the back end had five Codex lanes; with three, each one carries a bigger share, so C2 and C3 run in two passes each (the lanes table says which).")
rep("SC-1 (API casing), SC-2, SC-3, SC-4 (routes), SC-6 (reason codes), SC-7;", "SC-1 (API casing), SC-2, SC-3, SC-4 (routes), SC-6 (reason codes, including the index-fund text), SC-7;")
rep('SC-6 texts, SC-7 methodology line, SC-8 PassiveScoreCard and methodology section, SC-9, SC-10 (mockups 1, 2, 13, 14)', 'SC-6 texts, SC-7 methodology line, SC-9, SC-10 (mockups 1, 2, 13)')
rep("(mockups 3, 11, 12, 15)", "(mockups 3, 11, 12, 14)")
rep("(orange = Codex, blue = Antigravity)", "(filled grey = Codex, outlined = Antigravity)")

# ---------------- glance, risks, build, diag ----------------
rep('"Front end, back end, one migration (passive score)", "November expense ratios; P/E rows", "C1, C2, A1"', '"Front end, back end (no migration)", "November expense ratios; P/E rows", "C1, A1"')
rep('"GN7 JSON comparison", "C3, A2"', '"GN7 JSON comparison", "C2, A2"')
rep('"Gold rate rows; PIN directory; stamp-duty sources", "C3, A2"', '"Gold rate rows; PIN directory; stamp-duty sources", "C2, A2"')
rep('"Two settings", "C3, A2, A4"', '"Two settings", "C2, C3, A2, A4"')
rep(' ["Passive score method", "A new method needs your approval and a total-return index series", "Own switch; weights approved first; confirm the TRI data"],\n', '')
a = s.index(' ["C3 is the heaviest lane"'); b = s.index("\n", a)
s = s[:a].rstrip().rstrip(",") + "\n" + s[b+1:] if False else s
# remove the heaviest-lane row cleanly
rep(',\n ["C3 is the heaviest lane", "Seven lanes instead of nine leaves one Codex lane with most of the back end", "Two passes; if it stalls, split pass 2 off to a fourth Codex window or fall back per the standing order"]', '')
rep("0097 scheme_index_map, fund_scores_v2.method, admin_reminders;", "0097 admin_reminders;")
rep("the Passive score has its own switch; ", "")
rep('["10", "Inventory of unscored funds (query sketch below)", "Counts for item 1", "SC-8"]', '["10", "Optional: inventory of unscored funds (query sketch below)", "Counts per group, for the wording only", "SC-6"]')
rep("B4 Passive score (own lane, own switch). ", "")

# ---------------- CSS: calmer, premium ----------------
a = s.index('CSS = """'); b = s.index('"""', a + 10) + 3
CSS_NEW = '''CSS = """
:root{--bg:#f7f7f5;--surface:#fff;--ink:#14181a;--muted:#667069;--line:#e8eae7;--line2:#cdd2ce;--green:#166534;--greenbg:#f0f5f1;--code:#f2f3f1}
@media (prefers-color-scheme:dark){:root{--bg:#0f1311;--surface:#161b18;--ink:#e9eeea;--muted:#9aa59d;--line:#262d28;--line2:#39433c;--green:#6fcf97;--greenbg:#16241b;--code:#1d241f;color-scheme:dark}}
*{box-sizing:border-box}body{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,sans-serif;font-size:15px;line-height:1.6;margin:0;padding:40px 16px 80px;-webkit-font-smoothing:antialiased}
main{max-width:1000px;margin:0 auto;display:flex;flex-direction:column;gap:20px}
h1{font-family:'DM Sans',Inter,sans-serif;font-size:30px;font-weight:600;letter-spacing:-.02em;margin:10px 0 8px;line-height:1.2}h2{font-family:'DM Sans',Inter,sans-serif;font-size:20px;font-weight:600;letter-spacing:-.01em;margin:0 0 12px}h3{font-size:15px;font-weight:600;margin:20px 0 6px}
p{margin:0 0 12px;max-width:78ch}ul,ol{margin:0 0 12px;padding-left:22px}li{margin-bottom:4px}.sub{color:var(--muted)}
section{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:26px 28px;min-width:0}
code{font-family:"JetBrains Mono",monospace;font-size:12.5px;background:var(--code);padding:1px 6px;border-radius:5px;overflow-wrap:anywhere}
pre{font-family:"JetBrains Mono",monospace;font-size:12px;background:var(--code);padding:14px;border-radius:10px;overflow-x:auto;margin:0 0 12px;line-height:1.55}
.pill{display:inline-block;font-size:11px;font-weight:500;letter-spacing:.03em;text-transform:uppercase;padding:2px 9px;border-radius:99px;border:1px solid var(--line);color:var(--muted);white-space:nowrap}
.pill.g{background:var(--greenbg);color:var(--green);border-color:transparent}.pill.w{background:var(--code);color:var(--ink);border-color:transparent}.pill.b{border-color:var(--line2);color:var(--ink)}.pill.r{background:var(--ink);color:var(--surface);border-color:transparent}
.callout{border-left:3px solid var(--line2);background:var(--code);padding:12px 16px;border-radius:0 10px 10px 0;margin-bottom:12px}.callout.ok{border-color:var(--green)}.callout.no{border-color:var(--ink)}
table.t{border-collapse:collapse;width:100%;font-size:13.5px;margin:0 0 14px}table.t th,table.t td{border:0;border-bottom:1px solid var(--line);padding:9px 10px;text-align:left;vertical-align:top}table.t th{background:transparent;color:var(--muted);font-weight:600;font-size:12px;letter-spacing:.02em;border-bottom:1px solid var(--line2)}
.item{border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin:0 0 14px}.item header{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:10px}.item header b{font-size:15.5px;font-weight:600}
.kv{display:grid;grid-template-columns:110px 1fr;gap:6px 14px;font-size:14px;margin:0}.kv dt{color:var(--muted);font-weight:500}.kv dd{margin:0 0 6px}
.nav a{margin-right:14px;white-space:nowrap;color:var(--ink);text-decoration:none;border-bottom:1px solid var(--line2)}
.mk{background:#fff;color:#111827;color-scheme:light;--g:#16a34a;--bd:#e8eaed;--mut:#6b7280;--or:#9ca3af;--rd:#6b7280}
.mk .ref{font-size:12px;color:#6b7280;margin-bottom:10px}.mk .prob{font-size:13px;background:#f9fafb;border-left:3px solid #d1d5db;padding:9px 12px;border-radius:0 8px 8px 0;margin-bottom:14px}
.mk .row{display:grid;grid-template-columns:1fr 1fr;gap:18px}.mk .row3{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}.mk .lbl{font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;margin-bottom:8px}
.mk .before .lbl{color:#6b7280}.mk .after .lbl,.mk .rec .lbl{color:#166534}
.mk .box{border:1px solid var(--bd);border-radius:12px;padding:16px;background:#fff;font-size:13px}.mk .b{background:#fafafa}.mk .mut{color:var(--mut)}
.mk .chip{display:inline-block;padding:2px 10px;border-radius:99px;font-size:11px;font-weight:500}.mk .ex{background:#f0f5f1;color:#166534}.mk .gd{background:#f3f4f6;color:#374151}.mk .av{background:#f3f4f6;color:#6b7280}
.mk .bar{height:5px;background:#eef0f1;border-radius:9px;overflow:hidden}.mk .bar i{display:block;height:100%;background:#166534}
.mk .btn{display:inline-block;padding:7px 15px;border-radius:9px;background:var(--g);color:#fff;font-weight:600;font-size:12px}.mk .btn.o{background:#fff;color:#111827;border:1px solid var(--bd)}
.mk .ring{width:84px;height:84px;border-radius:50%;background:conic-gradient(#166534 0 88%,#e5e7eb 0);display:grid;place-items:center}.mk .ring b{width:62px;height:62px;border-radius:50%;background:#fff;display:grid;place-items:center;font-size:22px}
.mk .li{display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid #f0f1f2}.mk .li:last-child{border:0}
.mk input.f{width:100%;padding:8px;border:1px solid var(--bd);border-radius:8px;font-size:13px}.mk .grid2{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.mk .ov{background:#0000001a;padding:14px;border-radius:10px}.mk .track{position:relative;height:6px;background:#d1d5db;border-radius:9px;margin:18px 6px}.mk .track i{position:absolute;left:0;top:0;height:6px;width:55%;background:#166534;border-radius:9px}
.mk .thumb{position:absolute;left:55%;top:-8px;width:22px;height:22px;border-radius:50%;background:#fff;border:3px solid #166534;box-shadow:0 1px 4px #0004;margin-left:-11px}.mk .note{font-size:12px;color:var(--mut);margin-top:12px}
.mk .big{font-size:24px;font-weight:600;letter-spacing:-.01em}.mk .seg{display:flex;height:10px;border-radius:9px;overflow:hidden;margin:10px 0}.mk .seg i{display:block;height:100%}
@media(max-width:720px){.mk .row,.mk .row3{grid-template-columns:1fr}.kv{grid-template-columns:1fr}}
"""'''
s = s[:a] + CSS_NEW + s[b:]

# ---------------- final page-level colour fixes (calm palette) ----------------
FIXES = '''
FINAL_FIXES += [
 ("width:36%;background:#16a34a", "width:36%;background:#166534"),
 ("width:36.2%;background:#16a34a", "width:36.2%;background:#166534"),
 ("background:#2563eb", "background:#5b9a73"),
 ("background:#ec4899", "background:#c3d9ca"),
 ('<div style="height:4px;background:linear-gradient(90deg,#16a34a,#4ade80)"></div>', ''),
 ("background:#e8f7ee", "background:#f3f4f6"),
 ('stroke="#16a34a"', 'stroke="#4b5563"'),
 ("background:#fef2f2;border:1px solid #fecaca", "background:#fafafa;border:1px solid #e8eaed"),
 ("background:#fee2e2", "background:#f3f4f6"),
 ('stroke="#dc2626"', 'stroke="#4b5563"'),
 ("color:#991b1b", "color:#111827"),
 ('color:#16a34a">Before you add', 'color:#6b7280">Before you add'),
]
'''
rep("for _a,_b in FINAL_FIXES:", FIXES + "for _a,_b in FINAL_FIXES:")
open(P, "w", encoding="utf-8").write(s)
open(D, "w", encoding="utf-8").write(d)
print("patched")
