from __future__ import annotations

import importlib
import json
import logging
import sys

import pytest

from types import SimpleNamespace

from overlay_client import launcher


def test_resolve_port_file_uses_state_dir_when_no_explicit_path(tmp_path, monkeypatch):
    monkeypatch.delenv("EDMC_OVERLAY_PORT_FILE", raising=False)
    monkeypatch.setenv("EDMC_OVERLAY_STATE_DIR", str(tmp_path / "state"))

    assert launcher.resolve_port_file(None) == tmp_path / "state" / "port.json"


def test_resolve_port_file_defaults_to_user_state(tmp_path, monkeypatch):
    monkeypatch.delenv("EDMC_OVERLAY_PORT_FILE", raising=False)
    monkeypatch.delenv("EDMC_OVERLAY_STATE_DIR", raising=False)
    monkeypatch.setattr(launcher, "resolve_state_dir", lambda: tmp_path / "state")

    assert launcher.resolve_port_file(None) == tmp_path / "state" / "port.json"


def test_resolve_state_file_migrates_legacy_config_to_user_state(tmp_path, monkeypatch):
    plugin_dir = tmp_path / "readonly-plugin"
    client_dir = plugin_dir / "overlay_client"
    client_dir.mkdir(parents=True)
    legacy = plugin_dir / "debug.json"
    legacy.write_text('{"trace_enabled": true}', encoding="utf-8")
    state_dir = tmp_path / "state"
    monkeypatch.setattr(launcher, "CLIENT_DIR", client_dir)
    monkeypatch.setenv("EDMC_OVERLAY_STATE_DIR", str(state_dir))

    resolved = launcher._resolve_state_file("debug.json")

    assert resolved == state_dir / "debug.json"
    assert resolved.read_text(encoding="utf-8") == legacy.read_text(encoding="utf-8")
    assert legacy.read_text(encoding="utf-8") == '{"trace_enabled": true}'


def test_resolve_log_level_prefers_port(tmp_path, monkeypatch):
    port_path = tmp_path / "port.json"
    port_path.write_text(json.dumps({"log_level": {"value": 10, "name": "DEBUG"}}), encoding="utf-8")
    monkeypatch.setenv("EDMC_OVERLAY_LOG_LEVEL", "30")
    monkeypatch.setenv("EDMC_OVERLAY_LOG_LEVEL_NAME", "ERROR")

    value, name, source = launcher.resolve_log_level_hint(port_path)
    assert value == 10
    assert name == "DEBUG"
    assert source == "port.json"


def test_resolve_log_level_uses_env_when_port_missing(tmp_path, monkeypatch):
    port_path = tmp_path / "missing.json"
    monkeypatch.setenv("EDMC_OVERLAY_LOG_LEVEL", "30")
    monkeypatch.delenv("EDMC_OVERLAY_LOG_LEVEL_NAME", raising=False)

    value, name, source = launcher.resolve_log_level_hint(port_path)
    assert value == 30
    assert name == "WARNING"  # logging resolves default name
    assert source == "env"


def test_resolve_log_level_defaults_when_unavailable(tmp_path, monkeypatch):
    port_path = tmp_path / "port.json"
    port_path.write_text("{}", encoding="utf-8")
    monkeypatch.delenv("EDMC_OVERLAY_LOG_LEVEL", raising=False)
    monkeypatch.delenv("EDMC_OVERLAY_LOG_LEVEL_NAME", raising=False)

    value, name, source = launcher.resolve_log_level_hint(port_path)
    assert value is None
    assert name is None
    assert source == "default"


def test_resolve_log_level_accepts_name_only(tmp_path, monkeypatch):
    port_path = tmp_path / "missing.json"
    monkeypatch.delenv("EDMC_OVERLAY_LOG_LEVEL", raising=False)
    monkeypatch.setenv("EDMC_OVERLAY_LOG_LEVEL_NAME", "ERROR")

    value, name, source = launcher.resolve_log_level_hint(port_path)
    assert value == logging.ERROR
    assert name == "ERROR"
    assert source == "env"


def _reload_client_module():
    if "overlay_client.overlay_client" in sys.modules:
        return importlib.reload(sys.modules["overlay_client.overlay_client"])
    return importlib.import_module("overlay_client.overlay_client")


@pytest.fixture
def client_module():
    mod = _reload_client_module()
    yield mod
    _reload_client_module()


def test_apply_log_level_hint_sets_level(client_module):
    client_module.apply_log_level_hint(logging.DEBUG, source="test")
    assert client_module._CLIENT_LOGGER.level == logging.DEBUG


def test_apply_log_level_hint_ignores_invalid(client_module):
    initial = client_module._CLIENT_LOGGER.level
    client_module.apply_log_level_hint("invalid")  # type: ignore[arg-type]
    assert client_module._CLIENT_LOGGER.level == initial


def test_apply_log_level_hint_clamps_in_dev_mode(client_module, monkeypatch):
    monkeypatch.setattr(client_module, "DEBUG_CONFIG_ENABLED", True, raising=False)
    client_module._CLIENT_LOGGER.setLevel(logging.INFO)
    client_module.apply_log_level_hint(logging.INFO, source="port")
    assert client_module._CLIENT_LOGGER.level == logging.DEBUG


def test_diagnostics_enabled_when_edmc_debug(monkeypatch):
    monkeypatch.setattr(launcher, "DEBUG_CONFIG_ENABLED", False, raising=False)
    settings = SimpleNamespace(edmc_log_level=logging.DEBUG)
    assert launcher._diagnostics_enabled(settings) is True


def test_diagnostics_disabled_for_info_level(monkeypatch):
    monkeypatch.setattr(launcher, "DEBUG_CONFIG_ENABLED", False, raising=False)
    settings = SimpleNamespace(edmc_log_level=logging.INFO)
    assert launcher._diagnostics_enabled(settings) is False


def test_diagnostics_enabled_in_dev_mode(monkeypatch):
    monkeypatch.setattr(launcher, "DEBUG_CONFIG_ENABLED", True, raising=False)
    settings = SimpleNamespace(edmc_log_level=None)
    assert launcher._diagnostics_enabled(settings) is True
