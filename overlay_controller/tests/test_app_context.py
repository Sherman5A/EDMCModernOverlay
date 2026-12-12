from __future__ import annotations

from overlay_controller.controller import build_app_context
from overlay_controller.input_bindings import BindingConfig
from overlay_controller.services import GroupStateService


def test_build_app_context_paths_and_bridge(tmp_path, monkeypatch):
    shipped = tmp_path / "overlay_groupings.json"
    shipped.write_text("{}", encoding="utf-8")
    user = tmp_path / "custom.user.json"
    state_dir = tmp_path / "state"
    monkeypatch.setenv("MODERN_OVERLAY_USER_GROUPINGS_PATH", str(user))
    monkeypatch.setenv("EDMC_OVERLAY_STATE_DIR", str(state_dir))

    ctx = build_app_context(root=tmp_path, logger=lambda *_args, **_kwargs: None)

    assert ctx.shipped_path == shipped
    assert ctx.user_groupings_path == user
    assert ctx.cache_path == state_dir / "overlay_group_cache.json"
    assert ctx.settings_path == state_dir / "overlay_settings.json"
    assert ctx.port_path == state_dir / "port.json"
    assert ctx.plugin_bridge is not None
    assert ctx.force_render_override is ctx.plugin_bridge.force_render_override
    active = ctx.mode_profile.resolve("active")
    inactive = ctx.mode_profile.resolve("inactive")
    assert active.write_debounce_ms == 75
    assert inactive.status_poll_ms == 2500


def test_build_app_context_uses_port_file_from_environment(tmp_path, monkeypatch):
    port_path = tmp_path / "state" / "port.json"
    monkeypatch.setenv("EDMC_OVERLAY_PORT_FILE", str(port_path))
    monkeypatch.delenv("EDMC_OVERLAY_STATE_DIR", raising=False)

    ctx = build_app_context(root=tmp_path)

    assert ctx.port_path == port_path
    assert ctx.plugin_bridge.read_port() is None


def test_build_app_context_uses_user_state_for_mutable_data_paths(tmp_path, monkeypatch):
    state_dir = tmp_path / "user-state"
    monkeypatch.setenv("EDMC_OVERLAY_STATE_DIR", str(state_dir))
    monkeypatch.delenv("MODERN_OVERLAY_USER_GROUPINGS_PATH", raising=False)

    ctx = build_app_context(root=tmp_path)

    assert ctx.shipped_path == tmp_path / "overlay_groupings.json"
    assert ctx.user_groupings_path == state_dir / "overlay_groupings.user.json"
    assert ctx.cache_path == state_dir / "overlay_group_cache.json"
    assert ctx.settings_path == state_dir / "overlay_settings.json"


def test_default_keybindings_are_created_in_user_state(tmp_path, monkeypatch):
    state_dir = tmp_path / "state"
    monkeypatch.setenv("EDMC_OVERLAY_STATE_DIR", str(state_dir))

    config = BindingConfig.load()

    assert config.source_path == state_dir / "keybindings.json"
    assert config.source_path.is_file()


def test_group_state_defaults_to_user_state_paths(tmp_path, monkeypatch):
    state_dir = tmp_path / "state"
    monkeypatch.setenv("EDMC_OVERLAY_STATE_DIR", str(state_dir))

    service = GroupStateService(root=tmp_path)

    assert service._user_path == state_dir / "overlay_groupings.user.json"
    assert service._cache_path == state_dir / "overlay_group_cache.json"


def test_controller_pid_is_written_to_user_state(tmp_path, monkeypatch):
    from overlay_controller import overlay_controller as controller

    state_dir = tmp_path / "state"
    state_dir.mkdir()

    class FakeApp:
        def mainloop(self):
            return None

    monkeypatch.setattr(controller, "resolve_state_dir", lambda: state_dir)
    monkeypatch.setattr(controller, "OverlayConfigApp", FakeApp)
    monkeypatch.setattr(controller, "_install_exception_hooks", lambda _root: None)
    monkeypatch.setattr(controller, "_controller_debug", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(controller, "_log_startup_event", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(controller.atexit, "register", lambda _callback: None)

    controller.launch()

    assert (tmp_path / "state" / "overlay_controller.pid").is_file()
