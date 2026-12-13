from pathlib import Path

from overlay_client import logging_utils
from overlay_client.logging_utils import resolve_logs_dir, resolve_state_dir


def test_resolve_logs_dir_prefers_xdg_state_over_plugin_tree(tmp_path, monkeypatch):
    plugin_dir = tmp_path / "EDMarketConnector" / "Plugins" / "EDMCModernOverlay"
    plugin_dir.mkdir(parents=True)
    state_home = tmp_path / "xdg-state"
    monkeypatch.setenv("XDG_STATE_HOME", str(state_home))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg-cache"))
    monkeypatch.chdir(plugin_dir)

    logs_dir = resolve_logs_dir(plugin_dir)

    assert logs_dir == state_home / "EDMarketConnector" / "logs" / "EDMCModernOverlay"
    assert logs_dir.is_dir()


def test_resolve_logs_dir_uses_home_defaults_for_relative_xdg_values(tmp_path, monkeypatch):
    home = tmp_path / "home"
    plugin_dir = tmp_path / "readonly-plugin"
    plugin_dir.mkdir()
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.setenv("XDG_STATE_HOME", "relative-state")
    monkeypatch.setenv("XDG_CACHE_HOME", "relative-cache")
    monkeypatch.chdir(plugin_dir)

    logs_dir = resolve_logs_dir(plugin_dir)

    assert logs_dir == home / ".local" / "state" / "EDMarketConnector" / "logs" / "EDMCModernOverlay"
    assert logs_dir.is_dir()


def test_resolve_state_dir_prefers_user_state_over_plugin_tree(tmp_path, monkeypatch):
    plugin_dir = tmp_path / "EDMarketConnector" / "Plugins" / "EDMCModernOverlay"
    plugin_dir.mkdir(parents=True)
    state_home = tmp_path / "xdg-state"
    monkeypatch.setenv("XDG_STATE_HOME", str(state_home))
    monkeypatch.delenv("EDMC_OVERLAY_STATE_DIR", raising=False)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)

    state_dir = resolve_state_dir()

    assert state_dir == state_home / "EDMarketConnector" / "EDMCModernOverlay"
    assert state_dir.is_dir()


def test_resolve_state_dir_uses_home_default_for_relative_xdg_value(tmp_path, monkeypatch):
    home = tmp_path / "home"
    monkeypatch.setattr(Path, "home", lambda: home)
    monkeypatch.setenv("XDG_STATE_HOME", "relative-state")
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.delenv("EDMC_OVERLAY_STATE_DIR", raising=False)

    state_dir = resolve_state_dir()

    assert state_dir == home / ".local" / "state" / "EDMarketConnector" / "EDMCModernOverlay"
    assert state_dir.is_dir()


def test_resolve_state_dir_falls_back_to_xdg_cache_when_state_is_unavailable(tmp_path, monkeypatch):
    state_dir = tmp_path / "xdg-state" / "EDMarketConnector" / "EDMCModernOverlay"
    cache_dir = tmp_path / "xdg-cache" / "EDMarketConnector" / "EDMCModernOverlay"
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "xdg-state"))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg-cache"))
    monkeypatch.delenv("EDMC_OVERLAY_STATE_DIR", raising=False)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    original_mkdir = Path.mkdir

    def deny_state_dir(path, *args, **kwargs):
        if path == state_dir:
            raise PermissionError("state directory is read-only")
        return original_mkdir(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", deny_state_dir)

    resolved_dir = resolve_state_dir()

    assert resolved_dir == cache_dir
    assert resolved_dir.is_dir()


def test_resolve_state_dir_falls_back_when_existing_state_directory_is_read_only(tmp_path, monkeypatch):
    state_home = tmp_path / "xdg-state"
    state_dir = state_home / "EDMarketConnector" / "EDMCModernOverlay"
    state_dir.mkdir(parents=True)
    cache_dir = tmp_path / "xdg-cache" / "EDMarketConnector" / "EDMCModernOverlay"
    monkeypatch.setenv("XDG_STATE_HOME", str(state_home))
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg-cache"))
    monkeypatch.delenv("EDMC_OVERLAY_STATE_DIR", raising=False)
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    original_named_temp_file = logging_utils.tempfile.NamedTemporaryFile

    def deny_state_dir(*args, **kwargs):
        if Path(kwargs["dir"]) == state_dir:
            raise PermissionError("state directory is read-only")
        return original_named_temp_file(*args, **kwargs)

    monkeypatch.setattr(logging_utils.tempfile, "NamedTemporaryFile", deny_state_dir)

    resolved_dir = resolve_state_dir()

    assert resolved_dir == cache_dir
