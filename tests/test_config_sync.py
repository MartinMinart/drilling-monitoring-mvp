"""Тесты синхронности конфигурации (P1 A-05): Settings ↔ .env.example ↔ render.yaml."""
import re
from pathlib import Path

from app.config import Settings

ROOT = Path(__file__).resolve().parent.parent
PLATFORM_ENV_KEYS = {"PYTHON_VERSION"}


def _settings_keys() -> set[str]:
    return {name.upper() for name in Settings.model_fields}


def _env_example_keys() -> set[str]:
    keys: set[str] = set()
    for line in (ROOT / ".env.example").read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        keys.add(stripped.split("=", 1)[0].strip())
    return keys


def _render_keys() -> set[str]:
    text = (ROOT / "render.yaml").read_text(encoding="utf-8")
    return set(re.findall(r"^\s*-\s+key:\s*([A-Z][A-Z0-9_]*)\s*$", text, re.MULTILINE))


def test_env_example_matches_settings():
    """T-CONF1: набор env-ключей Settings совпадает с .env.example."""
    assert _env_example_keys() == _settings_keys()


def test_render_yaml_matches_settings():
    """T-CONF2: набор env-ключей render.yaml совпадает с Settings (кроме PYTHON_VERSION)."""
    assert _render_keys() - PLATFORM_ENV_KEYS == _settings_keys()


def test_demo_stale_seconds_declared_in_both_configs():
    """T-CONF3: DEMO_STALE_SECONDS=300 указан в .env.example и render.yaml."""
    env_example = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "DEMO_STALE_SECONDS=300" in env_example
    render_text = (ROOT / "render.yaml").read_text(encoding="utf-8")
    assert re.search(
        r"-\s+key:\s*DEMO_STALE_SECONDS\s*\n\s+value:\s*\"?300\"?",
        render_text,
    )
