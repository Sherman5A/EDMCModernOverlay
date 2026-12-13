# Troubleshooting Modern Overlay

Use these steps to gather diagnostics when the overlay misbehaves. EDMC’s own DEBUG log level now drives every Modern Overlay logger (plugin, client, controller, payload mirror) so a single toggle unlocks full verbosity. Dev mode remains the gate for risky UI helpers, but it now forces the same DEBUG behaviour even if EDMC stays at INFO/WARN.

## Enable overlay dev mode (optional)
- Run the overlay in DEV mode by updating `version.py` and making sure `__version__` ends with `-dev` (e.g., `0.7.4-dev`), or export `MODERN_OVERLAY_DEV_MODE=1` before launching EDMC. Set `MODERN_OVERLAY_DEV_MODE=0` to force release behaviour.
- Verify startup: the EDMC log will include `Running Modern Overlay dev build (...)`.
- Dev mode now forces every Modern Overlay logger (plugin, overlay client, overlay controller, payload mirror) to DEBUG even if EDMC stays at INFO/WARN, and stdout/stderr capture follows suit whenever `capture_client_stderrout` is true. Use this to debug locally without touching EDMC’s setting.
- Dev mode still unlocks `debug.json` visual helpers (tracing, payload mirroring, repaint logging, group outlines, title-bar tweaks, etc.), so keep it disabled for normal gameplay builds.

## Set EDMC log level to DEBUG
- In EDMC, set the application log level to DEBUG (UI option if available in your build), then restart EDMC. This sets `loglevel=DEBUG` in EDMC’s config.
- DEBUG automatically raises the plugin, overlay client, and overlay controller loggers to DEBUG and creates `debug.json` on first run so payload mirroring/capture toggles are available even in release builds.
- When `capture_client_stderrout` is true, DEBUG mode (or the dev override) pipes overlay stdout/stderr back to EDMC so controller launch failures and PyQt stack traces appear in a single log.

## Configure diagnostics from the preferences panel
- Open EDMC’s settings and select the Modern Overlay tab. When DEBUG logging (or dev mode) is active a new **Diagnostics** group appears.
- Use the **Capture overlay stdout/stderr** checkbox to mirror the client/controller output back into the EDMC log without editing `debug.json`.
- Enable the **Override overlay log retention** switch to clamp the rotating client logs (1–20 files), or clear it to fall back to the normal preference.
- Enter a comma-separated list of plugin IDs in the exclusion field to keep noisy payload sources out of `overlay-payloads.log`.
- Gridlines, grid spacing, and payload ID cycling are now regular user controls instead of dev-only toggles, so release builds can use them while troubleshooting layout problems.
- Per-monitor clamp overrides: when physical clamp is enabled, you can set `DisplayPort-2=1.0, HDMI-0=1.25` in the per-monitor field to force a scale on specific screens. Screen names match the ones printed in the overlay client log (`Geometry normalisation: screen='...'`). Leave blank to clear overrides.

## Where to find logs
- EDMC log (core):  
  - Windows: `%LOCALAPPDATA%\\EDMarketConnector\\EDMarketConnector.log`   
  - Linux: `~/.local/share/EDMarketConnector/EDMarketConnector.log`
  - Flatpak: `~/.var/app/io.edcd.EDMarketConnector/data/EDMarketConnector/EDMarketConnector.log`
- Overlay logs (client): `$XDG_STATE_HOME/EDMarketConnector/logs/EDMCModernOverlay/overlay_client.log` (defaults to `~/.local/state/EDMarketConnector/logs/EDMCModernOverlay/overlay_client.log`; `XDG_CACHE_HOME` is used if the state directory is unavailable). Set `EDMC_OVERLAY_LOG_DIR` to override the location. The plugin directory is not used as a log destination. Payload mirroring writes `overlay-payloads.log` beside the client log.
- Runtime state, including the broadcaster `port.json`, controller PID file, user groupings, group cache, `overlay_settings.json`, `debug.json`, `dev_settings.json`, `keybindings.json`, and Windows `overlay_python.txt`, is stored in a per-user directory outside the plugin installation. On Linux/macOS this defaults to `$XDG_STATE_HOME/EDMarketConnector/EDMCModernOverlay` (usually `~/.local/state/EDMarketConnector/EDMCModernOverlay`); on Windows it prefers `%LOCALAPPDATA%\\EDMarketConnector\\EDMCModernOverlay`. If unavailable, XDG cache and then a temporary directory are tried. Set `EDMC_OVERLAY_STATE_DIR` to override this location. Existing settings/debug files in the plugin directory are read or migrated as a fallback; the plugin installation is never used as a write destination.
- Overlay Controller log: `overlay_controller.log` in the same log directory. The controller writes a startup banner every time `!ovr` launches it and captures any uncaught exceptions or stack traces before it exits. Set EDMC to DEBUG (or use dev mode) so geometry/routing DEBUG logs are flushed to the file even before Tk initialises.
- Modern Overlay auto-creates `debug.json` in the per-user runtime state directory whenever EDMC logging is DEBUG (or dev mode is active), so users don’t need to craft it manually before capturing payloads. Developer-only overlay helpers (tracing, outlines, vertex markers) live in `dev_settings.json` in the same directory and are created/read only when dev mode is enabled so normal troubleshooting stays focused on capture/logging knobs.

## Windows: Python auto-install (installer)
- The Windows `.exe` installer can download and install Python automatically if no Python 3.10+ is found.
- If Python is detected on `PATH`, it will be reused; otherwise the installer checks the default per-user install path.
- To force a fresh Python install, run the installer with `/ForcePythonInstall` (you will still be prompted to confirm the download).
- If the download or install fails, install Python manually from https://www.python.org/downloads/windows/ and re-run the installer.

## Manual config reference

Most users never need to edit JSON by hand because the Diagnostics section writes these values for you, but support workflows sometimes require double-checking what is on disk. `debug.json` is the troubleshooting store; only edit it when you want to seed capture/log-retention defaults before EDMC launches:

```json
{
  "capture_client_stderrout": true,
  "overlay_logs_to_keep": 5,
  "payload_logging": {
    "overlay_payload_log_enabled": true,
    "exclude_plugins": []
  }
}
```

`dev_settings.json` is only honoured in dev mode and holds purely developer-facing toggles:

```json
{
  "tracing": {
    "enabled": false,
    "payload_ids": []
  },
  "overlay_outline": true,
  "group_bounds_outline": true,
  "payload_vertex_markers": false,
  "repaint_debounce_enabled": true,
  "log_repaint_debounce": false
}
```

If you do edit these files manually, restart EDMC afterwards so the plugin reloads them, and make sure EDMC log level is still set to DEBUG so diagnostics remain active.
