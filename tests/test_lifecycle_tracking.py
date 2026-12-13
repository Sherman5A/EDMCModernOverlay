from __future__ import annotations

import json

import load


class _DummyTimer:
    def __init__(self):
        self.cancelled = False

    def cancel(self) -> None:
        self.cancelled = True


class _DummyThread:
    def __init__(self, name: str):
        self.name = name
        self._alive = True

    def is_alive(self) -> bool:
        return self._alive

    def join(self, timeout: float | None = None) -> None:
        self._alive = False


class _DummyHandle:
    def stop(self) -> bool:
        return True


class _DummyBroadcaster:
    def __init__(self, *args, **kwargs):
        self.port = 1234
        self.started = False

    def start(self) -> bool:
        self.started = True
        return True

    def stop(self) -> None:
        self.started = False

    def publish(self, payload) -> None:  # pragma: no cover - stub
        return


class _FakePrefs:
    def __init__(self, plugin_dir):
        self.plugin_dir = plugin_dir
        self.overlay_opacity = 0.5
        self.show_connection_status = False
        self.debug_overlay_corner = "NW"
        self.status_message_gutter = 0
        self.client_log_retention = load.DEFAULT_CLIENT_LOG_RETENTION
        self.gridlines_enabled = False
        self.gridline_spacing = 120
        self.force_render = False
        self.force_xwayland = False
        self.show_debug_overlay = False
        self.min_font_point = 6.0
        self.max_font_point = 24.0
        self.title_bar_enabled = False
        self.title_bar_height = 0
        self.cycle_payload_ids = False
        self.copy_payload_id_on_cycle = False
        self.scale_mode = "fit"
        self.nudge_overflow_payloads = False
        self.payload_nudge_gutter = 30
        self.payload_log_delay_seconds = 0.0
        self.log_payloads = False
        self.controller_launch_command = "!ovr"

    def status_bottom_margin(self) -> int:
        return 0

    def save(self) -> None:
        return


def _make_runtime(monkeypatch, tmp_path):
    # NOP out external side effects and wire dummy resources.
    monkeypatch.setattr(load, "WebSocketBroadcaster", _DummyBroadcaster)
    monkeypatch.setattr(load, "OverlayWatchdog", _DummyHandle)
    monkeypatch.setattr(load, "LegacyOverlayTCPServer", _DummyHandle)
    monkeypatch.setattr(load, "register_grouping_store", lambda *args, **kwargs: None)
    monkeypatch.setattr(load, "unregister_grouping_store", lambda *args, **kwargs: None)
    monkeypatch.setattr(load, "register_publisher", lambda *args, **kwargs: None)
    monkeypatch.setattr(load, "unregister_publisher", lambda *args, **kwargs: None)
    monkeypatch.setattr(load._PluginRuntime, "_configure_payload_logger", lambda self: None)
    monkeypatch.setattr(load._PluginRuntime, "_load_payload_debug_config", lambda self, force=False: None)
    monkeypatch.setattr(load._PluginRuntime, "_load_dev_settings", lambda self, force=False: None)
    monkeypatch.setattr(load._PluginRuntime, "_enforce_force_xwayland", lambda self, **kwargs: False)
    monkeypatch.setattr(load._PluginRuntime, "_publish_payload", lambda self, payload: None)
    monkeypatch.setattr(load._PluginRuntime, "_maybe_emit_version_update_notice", lambda self: None)
    monkeypatch.setattr(load._PluginRuntime, "_platform_context_payload", lambda self: {})
    monkeypatch.setattr(load._PluginRuntime, "_legacy_overlay_active", lambda self: False)

    def _fake_start_watchdog(self) -> bool:
        self.watchdog = _DummyHandle()
        self._track_handle(self.watchdog)
        return True

    def _fake_start_legacy_tcp_server(self) -> None:
        server = _DummyHandle()
        self._legacy_tcp_server = server
        self._track_handle(server)

    def _fake_start_force_monitor(self) -> None:
        thread = _DummyThread("ModernOverlayForceMonitor")
        self._force_monitor_thread = thread
        self._track_thread(thread)

    def _fake_start_version_check(self) -> None:
        thread = _DummyThread("ModernOverlayVersionCheck")
        self._version_check_thread = thread
        self._track_thread(thread)

    def _fake_start_prefs_worker(self) -> None:
        thread = _DummyThread("ModernOverlayPrefs")
        self._prefs_worker = thread
        self._track_thread(thread)

    def _fake_schedule_config(self, count: int = 1, interval: float = 0.1) -> None:
        timers = [_DummyTimer() for _ in range(max(0, count))]
        with self._config_timer_lock:
            self._config_timers.update(timers)

    monkeypatch.setattr(load._PluginRuntime, "_start_watchdog", _fake_start_watchdog)
    monkeypatch.setattr(load._PluginRuntime, "_start_legacy_tcp_server", _fake_start_legacy_tcp_server)
    monkeypatch.setattr(load._PluginRuntime, "_start_force_render_monitor_if_needed", _fake_start_force_monitor)
    monkeypatch.setattr(load._PluginRuntime, "_start_version_status_check", _fake_start_version_check)
    monkeypatch.setattr(load._PluginRuntime, "_start_prefs_worker", _fake_start_prefs_worker)
    monkeypatch.setattr(load._PluginRuntime, "_schedule_config_rebroadcasts", _fake_schedule_config)

    prefs = _FakePrefs(tmp_path)
    runtime = load._PluginRuntime(str(tmp_path), prefs)
    return runtime


def test_start_stop_drains_tracked_resources(monkeypatch, tmp_path):
    runtime = _make_runtime(monkeypatch, tmp_path)

    runtime.start()
    runtime.stop()

    assert not runtime._tracked_threads
    assert not runtime._tracked_handles
    assert not runtime._config_timers
    assert not runtime._version_notice_timers


def test_port_file_is_written_to_user_state_directory(monkeypatch, tmp_path):
    state_home = tmp_path / "xdg-state"
    monkeypatch.setenv("XDG_STATE_HOME", str(state_home))
    monkeypatch.delenv("EDMC_OVERLAY_STATE_DIR", raising=False)
    monkeypatch.delenv("EDMC_OVERLAY_PORT_FILE", raising=False)
    plugin_dir = tmp_path / "readonly-plugin"
    plugin_dir.mkdir()
    legacy_groupings = plugin_dir / "overlay_groupings.user.json"
    legacy_groupings.write_text('{"legacy": true}', encoding="utf-8")
    legacy_debug = plugin_dir / "debug.json"
    legacy_debug.write_text('{"legacy_debug": true}', encoding="utf-8")
    legacy_dev_settings = plugin_dir / "dev_settings.json"
    legacy_dev_settings.write_text('{"legacy_dev": true}', encoding="utf-8")
    runtime = _make_runtime(monkeypatch, plugin_dir)
    runtime._preferences.dev_mode = False

    runtime._write_port_file()
    overlay_env = runtime._build_overlay_environment()

    port_file = state_home / "EDMarketConnector" / "EDMCModernOverlay" / "port.json"
    assert json.loads(port_file.read_text(encoding="utf-8"))["port"] == runtime.broadcaster.port
    assert overlay_env["EDMC_OVERLAY_STATE_DIR"] == str(port_file.parent)
    assert overlay_env["EDMC_OVERLAY_PORT_FILE"] == str(port_file)
    assert overlay_env["MODERN_OVERLAY_USER_GROUPINGS_PATH"] == str(
        port_file.parent / "overlay_groupings.user.json"
    )
    assert runtime._groupings_user_path == port_file.parent / "overlay_groupings.user.json"
    assert json.loads(runtime._groupings_user_path.read_text(encoding="utf-8"))["legacy"] is True
    assert runtime._payload_filter_path == port_file.parent / "debug.json"
    assert runtime._payload_filter_path.read_text(encoding="utf-8") == legacy_debug.read_text(encoding="utf-8")
    assert runtime._dev_settings_path == port_file.parent / "dev_settings.json"
    assert runtime._dev_settings_path.read_text(encoding="utf-8") == legacy_dev_settings.read_text(encoding="utf-8")
    assert runtime._resolve_payload_logs_dir() == (
        state_home / "EDMarketConnector" / "logs" / "EDMCModernOverlay"
    )
    assert runtime._controller_pid_path == port_file.parent / "overlay_controller.pid"
    assert not (plugin_dir / "port.json").exists()


def test_labwc_session_is_detected_as_labwc(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "labwc:wlroots")
    runtime = _make_runtime(monkeypatch, tmp_path)

    assert runtime._detect_wayland_compositor() == "labwc"


def test_force_xwayland_overrides_inherited_qt_platform(monkeypatch, tmp_path):
    runtime = _make_runtime(monkeypatch, tmp_path)
    runtime._preferences.force_xwayland = True
    runtime._preferences.dev_mode = False
    monkeypatch.setenv("XDG_SESSION_TYPE", "wayland")
    monkeypatch.setenv("XDG_CURRENT_DESKTOP", "labwc:wlroots")
    monkeypatch.setenv("QT_QPA_PLATFORM", "wayland")

    overlay_env = runtime._build_overlay_environment()

    assert overlay_env["EDMC_OVERLAY_COMPOSITOR"] == "labwc"
    assert overlay_env["EDMC_OVERLAY_FORCE_XWAYLAND"] == "1"
    assert overlay_env["QT_QPA_PLATFORM"] == "xcb"


def test_overlay_python_uses_system_python_not_plugin_venv(monkeypatch, tmp_path):
    runtime = _make_runtime(monkeypatch, tmp_path)
    monkeypatch.setattr(load.sys, "platform", "linux")
    monkeypatch.setattr(load.shutil, "which", lambda name: "/usr/bin/python3" if name == "python3" else None)

    assert runtime._locate_overlay_python() == ["/usr/bin/python3"]


def test_overlay_python_discovers_package_wrapper(monkeypatch, tmp_path):
    output = tmp_path / "guix-output"
    plugin_dir = output / "share" / "edmarketconnector" / "plugins" / "EDMCModernOverlay"
    plugin_dir.mkdir(parents=True)
    wrapper = output / "bin" / "edmc-modern-overlay-python"
    wrapper.parent.mkdir()
    wrapper.write_text("#!/bin/sh\nexec python3 \"$@\"\n", encoding="utf-8")
    wrapper.chmod(0o755)
    runtime = _make_runtime(monkeypatch, plugin_dir)
    monkeypatch.setattr(load.sys, "platform", "linux")
    monkeypatch.setattr(load.shutil, "which", lambda name: "/usr/bin/python3" if name == "python3" else None)

    assert runtime._locate_overlay_python() == [str(wrapper)]


def test_overlay_python_uses_installer_selected_interpreter_on_windows(monkeypatch, tmp_path):
    state_dir = tmp_path / "state"
    monkeypatch.setenv("EDMC_OVERLAY_STATE_DIR", str(state_dir))
    runtime = _make_runtime(monkeypatch, tmp_path)
    selected_python = tmp_path / "system-python.exe"
    selected_python.write_text("", encoding="utf-8")
    (state_dir / "overlay_python.txt").write_text(str(selected_python), encoding="utf-8-sig")
    monkeypatch.setattr(load.sys, "platform", "win32")

    assert runtime._locate_overlay_python() == [str(selected_python)]


def test_send_test_overlay_emits_asset_payloads(monkeypatch, tmp_path):
    runtime = _make_runtime(monkeypatch, tmp_path)
    runtime._running = True
    asset_path = runtime.plugin_dir / "assets" / "ed-logo-test.log"
    asset_path.parent.mkdir(parents=True)
    asset_path.write_text(
        "\n".join(
            (
                '{"type":"message","id":"logo-label","text":"EDMC Modern Overlay","x":20,"y":30}',
                '{"type":"shape","shape":"vect","id":"logo-mark","vector":[{"x":1,"y":2},{"x":3,"y":4}]}',
            )
        ),
        encoding="utf-8",
    )
    sent = []

    class _FakeOverlay:
        def send_message(self, *args, **kwargs):
            sent.append(("message", args, kwargs))

        def send_raw(self, payload):
            sent.append(("raw", payload))

    overlay = _FakeOverlay()
    monkeypatch.setattr(runtime, "_legacy_overlay", lambda: overlay)

    runtime.send_test_overlay()

    assert len(sent) == 3
    assert sent[0][0] == "message"
    assert sent[1] == ("raw", {
        "id": "logo-mark",
        "shape": "vect",
        "color": "white",
        "ttl": load.TEST_OVERLAY_TTL_SECONDS,
        "vector": [{"x": 1, "y": 2}, {"x": 3, "y": 4}],
    })
    assert sent[2][0] == "message"


def test_repeated_start_stop_is_idempotent(monkeypatch, tmp_path):
    runtime = _make_runtime(monkeypatch, tmp_path)

    runtime.start()
    runtime.stop()
    runtime.start()
    runtime.stop()

    assert not runtime._tracked_threads
    assert not runtime._tracked_handles
    assert not runtime._config_timers
    assert not runtime._version_notice_timers


def test_stop_without_start_is_safe(monkeypatch, tmp_path):
    runtime = _make_runtime(monkeypatch, tmp_path)

    runtime.stop()

    assert runtime._prefs_worker is None
    assert not runtime._tracked_threads
    # Broadcaster is created during __init__; when not started, handles remain limited to it.
    assert runtime._tracked_handles == [runtime.broadcaster]


def test_hotkeys_manager_start_stop_are_lightweight_tie_ins(monkeypatch, tmp_path):
    class _DummyHotkeysManager:
        def __init__(self, **kwargs):
            self.start_calls = 0
            self.stop_calls = 0

        def start(self):
            self.start_calls += 1
            return True

        def stop(self):
            self.stop_calls += 1

    monkeypatch.setattr(load, "HotkeysManager", _DummyHotkeysManager)
    runtime = _make_runtime(monkeypatch, tmp_path)

    assert isinstance(runtime._hotkeys, _DummyHotkeysManager)
    runtime.start()
    runtime.stop()

    assert runtime._hotkeys.start_calls == 1
    assert runtime._hotkeys.stop_calls == 1
