"""Translate supported desktop .tb containers into Console's per-profile files."""
from __future__ import annotations

import base64
import gzip
import io
import json
import re
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree as XML

from presets import LIMIT
from tourbox_preset.table import ConfigTable


DEFAULTS = Path(__file__).with_name("blender-console-defaults.json")
VERSIONS = {"1.7", "1.8", "1.9"}
FIELDS = {"version", "configBytes", "presetName", "shortCuts", "presetConf", "hudList", "tourMenuBox", "macros"}
LISTS = {"category", "items", "foldItems", "menus"}
STRINGS = {"name", "d", "shortDesc", "longDesc", "html", "builtinTextId", "builtinExtend", "operator",
           "param", "select", "ok", "close", "adjust", "reset"}
COLLECTION_CLASSES = {"items": {"class": "linked-hash-set"}, "locations": {"class": "linked-hash-map"}}


@dataclass
class DesktopPreset:
    name: str
    table: ConfigTable
    sidecars: dict[str, bytes]


def xml_bytes(root):
    XML.indent(root, space="  ")
    return XML.tostring(root, encoding="utf-8").replace(b" />", b"/>")


def as_json(node):
    if node.tag in LISTS:
        return [as_json(child) for child in node]
    if node.tag in {"locations", "ballConfigs"}:
        if any(entry.tag != "entry" or len(entry) != 2 or entry[0].tag != "int" for entry in node):
            raise ValueError("Das Preset verwendet ein anderes Format für Zuordnungen.")
        return {entry[0].text: as_json(entry[1]) for entry in node}
    if len(node):
        result = {child.tag: as_json(child) for child in node}
        if len(result) != len(node):
            raise ValueError("Das Preset enthält mehrfach definierte Einstellungen.")
        return result
    text = node.text or ""
    if node.tag in STRINGS:
        return text
    if text in ("true", "false"):
        return text == "true"
    return int(text) if re.fullmatch(r"-?\d+", text) else text


def json_bytes(data):
    return json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8")


def preset_xml(payload):
    if payload.startswith(b"\x1f\x8b"):
        with gzip.GzipFile(fileobj=io.BytesIO(payload)) as stream:
            raw = stream.read(LIMIT + 1)
    else:
        raw = payload
    if len(raw) > LIMIT or b"<!DOCTYPE" in raw.upper():
        raise ValueError("Die Preset-Datei hat ein ungültiges Format.")
    root = XML.fromstring(raw)
    if root.tag != "TableTransfer" or root.findtext("version") not in VERSIONS:
        raise ValueError("Dieses ältere Preset lässt sich über TourBox Console importieren.")
    return root


def desktop_preset(payload):
    root = preset_xml(payload)
    if any(field.tag not in FIELDS for field in root) or len({field.tag for field in root}) != len(root):
        raise ValueError("Dieses Preset verwendet Zusatzdaten für den Import in TourBox Console.")
    if any(element.attrib and element.attrib != COLLECTION_CLASSES.get(element.tag) for element in root.iter()):
        raise ValueError("Dieses Preset verwendet ein anderes XML-Format.")
    name = (root.findtext("presetName") or "").strip()
    if not name or len(name) > 160 or any(ord(char) < 32 for char in name):
        raise ValueError("Der Preset-Name ist ungültig.")
    raw_table = base64.b64decode(root.findtext("configBytes") or "", validate=True)
    table = ConfigTable.from_bytes(raw_table)
    if not 1 <= table.header[1] <= 40:
        raise ValueError("Dieses Preset verwendet einen unbekannten Profiltyp.")

    shortcuts = root.find("shortCuts")
    dictionary = XML.Element("Preset")
    labels = XML.SubElement(dictionary, "dictionary")
    if shortcuts is not None:
        for item in shortcuts:
            if item.tag != "ShortDesc" or any(child.tag not in {"m", "s", "d"} or len(child) for child in item):
                raise ValueError("Die Beschriftungen benötigen den Import in TourBox Console.")
            labels.append(deepcopy(item))
    sidecars = {"presets": xml_bytes(dictionary), "import": payload}
    defaults = json.loads(DEFAULTS.read_bytes())
    config = root.find("presetConf")
    if config is not None and config.find("category") is not None:
        custom = as_json(config)
        # Standard button groups include the extra controls on current TourBox models.
        standard = defaults["presetConf"]["category"]
        generated_items = standard[1]["items"]
        categories = custom["category"]
        if not any(group.get("items") == generated_items for group in categories):
            categories.insert(1, dict(standard[1]))
        defaults["presetConf"] = custom
    hud = root.find("hudList")
    if hud is not None:
        defaults["hud"].update(as_json(hud))
        # Position values belong to the computer that exported the preset.
        defaults["hud"].update(x=0, y=0, monitorArea={"x": 0, "y": 0, "width": 0, "height": 0}, locations={})
    sidecars.update({field: json_bytes(value) for field, value in defaults.items()})

    menus = root.find("tourMenuBox")
    if menus is not None:
        sidecars["tourmenus"] = json_bytes(as_json(menus))

    macros = root.find("macros")
    if macros is not None and len(macros):
        # The native import remains available for presets with separate macro storage.
        raise ValueError("Dieses Preset enthält Makros für den nativen TourBox-Import.")
    return DesktopPreset(name, table, sidecars)
