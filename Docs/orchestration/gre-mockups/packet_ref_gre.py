"""Print reference strings, elements and notes from extracted mockup states."""

import argparse
from dataclasses import dataclass, field
from html.parser import HTMLParser
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
VOID_TAGS = frozenset("area base br col embed hr img input link meta param source track wbr".split())


def collapse(text: str) -> str:
    return " ".join(text.split())


@dataclass
class Element:
    tag: str
    attrs: dict[str, str | None]
    children: list = field(default_factory=list)

    @property
    def classes(self) -> list[str]:
        return (self.attrs.get("class") or "").split()

    @property
    def hidden(self) -> bool:
        style = (self.attrs.get("style") or "").replace(" ", "").lower()
        return (self.tag in {"script", "style", "head", "template"}
                or "hidden" in self.attrs or "display:none" in style
                or "visibility:hidden" in style)

    def walk(self):
        if self.hidden:
            return
        yield self
        for child in self.children:
            if isinstance(child, Element):
                yield from child.walk()

    def text_nodes(self):
        if self.hidden:
            return
        for child in self.children:
            if isinstance(child, str):
                yield child
            else:
                yield from child.text_nodes()


class MockupParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Element("document", {})
        self.stack = [self.root]

    def handle_starttag(self, tag, attrs):
        element = Element(tag, dict(attrs))
        self.stack[-1].children.append(element)
        if tag not in VOID_TAGS:
            self.stack.append(element)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                del self.stack[index:]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def render_state(set_id: str, state: int | str) -> str:
    """Render one manifest state, selected by its 1-based number or file stem."""
    entries = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    entry = next((item for item in entries if item["set"] == set_id
                  and (str(item["state"]) == str(state)
                       or Path(item["file"]).stem == str(state))), None)
    if entry is None:
        raise ValueError(f"Unknown state: {set_id} {state}")
    parser = MockupParser()
    parser.feed((ROOT / entry["file"]).read_text(encoding="utf-8"))
    parser.close()
    drawing = next(node for node in parser.root.walk() if "mock" in node.classes)
    strings = [collapse(text) for child in drawing.children
               if isinstance(child, Element) and 'chrome' not in child.classes
               for text in child.text_nodes() if collapse(text)]
    elements = []
    for node in drawing.walk():
        if any(c.startswith("m-") for c in node.classes) or any(
                collapse(text) for text in node.text_nodes()):
            name = ".".join([node.tag, *node.classes])
            style = "; ".join(prop.strip() for prop in
                              (node.attrs.get("style") or "").split(";") if prop.strip())
            elements.append(f"{name} | {style}".rstrip())
    drawing_ids = {id(node) for node in drawing.walk()}
    notes = []
    for node in parser.root.walk():
        if node.tag != "ol" or id(node) in drawing_ids:
            continue
        number = int(node.attrs.get("start") or "1")
        for item in node.children:
            if not isinstance(item, Element) or item.tag != "li":
                continue
            number = int(item.attrs.get("value") or number)
            parts = []
            for child in item.children:
                if isinstance(child, str):
                    parts.append(child)
                elif "mn" not in child.classes:
                    parts.extend(child.text_nodes())
            notes.append(f"{number}. {collapse(''.join(parts))}")
            number += 1
    for node in parser.root.walk():
        if 'mock-annot' not in node.classes:
            continue
        for item in node.children:
            if not isinstance(item, Element):
                continue
            number = next((collapse(''.join(n.text_nodes())) for n in item.children
                           if isinstance(n, Element) and n.tag == 'i'), '')
            content = next((collapse(''.join(n.text_nodes())) for n in item.children
                            if isinstance(n, Element) and n.tag == 'span'), '')
            notes.append(f"{number}. {content}")
    return ("Strings:\n" + "\n".join(strings) + "\n\nElements:\n"
            + "\n".join(elements) + "\n\nNotes:\n" + "\n".join(notes))


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("set_id", help="Mockup set, for example G1")
    parser.add_argument("state", nargs="?", help="1-based state number or file stem")
    args = parser.parse_args()
    try:
        if args.state is not None:
            print(render_state(args.set_id, args.state))
        else:
            entries = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
            states = sorted((item for item in entries if item["set"] == args.set_id),
                            key=lambda item: item["state"])
            if not states:
                raise ValueError(f"Unknown set: {args.set_id}")
            print("\n\n".join(f"{args.set_id} {item['state']}: {item['label']}\n"
                              f"{item['caption']}\n\n"
                              + render_state(args.set_id, item["state"]) for item in states))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
