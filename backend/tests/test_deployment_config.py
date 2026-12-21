from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_runtime_requirements_are_fully_pinned_and_drop_dead_password_hashing_dependencies():
    requirement_lines = [
        line.strip()
        for line in (BACKEND_ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]

    assert requirement_lines
    assert all("==" in line for line in requirement_lines)
    assert not any(line.lower().startswith("passlib") for line in requirement_lines)
    assert not any(line.lower().startswith("bcrypt") for line in requirement_lines)


def test_dockerfile_installs_chromium_and_delegates_startup_to_the_entrypoint_script():
    dockerfile = (BACKEND_ROOT / "Dockerfile").read_text(encoding="utf-8")

    assert dockerfile.startswith("FROM python:3.12-")
    assert "pip install --no-cache-dir -r requirements.txt" in dockerfile
    assert "playwright install --with-deps chromium" in dockerfile
    assert "EXPOSE 8000" in dockerfile
    assert 'ENTRYPOINT ["/app/docker-entrypoint.sh"]' in dockerfile

    # The entrypoint script (not the Dockerfile) resolves DATABASE_URL from
    # discrete env vars at container start, then binds uvicorn to all
    # interfaces when no command override is passed.
    entrypoint = (BACKEND_ROOT / "docker-entrypoint.sh").read_text(encoding="utf-8")
    assert "exec uvicorn app.main:app --host 0.0.0.0 --port 8000" in entrypoint



def test_caddy_routes_admin_api_and_separate_admin_shell():
    import json
    import os
    import shutil
    import subprocess
    import pytest

    executable = os.environ.get("CADDY_BIN") or shutil.which("caddy")
    if not executable:
        pytest.skip("Caddy executable required for config adaptation")
    config = BACKEND_ROOT.parent / "deploy/leapswitch/Caddyfile"
    adapted = subprocess.run([executable, "adapt", "--config", str(config), "--adapter", "caddyfile"],
        text=True, capture_output=True, check=True)
    servers = json.loads(adapted.stdout)["apps"]["http"]["servers"]
    routes = [r for server in servers.values() for r in server["routes"]]
    admin = next((r for r in routes if any("admin.unifolio.in" in m.get("host", []) for m in r.get("match", []))), None)
    assert admin is not None, "Admin host has no route"

    def walk(value):
        if isinstance(value, dict):
            yield value
            for child in value.values():
                yield from walk(child)
        elif isinstance(value, list):
            for child in value:
                yield from walk(child)

    handlers = list(walk(admin))
    assert any(r.get("root") == "/srv/frontend-admin" for r in handlers)
    assert any(r.get("try_files") == ["{http.request.uri.path}", "/admin.html"] for r in handlers)
    assert any(r.get("handler") == "rewrite" and r.get("uri") == "{http.matchers.file.relative}" for r in handlers)
    proxy_branches = [r for r in handlers if r.get("match") == [{"path":["/admin/api/*"]}]]
    assert len(proxy_branches) == 1
    proxies = [r for r in walk(proxy_branches[0]) if r.get("handler") == "reverse_proxy"]
    assert len(proxies) == 1 and proxies[0]["upstreams"] == [{"dial":"backend:8000"}]
    assert sum(r.get("handler") == "reverse_proxy" for r in handlers) == 1



def test_caddy_admin_bundle_has_a_separate_read_only_mount():
    import yaml
    config = yaml.safe_load((BACKEND_ROOT.parent / "deploy/leapswitch/docker-compose.yml").read_text())
    mounts = config["services"]["caddy"]["volumes"]
    assert "${ADMIN_FRONTEND_DIST:-../../frontend/dist-admin}:/srv/frontend-admin:ro" in mounts
