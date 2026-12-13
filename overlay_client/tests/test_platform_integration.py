import logging

from overlay_client import platform_integration


def test_labwc_initialises_layer_shell(monkeypatch):
    integration = object.__new__(platform_integration._WaylandIntegration)
    integration._widget = object()
    integration._logger = logging.getLogger(__name__)
    integration._context = platform_integration.PlatformContext(compositor="labwc")
    integration._window = None
    integration._layer_shell = None
    initialized = []
    monkeypatch.setattr(integration, "_initialise_layer_shell", initialized.append)
    window = object()

    integration.prepare_window(window)

    assert initialized == [window]
