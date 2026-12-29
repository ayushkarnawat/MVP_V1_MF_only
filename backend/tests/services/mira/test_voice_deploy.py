"""Deployment configuration tests for `mira-voice` on LeapSwitch."""
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]
COMPOSE_PATH = REPO_ROOT / "deploy" / "leapswitch" / "docker-compose.yml"
DOCKERFILE_VOICE_PATH = REPO_ROOT / "deploy" / "leapswitch" / "mira" / "Dockerfile.voice"
VOICE_SERVER_PATH = REPO_ROOT / "deploy" / "leapswitch" / "mira" / "voice_server.py"


def test_mira_voice_service_in_docker_compose():
    compose = yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))
    services = compose["services"]
    assert "mira-voice" in services

    voice = services["mira-voice"]
    assert voice["mem_limit"] == "1g"
    assert str(voice["cpus"]) == "2.0"
    assert voice["read_only"] is True
    assert voice["restart"] == "unless-stopped"
    assert "mira" in voice["profiles"]
    assert "ports" not in voice
    assert "8010" in [str(p) for p in voice["expose"]]
    assert voice["environment"]["HF_HUB_OFFLINE"] == "1"
    assert voice["environment"]["MIRA_SPEAK_SID"] == "${MIRA_SPEAK_SID:-}"
    assert any(":/models:ro" in vol for vol in voice["volumes"])
    assert any(str(t).startswith("/tmp") for t in voice["tmpfs"])

    networks = compose["networks"]
    assert networks["mira_internal"]["internal"] is True
    assert voice["networks"] == ["mira_internal"]

    backend = services["backend"]
    assert set(backend["networks"]) == {"default", "mira_internal"}
    assert "mira-voice" not in backend.get("depends_on", {})


def test_existing_services_reach_each_other_without_mira_profile():
    compose = yaml.safe_load(COMPOSE_PATH.read_text(encoding="utf-8"))
    services = compose["services"]
    for name in ("postgres", "backend", "worker", "caddy"):
        svc = services[name]
        assert "profiles" not in svc
        assert "mira-voice" not in svc.get("depends_on", {})
        svc_networks = svc.get("networks")
        assert svc_networks is None or "default" in svc_networks


def test_voice_server_has_no_app_imports_and_dockerfile_offline():
    server_src = VOICE_SERVER_PATH.read_text(encoding="utf-8")
    assert "from app" not in server_src
    assert "import app." not in server_src

    dockerfile_src = DOCKERFILE_VOICE_PATH.read_text(encoding="utf-8")
    assert "HF_HUB_OFFLINE=1" in dockerfile_src
    assert "voice_server.py" in dockerfile_src
    assert "8010" in dockerfile_src
    assert "python -m pip install" in dockerfile_src
    assert "sherpa-onnx==2.0.4" in dockerfile_src
    assert "av==" in dockerfile_src
    assert "USER voice" in dockerfile_src
    assert "HEALTHCHECK " in dockerfile_src
