import json
from pathlib import Path
import extract_qf

HERE = Path(__file__).resolve().parent


def test_fifteen_mockups_extracted():
    extract_qf.main()
    files = sorted(HERE.glob("mk-*.html"))
    assert len(files) == 15
    for n in range(1, 16):
        assert f'id="mk-{n}"' in (HERE / f"mk-{n}.html").read_text(encoding="utf-8")


def test_manifest_items():
    man = {m["n"]: m for m in json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))}
    assert "HM-1" in man[12]["items"] or "HM-2" in man[12]["items"]
    assert any(i.startswith("MF-") for i in man[9]["items"])
