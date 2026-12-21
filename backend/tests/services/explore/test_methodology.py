from app.services.explore.methodology import methodology_sections


def test_sections_parsed(tmp_path):
    path = tmp_path / "methodology.md"
    path.write_text("Preamble ignored\n## What is this?\nTwo lines\njoined together.\n\nNext paragraph.\n- Item one\n- Item two\n## Inputs & weights\nSeven inputs.\n", encoding="utf-8")
    assert [s.model_dump() for s in methodology_sections(path)] == [
        {"key": "what_is_this", "title": "What is this?", "paragraphs": [
            "Two lines joined together.", "Next paragraph.", "- Item one", "- Item two"]},
        {"key": "inputs_weights", "title": "Inputs & weights", "paragraphs": ["Seven inputs."]}]


def test_missing_file_is_none(tmp_path):
    assert methodology_sections(tmp_path / "missing.md") is None


def test_html_is_text(tmp_path):
    path = tmp_path / "methodology.md"
    path.write_text("## A < B\n<script>alert('x')</script>\n", encoding="utf-8")
    section = methodology_sections(path)[0]
    assert section.title == "A < B"
    assert section.paragraphs == ["<script>alert('x')</script>"]


def test_no_sections(tmp_path):
    path = tmp_path / "methodology.md"
    path.write_text("Only a preamble", encoding="utf-8")
    assert methodology_sections(path) == []
