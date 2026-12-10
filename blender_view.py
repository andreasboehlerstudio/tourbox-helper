"""Small script run inside an isolated background instance of installed Blender."""
import json
from pathlib import Path
import bpy

preset = Path(bpy.utils.system_resource("SCRIPTS")) / "presets" / "keyconfig" / "Blender.py"
if not preset.is_file() or not bpy.utils.keyconfig_set(str(preset)):
    raise RuntimeError("Blender-Standardbelegung konnte nicht geladen werden.")
configuration = bpy.context.window_manager.keyconfigs.user
scopes = {"Window", "Screen", "Object Mode", "Object Non-modal", "Mesh", "3D View",
          "3D View Generic", "Transform Modal Map"}
items = []
for keymap in configuration.keymaps:
    if keymap.is_modal or keymap.name not in scopes:
        continue
    for item in keymap.keymap_items:
        if item.active and item.value in {"PRESS", "CLICK", "ANY"}:
            items.append({
                "scope": keymap.name, "id": item.idname, "name": item.name, "key": item.type,
                "value": item.value, "any": item.any, "ctrl": item.ctrl, "shift": item.shift,
                "alt": item.alt, "oskey": item.oskey, "key_modifier": item.key_modifier,
            })

print("TOURBOX_RESULT " + json.dumps({
    "version": bpy.app.version_string, "map": configuration.name, "bindings": items,
}, ensure_ascii=True))
