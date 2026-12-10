"""Start the release's bundled Windows runtime and verify the desktop service."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from zipfile import ZipFile


def wait_for_service(process, connection):
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline and process.poll() is None:
        if connection.is_file():
            url = connection.read_text(encoding="ascii").strip()
            if url.startswith("http://127.0.0.1:"):
                return url
        time.sleep(0.25)
    raise RuntimeError("The bundled runtime did not start the local launcher service.")


def test_archive(archive):
    with tempfile.TemporaryDirectory(prefix="tourbox-windows-test-") as directory:
        test = Path(directory)
        with ZipFile(archive) as bundled:
            bundled.extractall(test)
        package = test / "TourBox-Helper"
        python = package / "Windows Runtime/python.exe"
        resources = package / "TourBox Helper.app/Contents/Resources"
        state_dir = test / "test-library"
        state_dir.mkdir()
        (state_dir / "library.json").write_text(json.dumps({
            "preferences": {"layout": "auto", "model": "Elite", "auto": False},
            "subscriptions": {}, "profiles": {}, "sources": [],
            "gallerySources": [], "galleryChecked": time.time(),
        }), encoding="utf-8")

        # Running from an unrelated directory catches a missing path in the embedded Python config.
        icon_test = (
            "from pathlib import Path; import os, webview; from app_icons import windows_png; "
            "png = windows_png(Path(os.environ['WINDIR']) / 'explorer.exe', 0); "
            "assert png and png.startswith(bytes.fromhex('89504e470d0a1a0a'))"
        )
        subprocess.run([str(python), "-B", "-c", icon_test], cwd=test, timeout=30, check=True)
        print("Verified Windows webview import and icon extraction from Explorer.", flush=True)

        with (test / "service.log").open("w+b") as output:
            process = subprocess.Popen(
                [str(python), "-B", str(resources / "app.py"), "--data-dir", str(state_dir), "--no-browser"],
                cwd=test, stdout=output, stderr=subprocess.STDOUT,
            )
            try:
                base = wait_for_service(process, state_dir / "session.url")
                for path, expected in (("", b"TourBox Helper"), ("i18n.js", b"App-Sprache")):
                    with urlopen(base + path, timeout=10) as response:
                        assert expected in response.read(), path
                with urlopen(base + "api/state", timeout=10) as response:
                    snapshot = json.load(response)
                assert snapshot["os"] == "Windows"
                assert any(profile["id"] == "blender-starter" and profile["current"]
                           for profile in snapshot["profiles"])
                print("Verified startup, shared UI and starter profiles with the release's embedded Python.")
            except Exception:
                output.seek(0)
                print(output.read().decode("utf-8", errors="replace"), file=sys.stderr)
                raise
            finally:
                if process.poll() is None:
                    process.terminate()
                    process.wait(timeout=10)


if __name__ == "__main__":
    if sys.platform != "win32" or len(sys.argv) != 2:
        raise SystemExit("Run on Windows: python scripts/smoke_windows_package.py TourBox-Helper.zip")
    test_archive(Path(sys.argv[1]).resolve())
