"""Run with the backend virtual environment's Python and pytest."""

import importlib.util
import json
from pathlib import Path


def test_render_writes_png_and_visible_element_measurements(tmp_path: Path) -> None:
    spec = importlib.util.spec_from_file_location(
        "mockup_render", Path(__file__).with_name("render.py")
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    state = tmp_path / "01-example.html"
    state.write_text(
        """<!doctype html><style>
        body { margin: 0 }
        .sample { width: 200px; height: 40px; font-size: 20px }
        </style><div class="sample">  Example <span>child</span>  </div>
        <div hidden>Hidden</div>""",
        encoding="utf-8",
    )

    module.render(state)

    assert state.with_suffix(".png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    tree = json.loads(state.with_suffix(".tree.json").read_text(encoding="utf-8"))
    element = next(item for item in tree if item["class"] == "sample")
    assert element["tag"] == "div"
    assert element["text"] == "Example"
    assert element["font-size"] == "20px"
    assert element["box"] == {"x": 0, "y": 0, "w": 200, "h": 40}
    assert not any(item["text"] == "Hidden" for item in tree)
