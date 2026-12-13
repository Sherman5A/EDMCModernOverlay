from types import SimpleNamespace

import overlay_controller.overlay_controller as oc


def test_emit_startup_override_reload_schedules_emit_signal() -> None:
    calls: list[tuple[int, object]] = []

    fake = SimpleNamespace(
        after=lambda delay, callback: calls.append((delay, callback)),
        _emit_override_reload_signal=lambda: None,
    )

    oc.OverlayConfigApp._emit_startup_override_reload(fake)

    assert len(calls) == 1
    assert calls[0][0] == 0
    assert calls[0][1] is fake._emit_override_reload_signal


def test_emit_startup_override_reload_calls_bound_signal_method() -> None:
    calls: list[object] = []
    sent: list[dict[str, object]] = []
    app = object.__new__(oc.OverlayConfigApp)
    app.after = lambda _delay, callback: calls.append(callback)
    app._edit_controller = None
    app._last_override_reload_ts = 0.0
    app._user_overrides_nonce = ""
    app._plugin_bridge = None
    app._send_plugin_cli = lambda payload: sent.append(payload)

    oc.OverlayConfigApp._emit_startup_override_reload(app)
    callback = calls[0]
    assert callable(callback)
    callback()

    assert sent[0]["cli"] == "controller_override_reload"
