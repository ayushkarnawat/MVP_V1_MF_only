"""Build sv-review.html (one self-contained page of every SV state, light/dark toggle). Run after build_sv.py."""
import re, glob
from pathlib import Path
H = Path(__file__).resolve().parent
css = (H / "_plan.css").read_text(encoding="utf8")
extra = re.search(r"<style>(.*?)</style>", (H / "SV1/01-ready.html").read_text(encoding="utf8"), re.S).group(1)
names = {"SV1": "SV1 · Fund page score card (Overview)", "SV2": "SV2 · Home, Worth a look", "SV3": "SV3 · Other Analytics, Fund scores",
         "SV4": "SV4 · Mobile, Your funds' scores", "SV5": "SV5 · PDF export, last page"}
parts = []
for k in names:
    parts.append(f'<h2 id="{k}">{names[k]}</h2>')
    for f in sorted(glob.glob(str(H / k / "*.html"))):
        if f.endswith(".dark.html"):
            continue
        b = Path(f).read_text(encoding="utf8")
        parts.append('<div class="frame">' + b[b.index("<body>") + 6:b.index("</body>")] + "</div>")
page = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=1440"><title>Scorer V2 mockups SV1 to SV5</title>
<meta name="claude:search" content="Static design mockups for the Scorer V2 fund score on five screens: the fund page score card in nine states, Home cards, the Fund scores table on Other Analytics, the mobile list and the PDF page. Light and dark toggle.">
<style>{css}
{extra}
body{{margin:0;background:#E9E9E9;padding:16px;font-family:Manrope,system-ui,sans-serif}}.top{{max-width:1100px;margin:0 auto 18px;background:#fff;border-radius:12px;padding:14px 18px;font-size:13px;line-height:1.5}}
.top button{{padding:6px 12px;border-radius:8px;border:1px solid #bbb;background:#fff;cursor:pointer;font-weight:700}}h2{{max-width:1100px;margin:28px auto 8px;font-size:18px}}.frame{{margin:0 auto 22px}}</style></head>
<body><div id="mockups" data-app="light">
<div class="top"><button id="tg">Switch to dark</button>
<p><b>Scorer V2 mockups, approved 9 Dec 2026.</b> Wording is the 3 Dec approved list (owner decision 9 Dec); the built Explore card will be changed to match it. Dashed amber marks a sentence still drafted for approval (<b>TODO(copy)</b>). Green dashed marks are the plan-page "new" markers, not part of the design.</p></div>
{"".join(parts)}</div>
<script>var d=document.getElementById('mockups'),b=document.getElementById('tg');b.onclick=function(){{var k=d.dataset.app==='dark';d.dataset.app=k?'light':'dark';b.textContent=k?'Switch to dark':'Switch to light'}}</script></body></html>'''
(H / "sv-review.html").write_text(page, encoding="utf8")
print(len(page))
