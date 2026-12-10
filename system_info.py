from __future__ import annotations

import ctypes as C
import os
import platform
import plistlib
import re
import shutil
import subprocess
import unicodedata
from pathlib import Path

OS = {"Darwin": "macOS", "Windows": "Windows"}.get(platform.system(), platform.system())
LAYOUT_NAMES = {"de": "Deutsch · QWERTZ", "us": "US · QWERTY", "fr": "Französisch · AZERTY",
                "jp": "Japanisch · JIS", "unknown": "Unbekannt"}


def mac_input_source():
    carbon = C.CDLL("/System/Library/Frameworks/Carbon.framework/Carbon")
    core = C.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
    carbon.TISCopyCurrentKeyboardInputSource.restype = C.c_void_p
    carbon.TISGetInputSourceProperty.argtypes = [C.c_void_p, C.c_void_p]
    carbon.TISGetInputSourceProperty.restype = C.c_void_p
    core.CFStringGetCString.argtypes = [C.c_void_p, C.c_void_p, C.c_long, C.c_uint32]
    core.CFStringGetCString.restype = C.c_bool
    core.CFRelease.argtypes = [C.c_void_p]
    handle = carbon.TISCopyCurrentKeyboardInputSource()
    if not handle:
        return ""
    try:
        prop = C.c_void_p.in_dll(carbon, "kTISPropertyInputSourceID")
        value = carbon.TISGetInputSourceProperty(handle, prop)
        buffer = C.create_string_buffer(512)
        if value and core.CFStringGetCString(value, buffer, len(buffer), 0x08000100):
            return buffer.value.decode("utf-8")
        return ""
    finally:
        core.CFRelease(handle)


def windows_input_source():
    from ctypes import wintypes

    user = C.WinDLL("user32")
    user.GetForegroundWindow.restype = wintypes.HWND
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, C.c_void_p]
    user.GetWindowThreadProcessId.restype = wintypes.DWORD
    user.GetKeyboardLayout.argtypes = [wintypes.DWORD]
    user.GetKeyboardLayout.restype = C.c_void_p
    thread = user.GetWindowThreadProcessId(user.GetForegroundWindow(), None)
    handle = user.GetKeyboardLayout(thread) or 0
    return f"{handle & 0xFFFFFFFF:08X}"


def layout(override="auto"):
    input_id = ""
    detected = "unknown"
    try:
        if OS == "macOS":
            input_id = mac_input_source()
            suffix = input_id.rsplit(".", 1)[-1].lower().replace("-", "")
            detected = {"german": "de", "germanstandard": "de",
                        "abcqwertz": "de", "abc": "us", "us": "us", "usinternationalpc": "us",
                        "french": "fr", "frenchpc": "fr", "frenchnumerical": "fr",
                        "japanese": "jp"}.get(suffix, "unknown")
        elif OS == "Windows":
            input_id = windows_input_source()
            detected = {"04070407": "de", "00000407": "de", "04090409": "us",
                        "00000409": "us", "040C040C": "fr", "0000040C": "fr",
                        "04110411": "jp", "00000411": "jp"}.get(input_id, "unknown")
    except (OSError, ValueError, AttributeError):
        pass
    effective = override if override in LAYOUT_NAMES and override != "unknown" else detected
    return {"detected": detected, "effective": effective, "label": LAYOUT_NAMES[effective],
            "id": input_id, "manual": override != "auto"}


def app_key(name):
    value = unicodedata.normalize("NFKC", name).strip().casefold()
    value = re.sub(r"^adobe\s+", "", value)
    value = re.sub(r"(?:\s+(?:20\d\d|\d+\.\d+(?:\.\d+)*|\(64-bit\)))+$", "", value)
    value = "".join(character for character in value if character.isalnum())
    return {
        "googlechrome": "chrome", "mozillafirefox": "firefox",
        "davinciresolvestudio": "davinciresolve", "剪映": "capcut",
        "autodeskfusion": "fusion360", "autodeskfusion360": "fusion360",
        "obs": "obsstudio",
    }.get(value, value)


def program_roots():
    if OS == "macOS":
        return [Path("/Applications"), Path.home() / "Applications"]
    roots = [Path(os.environ[key]) for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")
             if os.environ.get(key)]
    return roots + [p / sub for p in roots for sub in ("Adobe", "Blackmagic Design", "Blender Foundation", "Programs")]


def mac_app_records():
    roots = program_roots() + [Path("/System/Applications"), Path("/System/Cryptexes/App/System/Applications")]
    for base in roots:
        for directory, folders, _ in os.walk(base):
            entries = [name for name in folders if name.lower().endswith(".app")]
            if len(Path(directory).relative_to(base).parts) >= 2:
                folders[:] = []
            else:
                folders[:] = [name for name in folders if not name.startswith(".") and "." not in name]
            for entry in entries:
                bundle = Path(directory) / entry
                try:
                    info = plistlib.loads((bundle / "Contents" / "Info.plist").read_bytes())
                except (OSError, plistlib.InvalidFileException, ValueError):
                    continue
                titles = (info.get("CFBundleDisplayName"), bundle.stem, info.get("CFBundleName"))
                names = tuple(dict.fromkeys(title for title in titles if isinstance(title, str) and title.strip()))
                if names and info.get("CFBundlePackageType", "APPL") == "APPL":
                    yield bundle, info, names


def mac_bundles():
    return ((info, names) for _, info, names in mac_app_records())


def windows_icon_location(value):
    if not isinstance(value, str):
        return None
    path, comma, index = value.strip().rpartition(",")
    if not comma or not re.fullmatch(r"-?\d{1,10}", index.strip()):
        path, index = value, "0"
    path = Path(os.path.expandvars(path.strip().strip('"')))
    index = int(index)
    if path.is_absolute() and not str(path).startswith("\\\\") and -(2**31) <= index < 2**31:
        if path.suffix.casefold() in {".exe", ".ico", ".dll"} and path.is_file():
            return path, index
    return None


def windows_app_records():
    import winreg

    uninstall = r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    views = (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY)
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in views:
            try:
                with winreg.OpenKey(hive, uninstall, access=winreg.KEY_READ | view) as root:
                    for index in range(winreg.QueryInfoKey(root)[0]):
                        try:
                            with winreg.OpenKey(root, winreg.EnumKey(root, index)) as entry:
                                name = winreg.QueryValueEx(entry, "DisplayName")[0]
                                try:
                                    hidden = winreg.QueryValueEx(entry, "SystemComponent")[0]
                                except FileNotFoundError:
                                    hidden = False
                                if isinstance(name, str) and name.strip() and not hidden:
                                    try:
                                        icon = windows_icon_location(winreg.QueryValueEx(entry, "DisplayIcon")[0])
                                    except OSError:
                                        icon = None
                                    yield (name,), icon
                        except OSError:
                            continue
            except OSError:
                continue
    for base in program_roots():
        for directory in base.glob("*"):
            executable = directory / (directory.name + ".exe")
            if executable.is_file():
                yield (directory.name,), (executable, 0)
    blender = blender_binary()
    if blender:
        yield ("Blender",), (blender, 0)

    start_menu = shutil.which("powershell.exe")
    if start_menu:
        import json

        script = "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; Get-StartApps | Select-Object -ExpandProperty Name | ConvertTo-Json -Compress"
        try:
            response = subprocess.run([start_menu, "-NoProfile", "-NonInteractive", "-Command", script],
                                      capture_output=True, encoding="utf-8-sig", timeout=5,
                                      creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            names = json.loads(response.stdout)
        except (OSError, ValueError, subprocess.SubprocessError):
            names = []
        if isinstance(names, str):
            names = [names]
        for name in names or ():
            if isinstance(name, str) and name.strip():
                yield (name,), None


def installed_apps(catalog_names=()):
    known = {app_key(name): name for name in catalog_names}
    known["capcut"] = "CapCut"
    inventory = ((names, (bundle, 0)) for bundle, _, names in mac_app_records()) if OS == "macOS" else (
        windows_app_records() if OS == "Windows" else ())
    result = {}
    icons = {}
    for names, icon in inventory:
        name = next((known[app_key(alias)] for alias in names if app_key(alias) in known), names[0])
        name = result.setdefault(app_key(name), name)
        if icon:
            icons.setdefault(name, icon)
    return sorted(result.values(), key=str.casefold), icons


def blender_binary():
    command = shutil.which("blender")
    if command:
        return Path(command)
    patterns = ("Blender.app/Contents/MacOS/Blender", "Blender*/Blender.app/Contents/MacOS/Blender",
                "Blender*/blender.exe", "Blender/blender.exe", "blender.exe")
    candidates = {path for root in program_roots() for pattern in patterns for path in root.glob(pattern)
                  if path.is_file()}
    return sorted(candidates, reverse=True)[0] if candidates else None


def app_versions():
    blender = blender_binary()
    if not blender:
        return {}
    try:
        result = subprocess.run([str(blender), "--version"], capture_output=True, text=True, timeout=8,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        first = result.stdout.splitlines()[0]
        return {"Blender": first.removeprefix("Blender ")}
    except (OSError, subprocess.SubprocessError, IndexError):
        return {}


def default_data_dir():
    if OS == "macOS":
        return Path.home() / "Library" / "Application Support" / "Profile for TourBox"
    if OS == "Windows":
        return Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "Profile for TourBox"
    return Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))) / "profile-for-tourbox"
