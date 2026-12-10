"""Build the macOS universal app and Windows x64 launcher as one ZIP."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile

from windows_runtime import PYTHON_PATH, build_runtime

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "TourBox-Helper"
VERSION = (ROOT / "VERSION").read_text(encoding="ascii").strip()
SOURCE_FILES = (
    "app.py", "app_icons.py", "blender-console-defaults.json", "blender_view.py",
    "catalog.py", "console_install.py", "console_preset.py", "console_windows.py",
    "gallery-index.json", "handoff.py", "instance.py", "launcher_windows.py",
    "photoshop.py", "presets.py", "system_info.py",
)
WINDOWS_START = r"""@echo off
setlocal
set "APP_ROOT=%~dp0"
start "" "%APP_ROOT%Windows Runtime\pythonw.exe" -B "%APP_ROOT%TourBox Helper.app\Contents\Resources\app.py" --launcher
"""


def compile_launcher(architecture, scratch):
    output = scratch / f"launcher-{architecture}"
    subprocess.run([
        "/usr/bin/xcrun", "swiftc", "-O", "-parse-as-library", "-target", f"{architecture}-apple-macos11.0",
        str(ROOT / "macos/Launcher.swift"), str(ROOT / "macos/LibraryClient.swift"), "-o", str(output),
    ], check=True)
    return output


def build_mac_app(package, scratch):
    bundle = package / "TourBox Helper.app"
    contents = bundle / "Contents"
    resources = contents / "Resources"
    executable = contents / "MacOS" / "ProfileForTourBox"
    resources.mkdir(parents=True)
    executable.parent.mkdir()
    for name in SOURCE_FILES:
        shutil.copyfile(ROOT / name, resources / name)
    for folder in ("web", "vendor"):
        shutil.copytree(ROOT / folder, resources / folder,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))

    with ThreadPoolExecutor(max_workers=2) as compiler:
        binaries = list(compiler.map(lambda arch: compile_launcher(arch, scratch), ("arm64", "x86_64")))
    subprocess.run(["/usr/bin/lipo", "-create", *map(str, binaries), "-output", str(executable)], check=True)
    executable.chmod(0o755)
    major, minor, patch = (int(value) for value in VERSION.split("."))
    metadata = {
        "CFBundleName": "TourBox Helper", "CFBundleDisplayName": "TourBox Helper",
        "CFBundleExecutable": executable.name, "CFBundleIdentifier": "local.profile-for-tourbox.prototype",
        "CFBundlePackageType": "APPL", "CFBundleShortVersionString": VERSION,
        "CFBundleVersion": str(major * 10000 + minor * 100 + patch),
        "CFBundleLocalizations": ["de", "en", "fr", "es", "it", "pt"],
        "LSMinimumSystemVersion": "11.0", "LSUIElement": True, "NSHighResolutionCapable": True,
    }
    (contents / "Info.plist").write_bytes(plistlib.dumps(metadata))
    subprocess.run(["/usr/bin/codesign", "--force", "--sign", "-", str(bundle)], check=True)
    subprocess.run(["/usr/bin/codesign", "--verify", "--strict", str(bundle)], check=True)


def build_archive(output, windows_runtime):
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tourbox-build-", dir=output) as directory:
        scratch = Path(directory)
        package = scratch / PACKAGE
        build_mac_app(package, scratch)
        runtime = package / "Windows Runtime"
        if windows_runtime:
            if not all((windows_runtime / file).is_file()
                       for file in ("pythonw.exe", "python313.zip", "site-packages/webview/__init__.py")):
                raise ValueError("The supplied directory is missing the Windows x64 runtime or WebView2 launcher.")
            shutil.copytree(windows_runtime, runtime, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            (runtime / "python313._pth").write_text(PYTHON_PATH, encoding="ascii")
        else:
            build_runtime(runtime)
        (package / "Start Windows.cmd").write_bytes(WINDOWS_START.replace("\n", "\r\n").encode("ascii"))
        shutil.copyfile(ROOT / "START.md", package / "START.md")
        archive = scratch / f"{PACKAGE}.zip"
        subprocess.run(["/usr/bin/ditto", "-c", "-k", "--norsrc", "--keepParent", str(package), str(archive)], check=True)
        subprocess.run(["/usr/bin/unzip", "-tq", str(archive)], check=True)
        destination = output / archive.name
        archive.replace(destination)
        return destination


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    parser.add_argument("--windows-runtime", type=Path, help="Reuse an existing packaged Windows runtime.")
    args = parser.parse_args()
    if sys.platform != "darwin":
        parser.error("Build this universal bundle on macOS with the Swift command-line tools.")
    print(build_archive(args.out.resolve(), args.windows_runtime))


if __name__ == "__main__":
    main()
