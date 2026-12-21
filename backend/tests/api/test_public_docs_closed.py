"""The interactive API docs and the schema must not be public outside development (14 Dec 2026 review)."""
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2]


def _flags(environment: str) -> str:
    # A fresh interpreter: the app object is built at import time from the environment, so the
    # environment must be set before import.
    code = "from app.main import app; print(app.openapi_url, app.docs_url, app.redoc_url)"
    env = {**os.environ, "ENVIRONMENT": environment}
    out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, env=env, capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-600:]
    return out.stdout.strip().splitlines()[-1]


def test_docs_and_schema_are_off_in_staging_and_production():
    assert _flags("staging") == "None None None"
    assert _flags("production") == "None None None"


def test_docs_and_schema_stay_on_in_development():
    assert _flags("development") == "/openapi.json /docs /redoc"
