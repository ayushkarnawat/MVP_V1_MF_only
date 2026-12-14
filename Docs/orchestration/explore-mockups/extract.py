"""Extract every Explore mockup state from the plan page into standalone files.

Usage (from the repo root):
    python Docs/orchestration/explore-mockups/extract.py

Reads  Docs/orchestration/2026-12-07-explore-feature-decisions-v4.html (the plan page, the owner-approved mockups)
Writes Docs/orchestration/explore-mockups/_plan.css      (the plan page CSS, once)
       Docs/orchestration/explore-mockups/<ID>/<NN>-<slug>.html   (one state; links ../_plan.css; any script kept inline)
       Docs/orchestration/explore-mockups/manifest.json  (id, state, label, caption, note, file, bytes)

A state is everything from one <div class="m-cap"> up to the next m-cap, the next h3.sub or the next h2: the drawing
(m-wrap) plus the numbered notes under it (ol.steps), which are part of the spec. Re-run after the plan page changes.
Standard library only.
"""
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(HERE, "..", "2026-12-07-explore-feature-decisions-v4.html")
s = open(PAGE, encoding="utf8").read()


def plain(x):
    x = re.sub(r"<[^>]+>", " ", x)
    for a, b in (("&rsquo;", "'"), ("&ldquo;", '"'), ("&rdquo;", '"'), ("&amp;", "&"), ("&nbsp;", " "), ("&#8377;", "Rs")):
        x = x.replace(a, b)
    return re.sub(r"\s+", " ", x).strip()


def slug(x):
    return re.sub(r"[^a-z0-9]+", "-", x.lower()).strip("-")[:44]


css = "\n".join(re.findall(r"<style[^>]*>([\s\S]*?)</style>", s))
fonts = "\n".join(re.findall(r'<link rel="stylesheet" href="[^"]*fonts[^"]*">', s))
open(os.path.join(HERE, "_plan.css"), "w", encoding="utf8").write(css)

h3s = [(m.start(), plain(m.group(1))) for m in re.finditer(r'<h3 class="sub"[^>]*>([\s\S]*?)</h3>', s)]
bounds = sorted([m.start() for m in re.finditer(r'<h3 class="sub"|<h2[ >]', s)])
caps = [m.start() for m in re.finditer(r'<div class="m-cap">', s)]

manifest = []
counts = {}
for i, start in enumerate(caps):
    nxt = [b for b in bounds if b > start]
    nxt_cap = caps[i + 1] if i + 1 < len(caps) else len(s)
    end = min([nxt_cap] + nxt[:1])
    block = s[start:end]
    # the nearest h3 at or before this state names the set
    owner = [h for h in h3s if h[0] < start]
    title = owner[-1][1] if owner else "unknown"
    m = re.match(r"(S\d+[a-z]?)\.", title)
    sid = m.group(1) if m else slug(title)[:6]
    counts[sid] = counts.get(sid, 0) + 1
    nn = counts[sid]
    cap = re.search(r'<div class="m-cap">([\s\S]*?)</div>', block)
    label = plain(re.search(r"<b>([\s\S]*?)</b>", cap.group(1)).group(1)) if cap and "<b>" in cap.group(1) else "state"
    caption = plain(re.search(r'<span class="c">([\s\S]*?)</span>', cap.group(1)).group(1)) if cap and 'class="c"' in cap.group(1) else ""
    d = os.path.join(HERE, sid)
    os.makedirs(d, exist_ok=True)
    fn = f"{nn:02d}-{slug(label)}.html"
    doc = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=1440">'
           f"<title>{sid} {label}</title>{fonts}<link rel=\"stylesheet\" href=\"../_plan.css\">"
           f"<style>body{{margin:0;background:#E9E9E9;padding:16px}}</style></head><body>{block}</body></html>")
    open(os.path.join(d, fn), "w", encoding="utf8").write(doc)
    manifest.append({"set": sid, "setTitle": title, "state": nn, "label": label, "caption": caption,
                     "file": f"{sid}/{fn}", "bytes": len(doc)})

json.dump(manifest, open(os.path.join(HERE, "manifest.json"), "w", encoding="utf8"), indent=1, ensure_ascii=False)
print(len(manifest), "states;", {k: v for k, v in counts.items()})
