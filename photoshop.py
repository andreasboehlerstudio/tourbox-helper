"""Official Photoshop templates and layout-dependent rotary bindings."""
from __future__ import annotations

import base64
import gzip
import io
from functools import lru_cache
from pathlib import PurePosixPath
from xml.etree.ElementTree import ParseError
from xml.etree import ElementTree as XML
from zipfile import ZipFile

from catalog import MAX_DOWNLOAD, MODELS
from console_preset import preset_xml
from handoff import console_target
from system_info import OS, program_roots
from tourbox_preset.codes import button_name
from tourbox_preset.table import ConfigTable

LANGUAGES = {"en": "Englisch", "de": "Deutsch", "fr": "Französisch", "ja": "Japanisch"}
FAMILY = {"standard": MODELS, "lite": ("Lite",)}
SOURCE_PAGE = "https://www.tourboxtech.com/en/news/how-to-create-presets-in-tourbox.html"
# The file format stores an English brush shortcut as a pair of five-byte key actions.
ENGLISH_BRUSH = {
    bytes.fromhex("000000005b000000005d"): (0, "Pinselgröße", ("Decrease Brush Size", "Increase Brush Size")),
    bytes.fromhex("020000005b020000005d"): (2, "Pinselhärte", ("Decrease Brush Hardness", "Increase Brush Hardness")),
}


def sources():
    return [
        {"id": f"console-photoshop-{language}-{family}", "app": "Photoshop",
         "provider": "console", "title": f"Offizielles Photoshop-Preset · {label}",
         "author": "TourBox", "systems": ("macOS", "Windows"), "models": models,
         "modelSource": "TourBox Console", "language": language, "family": family,
         "languages": [label], "layout": "unknown", "page": SOURCE_PAGE, "starter": True}
        for language, label in LANGUAGES.items() for family, models in FAMILY.items()
    ]


def archive_path():
    target = console_target()
    if target and OS == "macOS":
        return target / "Contents" / "Resources" / "LibTM.dec"
    if target and OS == "Windows":
        return target.with_name("LibTW.dec")
    return None


@lru_cache(maxsize=3)
def read_templates(archive, modified, size, platform):
    """Keep the original vendor files together with their platform and model provenance."""
    with ZipFile(archive) as bundle:
        result = {}
        for entry in bundle.infolist():
            path = PurePosixPath(entry.filename)
            for language in LANGUAGES:
                if path.name != f"ps_{platform}_{language}.tb" or entry.file_size > MAX_DOWNLOAD:
                    continue
                family = "lite" if "lite" in path.parts[:-1] else "standard"
                key = f"console-photoshop-{language}-{family}"
                if key in result:
                    raise ValueError("Die Console enthält mehrere gleichnamige Photoshop-Profile.")
                payload = bundle.read(entry)
                preset_xml(payload)
                label = "Lite" if family == "lite" else "Standard"
                result[key] = (f"Photoshop - TourBox - {LANGUAGES[language]} - {platform} - {label}.tb", payload)
        return result


def templates():
    archive = archive_path()
    if archive is None:
        return {}, None
    details = archive.stat()
    signature = (str(archive), details.st_mtime_ns, details.st_size)
    if OS == "macOS":
        import plistlib

        info = plistlib.loads((archive.parents[1] / "Info.plist").read_bytes())
        version = info.get("CFBundleShortVersionString")
    else:
        version = None
    files = read_templates(*signature, "MacOS" if OS == "macOS" else "Windows")
    return files, (signature, version)


def brush_drag(speed, *, vertical, platform):
    """Console builtin 498, with Adobe's platform-specific brush gesture."""
    mac = platform == "macOS"
    mouse_button = 1 if mac else 3  # left click on macOS, right click on Windows
    axis = 1 if vertical else 0
    flags = (mouse_button << 5) | (axis << 4) | 4
    strength = 0x32  # Console's defaults for step size and sensitivity
    # Console encodes macOS Control as bit 0 and Command as bit 3.
    modifiers = 0x05 if mac else 0x04
    return bytes([speed, 4, 0x01, 0xF2, 0, flags, strength, modifiers, 0, 0, 0, 0])


@lru_cache(maxsize=128)
def adapted_file(path, keyboard, platform):
    """Return a separate preset for verified English brush pairs on another keyboard."""
    if keyboard not in {"de", "fr", "jp"} or platform not in {"macOS", "Windows"}:
        return None, []
    try:
        payload = path.read_bytes()
        root = preset_xml(payload)
        name = root.find("presetName")
        if name is None or not name.text:
            return None, []
        encoded = root.find("configBytes")
        table = ConfigTable.from_bytes(base64.b64decode(encoded.text, validate=True))
    except (OSError, EOFError, ValueError, TypeError, AttributeError, ParseError):
        return None, []
    changes = []
    for code, modifier, title in brush_pairs(root, table):
        table[code] = brush_drag(table[code][0], vertical=bool(modifier), platform=platform)
        changes.append({"control": button_name(code), "label": title, "code": code,
                        "before": "Shift+[ / Shift+]" if modifier else "[ / ]"})
    if not changes:
        return None, []
    encoded.text = base64.b64encode(table.to_bytes()).decode("ascii")
    name.text = name.text.strip()[:145] + " · Pinsel-Fix"
    data = XML.tostring(root, encoding="utf-8")
    return gzip.compress(data, mtime=0) if payload.startswith(b"\x1f\x8b") else data, changes


def brush_pairs(root, table):
    labels = {(item.findtext("m"), item.findtext("s")): (item.findtext("d") or "").strip().casefold()
              for item in root.findall("./shortCuts/ShortDesc")}
    for code, action in table.assigned().items():
        rule = ENGLISH_BRUSH.get(action[2:])
        if code < 4 or action[0] not in {0, 1, 2, 8, 9, 10} or action[1] or not rule:
            continue
        modifier, title, expected = rule
        if tuple(labels.get((str(modifier), str(key))) for key in (91, 93)) == tuple(s.casefold() for s in expected):
            yield code, modifier, title


def adobe_defaults(language, platform):
    """Read the selected locale's installed Adobe defaults without opening a document."""
    directory = "Mac" if platform == "macOS" else "Win"
    roots = program_roots()
    folders = [base for root in roots for pattern in ("Adobe Photoshop*", "Adobe/Adobe Photoshop*")
               for base in root.glob(pattern) if base.is_dir()]
    for folder in sorted(set(folders), reverse=True):
        candidates = sorted(folder.glob(f"Locales/{language}*/Support Files/Shortcuts/{directory}/*.kys"))
        for path in candidates:
            try:
                # The root filename marker identifies the Adobe defaults across languages.
                data = path.read_bytes()
                if len(data) > MAX_DOWNLOAD or b"<!DOCTYPE" in data.upper():
                    continue
                defaults = XML.fromstring(data)
                if "DefaultKeyboardShortcuts" not in defaults.get("filename", ""):
                    continue
                tools = {node.get("type"): (node.text or "").strip() for node in defaults.findall("./tool")}
                return folder.name, tools
            except (OSError, ParseError):
                continue
    return None, {}


def check_bindings(path, keyboard, platform, language):
    root = preset_xml(path.read_bytes())
    table = ConfigTable.from_bytes(base64.b64decode(root.findtext("configBytes") or "", validate=True))
    repaired, _ = adapted_file(path, keyboard, platform)
    if repaired:
        adapted = ConfigTable.from_bytes(base64.b64decode(preset_xml(repaired).findtext("configBytes"), validate=True))
    version, tools = adobe_defaults(language, platform)
    results = []
    for code, modifier, title in brush_pairs(root, table):
        shortcut_ids = ("9", "10") if modifier else ("7", "8")
        defaults = [tools.get(identifier) for identifier in shortcut_ids]
        results.append({"code": code, "control": button_name(code), "label": title,
                        "defaults": defaults if all(defaults) else None,
                        "planned": adapted[code].hex() if repaired else table[code].hex(),
                        "adapted": bool(repaired)})
    return version, results
