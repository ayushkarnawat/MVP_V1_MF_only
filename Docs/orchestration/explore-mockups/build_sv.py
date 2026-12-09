"""Build the Scorer V2 mockup sets SV1 to SV5 (standalone states, light and dark) from Python templates.

Usage (repo root):  python Docs/orchestration/explore-mockups/build_sv.py
Then:               python Docs/orchestration/explore-mockups/render.py SV1 SV2 SV3 SV4 SV5
Writes SV<n>/<NN>-<slug>.html and .dark.html next to _plan.css (same look as the Explore sets). Standard library only.
Wording: the score card uses the BUILT Explore copy (frontend/src/features/explore/exploreCopy.ts, exploreScoreCardCopy); the
group title and count line are the 3 Dec approved copy; anything marked TODO(copy) is drafted and needs the owner's approval.
"""
import html
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEAD = ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=1440">'
        '<title>{title}</title><link rel="stylesheet" href="../_plan.css"><style>body{{margin:0;background:#E9E9E9;padding:16px}}'
        '.sv-band{{display:inline-block;font:700 9.5px DM Sans,sans-serif;border-radius:99px;padding:3px 9px;white-space:nowrap}}'
        '.sv-ex{{background:var(--a-pos);color:#fff}}.sv-gd{{background:var(--a-posbg);color:var(--a-postext)}}'
        '.sv-av{{background:var(--a-card);color:var(--a-body);border:1px solid var(--a-div)}}'
        '.sv-bl{{background:color-mix(in srgb,var(--a-warn) 18%,var(--a-elev));color:var(--a-warn)}}'
        '.sv-wk{{background:color-mix(in srgb,var(--a-neg) 14%,var(--a-elev));color:var(--a-neg)}}'
        '.sv-row{{display:grid;grid-template-columns:118px 1fr 40px;gap:8px;align-items:center;margin:5px 0;font-size:10.5px}}'
        '.sv-row.am .m-bar i{{background:var(--a-warn)}}.sv-row.am b{{color:var(--a-warn)}}'
        '.sv-peer{{position:relative;height:16px;margin:8px 0 2px;border-bottom:1px solid var(--a-div)}}'
        '.sv-peer i{{position:absolute;bottom:-4px;width:7px;height:7px;border-radius:50%;background:var(--a-ico);margin-left:-3px}}'
        '.sv-peer i.me{{width:11px;height:11px;margin-left:-5px;bottom:-6px;background:var(--a-pos);box-shadow:0 0 0 2px var(--a-elev),0 0 0 3px var(--a-ink)}}'
        '.sv-chip{{display:inline-block;font:700 8.5px DM Sans,sans-serif;letter-spacing:.04em;border-radius:6px;padding:2px 6px;margin-right:4px;'
        'border:1px solid var(--a-div);color:var(--a-body);background:var(--a-card)}}.sv-chip.am{{color:var(--a-warn);border-color:var(--a-warn)}}'
        '.sv-tbl{{width:100%;border-collapse:collapse;font-size:10.5px}}.sv-tbl th{{text-align:left;color:var(--a-mut);font-weight:600;padding:6px 8px;'
        'border-bottom:1px solid var(--a-div)}}.sv-tbl td{{padding:7px 8px;border-bottom:1px solid var(--a-div);vertical-align:middle}}'
        '.sv-todo{{outline:1px dashed var(--a-warn)}}</style></head><body>')
SHELL_A = ('<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side"><span>Home</span>'
           '<span class="{p}">Portfolio</span><span>Explore</span><span>Liabilities</span><span>Planning</span>'
           '<span style="margin-top:auto;height:60px"></span><span class="off">Profile</span><span class="off">Help &amp; Support</span></div>'
           '<div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-in sp" style="flex:1;max-width:240px">Ask Mira</span>'
           '<span class="m-btn ol">+ Add data</span><span class="m-sel">Family Combined &#9662;</span><span class="m-ico">&#9790;</span></div>'
           '<div style="margin-top:12px">')
SHELL_B = '</div></div></div></div></div>'
BAND_CLASS = {"Excellent": "sv-ex", "Good": "sv-gd", "Average": "sv-av", "Below Average": "sv-bl", "Weak": "sv-wk"}
LABELS = ["Rolling returns", "Beats benchmark", "Market capture", "Information ratio", "Sortino", "Valuation", "Cost"]
WEIGHTS = [20, 15, 25, 10, 15, 10, 5]
BARS = [91.7, 95.8, 73.9, 65.2, 37.5, 100, 87.5]
PEERS = [12, 19, 24, 27, 31, 36, 40, 44, 48, 52, 55, 58, 61, 64, 66, 68, 71, 73, 75, 78, 82, 84, 86, 90, 77.7]


def esc(x):
    return html.escape(x, quote=True)


def band(b):
    return f'<span class="sv-band {BAND_CLASS[b]}">{b}</span>'


def card(*, score="77.7", b="Good", rank="Rank 2 of 25 &middot; Large Cap, Regular plans &middot; as of 30 Nov 2026", change="&#9650; 1.2 since 31 Oct 2026", notes=(), chips=(),
         neutral=(), twin=False, not_scored=None, peers=True, open_bar=None, diag=False, held=False):
    out = ['<div class="m-card"><div class="m-ch"><h3>Unifolio Fund Score</h3><span class="m-sub">vs similar Large Cap funds</span></div>']
    if not_scored:
        out.append(f'<p style="font-size:11px;margin:6px 0">{esc(not_scored)}</p>')
    else:
        out.append(f'<div style="display:flex;gap:12px;align-items:center"><span class="m-ring lgr" style="--p:{float(score)}"><span>{score}</span></span>'
                   f'<div>{band(b)}<div style="font-size:11px;margin-top:4px"><b>{rank}</b></div>'
                   f'<div class="m-note">{change}</div></div></div>' if rank else
                   f'<div style="display:flex;gap:12px;align-items:center"><span class="m-ring lgr" style="--p:{float(score)}"><span>{score}</span></span>'
                   f'<div>{band(b)}</div></div>')
        for t in ([("Scored on the Growth plan of this fund")] if twin else []) + list(notes):
            out.append(f'<p class="m-note nw" style="background:var(--a-card);padding:6px 8px;border-radius:8px;margin:8px 0 0">{esc(t)}</p>')
        if chips:
            out.append('<div style="margin-top:8px">' + "".join(f'<span class="sv-chip{" am" if c.startswith("DATA") else ""}">{esc(c)}</span>' for c in chips) + '</div>')
        if peers:
            dots = "".join(f'<i class="{"me" if i == len(PEERS) - 1 else ""}" style="left:{v}%"></i>' for i, v in enumerate(PEERS))
            out.append(f'<div class="sv-peer" title="Scores of the 25 funds in Large Cap, this fund marked">{dots}</div>'
                       '<div class="m-note">Each mark is one fund in the same category and plan. The highlighted mark is this fund.</div>')
        out.append('<div style="margin-top:8px">')
        for i, (lab, w, v) in enumerate(zip(LABELS, WEIGHTS, BARS)):
            n = i in neutral
            val = "50*" if n else (str(int(v)) if v == int(v) else f"{v:.1f}")
            out.append(f'<div class="sv-row{" am" if n else ""}"><span>{lab}</span><div class="m-bar"><i style="width:{50 if n else v}%"></i></div>'
                       f'<b>{val}</b></div>')
            if n:
                out.append(f'<div class="m-note" style="margin:-2px 0 4px 126px;color:var(--a-warn)">Not computable: {LABELS[i].lower()}, set to neutral</div>')
            if open_bar == i:
                out.append('<div class="m-note nw" style="margin:-2px 0 4px 126px">Captured 85% of the benchmark&rsquo;s up months and 87% of its down months. '
                           '<span class="sv-todo">TODO(copy)</span></div>')
        out.append('</div>')
        out.append('<div class="m-note" style="margin-top:4px">Weights 20 &middot; 15 &middot; 25 &middot; 10 &middot; 15 &middot; 10 &middot; 5</div>')
        out.append('<div style="margin-top:6px"><a class="m-note" style="color:var(--a-postext);font-weight:700">How is this calculated</a></div>')
    if diag:
        rows = [("Max drawdown", "-14.2%"), ("Upside capture", "96.8"), ("Downside capture", "89.4"), ("Alpha", "2.1%"), ("Beta", "0.94"),
                ("R-squared", "0.97"), ("Tracking error", "3.4%"), ("Expense ratio vs same-plan median", "-18 bps")]
        out.append('<div style="border-top:1px solid var(--a-div);margin-top:10px;padding-top:8px"><b style="font-size:11px" class="sv-todo">Risk diagnostics (TODO(copy))</b>'
                   '<div class="m-tiles4" style="margin-top:6px">' + "".join(f'<div class="m-tile"><small>{a}</small><b>{c}</b></div>' for a, c in rows) + '</div></div>')
    elif not not_scored:
        out.append('<div class="m-note" style="margin-top:8px;border-top:1px solid var(--a-div);padding-top:6px">&#9656; <span class="sv-todo">Risk diagnostics</span> (closed)</div>')
    out.append('</div>')
    return "".join(out)


def fundpage(body, held=True):
    return (SHELL_A.format(p="on nw") + '<div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Harbor Large Cap Fund</b></div>'
            '<div class="m-title"><div class="l"><i class="lg xl" style="background:#2563EB">HA</i><div><h1 style="font-size:16px">Harbor Large Cap Fund</h1>'
            '<div class="m-tags"><span class="m-pill">Regular</span><span class="m-pill">Growth</span><span class="m-pill">Large Cap</span></div></div></div></div>'
            '<div class="m-tabs"><div class="m-tl"><span class="m-tp on">Overview</span><span class="m-tp">Performance</span><span class="m-tp">Risk</span></div></div>'
            '<div class="m-two" style="grid-template-columns:minmax(0,1.5fr) minmax(0,1fr)"><div><div class="m-note">Existing Overview content (unchanged)</div></div>'
            f'<div>{body}</div></div>' + SHELL_B)


FUNDS = [("Harbor Large Cap Fund", "Asha", "Good", "77.7", "2 of 25", "+1.2", ["SMALL PEER GROUP"] if False else []),
         ("Meridian Flexi Cap Fund", "Asha", "Excellent", "84.2", "1 of 23", "+0.4", []),
         ("Summit Mid Cap Fund", "Vikram", "Average", "58.3", "11 of 19", "&minus;0.8", []),
         ("Crest Small Cap Fund", "Vikram", "Below Average", "41.9", "14 of 18", "&minus;6.1", ["DATA INCOMPLETE: IR"]),
         ("Orbit ELSS Tax Saver", "Asha", "Good", "69.0", "9 of 30", "+2.3", []),
         ("Pinnacle Multi Cap Fund", "Vikram", "Average", "55.4", "4 of 8", "&mdash;", ["SMALL PEER GROUP"]),
         ("Zenith Value Fund", "Asha", "Weak", "22.6", "12 of 12", "&minus;4.4", []),
         ("Lotus Balanced Advantage Fund", "Asha", None, None, None, None, []),
         ("Nimbus Corporate Bond Fund", "Vikram", None, None, None, None, [])]
NS_TEXT = "Not scored yet: our score covers diversified equity funds for now"


def table(funds):
    scored = [f for f in funds if f[2]]
    rows = ""
    for name, mem, b, sc, rk, ch, fl in sorted(funds, key=lambda f: -float(f[3]) if f[3] else 1):
        if b:
            rows += (f'<tr><td><b>{name}</b></td><td>{mem}</td><td>{band(b)}</td><td>{sc}</td><td>{rk}</td><td>{ch}</td>'
                     f'<td>{"".join(f"<span class=sv-chip>{c}</span>" for c in fl)}</td></tr>')
        else:
            rows += f'<tr><td><b>{name}</b></td><td>{mem}</td><td colspan="2" class="m-note">{NS_TEXT}</td><td>&mdash;</td><td>&mdash;</td><td></td></tr>'
    count = f"{len(scored)} of {len(funds)} funds scored; {len(funds) - len(scored)} not scored yet"
    return (f'<div class="m-card"><div class="m-ch"><h3>Fund scores</h3></div><p class="m-note" style="margin-bottom:6px">{count}</p>'
            '<table class="sv-tbl"><tr><th>Fund</th><th>Member</th><th>Band</th><th>Score</th><th>Rank</th><th>Change</th><th>Flags</th></tr>'
            f'{rows}</table></div>')


def worth(card_html):
    return (SHELL_A.format(p="on nw").replace('<span class="on nw">Portfolio</span>', '<span>Portfolio</span>').replace("<span>Home</span>", '<span class="on nw">Home</span>', 1)
            + '<h1 style="font-size:16px;margin-bottom:8px">Home</h1><div class="m-card"><div class="m-ch"><h3>Worth a look</h3></div>'
            + card_html + '</div>' + SHELL_B)


def wcard(title, line, extra=""):
    return (f'<div class="m-card" style="background:var(--a-card);margin-bottom:8px"><b style="font-size:11.5px" class="sv-todo">{title}</b>{extra}'
            f'<p class="m-note sv-todo" style="margin-top:4px">{line}</p><a class="m-note" style="color:var(--a-postext);font-weight:700">Open fund</a></div>')


def mobile(funds, scored_only=False):
    rows = ""
    for name, mem, b, sc, rk, ch, fl in sorted(funds, key=lambda f: -float(f[3]) if f[3] else 1):
        if b:
            rows += (f'<div style="display:flex;justify-content:space-between;align-items:center;padding:9px 0;border-bottom:1px solid var(--a-div)">'
                     f'<div><b style="font-size:11px">{name}</b><div class="m-note">Rank {rk}</div></div><div style="text-align:right">{band(b)}<div><b>{sc}</b></div></div></div>')
        else:
            rows += (f'<div style="padding:9px 0;border-bottom:1px solid var(--a-div)"><b style="font-size:11px">{name}</b>'
                     f'<div class="m-note">{NS_TEXT}</div></div>')
    scored = [f for f in funds if f[2]]
    return ('<div class="m-wrap" style="max-width:375px"><div class="m-app" style="padding:14px;min-height:560px"><h1 style="font-size:15px;margin-bottom:8px">Analytics</h1>'
            f'<div class="m-card"><div class="m-ch"><h3>Your funds&rsquo; scores</h3></div><p class="m-note">{len(scored)} of {len(funds)} funds scored; {len(funds) - len(scored)} not scored yet</p>{rows}</div></div></div>')


def pdf(funds):
    return ('<div class="m-wrap" style="max-width:794px"><div class="m-app" style="background:#fff;color:#111;padding:36px;min-height:900px;'
            '--a-page:#fff;--a-card:#f5f5f5;--a-elev:#fff"><div style="display:flex;justify-content:space-between;font-size:9px;color:#717171;margin-bottom:14px">'
            '<span>Portfolio report</span><span>Page 12</span></div>' + table(funds) + '</div></div>')



ADMIN_ROWS = [("Summit Mid Cap Fund", "Regular", "77.0", "Good", "58.3", "Average", "&minus;18.7", "Moved more than 15 points"),
              ("Crest Small Cap Fund", "Direct", "60.1", "Good", "41.9", "Below Average", "&minus;18.2", "Moved more than 15 points"),
              ("Orbit ELSS Tax Saver", "Direct", "52.0", "Average", "69.0", "Good", "+17.0", "Moved more than 15 points")]


def admin_shell(body):
    items = "".join(f'<span class="{"on nw" if n == "Scorer review" else ""}">{n}</span>' for n in
                    ["Today", "Jobs", "Results", "Imports", "Sources", "Scorer review", "Settings", "Audit", "Admins"])
    return ('<div class="m-wrap"><div class="m-app h780"><div style="display:flex;gap:10px;min-width:0"><div class="m-side">' + items +
            '</div><div style="flex:1;min-width:0"><div class="m-topbar"><span class="m-btn ol">Owner</span></div><div style="margin-top:12px">' + body + SHELL_B)


def admin_list(rows, dialog=False):
    if not rows:
        return admin_shell('<h1 style="font-size:16px;margin:8px 0">Scorer review</h1><div class="m-card"><p class="m-note">Nothing is waiting for your review.</p></div>')
    trs = "".join(f'<tr><td><input type="checkbox" checked></td><td><b>{n}</b></td><td>{pl}</td><td>{band(ob)} {o}</td><td>{band(nb)} {nw}</td><td>{mv}</td><td>{why}</td></tr>'
                  for n, pl, o, ob, nw, nb, mv, why in rows)
    dlg = ('<div class="m-card" style="border-color:var(--a-ink);margin-top:10px"><div class="m-ch"><h3>Publish 3 scores</h3></div>'
           '<p class="m-note">The new scores replace the last published ones for everyone.</p>'
           '<p class="m-note" style="margin:8px 0 2px">Reason</p><div class="m-in" style="height:46px"></div>'
           '<div style="display:flex;gap:8px;margin-top:10px;justify-content:flex-end"><span class="m-btn ol">Cancel</span><span class="m-btn">Publish</span></div></div>') if dialog else ""
    return admin_shell('<h1 style="font-size:16px;margin:8px 0">Scorer review</h1>'
                       '<p class="m-note" style="margin-bottom:8px">Funds whose new score moved more than 15 points from the last published one. The old score keeps showing until you decide.</p>'
                       f'<div class="m-card"><div class="m-ch"><h3>{len(rows)} scores waiting for your review</h3><span class="m-sub">as of 30 Nov 2026</span></div>'
                       '<table class="sv-tbl"><tr><th></th><th>Fund</th><th>Plan</th><th>Last published</th><th>New score</th><th>Move</th><th>Why held</th></tr>'
                       + trs + '</table><div style="display:flex;gap:8px;margin-top:10px;justify-content:flex-end"><span class="m-btn ol">Keep old scores</span><span class="m-btn">Publish selected</span></div></div>' + dlg)


SETS = {
    "SV1": [("01-ready", "Fund page, score card: ready", lambda: fundpage(card(open_bar=2))),
            ("02-provisional", "Provisional", lambda: fundpage(card(score="64.1", b="Good", rank=None, notes=["Provisional: under 7 years of history, scored on 3 years"], chips=["PROVISIONAL"]))),
            ("03-small-peer-group", "Small peer group", lambda: fundpage(card(score="55.4", b="Average", rank="Rank 4 of 8 in Multi Cap", notes=["Only 8 funds in this group"], chips=["SMALL PEER GROUP"]))),
            ("04-data-incomplete", "Data incomplete", lambda: fundpage(card(neutral=(3,), chips=["DATA INCOMPLETE: IR"]))),
            ("05-held", "Held", lambda: fundpage(card(notes=["Being reviewed"]))),
            ("06-not-scored-plan-unknown", "Not scored: plan unknown", lambda: fundpage(card(not_scored="Not scored: plan type unknown"))),
            ("07-not-scored-out-of-scope", "Not scored: out of scope", lambda: fundpage(card(not_scored=NS_TEXT))),
            ("08-idcw-growth-twin", "IDCW holding", lambda: fundpage(card(twin=True))),
            ("09-risk-diagnostics-open", "Risk diagnostics open", lambda: fundpage(card(diag=True)))],
    "SV2": [("01-chip", "Home: score chip", lambda: worth('<div style="display:flex;gap:8px;align-items:center;margin-bottom:8px"><b style="font-size:11px">Harbor Large Cap Fund</b><span class="m-pill">Score: Good</span></div>')),
            ("02-weak-fund-card", "Home: weak-fund card", lambda: worth(wcard("Zenith Value Fund scores Weak", "Weak: trailed the Nifty 500 in most rolling 3-year periods", '<span class="sv-band sv-wk" style="margin-left:8px">Weak</span>'))),
            ("03-band-drop-card", "Home: band-drop card", lambda: worth(wcard("Summit Mid Cap Fund moved down a band", "Moved from Good to Average this month", '<span class="sv-band sv-gd" style="margin-left:8px">Good</span> &rarr; <span class="sv-band sv-av">Average</span>')))],
    "SV3": [("01-table", "Other Analytics: Fund scores", lambda: fundpage_oa(table(FUNDS))),
            ("02-long-names", "Long fund names", lambda: fundpage_oa(table([(n + " - Direct Plan - Growth Option (Formerly Known As Old Name)", *r) for n, *r in FUNDS[:3]]))),
            ("03-none-scored", "Nothing scored yet", lambda: fundpage_oa(table(FUNDS[-2:])))],
    "SV4": [("01-list", "Mobile: Your funds' scores", lambda: mobile(FUNDS)), ("02-not-scored-only", "Mobile: only not-scored rows", lambda: mobile(FUNDS[-2:]))],
    "SV5": [("01-pdf-page", "PDF: Fund scores page", lambda: pdf(FUNDS))],
    "SV6": [("01-held-list", "Admin: scores waiting for review", lambda: admin_list(ADMIN_ROWS)),
            ("02-confirm", "Admin: confirm with a reason", lambda: admin_list(ADMIN_ROWS, dialog=True)),
            ("03-empty", "Admin: nothing waiting", lambda: admin_list([]))],
}


def fundpage_oa(body):
    return (SHELL_A.format(p="on nw") + '<div class="m-crumb">Portfolio &rsaquo; Mutual Funds &rsaquo; <b>Other Analytics</b></div>'
            '<h1 style="font-size:16px;margin:8px 0">Other Analytics</h1>' + body + SHELL_B)


def main():
    for key, states in SETS.items():
        d = HERE / key
        d.mkdir(exist_ok=True)
        for slug, label, fn in states:
            body = fn()
            cap = f'<div class="m-cap"><span class="tag open">NEW</span><b>{label}</b></div>'
            (d / f"{slug}.html").write_text(HEAD.format(title=f"{key} {label}") + cap + body + "</body></html>", encoding="utf-8")
            (d / f"{slug}.dark.html").write_text(HEAD.format(title=f"{key} {label} (dark)") + cap + '<div id="mockups" data-app="dark">' + body + "</div></body></html>", encoding="utf-8")
        print(key, len(states), "states")


if __name__ == "__main__":
    main()
