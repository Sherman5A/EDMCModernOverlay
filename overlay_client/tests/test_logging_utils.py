from pathlib import Path

from overlay_client.logging_utils import resolve_logs_dir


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
