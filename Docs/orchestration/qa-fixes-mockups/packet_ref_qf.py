"""Print the embeddable reference block for a mockup: files, verbatim strings, element lines.
Usage: python packet_ref_qf.py <n>"""
from html.parser import HTMLParser
from pathlib import Path
import json, sys

HERE = Path(__file__).resolve().parent


class Lines(HTMLParser):
    SKIP = {"style", "script", "head"}

    def __init__(self):
        super().__init__()
        self.stack, self.strings, self.els = [], [], []

    def handle_starttag(self, tag, attrs):
        self.stack.append(tag)
        a = dict(attrs)
        if tag not in self.SKIP and (a.get("class") or a.get("style")):
            self.els.append(f"<{tag} class=\"{a.get('class','')}\" style=\"{a.get('style','')}\">")

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1] == tag:
            self.stack.pop()

    def handle_data(self, d):
        if not any(t in self.SKIP for t in self.stack):
            s = " ".join(d.split())
            if s:
                self.strings.append(s)


def main(n):
    man = {m["n"]: m for m in json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))}
    html = (HERE / f"mk-{n}.html").read_text(encoding="utf-8")
    body = html[html.index("<body"):]
    L = Lines()
    L.feed(body)
    m = man[n]
    print(f"## Mockup {n}: {m['title']}\nItems: {', '.join(m['items'])}")
    print(f"Files (open them): qa-fixes-mockups/mk-{n}.html, mk-{n}.png (light), mk-{n}.dark.png (dark)")
    print("\n### Verbatim strings (in reading order; build exactly these, nothing else)")
    for s in L.strings:
        print(f"- {s}")
    print("\n### Elements with inline styles (first 120)")
    for e in L.els[:120]:
        print(e)


if __name__ == "__main__":
    main(int(sys.argv[1]))
