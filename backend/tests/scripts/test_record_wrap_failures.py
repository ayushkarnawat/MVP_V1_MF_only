import os
import shutil
import subprocess
from pathlib import Path

import pytest


def test_host_stats_alerts_only_on_first_consecutive_failure(tmp_path):
    bash = "C:/Program Files/Git/bin/bash.exe" if os.name == "nt" else shutil.which("sh")
    if not bash:
        pytest.skip("POSIX shell unavailable")
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    source = Path(__file__).resolve().parents[3] / "deploy/leapswitch/scripts/record-wrap.sh"
    shutil.copy(source, scripts / "record-wrap.sh")
    (scripts / "lib-record.sh").write_text("take_job_lock() { return 0; }\nrecord_start() { echo 1; }\nrecord_end() { cat >/dev/null; }\n")
    (tmp_path / "docker").write_text('#!/bin/sh\ncat >/dev/null\necho alert >> alerts\n')
    (tmp_path / "docker").chmod(0o755)
    env = {**os.environ, "PATH": str(tmp_path) + os.pathsep + os.environ["PATH"]}
    for code in (1, 1, 0, 1):
        run = subprocess.run([bash, str(scripts / "record-wrap.sh"), "host-stats", "sh", "-c", f"exit {code}"], env=env, capture_output=True, text=True, timeout=15)
        assert run.returncode == code, run.stderr
    assert (tmp_path / "alerts").read_text().splitlines() == ["alert", "alert"]
