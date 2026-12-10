"""Independent review, 10 Dec 2026 (M5): nav-digest.sh listed 'missing' peer histories for information only, so a
price service answering every request with an error body (counted as missing) mailed 'OK'. More than 10 percent
missing of all attempted peer histories now turns the digest to ATTENTION. Runs the real script with a stub docker."""
import os
import shutil
import subprocess
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "deploy/leapswitch/scripts/nav-digest.sh"

pytestmark = pytest.mark.skipif(shutil.which("sh") is None or os.name == "nt", reason="needs a POSIX shell")


def _subject(tmp_path, peer_line):
    today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    log = tmp_path / "nav.log"
    summary = f"NAV_SUMMARY ts={today}T{{}}:00+05:30 mode={{}} held=10"
    log.write_text("\n".join([
        peer_line,
        summary.format("06:00", "full"),
        summary.format("10:30", "held-only"),
        summary.format("14:00", "held-only"),
    ]) + "\n")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    captured = tmp_path / "args"
    (bin_dir / "docker").write_text(f'#!/bin/sh\nprintf "%s\\n" "$@" > "{captured}"\ncat > /dev/null\n')
    (bin_dir / "docker").chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}:{os.environ['PATH']}", "NAV_LOG": str(log)}
    subprocess.run(["sh", str(SCRIPT)], env=env, check=True, capture_output=True)
    return captured.read_text().splitlines()[-1]


def test_all_missing_peer_histories_now_alert(tmp_path):
    assert _subject(tmp_path, "PEER_HISTORY failed=0 of 0 missing=1563").endswith(": ATTENTION")


def test_more_than_ten_percent_missing_alerts(tmp_path):
    # 20 missing of 180 attempted (160 + 20) is 11 percent.
    assert _subject(tmp_path, "PEER_HISTORY failed=0 of 160 missing=20").endswith(": ATTENTION")


def test_a_few_closed_funds_stay_ok(tmp_path):
    # 12 missing of 1563 attempted: the usual handful of closed or merged funds.
    assert _subject(tmp_path, "PEER_HISTORY failed=3 of 1551 missing=12").endswith(": OK")


def test_exactly_ten_percent_missing_stays_ok(tmp_path):
    assert _subject(tmp_path, "PEER_HISTORY failed=0 of 90 missing=10").endswith(": OK")
