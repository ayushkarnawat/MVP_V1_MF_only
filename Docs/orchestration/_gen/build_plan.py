# -*- coding: utf-8 -*-
import sys, html, io
sys.path.insert(0, r"C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\_gen")
from plan_data import W, DECISIONS
e = html.escape
OVR = {"HM-1": "12", "HM-2": "14", "NV-1": "6", "NV-2": "6", "GD-7": "11"}
FIX = [("mockup 15; recommendation B", "mockup 12; recommendation B"), ("Options in mockup 14", "Options in mockup 14"),
       ("Three display options in mockup 15", "Three display options in mockup 12"),
       ("Mockup 15 shows A", "Mockup 12 shows A"), ("(mockup 16)", "(mockup 14)")]
def fx(s):
    for a, b in FIX: s = s.replace(a, b)
    return s

CSS = """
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
"""

def sev(s):
    m = {"H": ("High", "r"), "M": ("Medium", "w"), "L": ("Low", "g")}[s]
    return f'<span class="pill {m[1]}">{m[0]}</span>'


LANE_OF = {"SC-1":"C1 A1","SC-2":"C1","SC-3":"C1","SC-4":"C1 A1","SC-5":"A1","SC-6":"C1 A1","SC-7":"C1 A1","SC-8":"","SC-9":"A1","SC-10":"A1",
 "HM-1":"C3 A2","HM-2":"C3 A2","HM-3":"C3 A2","HM-4":"C3","HM-5":"C3 A2","HM-6":"C3 A2",
 "GD-1":"C3 A2","GD-2":"C3 A2","GD-3":"C3 A2","GD-4":"C3","GD-5":"C3 A2","GD-6":"C3 A2","GD-7":"A2","GD-8":"C3 A2",
 "MF-1":"A3","MF-2":"A3","MF-3":"C3 A3","MF-4":"A3","MF-5":"C3 A3","MF-6":"C3","MF-7":"C3 A3","MF-8":"C3 A3",
 "NV-1":"A4","NV-2":"A4","NV-3":"A4 A3","EX-1":"C3 A4","EX-2":"C3 A4","EX-3":"C3","EX-4":"C3 A4","EX-5":"A4","EX-6":"C3 A4",
 "TX-1":"C3 A2","TX-2":"C3 A2","TX-3":"C3 A4","SE-1":"Manager"}
LANE_OF.update({"HM-1":"C2 A2","HM-2":"C2 A2","HM-3":"C2 A2","HM-4":"C2","HM-5":"C2 A2","HM-6":"C2 A2",
 "GD-1":"C2 A2","GD-2":"C2 A2","GD-3":"C2 A2","GD-4":"C2","GD-5":"C2 A2","GD-6":"C2 A2","GD-8":"C2 A2","TX-2":"C2 A2"})
def lanepills(i):
    return "".join(f'<span class="pill {"b" if l.startswith("A") else "w" if l.startswith("C") else ""}">{l}</span>' for l in LANE_OF.get(i, "").split())

def item(x):
    mk = OVR.get(x["id"], x["mock"])
    link = f' <a href="#mk-{mk}"><span class="pill b">mockup {mk}</span></a>' if mk else ""
    rows = [("Issue", x["issue"]), ("Fix", x["fix"]), ("Before / after", x["flow"]), ("Front end", x["fe"]), ("Back end", x["be"]), ("Database", x["db"]), ("Tests", x["test"]), ("Risk", x["risk"])]
    kv = "".join(f"<dt>{a}</dt><dd>{e(fx(b))}</dd>" for a, b in rows)
    return f'<article class="item" id="{x["id"]}"><header><span class="pill">{x["id"]}</span>{sev(x["sev"])}<b>{e(x["title"])}</b>{lanepills(x["id"])}{link}</header><dl class="kv">{kv}</dl></article>'

def workstream(w):
    return f'<section id="{w["code"]}"><h2>{w["code"]} · {e(w["title"])}</h2><p class="sub">{e(w["intro"])}</p>' + "".join(item(i) for i in w["items"]) + "</section>"

def mk(n, title, ref, body, prob=None):
    p = f'<div class="prob">{prob}</div>' if prob else ""
    return f'<section class="mk" id="mk-{n}"><h2>Mockup {n} · {title}</h2><div class="ref">{ref}</div>{p}{body}</section>'

M = []
M.append(mk(1,"Score card and band (CHANGED)","UI1 / SC-10. Fund page, Parag Parikh Flexi Cap (Direct). The current layout, with better spacing and a calmer look.",'<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">Unifolio score &nbsp; <b>88.0</b> Excellent<br><span class="mut">Rank 3 of 23 · Flexi Cap, Regular plans</span><br><br>Rolling returns 86.4 · Beats benchmark 77.3 · Market capture 100 · Information ratio 72.7 · Sortino 95.5 · Valuation 100 · Cost (data incomplete)</div></div><div class="after"><div class="lbl">After</div><div class="box" style="padding:24px 26px;max-width:460px"><div style="display:flex;justify-content:space-between;align-items:flex-start"><div><div class="mut" style="font-size:12px">Unifolio score</div><div style="display:flex;align-items:baseline;gap:10px;margin-top:2px"><span style="font-size:34px;font-weight:600;letter-spacing:-.02em">88.0</span><span class="chip ex">Excellent</span></div></div><div class="mut" style="font-size:12px;text-align:right;line-height:1.5">As of 30 Nov 2026<br>method 2.0</div></div><div style="margin:6px 0 16px;font-size:13px">Rank 3 of 23 · Flexi Cap, Direct plans</div><div style="padding:11px 0;border-top:1px solid #f0f1f2"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px"><span style="font-size:13px">Rolling returns <span class="mut" style="font-size:11px;margin-left:4px">20%</span></span><span style="font-size:13px;font-variant-numeric:tabular-nums">86.4</span></div><div style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden"><i style="display:block;height:100%;width:86.4%;background:#166534"></i></div></div><div style="padding:11px 0;border-top:1px solid #f0f1f2"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px"><span style="font-size:13px">Beats benchmark <span class="mut" style="font-size:11px;margin-left:4px">15%</span></span><span style="font-size:13px;font-variant-numeric:tabular-nums">77.3</span></div><div style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden"><i style="display:block;height:100%;width:77.3%;background:#166534"></i></div></div><div style="padding:11px 0;border-top:1px solid #f0f1f2"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px"><span style="font-size:13px">Market capture <span class="mut" style="font-size:11px;margin-left:4px">25%</span></span><span style="font-size:13px;font-variant-numeric:tabular-nums">100</span></div><div style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden"><i style="display:block;height:100%;width:100%;background:#166534"></i></div></div><div style="padding:11px 0;border-top:1px solid #f0f1f2"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px"><span style="font-size:13px">Information ratio <span class="mut" style="font-size:11px;margin-left:4px">10%</span></span><span style="font-size:13px;font-variant-numeric:tabular-nums">72.7</span></div><div style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden"><i style="display:block;height:100%;width:72.7%;background:#166534"></i></div></div><div style="padding:11px 0;border-top:1px solid #f0f1f2"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px"><span style="font-size:13px">Sortino <span class="mut" style="font-size:11px;margin-left:4px">15%</span></span><span style="font-size:13px;font-variant-numeric:tabular-nums">95.5</span></div><div style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden"><i style="display:block;height:100%;width:95.5%;background:#166534"></i></div></div><div style="padding:11px 0;border-top:1px solid #f0f1f2"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px"><span style="font-size:13px">Valuation <span class="mut" style="font-size:11px;margin-left:4px">10%</span></span><span style="font-size:13px;font-variant-numeric:tabular-nums">100</span></div><div style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden"><i style="display:block;height:100%;width:100%;background:#166534"></i></div></div><div style="padding:11px 0;border-top:1px solid #f0f1f2"><div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:7px"><span style="font-size:13px">Cost <span class="mut" style="font-size:11px;margin-left:4px">5%</span></span><span class="chip av">not available, counted as 50</span></div><div style="height:4px;border-radius:9px;background:#eef0f1;overflow:hidden"><i style="display:block;height:100%;width:50%;background:#d1d5db"></i></div></div><div style="border-top:1px solid #f0f1f2;padding-top:14px;margin-top:2px;font-size:12px" class="mut"><div>Band scale: Weak &lt;35 · Below average 35 · Average 50 · Good 65 · Excellent 80.</div><div style="display:flex;justify-content:space-between;margin-top:6px"><span>This is information, not advice.</span><u>How is this calculated?</u></div></div></div></div></div><div class="note">Same content and wording as today. Only the spacing, type size and alignment change, bars are thin and one colour, and the rank line says Direct plans.</div>',"Looks poor; the rank line wrongly says Regular plans for a Direct fund (SCA); no not-advice line (S3); the Cost part is neutral on every fund (SCB)."))
M.append(mk(2,"Fund page layout: the empty left area","UI2 (unchanged mockup)","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box" style="display:grid;grid-template-columns:1fr 1fr;gap:10px"><div class="b" style="height:170px;padding:8px">Stat band<br><span class="mut">(rest of the box is empty)</span></div><div class="b" style="height:170px;padding:8px">Score card + Risk diagnostics (tall)</div></div></div>
<div class="after"><div class="lbl">After</div><div class="box" style="display:grid;gap:10px"><div class="b" style="padding:8px">Stat band, full width (NAV · returns · risk · cost · size)</div><div class="grid2"><div class="b" style="padding:8px;height:80px">Score card</div><div class="b" style="padding:8px;height:80px">Risk diagnostics, 8 rows in two columns</div></div></div></div></div>""","The left box is stretched to the height of the score card, leaving a large blank space."))
M.append(mk(3,"Consent screen (gold, property, Explore fit) (CHANGED)","GC1 / TX-1. No emojis; clearer layout. The same copy is used for Explore fit consent. The sentences are the existing draft wording; the grey helper line under the title is new and optional.","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">**Track your gold and property in Unifolio**<br>- Unifolio stores the gold and property details you add &nbsp;&nbsp;&nbsp;&nbsp; what you own, quantities…<br>- **Withdrawing deletes all your gold and property data immediately and permanently.**</div></div><div class="after"><div class="lbl">After</div><div class="box" style="padding:0;overflow:hidden;max-width:440px"><div style="height:4px;background:linear-gradient(90deg,#16a34a,#4ade80)"></div><div style="padding:18px 20px"><div style="font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#16a34a">Before you add gold or property</div><div style="font-size:18px;font-weight:700;margin:4px 0 2px">Track your gold and property</div><div class="mut" style="font-size:12px;margin-bottom:6px">Read this once. You can withdraw at any time from Profile.</div><div style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2"><span style="flex:none;width:30px;height:30px;border-radius:9px;background:#e8f7ee;display:grid;place-items:center"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg></span><span style="font-size:13px">Private to your family; stored only with your consent</span></div><div style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2"><span style="flex:none;width:30px;height:30px;border-radius:9px;background:#e8f7ee;display:grid;place-items:center"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 17l5-5 4 4 7-8"/><path d="M15 8h5v5"/></svg></span><span style="font-size:13px">Used for your estimated values and reminders you choose</span></div><div style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2"><span style="flex:none;width:30px;height:30px;border-radius:9px;background:#e8f7ee;display:grid;place-items:center"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/></svg></span><span style="font-size:13px">Estimates, not valuations, not investment advice</span></div><div style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2"><span style="flex:none;width:30px;height:30px;border-radius:9px;background:#e8f7ee;display:grid;place-items:center"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/></svg></span><span style="font-size:13px">Never sold, never used for advertising</span></div><div style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2"><span style="flex:none;width:30px;height:30px;border-radius:9px;background:#e8f7ee;display:grid;place-items:center"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12l4 4 10-10"/></svg></span><span style="font-size:13px">Optional: mutual fund tracking is unchanged</span></div><div style="display:flex;gap:12px;align-items:center;margin-top:12px;padding:10px 12px;border-radius:10px;background:#fef2f2;border:1px solid #fecaca"><span style="flex:none;width:30px;height:30px;border-radius:9px;background:#fee2e2;display:grid;place-items:center"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#dc2626" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l9 16H3z"/><path d="M12 10v4M12 17h.01"/></svg></span><span style="font-size:13px;color:#991b1b"><b>Withdrawing deletes this data permanently</b></span></div><label style="display:flex;gap:10px;align-items:center;margin-top:14px;font-size:13px"><span style="width:18px;height:18px;border:2px solid #9ca3af;border-radius:5px;display:inline-block"></span>I agree. <u>Privacy Policy</u></label><div style="display:flex;gap:10px;justify-content:flex-end;margin-top:14px"><span class="btn o">Not now</span><span class="btn" style="opacity:.5">Agree and continue</span></div></div></div></div></div>""","Raw ** marks show, and the first bullet is split into two misaligned columns. The text is still a draft."))
M.append(mk(4,"Explore: news that can be opened","E4 / EX-4 (unchanged mockup)","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">Disclosure notice, 12 Dec<br>Disclosure notice, 5 Dec<br><span class="mut">(plain text, nothing happens on click)</span></div></div>
<div class="after"><div class="lbl">After</div><div class="box"><div class="li"><div><b>Nippon India Small Cap: monthly portfolio disclosed</b><div class="mut">Fund house · AMC site · 3 h ago</div></div><span>↗</span></div><div class="li"><div><b>Small-cap funds see record SIP inflows</b><div class="mut">Sector news · Mint · 6 h ago</div></div><span>↗</span></div><div class="note">Opens the source in a new tab. Same card style as Home news.</div></div></div></div>"""))
M.append(mk(5,"SIP calculator: visible slider and typed amount","E5, E6 / EX-5 (unchanged mockup)","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">Monthly amount<br><br><span style="display:inline-block;width:18px;height:18px;border-radius:50%;background:var(--g);margin-left:90px"></span></div></div>
<div class="after"><div class="lbl">After</div><div class="box">Monthly amount<div style="display:flex;gap:8px;align-items:center;margin-top:6px"><span class="mut">₹</span><input class="f" style="width:130px" value="5,000"><span class="mut">drag or type</span></div><div class="track"><i></i><span class="thumb"></span></div><div style="display:flex;justify-content:space-between" class="mut"><span>₹500</span><span>₹1,00,000</span></div></div></div></div>"""))
M.append(mk(6,"Add data and Add Investment","NV-1, NV-2, NV-3 (unchanged mockup)","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">[▶ + Add data] &nbsp; Investments: Gold <span class="chip av">new</span><br><br>Click "Mutual Fund": the page behind becomes the CAS upload page.</div></div>
<div class="after"><div class="lbl">After</div><div class="box"><span class="btn o">+ Add data</span> &nbsp; <span class="btn">+ Add Investment ▾</span><div class="box" style="margin-top:8px;padding:6px 10px"><div class="li">Mutual fund (CAS upload)</div><div class="li">Gold</div><div class="li">Real estate</div></div><div class="ov" style="margin-top:10px"><div class="box">Pop-up: choose family member → upload options<br><span class="mut">The page behind stays on Investments.</span></div></div><div class="note">No arrow icon, no "New" chips anywhere.</div></div></div></div>""","Add Investment never offers Gold or Real Estate; the pop-up changes the page behind it; a stray arrow; permanent New badges."))
M.append(mk(7,"Journal: first view","MF-2 (unchanged mockup; best reading of the owner's note)","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">Journal: empty panel until a note is opened and closed.</div></div>
<div class="after"><div class="lbl">After</div><div class="box"><div class="grid2"><div><b>Your notes</b><div class="li">Why I bought Parag Parikh<span class="mut">12 Dec</span></div><div class="li">Review SIP in March<span class="mut">3 Dec</span></div></div><div><b>Suggestions</b><div class="li">Add a note on a recent change</div><div class="li">Set a review date for a fund</div><div class="li">Record why you sold</div></div></div><div style="margin-top:8px"><span class="btn">+ New note</span></div></div></div></div>"""))
M.append(mk(8,"What-If: type, then calculate","MF-1 (unchanged mockup)","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">Amount: 1 → reload · 12 → reload · 125 → reload …</div></div>
<div class="after"><div class="lbl">After</div><div class="box">Amount to sell <input class="f" style="width:140px" value="125000"> <span class="btn">Show result</span><div class="note">Runs on Enter or the button, or 600 ms after the last key. The previous result stays on screen meanwhile.</div></div></div></div>"""))
M.append(mk(9,"Profile > Documents: a simple list inside Profile (CHANGED)","MF-4, owner item 4. The Vault stays exactly as it is.","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">Profile → Documents → jumps to Mutual Funds → Vault (a second copy of the same list, with all the Vault tools).</div></div>
<div class="after"><div class="lbl">After</div><div class="box"><span class="chip gd">Personal</span> <span class="chip gd">Family</span> <span class="chip ex">Documents</span> <span class="chip gd">Data sources</span>
<div style="display:flex;justify-content:space-between;align-items:center;margin:10px 0"><div><b>Your documents</b><div class="mut">A simple view. To request statements or upload, use the Vault.</div></div><span class="btn o">Open Vault ↗</span></div>
<div style="margin-bottom:6px"><span class="chip ex">All 9</span> <span class="chip gd">Statements 4</span> <span class="chip gd">SOAs 2</span> <span class="chip gd">Tax 2</span> <span class="chip gd">Other 1</span></div>
<div class="li"><div>CAS statement, Nov 2026<div class="mut">Statements · 2 Dec 2026 · 412 KB</div></div><span><u>View</u> · <u>Download</u></span></div>
<div class="li"><div>SOA, Parag Parikh Flexi Cap<div class="mut">SOAs · 14 Nov 2026 · 96 KB</div></div><span><u>View</u> · <u>Download</u></span></div>
<div class="li"><div>Capital gains report FY 2025-26<div class="mut">Tax · 3 Aug 2026 · 188 KB</div></div><span><u>View</u> · <u>Download</u></span></div>
<div class="note">Read-only: no upload, no request, no delete here. If Vault consent is not accepted (or was withdrawn) this page shows: "Documents live in your Vault. Open Vault to get started."</div></div></div></div>"""))
M.append(mk(10,"Contacts: everything stays, suggestions in three groups, names filled (CHANGED)","MF-5, owner items 5 and 6. Add, edit, delete and search are unchanged.","""<div class="row"><div class="before"><div class="lbl">Before (from the owner's screenshot)</div><div class="box b"><b>Found in your statements</b> <span class="mut">Dismiss</span><br>2 distributors from your folios aren't in your contacts yet.<br><div class="li"><div><b>Name not found at AMFI</b><div class="mut">ARN-0145 · 1 fund · CHANDRA TRIPATHI</div></div><span class="btn o">+ Add</span></div><div class="li"><div><b>Name not found at AMFI</b><div class="mut">ARN-0845 · 1 fund · CHANDRA TRIPATHI</div></div><span class="btn o">+ Add</span></div></div></div>
<div class="after"><div class="lbl">After</div><div class="box"><div style="display:flex;gap:8px;margin-bottom:8px"><input class="f" value="Search name, firm or ARN / INA / INZ"><span class="btn">+ Add contact</span></div>
<b>Found in your statements</b> <span class="chip gd">names from AMFI's register</span>
<div class="li"><div><b>Sample Wealth Services Pvt Ltd</b><div class="mut">ARN-1234 · 3 funds · AMFI register, checked 14 Dec</div></div><span class="btn o">+ Add</span></div>
<div class="li"><div><b>ARN-0145</b> <span class="chip av">not in the register</span><div class="mut">1 fund · <input class="f" style="width:150px;display:inline-block;padding:3px" value="Type a name (optional)"></div></div><span class="btn o">+ Add</span></div>
<b style="display:block;margin-top:8px">Fund houses and registrars for your funds</b>
<div class="li"><div>DSP Mutual Fund<div class="mut">Investor service · 1 fund</div></div><span class="btn o">+ Add</span></div><div class="li"><div>CAMS<div class="mut">Registrar · 4 funds</div></div><span class="btn o">+ Add</span></div>
<b style="display:block;margin-top:8px">Complaints and regulators</b>
<div class="li"><div>SEBI SCORES<div class="mut">Complaints about listed entities and intermediaries</div></div><span class="btn o">+ Add</span></div>
<b style="display:block;margin-top:8px">Your contacts <span class="mut">(unchanged)</span></b><div class="li"><div>Anil Kumar · Adviser<div class="mut">edit · delete</div></div></div><div class="note">Nothing is added until you press + Add. Dismiss hides a group.</div></div></div></div>""","The names of both distributors read \"Name not found at AMFI\" even though the ARN is known."))
M.append(mk(11,"Add property: PIN fills the locality, calendar only","GD-7 (unchanged mockup; needs the PIN directory loaded)","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">PIN 110001 · Locality (blank)<br>Purchase date: free typing, no calendar icon on one form</div></div>
<div class="after"><div class="lbl">After</div><div class="box"><div class="grid2"><div>PIN code<input class="f" value="110001"></div><div>Locality <span class="chip ex">auto</span><input class="f" value="Connaught Place"></div></div><div style="margin-top:8px">Purchase date<input class="f" value="📅  Pick a date" readonly></div><div class="note">Locality is editable. Dates use a calendar picker only, shown as dd/mm/yyyy.</div></div></div></div>"""))
M.append(mk(12,"Home headline: whole number, three options (CHANGED)","HM-1, owner item 7. Numbers are the synthetic household's: mutual funds ₹1,04,80,872 + gold ₹4,78,377 + property ₹1,80,00,000 = ₹2,89,59,272","""<div class="row3">
<div class="box"><div class="lbl" style="color:#6b7280">Option A · whole numbers everywhere</div>Your family's wealth<div class="big">₹2,89,59,272</div><div class="mut">▲ +₹3,37,729 (+3.33%) market change this month</div><div class="seg"><i style="width:36%;background:#16a34a"></i><i style="width:2%;background:#2563eb"></i><i style="width:62%;background:#ec4899"></i></div>
<div class="li"><span>Mutual funds</span><b>₹1,04,80,872</b></div><div class="li"><span>Gold</span><b>₹4,78,377</b></div><div class="li"><span>Real estate</span><b>₹1,80,00,000</b></div><div class="note">Most exact. Eight-digit numbers get wide in small tiles.</div></div>
<div class="box rec" style="border-color:#16a34a"><div class="lbl">Option B · recommended</div>Your family's wealth<div class="big">₹2,89,59,272</div><div class="mut">▲ +₹3,37,729 (+3.33%) market change this month</div><div class="seg"><i style="width:36%;background:#16a34a"></i><i style="width:2%;background:#2563eb"></i><i style="width:62%;background:#ec4899"></i></div>
<div class="li"><span>Mutual funds</span><b>₹1.05 Cr</b></div><div class="li"><span>Gold</span><b>₹4.78 L</b></div><div class="li"><span>Real estate</span><b>₹1.80 Cr</b></div><div class="note">Whole number where it matters (headline, Gold and Real Estate main tiles); compact in small tiles; full value on hover or tap.</div></div>
<div class="box"><div class="lbl" style="color:#6b7280">Option C · compact (today's style)</div>Your family's wealth<div class="big">₹2.90 Cr</div><div class="mut">▲ +₹3.38 L (+3.33%) market change this month</div><div class="seg"><i style="width:36%;background:#16a34a"></i><i style="width:2%;background:#2563eb"></i><i style="width:62%;background:#ec4899"></i></div>
<div class="li"><span>Mutual funds</span><b>₹1.05 Cr</b></div><div class="li"><span>Gold</span><b>₹4.78 L</b></div><div class="li"><span>Real estate</span><b>₹1.80 Cr</b></div><div class="note">Cleanest, but rounds away ₹40,000 on the headline.</div></div></div>
<div class="note">In every option the headline includes gold and property (today it shows mutual funds only). The "market change this month" line stays about market-priced assets and carries that label.</div>""","Today the headline is ₹1,04,80,872 (mutual funds only) while the donut says ₹2.90 Cr."))
M.append(mk(13,"Fund with no score: no card, full-width stat band (CHANGED)","SC-9, owner item 9. Example: DSP Nifty Next 50 Index (₹25,563 current, ₹24,000 invested, +₹1,563, 11.3% XIRR, 0.39% expense ratio, from the owner's screenshot)","""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b" style="display:grid;grid-template-columns:1.6fr 1fr;gap:10px"><div style="border:1px solid #e5e7eb;border-radius:8px;padding:8px;height:200px">Stat band<br><span class="mut">Current ₹25,563 · Invested ₹24,000 · Gain +₹1,563 · XIRR 11.3% · Expense 0.39%</span><br><span class="mut">(large blank area)</span></div><div style="border:1px solid #e5e7eb;border-radius:8px;padding:8px;height:200px">Unifolio Fund Score<br><span class="mut">Not scored yet: our score covers diversified equity funds for now</span><br><br>Rolling returns –<br>Beats benchmark –<br>Market capture –<br>… seven dashes</div></div></div>
<div class="after"><div class="lbl">After (liquid, arbitrage, debt: permanent, no card)</div><div class="box"><div style="margin-bottom:8px"><span class="chip gd">Direct Plan</span> <span class="chip gd">Debt</span> <span class="chip av">Not scored: liquid funds are not scored</span></div><div style="border:1px solid #e5e7eb;border-radius:8px;padding:8px">Stat band, full width<br><span class="mut">Current · Invested · Gain · XIRR · Expense ratio</span></div><div class="note">Below it, the rest of the page moves up.</div></div>
<div class="box" style="margin-top:10px"><div class="lbl" style="color:#6b7280">After (index fund or ETF: same treatment)</div><span class="chip av">Not scored: index funds are not scored</span> <span class="mut">one line in the header chips, no card</span></div>
<div class="box" style="margin-top:10px"><div class="lbl" style="color:#6b7280">After (a scoreable fund with a data gap)</div><span class="chip av">Score pending: November expense ratio not loaded</span> a slim one-line card, no seven dashes.</div></div></div>""","A tall card of dashes and a blank area on the left for every unscored fund."))
M.append(mk(14,"Wealth by class: one bar instead of three tiles (NEW)","HM-2, owner item 8. Three options","""<div class="box b"><b>Today:</b> [Gold 1.7% of tracked wealth · ₹4.78 L of ₹2.90 Cr] [Real Estate 62.3% net of loans] [Not yet tracked: Equity, FDs] &nbsp;<span class="mut">(donut below says Real Estate 62.4%)</span></div>
<div class="row3" style="margin-top:12px">
<div class="box"><div class="lbl" style="color:#6b7280">Option A · remove the strip</div>The donut card below already shows every class. Gold and Real Estate rows there become clickable.<div class="note">Least clutter, but no quick glance under the headline.</div></div>
<div class="box rec" style="border-color:#16a34a"><div class="lbl">Option B · recommended</div><b>Where your wealth sits</b><div class="seg"><i style="width:36.2%;background:#16a34a"></i><i style="width:1.7%;background:#2563eb"></i><i style="width:62.2%;background:#ec4899"></i></div><div class="li"><span>● Mutual funds</span><span>₹1,04,80,872 · 36.2%</span></div><div class="li"><span>● Gold</span><span>₹4,78,377 · 1.7%</span></div><div class="li"><span>● Real estate (net of loans)</span><span>₹1,80,00,000 · 62.2%</span></div><div class="note">Each row opens its page. Same numbers as the donut (one formula). Classes not tracked yet are listed in one grey line: "Direct stocks, FDs and bonds, US stocks: coming soon".</div></div>
<div class="box"><div class="lbl" style="color:#6b7280">Option C · keep three tiles, fix them</div>[Gold ₹4,78,377 · 1.7%] [Real estate ₹1,80,00,000 · 62.2%] [Coming soon: direct stocks, FDs, US stocks]<div class="note">Same layout as today with whole numbers and the wrong "Equity" wording fixed.</div></div></div>"""))
M.append(mk(15,"Reminder email for the Scorer insight-line test (NEW)","Owner item 3; plan in section 5.3","""<div class="box" style="max-width:560px"><div class="mut">From: Unifolio admin &lt;no-reply@…&gt; · To: owner</div><div style="margin:6px 0"><b>Subject: Test the Scorer insight line: two months of scores now exist</b></div>
<p>The second month of Scorer V2 scores (31 Dec 2026) was published on <b>22 Jan 2027</b>. The "Moved from … to …" line could not be tested before because only one month existed.</p>
<p><b>Please check (about 10 minutes):</b></p><ol><li>Fund page, Insights: a fund whose band changed shows "Score rose/fell from … to … this month".</li><li>Home: a fund that dropped a band shows a "Worth a look" card.</li><li>Fund scores table: the Change column has numbers, not dashes.</li><li>Admin, Scorer review: funds that moved more than 15 points are listed.</li></ol>
<p class="mut">Full steps: Part 8, row SC-08 of the manual QA guide. Reply to this email with Pass, Fail or notes.</p><div class="note">If the second month is not published by 25 Jan, a different email says so and asks the manager why.</div></div>"""))

import re
_orig = io.open(r"C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\_gen\original-mockups-backup.html", encoding="utf-8").read()
_blocks = _orig.split('<div class="card">')[1:]
UNCHANGED = {}
for _b in _blocks:
    _b = _b[:_b.rindex('</div>')]
    _n = int(re.match(r'<h2>(\d+)\.', _b).group(1))
    _b = re.sub(r'<h2>(\d+)\. ', r'<h2>Mockup \1 · ', _b, 1)
    UNCHANGED[_n] = f'<section class="mk" id="mk-{_n}">' + _b + '</section>'
TAG = {1: "changed", 3: "changed", 9: "changed", 10: "changed", 12: "changed", 13: "changed", 14: "new", 15: "new"}
for _i in range(len(M)):
    _n = _i + 1
    if _n in (2, 4, 5, 6, 7, 8, 11):
        M[_i] = UNCHANGED[_n]
        _t = "unchanged"
    else:
        _t = TAG[_n]
    _cls = {"unchanged": "g", "changed": "w", "new": "b"}[_t]
    M[_i] = M[_i].replace("</h2>", f' <span class="pill {_cls}">{_t}</span></h2>', 1)
FINAL_FIXES = [
 ("4,78,377", "4,78,400"),
 ("▲ +₹3,37,729 (+3.33%) market change this month", "▲ change this month (market-priced assets only)"),
 ("▲ +₹3.38 L (+3.33%) market change this month", "▲ change this month (market-priced assets only)"),
 ("rounds away ₹40,000 on the headline", "rounds away about ₹41,000 on the headline"),
 ("Example: DSP Nifty Next 50 Index (₹25,563 current, ₹24,000 invested, +₹1,563, 11.3% XIRR, 0.39% expense ratio, from the owner's screenshot)", "Example: DSP Nifty Next 50 Index Fund (the fund page in your screenshot)"),
 ("Current ₹25,563 · Invested ₹24,000 · Gain +₹1,563 · XIRR 11.3% · Expense 0.39%", "Current · Invested · Gain · XIRR · Expense ratio"),
 ("ARN-0145 · 1 fund · CHANDRA TRIPATHI", "ARN-0145 · CHANDRA TRIPATHI"),
 ("ARN-0845 · 1 fund · CHANDRA TRIPATHI", "ARN-0845 · CHANDRA TRIPATHI"),
 ('<div class="mut">1 fund · <input', '<div class="mut"><input'),
 ("= ₹2,89,59,272", "= ₹2,89,59,272 (gold rounded to the nearest ₹100 so the rows add up)"),
 ("The monthly job runs on the 22nd at 08:00, so the second month (31 December) is expected on <b>22 January 2027</b>, not 16 January, unless the manager publishes it by hand earlier.", "The monthly job is believed to run around the 22nd (the manager should confirm), so the second month (31 December) is expected around <b>22 January 2027</b>, not 16 January, unless the manager publishes it by hand earlier."),
]

def tbl(head, rows):
    return '<table class="t"><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>"

total = sum(len(w["items"]) for w in W)
glance = tbl(["Workstream", "Items", "What changes", "Needs data or ops first", "Lanes"], [
 ["W1 Scorer V2", len(W[0]["items"]), "Front end, back end (no migration)", "November expense ratios; P/E rows", "C1, A1"],
 ["W2 Home and Investments", len(W[1]["items"]), "Front end, one back-end aggregate", "GN7 JSON comparison", "C2, A2"],
 ["W3 Gold and Real Estate", len(W[2]["items"]), "Front end, back end, rules data", "Gold rate rows; PIN directory; stamp-duty sources", "C2, A2"],
 ["W4 Mutual Fund pages", len(W[3]["items"]), "Front end mostly; contacts back end", "Tax report error_code; SBI debt file", "C3, A3"],
 ["W5 Navigation", len(W[4]["items"]), "Front end only (routing)", "none", "A4 (A3 for profileNav)"],
 ["W6 Explore", len(W[5]["items"]), "Front end, small back end", "Consent text published; news job", "C3, A4"],
 ["W7 Consent, Data sources, Admin", len(W[6]["items"]), "Front end, admin queries", "Two settings", "C2, C3, A2, A4"],
 ["W8 Security", len(W[7]["items"]), "Server config", "Owner approval of headers", "Manager (server config)"],
])
dec = tbl(["#", "Decision", "Answer", "Status"], [[a, e(b), e(fx(c)), '<span class="pill g">Approved 16 Dec</span>'] for a, b, c in DECISIONS])
ws_html = "".join(workstream(w) for w in W)

PASSIVE_TABLE = tbl(["Group", "Examples", "Why it is not scored", "What the user sees (wording to be approved)"], [
 ["Index funds and ETFs on equity indices", "DSP Nifty Next 50 Index, UTI Nifty 50 Index, Nippon India Index Fund Nifty 50", "Filed under Other Scheme - Index Funds / ETFs, outside the 11 equity categories (benchmarks.py:16); the seven parts measure a manager beating an index, which an index fund does not try to do", "One line: \"Not scored: index funds are not scored\""],
 ["Sectoral and Thematic", "Banking, pharma, technology, consumption funds", "Each fund's right benchmark is its own sector index; the scorer has one benchmark per category", "One line: \"Not scored: sector funds are not scored\""],
 ["Aggressive Hybrid, Balanced Advantage, Multi Asset, Equity Savings", "Funds mixing equity, debt, gold", "A pure equity benchmark would mislead; the mix changes over time", "One line: \"Not scored: hybrid funds are not scored\""],
 ["Solution oriented, International fund of funds", "Retirement and children's funds; overseas feeders", "Lock-ins and currency effects", "One line, same pattern"],
 ["Arbitrage", "Tata Arbitrage, SBI Arbitrage", "Designed to earn cash-like returns; an equity score would punish it unfairly", "One line: \"Not scored: arbitrage funds are not scored\""],
 ["Debt, liquid, money market", "SBI Liquid, corporate bond funds", "Different risk measures (credit, duration)", "One line: \"Not scored: liquid funds are not scored\""],
 ["Equity funds that fail the rules", "History under 3 years; group under 6 funds; plan unknown; data gaps", "Already handled (reason codes exist)", "Slim card or one line naming the exact reason (SC-6)"]])

SEC5 = f"""
<section id="s5"><h2>5 · Deep dives for the owner's items</h2>
<h3 id="s51">5.1 Item 1: index funds and other funds with no score (decided: they stay unscored)</h3>
<p><b>What I checked.</b> The scorer only scores funds in 11 equity categories (Large, Large and Mid, Mid, Small, Multi, Flexi, Focused, ELSS, Value, Contra, Dividend Yield). DSP Nifty Next 50 Index is an equity fund, but its category is Other Scheme - Index Funds, so it falls outside. That is a scope choice, not a bug in the code, and the same is true of every group in the table.</p>
<div class="callout ok"><b>Decision (16 Dec):</b> no second score for index funds, and no new scoring for the other groups. A fund with no score simply says so, in plain words, and takes no extra space on the page.</div>
{PASSIVE_TABLE}
<h3>What this means for the build</h3>
{tbl(["Layer", "Change"], [["Front end", "One line among the header chips for a permanent reason; no empty card (SC-9, mockup 13)"], ["Back end", "A reason code for each group above (SC-6); nothing else"], ["Database", "none"], ["Tests", "One test per reason code, and one that an unscored fund renders no score card"]])}
<p class="sub">Counting how many funds sit in each group is optional now. If you want the numbers, the manager can run the query in section 7.</p>

<h3 id="s52">5.2 Item 9: funds with no score do not take space</h3>
<p>Covered by SC-9 and mockup 13. The rule: <b>a permanent reason (debt, liquid, arbitrage) shows no card, only one line among the header chips</b>; a temporary reason (history, data gap) shows a slim one-line card; a scored fund shows the full card. The stat band always spans the full width, which also fixes the blank area (UI2).</p>

<h3 id="s53">5.3 Item 3: reminder to test the Scorer insight line</h3>
<p><b>Facts.</b> The line ("Score fell from Good to Average this month") needs two published months. Only November exists. The monthly job runs on the 22nd at 08:00, so the second month (31 December) is expected on <b>22 January 2027</b>, not 16 January, unless the manager publishes it by hand earlier. A reminder on 16 January could arrive before the test is possible.</p>
<p><b>Design.</b> A one-off admin reminder, not a new job: a row in a small table <code>admin_reminders</code> (key, message, earliest date 16 Jan 2027, condition "two or more published score months exist", recipient, sent at). The existing daily admin job checks it, and when the date has passed <i>and</i> the condition is true it sends the email through the same sending service the admin emails already use, then writes an audit entry. If the condition is still false on 25 Jan it sends a different email: "the second month is not published; ask the manager." Mockup 15 shows the email. It stays in the database as a record.</p>
<p><b>Until it is built,</b> I can also set a plain desktop reminder in this app for 16 January, if you want it (I have not created one).</p>
{tbl(["Layer", "Change"], [["Front end", "none"], ["Back end", "reminder check in the daily admin job; email template; audit entry"], ["Database", "table admin_reminders (one seed row)"], ["Tests", "Condition false, no email; condition true after the date, one email; second run sends nothing"]])}
</section>
"""

OUT = tbl(["Not in this plan", "Who", "Why"], [
 ["Holdings-history backfill (dry run per fund house, then real runs with a 2-second pause)", "Manager", "Already in progress"],
 ["Rankings rebuild", "Manager", "Already in progress. Rank text (E2, SCA wording) waits for it; nothing here changes how ranks are computed"],
 ["Tax D3 and D4: the Tax-rules admin page and partial totals", "Manager", "Already in progress"],
 ["Vault consent withdrawal", "Manager", "Already in progress. Documents tab (MF-4) only needs to show the same empty state afterwards"],
 ["Tax engine defects D2, D5 to D12; ELSS lock-in (N1); slab line (N2); past-year rules (T1)", "CA, then us", "Waiting for the CA's answers. The planning notes will be added when they arrive"],
 ["Anything that needs the server to diagnose", "Manager", "Listed in section 7; the plan's items depend on the answers"]])

DIAG = tbl(["#", "Check (manager, on staging)", "Why", "Unblocks"], [
 ["1", "Read error_code of the failed job (GET /reports/jobs/{id}) and the back-end log lines around _print_pdf", "Cause of the Tax report failure", "MF-8"],
 ["2", "Look at the stored 24k gold-rate rows for the last 60 days (the point near 30 Nov of about 14,970 per gram and 14 Dec about 10,883)", "-27.3% in a month", "GD-1"],
 ["3", "Check fund_pe_monthly for HDFC Flexi Cap and Edelweiss Mid Cap for Sep, Oct, Nov and their equity coverage", "P/E incomplete", "SC-3"],
 ["4", "Run the November expense-ratio load (refresh_ter for 11-2026)", "Cost part", "SC-2, D13"],
 ["5", "Load the SBI debt holdings file; load the India Post PIN directory (loader and a synthetic file exist)", "Debt tiles, locality", "MF-7, GD-7"],
 ["6", "Run the news job; name the 2 RBI notices skipped", "News tab; SGB anchors", "EX-4"],
 ["7", "Compare /household/aggregate/allocation and /real-estate/dashboard for real_estate net", "1.81 vs 1.80", "HM-4"],
 ["8", "Publish the Explore fit consent (after legal); set ADMIN_IP_ALLOWLIST and SES_FEEDBACK_TOPIC_ARN", "E1, AD4", "EX-1, TX-3"],
 ["9", "Is the duplicate member 'Aditi Digamber Shanbhag' the same PAN as 'Aditi Shanbhag'?", "Zero member", "HM-6"],
 ["10", "Optional: inventory of unscored funds (query sketch below)", "Counts per group, for the wording only", "SC-6"]])
SQL = """SELECT s.sebi_category, s.plan_type, COUNT(*) AS funds, COUNT(f.id) AS scored
FROM schemes s LEFT JOIN fund_scores_v2 f ON f.scheme_id = s.id AND f.as_of = '2026-11-30'
WHERE s.is_active GROUP BY 1, 2 ORDER BY funds DESC;   -- adapt column names to the real schema"""

BUILD = f"""<section id="s8"><h2>8 · How it will be built, tested and deployed</h2>
{tbl(["Step", "What"], [["Batches (superseded by section 4)", "B1 quick wins (SC-1, 5, 6, 7; MF-1, 2, 3, 6; NV-3; TX-1, 2; EX small). B2 numbers (HM-1 to 6, GD-1 to 4). B3 navigation, Documents and Contacts (NV-1, 2; MF-4, 5). B5 data-dependent fixes after the manager's checks (SC-2, SC-3, GD-6, GD-7, MF-7, MF-8, EX-1, EX-4)"], ["Lanes", "Seven in parallel: three Codex back-end lanes (C1 to C3) and four Antigravity front-end lanes (A1 to A4), Claude orchestrating; the lane table, contracts and waves are in section 4. Each Codex change gets the adversarial review gate; a whole-batch Opus review only at the named gate"], ["Tests first", "Every defect becomes a failing test, then the fix. The synthetic files already made (qa-synthetic-2026-12-15) become permanent tests: SCA case, TER month, V1 endpoints, GQ1 sign cases, GS1 Pune examples, PIN directory, E1 consent states, DB-15 and DB-16 to 20 values"], ["Migrations", "Alembic head is 0096. Tentative: 0097 admin_reminders; 0098 stamp-duty rule source and effective-date columns; gold asset duplicate flag. Numbers are fixed when built"], ["Deploy", "One combined staging deploy at the end of all batches, with a deploy guide written only on your word. A new QA round (the manual checklist rows for these items) follows"], ["Rollback", "Each new behaviour is behind a switch or is a pure front-end change; republished November scores keep the previous snapshot so they can be restored"], ["Does not change", "Tax figures, ranking logic, the Vault, consent withdrawal, holdings-history backfill"]])}
</section>"""
RISKS = tbl(["Risk", "Why it matters", "Mitigation"], [
 ["Headline change (HM-1)", "First number on the first screen", "Sum test against the donut; owner reviews mockup 12 first"],
 ["Republishing scores (SC-2)", "All 459 scores move a little", "Check Admin Scorer review; correction run with a reason; keep the old snapshot"],
 ["Routing change (NV-1)", "Import flow and the browser Back button", "Overlay with route state; test Back and refresh"],
 ["AMFI register lookups (MF-5)", "The register may be slow or down", "Timeout, cache, fallback to ARN with a typed name"],
 ["Data-dependent items", "Cannot be proven until staging data is checked", "Section 7 first"]])


LANES = [
("C1","Codex","Scorer back end","batch/q-c1-scorer-be","SC-1 (API casing), SC-2, SC-3, SC-4 (routes), SC-6 (reason codes, including the index-fund text), SC-7; the Scorer insight-line reminder (admin_reminders, 5.3)","scorer_v2 inputs, ranking and persist; explore/score_card.py; the two V1 score routes; admin Scorer review; the admin_reminders migration and job","Contract A","Back-end tests green; Claude has run the API tests; adversarial review done"),
("C2","Codex","Money, Gold and Real Estate back end","batch/q-c2-money-be","HM-1 to HM-6, GD-1 to GD-6, GD-8, TX-2 (Data sources status)","household aggregate and home.py, gold and real-estate services, stamp-duty data, instrument allocation, member de-duplication","Contracts B and D","Same gates; two passes: pass 1 the items with no data dependency, pass 2 after the manager's checks"),
("C3","Codex","Mutual Fund, Explore and Admin back end","batch/q-c3-mf-explore-be","MF-3, MF-5, MF-6, MF-7, MF-8 (after diagnosis), EX-1 to EX-4, EX-6, TX-1 (strip rule), TX-3","contacts services, overlap.py and insights rules, XIRR returns base, Explore services (not the scorer), consent strip rule, admin queries","Contract C","Same gates; two passes as C2"),
("A1","Antigravity","Scorer screens","batch/q-a1-scorer-ui","SC-1 (label), SC-4 (delete dead V1 files), SC-5 (ScoreDisclaimer and every score surface, including the PDF page), SC-6 texts, SC-7 methodology line, SC-9, SC-10 (mockups 1, 2, 13)","score card, fund page layout, methodology page, Fund scores table, mobile list, PDF score page, the dead V1 components","Contract A (builds on fixtures)","Front-end check lane green in WSL; visual check light and dark; review done"),
("A2","Antigravity","Home, Investments, Gold and Real Estate screens","batch/q-a2-home-gold-ui","HM-1, HM-2, HM-3, HM-5, HM-6, GD-1 to GD-3, GD-5 (notice), GD-6, GD-7, GD-8, TX-1 (the shared consent component), TX-2 (mockups 3, 11, 12, 14)","Home wealth card and class bar, Investments donut, Gold and Real Estate pages and forms, the consent component, Data sources page","Contracts B and D (fixtures); adds the Home Worth-card disclaimer once A1's ScoreDisclaimer lands","Same as A1"),
("A3","Antigravity","Mutual Fund pages and Contacts","batch/q-a3-mf-pages-ui","MF-1 to MF-5, MF-7, MF-8 (dialog), NV-3 for profileNav only (mockups 7, 8, 9, 10)","What-If, Journal, holdings strips, Profile (profileNav and the new Documents page), Contacts, the tax report dialog","Contract C (fixtures); adds the Insights-line disclaimer once A1's component lands","Same as A1"),
("A4","Antigravity","Navigation, Explore and Admin screens","batch/q-a4-nav-explore-ui","NV-1, NV-2, NV-3 (everything except profileNav), EX-1, EX-2, EX-4, EX-5, EX-6, TX-3 (admin screens) (mockups 4, 5, 6)","ImportProvider, FocusLayout, MutualFundsFrame, Explore pages, admin screens","Uses A2's consent component for the Explore fit card","Same as A1"),
]
LANE_TBL = tbl(["Lane", "Worker", "Job", "Branch (proposed)", "Items", "Files it owns", "Needs", "Done when"],
    [[f"<b>{a}</b>", b, c, f"<code>{d}</code>", e_, f, g, h] for a, b, c, d, e_, f, g, h in LANES])
CONTRACTS = tbl(["Contract", "What is frozen before any lane starts", "Producer", "Consumer"], [
 ["A. Score card payload", "plan in one case, reason-code list for not-scored, a flag for the disclaimer", "C1", "A1"],
 ["B. Household aggregate", "whole-rupee integer total, per-class values (mutual funds, gold, property net of loans), shares computed on the server, which classes are tracked", "C2", "A2"],
 ["C. Contacts suggestions", "three groups (distributors, fund houses and registrars, regulators); each item has name or null, the source of the name, and the ARN", "C3", "A3"],
 ["D. Gold and stamp-duty payloads", "signed amounts, direction (up or down), days of rate history and the first date, stamp-duty request that includes the purchase date", "C2", "A2"]])
WAVES = tbl(["Wave", "Who", "What happens"], [
 ["0. Before the lanes", "Claude", "Writes contracts A to D with fixtures; writes the seven handoff documents (each names the worker, the folder to open, the branch, and new or reuse); creates the worktrees and branches from the newest tag of the staged build (to be confirmed with the manager; gre-rc5 is the nearest I could see); logs them in the delegation log"],
 ["1. Seven lanes in parallel", "C1 C2 C3, A1 A2 A3 A4", "All seven start together. Front-end lanes build against the fixtures, so none waits for a back-end lane. File ownership (the table above) means no two lanes touch the same file"],
 ["2. Integration", "Claude", "Merges the lanes in this order: C1, C2, C3, then A1, A2, A3, A4, resolving the shared files (profileNav, MutualFundsFrame, the consent component). Claude runs the API tests (Codex cannot) and the front-end check in WSL. Every Codex change goes through the adversarial review gate; Sonnet for mid reviews; Opus only at the whole-batch gate"],
 ["3. Data-dependent items", "C2 and C3 second passes, and the matching screens", "SC-2 republish, GD-1, GD-6, GD-7 data, MF-7, MF-8, EX-1 wording, EX-4 news: start when the manager's checks in section 7 are answered"],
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
 '<p>Claude orchestrates; Codex builds the back end; Antigravity builds the front end. The earlier programs (MF new features, Explore, Gold and Real Estate) used 9 lanes (5 Codex, 4 Antigravity). This program uses 7 (3 Codex, 4 Antigravity). With nine lanes the back end had five Codex lanes; with three, each one carries a bigger share, so C2 and C3 run in two passes each (the lanes table says which).</p>'
 + '<div style="overflow-x:auto">' + LANE_TBL + '</div>' +
 '<h3>Contracts frozen first, so the screens never wait for the servers</h3>' + CONTRACTS +
 '<h3>Waves</h3>' + WAVES + '<h3>Standing rules</h3>' + RULES +
 '<div class="callout"><b>Each item card in section 6 now shows its lane(s)</b> (filled grey = Codex, outlined = Antigravity). SE-1 (server config) belongs to the manager, not to a lane.</div></section>')

PAGE = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Unifolio QA fixes: planning artifact (16 Dec 2026)</title><style>{CSS}</style></head><body><main>
<section><span class="pill w">Planning only: nothing is built or changed</span> <span class="pill b">16 Dec 2026</span>
<h1>QA fixes: planning artifact</h1>
<p class="sub">Execution plan: 7 lanes (3 Codex back end, 4 Antigravity front end), Claude orchestrating (section 4). Turns the QA report (<code>2026-12-15-qa-report.md</code>, sections A, B, C and A9) and your 10 notes into a build plan: what is wrong, how each item will be fixed, what changes in the front end, back end and database, and what the screen looks like before and after. This file is the earlier UI-mockups page, restructured: the mockups you did not ask to change are unchanged (2, 4 to 8 and 11); the ones you asked to change are rebuilt (1, 3, 9, 10, 12, 13); new ones are 14 and 15.</p>
<p class="nav"><a href="#s1">1 Scope</a><a href="#s2">2 Not in this plan</a><a href="#s3">3 At a glance</a><a href="#s4">4 Lanes</a><a href="#s5">5 Deep dives</a><a href="#W1">6 Workstreams</a><a href="#s7">7 Diagnose first</a><a href="#s8">8 Build and deploy</a><a href="#s9">9 Risks</a><a href="#mocks">10 Mockups</a></p></section>
<section id="s1"><h2>1 · Scope: {total} items in 8 workstreams</h2>
<p>In: every QA defect traced to code in the report, plus your items 1, 3, 4, 5, 6, 7, 8 and 9. Item 2 (tax) and item 10 (the manager's list) are out; see section 2.</p>
<div class="callout"><b>Source of truth for evidence:</b> every item names the file and line found in the code at tag gre-rc5. Staging runs a slightly later build (2fea02ef), so each batch starts by re-checking its lines against the newest tag. The tags sv2-retire-rc4 and gre-notices-rc4 may already contain some fixes (S1, S2); we verify before building.</div></section>
<section id="s2"><h2>2 · Not in this plan</h2>{OUT}<p>Item 2: when the CA's answers arrive, send them and a tax planning note will be added here as its own workstream (W9), without touching the other batches.</p></section>
<section id="s3"><h2>3 · At a glance</h2>{glance}</section>
{LANES_SEC}
{SEC5}
<section id="s6"><h2>6 · Workstreams</h2><p class="sub">Each item: the issue with its evidence, the fix, what the user sees before and after, then the front-end, back-end and database changes, the tests and the risk. Severity is the QA severity.</p><p class="nav">{"".join(f'<a href="#{w["code"]}">{w["code"]}</a>' for w in W)}</p></section>
{ws_html}
<section id="s7"><h2>7 · Diagnose first (manager, on staging)</h2><p>These need the server, which I cannot reach. None of them is a code change.</p>{DIAG}<pre>{e(SQL)}</pre></section>
{BUILD}
<section id="s9"><h2>9 · Risks</h2>{RISKS}</section>
<section id="mocks"><h2>10 · Mockups</h2><p class="sub">Sketches of intent, not final design. The copy inside is illustrative; the built wording stays unless you change it. Left = what you saw, right = suggested.</p></section>
{"".join(M)}
</main></body></html>"""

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
for _a,_b in FINAL_FIXES:
    assert _a in PAGE, _a[:50]
    PAGE = PAGE.replace(_a,_b)
out = r"C:\Users\Dell\Desktop\MVP v1\wt\docs\Docs\orchestration\2026-12-15-qa-ui-mockups.html"
io.open(out, "w", encoding="utf-8").write(PAGE)
print(len(PAGE), total)
