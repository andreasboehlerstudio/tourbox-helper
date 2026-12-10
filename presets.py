from __future__ import annotations

import gzip
import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "vendor"))
from tourbox_preset import decode_xml, encode_to_xml

from system_info import blender_binary

LIMIT = 12 * 1024 * 1024
BUTTONS = {
    "knob": "Drehknopf", "knob_press": "Drehknopf drücken", "scroll": "Scrollrad",
    "scroll_press": "Scrollrad drücken", "dial": "Einstellrad", "dial_press": "Einstellrad drücken",
    "side": "Seite", "tall": "Lang", "top": "Quer", "short": "Kurz",
    "up": "Oben", "down": "Unten", "left": "Links", "right": "Rechts",
    "c1": "C1", "c2": "C2", "tour": "Tour",
}
STARTER = {
    "knob_press": ("G", "Verschieben", "Bewegt die Auswahl im 3D-Viewport.", "transform.translate"),
    "c2": ("R", "Drehen", "Dreht das ausgewählte Objekt oder Mesh-Element.", "transform.rotate"),
    "c1": ("S", "Skalieren", "Ändert die Größe der Auswahl.", "transform.resize"),
    "tour": ("E", "Extrudieren", "Extrudiert die Auswahl im Mesh-Bearbeitungsmodus.", "view3d.edit_mesh_extrude_move_normal"),
    "scroll_press": ("Tab", "Bearbeitungsmodus umschalten", "Wechselt zwischen Objekt- und Bearbeitungsmodus.", "object.mode_set"),
    "top": ("F", "Kante oder Fläche erstellen", "Verbindet ausgewählte Punkte im Mesh-Bearbeitungsmodus.", "mesh.edge_face_add"),
    "short": ("X", "Löschen", "Öffnet die Löschoptionen für die aktuelle Auswahl.", None),
}

PLAYBACK = {
    "knob_press": ("Space", "Wiedergabe starten oder stoppen"),
    "left": ("J", "Rückwärts abspielen"),
    "down": ("K", "Wiedergabe stoppen"),
    "right": ("L", "Vorwärts abspielen"),
    "c1": ("I", "In-Punkt setzen"),
    "c2": ("O", "Out-Punkt setzen"),
}
DESKTOP_STARTERS = {
    "photoshop-starter": ("Photoshop", "Pinsel & Werkzeuge", {
        "knob_press": ("B", "Pinsel"), "short": ("E", "Radiergummi"), "top": ("I", "Pipette"),
        "tour": ("H", "Hand-Werkzeug"), "c1": ("V", "Verschieben"), "c2": ("T", "Text"),
    }),
    "premiere-starter": ("Premiere Pro", "Schnitt & Wiedergabe", {
        **PLAYBACK, "short": ("C", "Rasierklinge"), "top": ("V", "Auswahlwerkzeug"),
    }),
    "resolve-starter": ("DaVinci Resolve", "Schnitt & Wiedergabe", {
        **PLAYBACK, "short": ("B", "Klingenmodus"),
    }),
}


def starter_file(key="blender-starter"):
    app, title, bindings = ("Blender", "Modellierung", STARTER) if key == "blender-starter" else DESKTOP_STARTERS[key]
    xml = encode_to_xml({"format": "tourbox-preset", "schemaVersion": 1,
                         "name": app + " - " + title,
                         "bindings": {button: {"type": "key", "key": row[0]} for button, row in bindings.items()}})
    return gzip.compress(xml.encode(), mtime=0)


def parse_file(filename, data):
    if data.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
            raw = stream.read(LIMIT + 1)
    else:
        raw = data
    if len(raw) > LIMIT:
        raise ValueError("Die entpackte Preset-Datei ist zu groß.")
    if b"<!DOCTYPE" in raw.upper():
        raise ValueError("Die Preset-Datei enthält eine unerwartete XML-Definition.")
    if filename.lower().endswith(".tbx"):
        doc = json.loads(raw)
        if not isinstance(doc, dict) or not isinstance(doc.get("settings"), dict):
            raise ValueError("Unbekanntes TBX-Format.")
        return {"name": doc.get("presetName") or filename, "format": ".tbx",
                "bindings": {k: {"type": "raw", "data": v} for k, v in doc["settings"].items()}}
    document = ElementTree.fromstring(raw)
    if document.tag != "TableTransfer" or document.find("configBytes") is None:
        raise ValueError("Die Datei ist kein unterstütztes TourBox-Preset.")
    xml = raw.decode("utf-8-sig")
    try:
        doc = decode_xml(xml)
        bindings = doc["bindings"]
    except ValueError:
        bindings = {}
    opaque = not bindings and document.findtext("configBytes") is not None
    return {"name": document.findtext("presetName") or filename.removesuffix(".tb"), "format": ".tb",
            "bindings": bindings, "opaque": opaque}


def normalize_files(url, data):
    if not data:
        raise ValueError("Der Download ist leer.")
    name = unquote(PurePosixPath(urlsplit(url).path).name)
    if data.startswith(b"PK\x03\x04"):
        with ZipFile(io.BytesIO(data)) as archive:
            members = [item for item in archive.infolist() if not item.is_dir()
                       and not any(part.startswith(("._", "__MACOSX")) for part in PurePosixPath(item.filename).parts)
                       and item.filename.lower().endswith((".tb", ".tbx"))]
            if not members or len(members) > 24 or sum(m.file_size for m in members) > LIMIT:
                raise ValueError("Das ZIP enthält keine unterstützte Preset-Auswahl.")
            files = [(PurePosixPath(item.filename).name, archive.read(item)) for item in members]
    else:
        files = [(name if name.lower().endswith((".tb", ".tbx")) else "Preset.tb", data)]
    return [(filename, payload, parse_file(filename, payload)) for filename, payload in files]


def shortcut(action):
    if not action:
        return "—"
    kind = action.get("type")
    if kind == "key":
        return " + ".join([{"ctrl": "Ctrl", "shift": "Shift", "alt": "Alt", "win": "Cmd/Win"}.get(m, m)
                           for m in action.get("mods", [])] + [action["key"]])
    if kind == "rotary":
        def direction(value):
            if "key" in value:
                return shortcut({**value, "type": "key"})
            return value.get("mouse", "—")
        return direction(action["cw"]) + " / " + direction(action["ccw"])
    return {"mouse": "Mausaktion", "raw": "In Console prüfen", "builtin": "App-Funktion",
            "macro": "Makro", "tourmenu": "TourMenu"}.get(kind, "—")


def changes(before, after):
    previous = before.get("bindings", {})
    current = after.get("bindings", {})
    return [{"button": BUTTONS.get(k, k), "before": shortcut(previous.get(k)),
             "after": shortcut(current.get(k))}
            for k in sorted(previous.keys() | current.keys()) if previous.get(k) != current.get(k)]


def blender_key(value):
    return {"Tab": "TAB", "Escape": "ESC", "Space": "SPACE", "Enter": "RET",
            "Backspace": "BACK_SPACE", "Delete": "DEL", "ArrowUp": "UP_ARROW",
            "ArrowDown": "DOWN_ARROW", "ArrowLeft": "LEFT_ARROW", "ArrowRight": "RIGHT_ARROW",
            ".": "PERIOD", ",": "COMMA", "0": "ZERO", "1": "ONE", "2": "TWO", "3": "THREE",
            "4": "FOUR", "5": "FIVE", "6": "SIX", "7": "SEVEN", "8": "EIGHT", "9": "NINE"}.get(value, value.upper())


def match_blender(bindings, keymap, *, starter=False):
    details = {}
    for button, action in bindings.items():
        if action["type"] != "key":
            continue
        modifiers = tuple(name in action.get("mods", []) for name in ("ctrl", "shift", "alt", "win"))
        matching = [candidate for candidate in keymap if candidate["key"] == blender_key(action["key"])
                    and candidate["key_modifier"] == "NONE"
                    and (candidate["any"] or tuple(candidate[name] for name in ("ctrl", "shift", "alt", "oskey")) == modifiers)]
        expected = STARTER.get(button, (None, None, None, None))[3] if starter else None
        if starter and button == "short":
            expected = "wm.call_menu"
            matching = [row for row in matching if row["scope"] in {"Object Mode", "Mesh"}]
        accepted = [row for row in matching if not expected or row["id"] == expected]
        if starter and button == "scroll_press" and not accepted:
            accepted = [row for row in matching if row["id"] == "object.mode_set_with_submode"]
        details[button] = {"status": "match" if accepted else "check",
                           "matches": [{"name": row["name"], "scope": row["scope"], "id": row["id"]}
                                       for row in accepted[:7]]}
    return details


def blender_check(file, *, starter=False):
    bin_path = blender_binary()
    if not bin_path:
        raise ValueError("Blender wurde auf diesem Rechner nicht gefunden.")
    with tempfile.TemporaryDirectory(prefix="tourbox-blender-") as directory:
        import os
        environment = {**os.environ, "BLENDER_USER_RESOURCES": directory}
        run = subprocess.run([str(bin_path), "--background", "--factory-startup", "--disable-autoexec",
                              "--python-exit-code", "2", "--python", str(ROOT / "blender_view.py")],
                             env=environment, capture_output=True, encoding="utf-8", errors="replace", timeout=30,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    marker = next((line[len("TOURBOX_RESULT "):] for line in run.stdout.splitlines()
                   if line.startswith("TOURBOX_RESULT ")), None)
    if not marker or run.returncode:
        raise ValueError("Blender konnte seine Standardbelegung nicht auslesen.")
    data = json.loads(marker)
    return {"version": data["version"], "map": data["map"],
            "results": match_blender(file["bindings"], data["bindings"], starter=starter)}
