from __future__ import annotations

import logging
import os
import tempfile
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional


def _prepare_writable_directory(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path):
        pass


def resolve_logs_dir(base_path: Path, log_dir_name: str = "EDMCModernOverlay") -> Path:
    """
    Resolve the directory to store overlay logs.

    Strategy:
    - Use EDMC_OVERLAY_LOG_DIR if set.
    - Prefer XDG state/cache locations.
    - Fall back to an EDMC-style `EDMarketConnector/logs/<log_dir_name>` ancestor.
    - Final fallback: tempdir/<log_dir_name>.
    The plugin/install directory is intentionally avoided so we don't write logs into the plug-in tree.
    """
    current = base_path.resolve()
    parents = current.parents
    candidates = []

    env_override = os.environ.get("EDMC_OVERLAY_LOG_DIR")
    if env_override:
        try:
            candidates.append(Path(env_override).expanduser())
        except Exception:
            pass

    home = Path.home()
    state_default = home / ".local" / "state"
    cache_default = home / ".cache"
    state_home = Path(os.environ.get("XDG_STATE_HOME", state_default)).expanduser()
    cache_home = Path(os.environ.get("XDG_CACHE_HOME", cache_default)).expanduser()
    if not state_home.is_absolute():
        state_home = state_default
    if not cache_home.is_absolute():
        cache_home = cache_default
    candidates.append(state_home / "EDMarketConnector" / "logs")
    candidates.append(cache_home / "EDMarketConnector" / "logs")

    edmc_root = next((p for p in parents if p.name == "EDMarketConnector"), None)
    if edmc_root is not None:
        candidates.append(edmc_root / "logs")

    for base in candidates:
        try:
            target = base / log_dir_name
            _prepare_writable_directory(target)
            return target
        except Exception:
            continue

    temp_fallback = Path(tempfile.gettempdir()) / "EDMCModernOverlay" / log_dir_name
    temp_fallback.mkdir(parents=True, exist_ok=True)
    return temp_fallback


def resolve_state_dir(state_dir_name: str = "EDMCModernOverlay") -> Path:
    """Resolve a writable per-user directory for overlay runtime state."""
    candidates = []
    env_override = os.environ.get("EDMC_OVERLAY_STATE_DIR")
    if env_override:
        override_path = Path(env_override).expanduser()
        if override_path.is_absolute():
            candidates.append(override_path)

    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data).expanduser() / "EDMarketConnector" / state_dir_name)

    home = Path.home()
    state_default = home / ".local" / "state"
    state_home = Path(os.environ.get("XDG_STATE_HOME", state_default)).expanduser()
    if not state_home.is_absolute():
        state_home = state_default
    candidates.append(state_home / "EDMarketConnector" / state_dir_name)

    cache_default = home / ".cache"
    cache_home = Path(os.environ.get("XDG_CACHE_HOME", cache_default)).expanduser()
    if not cache_home.is_absolute():
        cache_home = cache_default
    candidates.append(cache_home / "EDMarketConnector" / state_dir_name)

    for candidate in candidates:
        try:
            _prepare_writable_directory(candidate)
            return candidate
        except OSError:
            continue

    temp_fallback = Path(tempfile.gettempdir()) / "EDMarketConnector" / state_dir_name
    temp_fallback.mkdir(parents=True, exist_ok=True)
    return temp_fallback


def build_rotating_file_handler(
    log_dir: Path,
    filename: str,
    *,
    retention: int = 5,
    max_bytes: int = 512 * 1024,
    formatter: Optional[logging.Formatter] = None,
) -> logging.Handler:
    """Construct a rotating file handler with sane defaults."""
    retention = max(1, retention)
    backup_count = max(0, retention - 1)
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / filename
    handler = RotatingFileHandler(
        log_path,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    if formatter is not None:
        handler.setFormatter(formatter)
    return handler


def resolve_log_level(debug_enabled: bool) -> int:
    """Return a log level consistent with overlay_client debug behavior."""
    return logging.DEBUG if debug_enabled else logging.INFO
