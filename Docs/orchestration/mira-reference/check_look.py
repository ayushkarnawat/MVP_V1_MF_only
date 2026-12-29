"""Compare a Mira screen in the running app with the approved measurements.

python check_look.py k2 "http://localhost:5199/__mira?case=k2"      one state against measures/k2.txt
python check_look.py --kit                                          prove the kit itself (63 of 66 exact; m1 is empty, two live-open states are scrolled)
python check_look.py --write co1                                    make measures and pictures from markup/co1.html
Sizes and positions may differ by 1 px; text, font, colour and corner must be equal. The last line is "0 differences" when the screen is right.
"""
import re, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
K = Path(__file__).parent
MEAS = r"""(sel)=>{const root=document.querySelector(sel),o=[];const b=root.getBoundingClientRect();
 root.querySelectorAll('*').forEach(e=>{if(e.closest('.scr')||e.closest('.no')||e.closest('svg')&&e.tagName!='svg')return;const r=e.getBoundingClientRect();if(!r.width||!r.height)return;const c=getComputedStyle(e);
  const own=[...e.childNodes].filter(n=>n.nodeType==3).map(n=>n.textContent.trim()).join(' ').trim();const box=c.backgroundColor!='rgba(0, 0, 0, 0)'||c.borderTopWidth!='0px';
  if(!own&&!box)return;const cl=(e.className.baseVal??e.className).trim().split(/\s+/).filter(Boolean).map(x=>'.'+x).join('');
  o.push(`${e.tagName.toLowerCase()}${cl}  ${own?('"'+own.slice(0,50)+'"'):'(box)'}  ${Math.round(r.x-b.x)} ${Math.round(r.y-b.y)} ${Math.round(r.width)} ${Math.round(r.height)}  ${parseFloat(c.fontSize)}/${c.fontWeight}  ${c.color.replace(/ /g,'')}  ${c.borderTopLeftRadius}`)});return o.join('\n')}"""
P = re.compile(r"^(.*?)  (-?\d+) (-?\d+) (\d+) (\d+)  (.*)$")

def diff(got, want):
    out = [] if len(got) == len(want) else [f"parts: {len(got)}, approved {len(want)}"]
    for x, y in zip(got, want):
        if x == y: continue
        a, c = P.match(x), P.match(y)
        if not a or not c or a[1] != c[1] or a[6] != c[6] or any(abs(int(a[i]) - int(c[i])) > 1 for i in (2, 3, 4, 5)):
            out.append(f"approved {y}\n     got {x}")
    return out

FONT = '<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@500;600;700&family=Manrope:wght@400;500;600;700&display=swap" rel="stylesheet">'
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    g = b.new_context(viewport={"width": 1440, "height": 900}, reduced_motion="reduce").new_page()
    if sys.argv[1] == "--write":
        css = (K / "mira.css").read_text(encoding="utf-8")
        for n in sys.argv[2:]:
            for mode in ("dark", "light"):
                g.set_content(f'<!DOCTYPE html><html data-theme="{mode}"><head>{FONT}<style>body{{margin:0;background:{"#111" if mode == "dark" else "#FCFCFC"}}}{css}</style></head><body>{(K / f"markup/{n}.html").read_text(encoding="utf-8")}</body></html>')
                g.wait_for_timeout(700)
                g.screenshot(path=str(K / f"pictures/{n}-{mode}.jpg"), type="jpeg", quality=80)
            (K / f"measures/{n}.txt").write_text(g.evaluate(MEAS, ".mira-stage") + "\n", encoding="utf-8", newline="\n")
    elif sys.argv[1] == "--kit":
        names = sorted(x.stem for x in (K / "markup").glob("*.html")); css = (K / "mira.css").read_text(encoding="utf-8"); ok = 0
        for n in names:
            g.set_content(f'<!DOCTYPE html><html data-theme="light"><head>{FONT}<style>body{{margin:0}}{css}</style></head><body>{(K / f"markup/{n}.html").read_text(encoding="utf-8")}</body></html>')
            g.wait_for_timeout(350)
            ok += not diff(g.evaluate(MEAS, ".mira-stage").split("\n"), (K / f"measures/{n}.txt").read_text(encoding="utf-8").strip().split("\n"))
        print(ok, "of", len(names), "exact")
    else:
        g.goto(sys.argv[2]); g.wait_for_selector(".mira-stage"); g.wait_for_timeout(900)
        if sys.argv[1] in ("live-open-why", "live-open-what-to-do"):   # their pictures were taken scrolled to the end
            g.evaluate("document.querySelectorAll('.mira-body').forEach(e => { e.scrollTop = e.scrollHeight })"); g.wait_for_timeout(200)
        d = diff(g.evaluate(MEAS, ".mira-stage").split("\n"), (K / f"measures/{sys.argv[1]}.txt").read_text(encoding="utf-8").strip().split("\n"))
        print("\n".join(d[:12])); print(len(d), "differences")
    b.close()
