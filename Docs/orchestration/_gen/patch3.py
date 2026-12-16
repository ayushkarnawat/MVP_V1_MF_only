import re
p='build_plan.py'
s=open(p,encoding='utf-8').read()
a=s.index('M.append(mk(3,'); b=s.index('M.append(mk(4,')
def ic(path): return '<span style="flex:none;width:30px;height:30px;border-radius:9px;background:#e8f7ee;display:grid;place-items:center"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#16a34a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'+path+'</svg></span>'
rows=[
 (ic('<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>'),"Private to your family; stored only with your consent"),
 (ic('<path d="M4 17l5-5 4 4 7-8"/><path d="M15 8h5v5"/>'),"Used for your estimated values and reminders you choose"),
 (ic('<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>'),"Estimates, not valuations, not investment advice"),
 (ic('<circle cx="12" cy="12" r="9"/><path d="M5.6 5.6l12.8 12.8"/>'),"Never sold, never used for advertising"),
 (ic('<path d="M5 12l4 4 10-10"/>'),"Optional: mutual fund tracking is unchanged"),
]
rowhtml=''.join(f'<div style="display:flex;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #eef0f2">{i}<span style="font-size:13px">{t}</span></div>' for i,t in rows)
warn='<div style="display:flex;gap:12px;align-items:center;margin-top:12px;padding:10px 12px;border-radius:10px;background:#fef2f2;border:1px solid #fecaca"><span style="flex:none;width:30px;height:30px;border-radius:9px;background:#fee2e2;display:grid;place-items:center"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#dc2626" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l9 16H3z"/><path d="M12 10v4M12 17h.01"/></svg></span><span style="font-size:13px;color:#991b1b"><b>Withdrawing deletes this data permanently</b></span></div>'
after=('<div class="box" style="padding:0;overflow:hidden;max-width:440px"><div style="height:4px;background:linear-gradient(90deg,#16a34a,#4ade80)"></div><div style="padding:18px 20px">'
 '<div style="font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#16a34a">Before you add gold or property</div>'
 '<div style="font-size:18px;font-weight:700;margin:4px 0 2px">Track your gold and property</div>'
 '<div class="mut" style="font-size:12px;margin-bottom:6px">Read this once. You can withdraw at any time from Profile.</div>'
 +rowhtml+warn+
 '<label style="display:flex;gap:10px;align-items:center;margin-top:14px;font-size:13px"><span style="width:18px;height:18px;border:2px solid #9ca3af;border-radius:5px;display:inline-block"></span>I agree. <u>Privacy Policy</u></label>'
 '<div style="display:flex;gap:10px;justify-content:flex-end;margin-top:14px"><span class="btn o">Not now</span><span class="btn" style="opacity:.5">Agree and continue</span></div></div></div>')
new=('M.append(mk(3,"Consent screen (gold, property, Explore fit) (CHANGED)","GC1 / TX-1. No emojis; clearer layout. The same copy is used for Explore fit consent. The sentences are the existing draft wording; the grey helper line under the title is new and optional.",'
 '"""<div class="row"><div class="before"><div class="lbl">Before</div><div class="box b">**Track your gold and property in Unifolio**<br>- Unifolio stores the gold and property details you add &nbsp;&nbsp;&nbsp;&nbsp; what you own, quantities…<br>- **Withdrawing deletes all your gold and property data immediately and permanently.**</div></div>'
 '<div class="after"><div class="lbl">After</div>'+after.replace('"""','')+'</div></div>""",'
 '"Raw ** marks show, and the first bullet is split into two misaligned columns. The text is still a draft."))\n')
s=s[:a]+new+s[b:]
# mockup 3 is now a changed one
s=s.replace('if _n in (1, 2, 3, 4, 5, 6, 7, 8, 11):','if _n in (1, 2, 4, 5, 6, 7, 8, 11):')
s=s.replace('TAG = {9: "changed"','TAG = {3: "changed", 9: "changed"')
s=s.replace('the mockups you did not ask to change are unchanged (1 to 8 and 11); the ones you asked to change are rebuilt (9, 10, 12, 13)','the mockups you did not ask to change are unchanged (1, 2, 4 to 8 and 11); the ones you asked to change are rebuilt (3, 9, 10, 12, 13)')
# decisions: approved
s=s.replace('dec = tbl(["#", "Decision", "Recommended answer"], [[a, e(b), e(fx(c))] for a, b, c in DECISIONS])','dec = tbl(["#", "Decision", "Answer", "Status"], [[a, e(b), e(fx(c)), \'<span class="pill g">Approved 16 Dec</span>\'] for a, b, c in DECISIONS])')
s=s.replace('<h2>4 · Decisions needed from you</h2><p>Every one has a recommended answer so you can approve in one pass. Mockups 12 and 15 are for D1 and D2: look at them first.</p>','<h2>4 · Decisions (all 15 approved as recommended, 16 Dec 2026)</h2><p>You approved every recommendation. D1 means option B in mockup 12 and D2 means option B in mockup 15. Items that still need outside input (for example D5 and D6, which need a source for the rates) stay open on that input, not on a decision.</p>')
open(p,'w',encoding='utf-8').write(s)
