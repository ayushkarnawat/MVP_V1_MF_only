"""Extract mockups 1-15 from the QA fixes planning artifact into standalone files.
Usage: python extract_qf.py   (writes mk-<n>.html and manifest.json next to this file)"""
from html.parser import HTMLParser
from pathlib import Path
import json, re

HERE = Path(__file__).resolve().parent
ART = HERE.parent / "2026-12-15-qa-ui-mockups.html"
VOID = set("area base br col embed hr img input link meta param source track wbr".split())


class Slicer(HTMLParser):
    def __init__(self, raw):
        super().__init__(convert_charrefs=False)
        self.raw, self.depth, self.start, self.cur, self.out = raw, 0, None, None, {}
        self.pos = [0]
        self.lines = [0]
        for m in re.finditer("\n", raw):
            self.lines.append(m.end())

    def abs_off(self):
        l, c = self.getpos()
        return self.lines[l - 1] + c

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if self.start is None and tag == "section" and "mk" in (a.get("class") or "").split() and (a.get("id") or "").startswith("mk-"):
            self.start, self.cur, self.depth = self.abs_off(), a["id"], 1
        elif self.start is not None and tag == "section":
            self.depth += 1

    def handle_endtag(self, tag):
        if self.start is not None and tag == "section":
            self.depth -= 1
            if self.depth == 0:
                end = self.raw.index(">", self.abs_off()) + 1
                self.out[self.cur] = self.raw[self.start:end]
                self.start = None


def main():
    raw = ART.read_text(encoding="utf-8")
    css = "\n".join(re.findall(r"<style[^>]*>(.*?)</style>", raw, re.S))
    sl = Slicer(raw)
    sl.feed(raw)
    manifest = []
    for mid, html in sorted(sl.out.items(), key=lambda kv: int(kv[0].split("-")[1])):
        n = int(mid.split("-")[1])
        page = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>' + css +
                '</style></head><body style="margin:0;padding:24px;max-width:1240px">' + html + "</body></html>")
        (HERE / f"mk-{n}.html").write_text(page, encoding="utf-8")
        title = re.search(r"<h[23][^>]*>(.*?)</h[23]>", html, re.S)
        manifest.append({"n": n, "title": re.sub(r"<[^>]+>", "", title.group(1)).strip() if title else "",
                         "items": sorted(set(re.findall(r"\b(?:SC|HM|GD|MF|NV|EX|TX|SE)-\d+\b", re.sub(r"<[^>]+>", " ", html))))})
    (HERE / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    print(f"{len(manifest)} mockups extracted")


if __name__ == "__main__":
    main()
