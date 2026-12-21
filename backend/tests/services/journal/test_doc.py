from copy import deepcopy

import pytest

from app.services.journal.doc import (UnsafeDoc, doc_text, mention_links, validate_doc,
                                      word_count)


def document(*nodes):
    return {"type": "doc", "content": list(nodes)}


@pytest.mark.parametrize("node", [
    {"type": "script"},
    {"type": "text", "text": "click", "marks": [{"type": "link", "attrs": {"href": "javascript:alert(1)"}}]},
    {"type": "text", "text": "bad", "marks": [{"type": "unknown"}]},
    {"type": "heading", "attrs": {"level": 4}},
])
def test_rejects_unknown_node_and_js_link(node):
    with pytest.raises(UnsafeDoc):
        validate_doc(document(node))


def test_drops_unlisted_attrs():
    doc = document({"type": "heading", "attrs": {"level": 2, "onclick": "alert(1)", "style": "bad"},
                    "content": [{"type": "text", "text": "Alpha"}]})
    original = deepcopy(doc)
    clean = validate_doc(doc)
    assert clean["content"][0]["attrs"] == {"level": 2}
    assert doc == original
    clean["content"][0]["content"][0]["text"] = "changed"
    assert doc == original


def test_doc_text_and_words():
    # ALPHA_NOTE is owned by the later RT task; exercise its stated 148-word count.
    alpha_note = document(*({"type": "paragraph", "content": [
        {"type": "text", "text": " ".join(["Alpha"] * n)}]} for n in (50, 50, 48)))
    assert word_count(alpha_note) == 148
    assert "Alpha\nAlpha" in doc_text(alpha_note)
    assert doc_text(document({"type": "paragraph"})) == ""


def test_mentions_become_links():
    doc = document({"type": "paragraph", "content": [
        {"type": "mention", "attrs": {"kind": "scheme", "id": "alpha", "label": "Alpha Flexi"}},
        {"type": "mention", "attrs": {"kind": "member", "target_id": "rahul", "label": "Rahul"}},
        {"type": "mention", "attrs": {"kind": "scheme", "id": "alpha", "label": "Alpha Flexi"}},
    ]})
    assert mention_links(doc) == {("scheme", "alpha"), ("member", "rahul")}
    assert "Alpha Flexi" in doc_text(doc)


@pytest.mark.parametrize("href", ["https://example.com/path", "mailto:alpha@example.com", "/portfolio/mutual-funds"])
def test_safe_links(href):
    doc = document({"type": "paragraph", "content": [{"type": "text", "text": "link",
        "marks": [{"type": "link", "attrs": {"href": href, "onclick": "bad"}}]}]})
    assert validate_doc(doc)["content"][0]["content"][0]["marks"][0]["attrs"] == {"href": href}


@pytest.mark.parametrize("href", ["//evil.test", "http://example.com", "data:text/html,x", "/portfolio/\\evil", "https:\n//example.com"])
def test_unsafe_links(href):
    with pytest.raises(UnsafeDoc):
        validate_doc(document({"type": "text", "text": "x", "marks": [{"type": "link", "attrs": {"href": href}}]}))


def test_size_depth_and_malformed_limits():
    node = {"type": "paragraph"}
    for _ in range(41):
        node = {"type": "blockquote", "content": [node]}
    for doc in (document(node), document({"type": "text", "text": "₹" * (180 * 1024)}),
                {"type": "doc", "content": "bad"}, {"type": "doc", "content": [None]},
                {"type": "paragraph"}, {"type": "doc", "attrs": {"bad": float("nan")}}):
        with pytest.raises(UnsafeDoc):
            validate_doc(doc)


def test_p3_table_and_typed_attrs():
    doc = document({"type": "table", "content": [{"type": "tableRow", "content": [
        {"type": "tableCell", "attrs": {"colspan": 1, "rowspan": 1, "colwidth": [120]},
         "content": [{"type": "paragraph", "content": [{"type": "text", "text": "₹100.25", "marks": [{"type": "bold"}]}]}]}]}]})
    assert "₹100.25" in doc_text(validate_doc(doc))
    with pytest.raises(UnsafeDoc):
        validate_doc(document({"type": "heading", "attrs": {"level": "2"}}))
