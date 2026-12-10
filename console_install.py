"""Install supported presets into the local desktop Console and link their target app."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path, PureWindowsPath
from xml.etree import ElementTree as XML

from console_preset import desktop_preset, xml_bytes
from handoff import console_target
from instance import lock_library
from presets import starter_file
from system_info import OS, app_key, default_data_dir, mac_bundles
from tourbox_preset.table import ConfigTable, TABLE_LEN


MAC_VERSION = "5.12.1"
WINDOWS_RELEASE = "1674f6b58fcc6bb542a42b9d166b371fd9ee1df17cdb7e538f6bbed1f1a8abef"  # 5.13.0
TABLES = 30
ORDER_OFFSET = TABLES * TABLE_LEN
TARGET_BUNDLE = "com.tourbox.ui.launch"
SIDECARS = ("presets", "presetConf", "hud", "import", "macros", "tourmenus", "submaping", "resource")
PROCESS_NAMES = {
    "photoshop": ("Adobe Photoshop", "Photoshop"),
    "premierepro": ("Adobe Premiere Pro", "Premiere Pro"),
    "davinciresolve": ("DaVinci Resolve", "Resolve"),
    "blender": ("Blender",),
    "lightroomclassic": ("Adobe Lightroom Classic", "Lightroom Classic"),
    "aftereffects": ("After Effects", "Adobe After Effects"),
    "illustrator": ("Adobe Illustrator", "Illustrator"),
    "indesign": ("Adobe InDesign", "InDesign"),
    "audition": ("Adobe Audition", "Audition"),
    "capcut": ("CapCut",),
    "chrome": ("Google Chrome", "Chrome"),
    "firefox": ("firefox", "Mozilla Firefox"),
    "obsstudio": ("OBS Studio", "obs64", "OBS"),
}


@dataclass
class MacConsole:
    path: Path
    helper: str

    def running(self):
        return run_helper(self.helper, ["--console-running"]) == 0

    def stop(self):
        if run_helper(self.helper, ["--console-stop"]):
            raise ValueError("TourBox Console konnte nicht regulär beendet werden.")

    def start(self):
        if run_helper(self.helper, ["--console-start", str(self.path)]):
            raise ValueError("TourBox Console konnte nicht gestartet werden.")


def run_helper(command, arguments):
    return subprocess.run([command, *arguments], capture_output=True, timeout=12).returncode


@lru_cache(maxsize=4)
def console_hash(path, mtime_ns, size):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def environment():
    path = console_target()
    if not path:
        return None
    try:
        if OS == "macOS":
            helper = os.environ.get("PROFILE_TOURBOX_EXECUTABLE")
            settings = Path.home() / "Library" / "Application Support" / "TourBox Console"
            info = plistlib.loads((path / "Contents" / "Info.plist").read_bytes())
            if (not helper or info.get("CFBundleIdentifier") != TARGET_BUNDLE or
                    info.get("CFBundleShortVersionString") != MAC_VERSION):
                return None
            controller = MacConsole(path, helper)
        elif OS == "Windows" and os.environ.get("APPDATA"):
            from console_windows import WindowsConsole

            settings = Path(os.environ["APPDATA"]) / "TourBox Console"
            resources = path.with_name("LibTW.dec")
            info = resources.stat()
            if console_hash(resources, info.st_mtime_ns, info.st_size) != WINDOWS_RELEASE:
                return None
            controller = WindowsConsole(path)
        else:
            return None
        read_config(settings)
        return settings, controller
    except (OSError, ValueError, TypeError, plistlib.InvalidFileException, XML.ParseError):
        return None


def process_key(name):
    candidate = PureWindowsPath(name).name
    if candidate.casefold().endswith(".exe"):
        candidate = candidate[:-4]
    return app_key(candidate)


def installed_targets(apps, settings=None):
    installed = {app_key(name) for name in apps}
    targets = {key: values for key, values in PROCESS_NAMES.items() if key in installed}
    if OS == "macOS":
        for info, names in mac_bundles():
            aliases = tuple(dict.fromkeys(str(name) for name in (
                info.get("CFBundleName"), info.get("CFBundleExecutable"), *names
            ) if name))
            for name in names:
                key = app_key(name)
                if key in installed:
                    targets[key] = tuple(dict.fromkeys((*targets.get(key, ()), *aliases)))
    elif OS == "Windows" and settings is not None:
        _, _, _, _, _, _, links = read_config(settings)
        for link in links.values():
            name = link.findtext("name") or ""
            key = process_key(name)
            if key in installed and key not in targets:
                targets[key] = (name,)
    return targets


def read_xml(path, tag):
    root = XML.fromstring(path.read_bytes())
    if root.tag != tag:
        raise ValueError("Die TourBox Console verwendet ein anderes Einstellungsformat.")
    return root


def index_entries(root, tag):
    entries = {}
    for entry in root:
        if len(entry) != 2:
            raise ValueError("Die TourBox Console verwendet ein anderes Preset-Format.")
        key, value = entry
        if entry.tag != "entry" or key.tag != "int" or value.tag != tag or int(key.text) in entries:
            raise ValueError("Die TourBox Console verwendet ein anderes Preset-Format.")
        entries[int(key.text)] = value
    return entries


def append_entry(root, slot, tag, value=None):
    entry = XML.SubElement(root, "entry")
    XML.SubElement(entry, "int").text = str(slot)
    node = XML.SubElement(entry, tag)
    node.text = value
    root[:] = sorted(root, key=lambda item: int(item[0].text))
    return node


def read_config(settings):
    database = read_xml(settings / "tourbox.db", "TBDB")
    names = database.find("presetNames")
    memory = database.find("configBytes")
    if database.findtext("version") != "1.9" or names is None or memory is None:
        raise ValueError("Die TourBox-Datenbank hat ein anderes Format.")
    data = bytearray(base64.b64decode(memory.text, validate=True))
    if len(data) != ORDER_OFFSET + 66:
        raise ValueError("Die TourBox-Datenbank hat ein anderes Tabellenformat.")
    slots = index_entries(names, "string")
    processes = read_xml(settings / "tableProcess", "map")
    links = index_entries(processes, "ProcessInfo")
    return database, names, memory, data, slots, processes, links


def scan_installations(settings):
    _, _, _, _, slots, _, links = read_config(settings)
    by_digest = {}
    for slot in slots:
        link = links.get(slot)
        if link is None or not link.findtext("name") or not 0 <= slot < TABLES:
            continue
        path = settings / "import" / str(slot)
        if path.is_file() and path.stat().st_size <= 12 * 1024 * 1024:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            by_digest.setdefault(digest, []).append((process_key(link.findtext("name")),
                                                      link.findtext("selected") == "true"))
    return by_digest


def active_table(settings, process_names):
    _, _, _, data, slots, _, links = read_config(settings)
    aliases = {process_key(name) for name in process_names}
    for slot, link in links.items():
        if (slot in slots and 0 <= slot < TABLES and link.findtext("selected") == "true"
                and process_key(link.findtext("name") or "") in aliases):
            return ConfigTable.from_bytes(data[slot * TABLE_LEN:(slot + 1) * TABLE_LEN])
    return None


def plan(settings, preset, process_names):
    database, names, memory, data, slots, processes, links = read_config(settings)
    aliases = {process_key(name) for name in process_names}
    related = {key: node for key, node in links.items() if key in slots and
               process_key(node.findtext("name") or "") in aliases}
    preferred = next((node for node in related.values() if node.findtext("selected") == "true"), None)
    if preferred is None:
        preferred = next(iter(related.values()), None)
    process = preferred.findtext("name") if preferred is not None else process_names[0]

    changes = {}
    existing = []
    imported = preset.sidecars["import"]
    for key in slots:
        source = settings / "import" / str(key)
        link = links.get(key)
        if (0 <= key < TABLES and (key in related or link is None or not link.findtext("name"))
                and source.is_file() and source.stat().st_size == len(imported) and source.read_bytes() == imported):
            existing.append(key)
    if existing:
        slot = next((key for key in existing if links.get(key) is preferred), existing[0])
    else:
        expected = set(slots).intersection(range(TABLES))
        order = data[ORDER_OFFSET:ORDER_OFFSET + TABLES]
        used = [key for key in order if key != 255]
        if set(used) != expected or len(used) != len(expected) or list(order[:len(used)]) != used:
            raise ValueError("Die Reihenfolge der TourBox-Profile hat ein anderes Format.")
        try:
            slot = next(key for key in range(TABLES) if key not in slots and key not in links
                        and not any((settings / part / str(key)).exists() for part in SIDECARS))
        except StopIteration:
            raise ValueError("TourBox Console hat keinen freien Profilplatz.") from None
        offset = slot * TABLE_LEN
        blank = ConfigTable.from_bytes(data[offset:offset + TABLE_LEN])
        if blank.header[:2] != bytes((slot, 2)):
            raise ValueError("Der freie TourBox-Profilplatz hat ein anderes Format.")
        # Keep the empty rotation mode defaults which Console adds on first import.
        payloads = [after if any(after) or before != b"\x08" + bytes(11) else before
                    for before, after in zip(blank.payloads, preset.table.payloads)]
        header = bytes((slot, preset.table.header[1])) + bytes(len(blank.header) - 2)
        data[offset:offset + TABLE_LEN] = ConfigTable(header, payloads).to_bytes()
        data[ORDER_OFFSET + len(used)] = slot
        memory.text = base64.b64encode(data).decode("ascii")
        taken = {entry.text for entry in slots.values()}
        label = preset.name
        suffix = 2
        while label in taken:
            label = f"{preset.name} ({suffix})"
            suffix += 1
        append_entry(names, slot, "string", label)
        changes.update({f"{part}/{slot}": content for part, content in preset.sidecars.items()})
        changes["tourbox.db"] = xml_bytes(database)

    link = links.get(slot)
    if link is None:
        link = append_entry(processes, slot, "ProcessInfo")
    if link.findtext("name") != process or link.findtext("selected") != "true":
        name = link.find("name")
        if name is None:
            name = XML.Element("name")
            link.insert(0, name)
        name.text = process
        selected = link.find("selected")
        if selected is None:
            selected = XML.SubElement(link, "selected")
        selected.text = "true"
        changes["tableProcess"] = xml_bytes(processes)
    for other, node in related.items():
        selected = node.find("selected")
        if other != slot and selected is not None and selected.text == "true":
            selected.text = "false"
            changes["tableProcess"] = xml_bytes(processes)
    return slot, changes


def replace(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        except BaseException:
            handle.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        temporary.chmod(path.stat().st_mode & 0o777 if path.exists() else 0o600)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def wait_for(controller, running):
    for _ in range(32):
        if controller.running() == running:
            return
        time.sleep(0.25)
    raise ValueError("TourBox Console reagiert nicht auf den Neustart.")


def install(payload, app, process_names, target):
    settings, controller = target
    preset = desktop_preset(payload)
    if payload == starter_file():
        # Console also mirrors the Blender Scrollrad-Klick into the compatibility record.
        preset.table[50] = preset.table[10]
    directory = default_data_dir() / "Console-Sicherungen"
    with lock_library(directory) as locked:
        if not locked:
            raise ValueError("Ein TourBox-Import läuft bereits.")
        _, changes = plan(settings, preset, process_names)
        if not changes:
            return {"installed": True, "app": app, "alreadyInstalled": True}

        controller.stop()
        wait_for(controller, False)
        originals = {}
        applied = []
        launched = False
        try:
            slot, changes = plan(settings, preset, process_names)
            backup = Path(tempfile.mkdtemp(prefix="Preset-", dir=directory))
            for name in changes:
                path = settings / name
                originals[name] = path.read_bytes() if path.exists() else None
                if originals[name] is not None:
                    copy = backup / name
                    copy.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, copy)
            (backup / "dateien.json").write_text(json.dumps(list(originals)), encoding="utf-8")
            order = sorted(changes, key=lambda name: name == "tourbox.db")
            for name in order:
                if controller.running():
                    raise ValueError("TourBox Console wurde während des Imports geöffnet.")
                replace(settings / name, changes[name])
                applied.append(name)
            if plan(settings, preset, process_names) != (slot, {}):
                raise ValueError("Die TourBox-Verknüpfung konnte nicht bestätigt werden.")
            controller.start()
            wait_for(controller, True)
            launched = True
            return {"installed": True, "app": app, "alreadyInstalled": False}
        finally:
            if not launched:
                try:
                    if applied:
                        controller.stop()
                        wait_for(controller, False)
                        for name in reversed(applied):
                            original = originals[name]
                            path = settings / name
                            if original is None:
                                path.unlink(missing_ok=True)
                            else:
                                replace(path, original)
                finally:
                    controller.start()
