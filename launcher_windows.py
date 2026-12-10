"""Host the shared launcher UI in one Windows application window."""
from __future__ import annotations

import ctypes


def run_launcher(url):
    try:
        import webview
    except ImportError:
        ctypes.windll.user32.MessageBoxW(
            None, "Installiere pywebview mit py -3 -m pip install pywebview.",
            "TourBox Helper", 0x10,
        )
        return

    try:
        from webview.guilib import initialize

        gui = initialize("edgechromium")
        if gui.renderer != "edgechromium":
            raise RuntimeError("Microsoft Edge WebView2 Runtime wird benötigt.")
        webview.settings["ALLOW_DOWNLOADS"] = True
        webview.create_window("TourBox Helper", url, width=1080, height=730, min_size=(690, 480))
        webview.start(gui="edgechromium")
    except Exception as error:
        ctypes.windll.user32.MessageBoxW(None, str(error), "TourBox Helper", 0x10)
