from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import secrets
import sys
import threading
import time
import tempfile
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from functools import lru_cache
from pathlib import Path
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError
from urllib.parse import quote, urlsplit

from catalog import SOURCES, MAX_DOWNLOAD, GALLERY, custom_source, fetch, fetch_gallery, gallery_models, gallery_sources, resolve
import console_install
from app_icons import icon_png
import photoshop
from console_preset import desktop_preset
from handoff import prepare_file
from instance import lock_library
from presets import BUTTONS, DESKTOP_STARTERS, STARTER, blender_check, changes, normalize_files, starter_file
from system_info import OS, app_key, app_versions, default_data_dir, installed_apps, layout

ROOT = Path(__file__).resolve().parent
CHECK_INTERVAL = 4 * 60 * 60
REMOTE_PROVIDERS = {"gallery", "direct", "release"}
CONSOLE_SOURCES = photoshop.sources()


def now():
    return datetime.now(timezone.utc).isoformat()


def version_id(files):
    fingerprints = [(name, hashlib.sha256(data).hexdigest()) for name, data, _ in files]
    return hashlib.sha256(json.dumps(fingerprints, ensure_ascii=False).encode()).hexdigest()


@lru_cache(maxsize=256)
def inspect_import(path):
    payload = path.read_bytes()
    fingerprint = hashlib.sha256(payload).hexdigest()
    try:
        desktop_preset(payload)
        return fingerprint, True
    except (OSError, EOFError, ValueError, TypeError, ParseError):
        return fingerprint, False


class Library:
    def __init__(self, path):
        self.path = path
        self.path.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.refresh_lock = threading.Lock()
        self.download_locks = {}
        self.testing = threading.Lock()
        self.running = False
        self.app_version = {}
        self.input = layout()
        self.input_at = time.monotonic()
        self.next_version_check = time.monotonic() + CHECK_INTERVAL
        self.state_path = path / "library.json"
        if self.state_path.exists():
            self.state = json.loads(self.state_path.read_text(encoding="utf-8"))
        else:
            self.state = {"preferences": {"layout": "auto", "model": "Elite", "auto": True},
                          "subscriptions": {}, "profiles": {}, "sources": []}
        if "gallerySources" not in self.state:
            baseline = json.loads((ROOT / "gallery-index.json").read_text(encoding="utf-8"))
            self.state["gallerySources"] = gallery_sources(baseline)
        self.gallery_lock = threading.Lock()
        self.gallery_error = False
        self.apps, self.icon_paths, self.icon_urls = self.scan_apps()
        self.console_lock = threading.Lock()
        self.console_targets = console_install.installed_targets(self.apps)
        self.console = None
        self.installations = {}
        self.active_photoshop = None
        self.next_console_check = 0
        self.console_sources_signature = None
        added_starter = False
        for source in SOURCES:
            if source["provider"] == "bundled" and source["id"] not in self.state["profiles"]:
                filename = f'{source["app"]} - {source["title"]}.tb'
                self.store(source, normalize_files(quote(filename), starter_file(source["id"])), {}, {})
                added_starter = True
        if added_starter:
            self.save()

    def save(self):
        temporary = self.state_path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.state_path)

    def preferences(self):
        return self.state["preferences"]

    def sources(self):
        added = self.state["sources"]
        refs = {item["ref"] for item in added if item["provider"] == "gallery"}
        return CONSOLE_SOURCES + SOURCES + added + [item for item in self.state["gallerySources"] if item["ref"] not in refs]

    def scan_apps(self):
        names = {app_key(source["app"]): source["app"] for source in reversed(self.sources())}
        apps, icons = installed_apps(names.values())
        paths, urls = {}, {}
        for name, (path, index) in icons.items():
            try:
                modified = path.stat().st_mtime_ns
            except OSError:
                continue
            digest = hashlib.sha256(f"{path}\0{index}\0{modified}".encode()).hexdigest()[:32]
            paths[digest] = (path, index, modified)
            urls[name] = "/api/icon/" + digest
        return apps, paths, urls

    def app_icon(self, key):
        with self.lock:
            entry = self.icon_paths.get(key)
        if entry:
            try:
                data = icon_png(*entry, os.environ.get("PROFILE_TOURBOX_EXECUTABLE"))
                if data and data.startswith(b"\x89PNG\r\n\x1a\n"):
                    return data
            except Exception:
                # Icon providers are optional. A missing icon should never block the app list.
                pass
        return None

    def refresh_gallery(self, force=False):
        if not self.gallery_lock.acquire(blocking=False):
            return False
        checked = self.state.get("galleryChecked", 0)
        if not force and time.time() - checked < CHECK_INTERVAL:
            self.gallery_lock.release()
            return False

        def worker():
            try:
                try:
                    entries = fetch_gallery()
                except (OSError, ValueError, KeyError, TypeError):
                    entries = None
                with self.lock:
                    if entries is not None:
                        keys = {item["id"] for item in entries}
                        saved = self.state["profiles"].keys() | self.state["subscriptions"].keys()
                        entries.extend(item for item in self.state["gallerySources"] if item["id"] in saved - keys)
                        self.state["gallerySources"] = entries
                    self.gallery_error = entries is None
                    self.state["galleryChecked"] = time.time()
                    self.apps, self.icon_paths, self.icon_urls = self.scan_apps()
                    self.console_targets = console_install.installed_targets(self.apps)
                    self.save()
            finally:
                self.gallery_lock.release()

        threading.Thread(target=worker, daemon=True).start()
        return True

    def follow(self, source):
        default = source["starter"] and source["app"] in self.apps and self.compatible(source)
        return self.state["subscriptions"].get(source["id"], default)

    def compatible(self, source):
        return ((not source["systems"] or OS in source["systems"])
                and (not source["models"] or self.preferences()["model"] in source["models"]))

    def photoshop_language(self):
        return self.preferences().get("photoshopLanguage", "en")

    def load_console_sources(self):
        try:
            files, signature = photoshop.templates()
        except (OSError, EOFError, ValueError, BadZipFile, ParseError):
            return
        if signature is None or signature == self.console_sources_signature:
            return
        for source in CONSOLE_SOURCES:
            entry = files.get(source["id"])
            if entry:
                filename, data = entry
                self.store(source, normalize_files(quote(filename), data), {},
                           {"remoteVersion": "Console " + signature[1]} if signature[1] else {})
        self.save()
        self.console_sources_signature = signature

    def get_source(self, key):
        with self.lock:
            for source in self.sources():
                if source["id"] == key:
                    return copy.deepcopy(source)
        raise ValueError("Das Preset wurde nicht gefunden.")

    def store(self, source, files, cache, metadata):
        key = source["id"]
        digest = version_id(files)
        profile = self.state["profiles"].setdefault(key, {})
        versions = profile.setdefault("versions", {})
        if digest not in versions:
            directory = self.path / "files" / key / digest
            directory.mkdir(parents=True, exist_ok=True)
            index = []
            for slot, (filename, payload, parsed) in enumerate(files):
                path = directory / str(slot)
                writing = path.with_suffix(".tmp")
                writing.write_bytes(payload)
                writing.replace(path)
                index.append({**parsed, "filename": filename, "slot": slot})
            versions[digest] = {"id": digest, "date": now(), "files": index, "tag": metadata.get("remoteVersion")}
        profile.update({"latest": digest, "cache": cache, "metadata": metadata, "checked": now(), "error": None})
        if profile.get("current") is None:
            profile["current"] = digest
        return profile

    def snapshot(self):
        with self.lock:
            preferences = self.preferences()
            self.check_console()
            if time.monotonic() - self.input_at > 2:
                self.input = layout(preferences["layout"])
                self.input_at = time.monotonic()
            profiles = []
            installed = {app_key(name): name for name in self.apps}
            for source in self.sources():
                if source["provider"] == "console" and source["language"] != self.photoshop_language():
                    continue
                status = self.state["profiles"].get(source["id"], {})
                metadata = status.get("metadata", {})
                source = {**source, **metadata}
                if source["provider"] == "gallery" and not source["models"] and not source.get("modelHint"):
                    source.update(gallery_models((), source.get("remoteTitle") or source["title"]))
                label = metadata.get("app", source["app"])
                label = installed.get(app_key(label), label)
                if "downloads" in source and label not in self.apps and not status and not self.follow(source):
                    continue
                history = status.get("versions", {})
                current = history.get(status.get("current"))
                latest = history.get(status.get("latest"))
                difference = None
                if current and latest and current["id"] != latest["id"]:
                    difference = []
                    for index, file in enumerate(latest["files"]):
                        old = current["files"][index] if index < len(current["files"]) else {}
                        difference.extend(changes(old, file))
                targets = self.console_targets.get(app_key(label), ()) if self.console and self.compatible(source) else ()
                if current is not None:
                    aliases = {console_install.process_key(name) for name in targets}
                    files = []
                    for item in current["files"]:
                        fingerprint, direct = self.inspect_file(source["id"], current["id"], item)
                        repair, warnings = self.photoshop_repair(label, source["id"], current["id"], item)
                        if repair:
                            fingerprint = hashlib.sha256(repair).hexdigest()
                            try:
                                desktop_preset(repair)
                            except (OSError, EOFError, ValueError, TypeError, ParseError):
                                direct = False
                        existing = [active for target, active in self.installations.get(fingerprint, ()) if target in aliases]
                        files.append({**item, "directInstall": bool(targets and direct),
                                      "linked": bool(existing), "active": any(existing), "repair": warnings})
                    current = {**current, "files": files}
                report = status.get("brushCheck")
                if report:
                    report = {**report, "results": [
                        {**row, "active": self.active_photoshop[row["code"]].hex() == row["planned"]
                         if self.active_photoshop else None} for row in report["results"]
                    ]}
                profiles.append({
                    **source, **metadata, "app": label, "compatible": self.compatible(source),
                    "following": self.follow(source), "current": current, "latest": latest,
                    "history": list(reversed([{"id": item["id"], "date": item["date"], "tag": item["tag"]}
                                              for item in history.values()])),
                    "diff": difference, "error": status.get("error"), "checked": status.get("checked"),
                    "test": status.get("test"), "brushCheck": report,
                    "manual": status.get("manual", {}),
                    "directDownload": bool(targets and source["provider"] in REMOTE_PROVIDERS),
                })
            return {"os": OS, "layout": self.input, "apps": self.apps, "appIcons": self.icon_urls,
                    "appVersions": self.app_version,
                    "preferences": {**preferences, "photoshopLanguage": self.photoshop_language()},
                    "photoshopLanguages": photoshop.LANGUAGES, "profiles": profiles, "running": self.running,
                    "gallery": GALLERY, "galleryError": self.gallery_error, "buttons": BUTTONS,
                    "starter": {"blender-starter": {key: {"label": value[1], "description": value[2]}
                                                     for key, value in STARTER.items()},
                                **{key: {button: {"label": row[1]} for button, row in value[2].items()}
                                   for key, value in DESKTOP_STARTERS.items()}},
                    "intervalHours": CHECK_INTERVAL // 3600}

    def check_console(self):
        if time.monotonic() < self.next_console_check:
            return
        self.next_console_check = time.monotonic() + 4
        self.load_console_sources()
        self.console = console_install.environment()
        self.active_photoshop = None
        try:
            if OS == "Windows":
                self.console_targets = console_install.installed_targets(self.apps, self.console[0] if self.console else None)
            self.installations = console_install.scan_installations(self.console[0]) if self.console else {}
            if self.console:
                self.active_photoshop = console_install.active_table(self.console[0], self.console_targets.get("photoshop", ()))
        except (OSError, ValueError, TypeError, ParseError):
            self.installations = {}

    def inspect_file(self, key, digest, item):
        if item["format"] != ".tb":
            return "", False
        try:
            return inspect_import(self.path / "files" / key / digest / str(item["slot"]))
        except OSError:
            return "", False

    def photoshop_repair(self, label, key, digest, item):
        if app_key(label) != "photoshop" or item["format"] != ".tb":
            return None, []
        filename = self.path / "files" / key / digest / str(item["slot"])
        return photoshop.adapted_file(filename, self.input["effective"], OS)

    def update_one(self, source, *, only_missing=False):
        key = source["id"]
        with self.lock:
            download_lock = self.download_locks.setdefault(key, threading.Lock())
        with download_lock:
            with self.lock:
                if only_missing and self.state["profiles"].get(key, {}).get("current"):
                    return
            self.download_source(source)

    def download_source(self, source):
        key = source["id"]
        try:
            url, metadata = resolve(source)
            with self.lock:
                cache = self.state["profiles"].get(key, {}).get("cache")
            data, cache = fetch(url, cache=cache)
            files = normalize_files(url, data) if data is not None else None
            with self.lock:
                if files:
                    self.store(source, files, cache, metadata)
                else:
                    self.state["profiles"][key].update({"checked": now(), "error": None, "metadata": metadata})
                self.save()
        except (OSError, ValueError, KeyError, TypeError, RuntimeError, BadZipFile, ParseError) as error:
            with self.lock:
                profile = self.state["profiles"].setdefault(key, {})
                profile.update({"checked": now(), "error": str(error)[:200]})
                self.save()

    def refresh(self, *, force=False, key=None):
        if not self.refresh_lock.acquire(blocking=False):
            return False
        with self.lock:
            selected = []
            for source in self.sources():
                if source["provider"] not in REMOTE_PROVIDERS:
                    continue
                chosen = source["id"] == key if key else self.follow(source)
                if not chosen or not self.compatible(source):
                    continue
                checked = self.state["profiles"].get(source["id"], {}).get("checked")
                if force or not checked or time.time() - datetime.fromisoformat(checked).timestamp() >= CHECK_INTERVAL:
                    selected.append(copy.deepcopy(source))
            self.running = bool(selected)
        if not selected:
            self.refresh_lock.release()
            return False

        def worker():
            try:
                if force or time.monotonic() >= self.next_version_check:
                    detected_versions = app_versions()
                    with self.lock:
                        self.app_version = detected_versions
                        self.next_version_check = time.monotonic() + CHECK_INTERVAL
                with ThreadPoolExecutor(max_workers=3) as executor:
                    list(executor.map(self.update_one, selected))
            finally:
                with self.lock:
                    self.running = False
                self.refresh_lock.release()

        threading.Thread(target=worker, daemon=True).start()
        return True

    def settings(self, fields):
        with self.lock:
            for key, allowed in (("layout", {"auto", "de", "us", "fr", "jp"}),
                                 ("appearance", {"system", "light", "dark"}),
                                 ("uiLanguage", {"system", "de", "en", "fr", "es", "it", "pt"}),
                                 ("photoshopLanguage", photoshop.LANGUAGES),
                                 ("model", {"Elite", "NEO", "Elite Plus", "Lite"})):
                if fields.get(key) in allowed:
                    self.preferences()[key] = fields[key]
            if isinstance(fields.get("auto"), bool):
                self.preferences()["auto"] = fields["auto"]
            self.input = layout(self.preferences()["layout"])
            self.input_at = time.monotonic()
            self.save()
        if self.preferences()["auto"] and any(key in fields for key in ("auto", "model", "layout", "photoshopLanguage")):
            self.refresh()

    def add(self, fields):
        source = custom_source(fields)
        source["id"] = "source-" + hashlib.sha256((source["provider"] + source["ref"] + source.get("asset", "")).encode()).hexdigest()[:16]
        with self.lock:
            for existing in self.sources():
                if (existing["provider"], existing.get("ref"), existing.get("asset", "")) == (source["provider"], source["ref"], source.get("asset", "")):
                    return existing["id"]
            self.state["sources"].append(source)
            self.state["subscriptions"][source["id"]] = True
            self.save()
        return source["id"]

    def local(self, filename, data, app):
        if not filename.lower().endswith((".tb", ".tbx", ".zip")):
            raise ValueError("Wähle eine .tb-, .tbx- oder ZIP-Datei.")
        filename = Path(filename).name
        files = normalize_files(quote(filename), data)
        source = {"id": "local-" + version_id(files)[:16], "provider": "local",
                  "title": Path(filename).stem, "app": app.strip()[:65] or "Unbekannt",
                  "author": "Lokale Datei", "systems": (), "models": (), "layout": "unknown", "starter": False}
        with self.lock:
            if source["id"] not in self.state["profiles"]:
                self.state["sources"].append(source)
                self.store(source, files, {}, {})
                self.save()
        return source["id"]

    def switch(self, key, digest):
        with self.lock:
            profile = self.state["profiles"].get(key, {})
            if digest not in profile.get("versions", {}):
                raise ValueError("Diese Preset-Version ist nicht gespeichert.")
            profile["current"] = digest
            self.save()

    def file(self, key, digest, slot):
        with self.lock:
            profile = self.state["profiles"].get(key, {})
            version = profile.get("versions", {}).get(digest or profile.get("current"))
            if not version or not 0 <= slot < len(version["files"]):
                raise ValueError("Die Preset-Datei wurde nicht gefunden.")
            item = version["files"][slot]
            return item, self.path / "files" / key / version["id"] / str(slot), version["id"]

    def preset_payload(self, key, digest, slot, adapted=False):
        source = self.get_source(key)
        item, path, digest = self.file(key, digest, slot)
        if not adapted:
            return item["filename"], path.read_bytes()
        with self.lock:
            label = self.state["profiles"][key].get("metadata", {}).get("app") or source["app"]
            payload, _ = self.photoshop_repair(label, key, digest, item)
        if payload is None:
            raise ValueError("Für dieses Tastaturlayout gibt es keine angepasste Datei.")
        return Path(item["filename"]).stem + " - Pinsel-Fix.tb", payload

    def prepare_import(self, key, slot):
        source = self.get_source(key)
        source.update(self.state["profiles"].get(key, {}).get("metadata", {}))
        if not self.compatible(source):
            raise ValueError("Das Preset passt zu einem anderen System oder Modell.")
        item, path, digest = self.file(key, None, slot)
        if item["format"] != ".tb":
            raise ValueError("Für .tbx-Dateien verwende den Teilen-Dialog der TourBox-App auf dem Tablet.")
        directory = self.path / "TourBox-Import" / key / digest[:12]
        with self.lock:
            self.input = layout(self.preferences()["layout"])
            adapted, _ = self.photoshop_repair(source["app"], key, digest, item)
        if not adapted:
            return prepare_file(path, directory, item["filename"])
        with tempfile.TemporaryDirectory(dir=self.path) as scratch:
            repair = Path(scratch) / "adapted.tb"
            repair.write_bytes(adapted)
            return prepare_file(repair, directory, Path(item["filename"]).stem + " - Pinsel-Fix.tb")

    def install(self, key, slot, digest=None):
        source = self.get_source(key)
        if not self.compatible(source):
            raise ValueError("Das Preset passt zu einem anderen System oder Modell.")
        if not self.console_lock.acquire(blocking=False):
            raise ValueError("Ein TourBox-Import läuft bereits.")
        try:
            target = console_install.environment()
            if target is None:
                raise ValueError("Direktinstallation benötigt eine unterstützte, eingerichtete TourBox Console.")
            if source["provider"] in REMOTE_PROVIDERS:
                self.update_one(source, only_missing=True)
            elif source["provider"] == "console":
                with self.lock:
                    self.load_console_sources()
            with self.lock:
                profile = self.state["profiles"].get(key, {})
                current = profile.get("versions", {}).get(profile.get("current"))
                if current is None:
                    raise ValueError(profile.get("error") or "Das Preset ist derzeit nicht verfügbar.")
                if digest is not None and current["id"] != digest:
                    raise ValueError("Die ausgewählte Preset-Version hat sich geändert. Wähle sie erneut aus.")
                metadata = profile.get("metadata", {})
                if not self.compatible({**source, **metadata}):
                    raise ValueError("Die Quelle nennt ein anderes TourBox-Modell.")
                label = metadata.get("app") or source["app"]
                processes = self.console_targets.get(app_key(label))
                if not processes:
                    raise ValueError("Die installierte Ziel-App konnte für die Verknüpfung nicht aufgelöst werden.")
                if slot is None:
                    candidates = [item["slot"] for item in current["files"]
                                  if self.inspect_file(key, current["id"], item)[1]]
                    if len(candidates) != 1:
                        raise ValueError("Wähle eine passende Datei unter Belegung ansehen.")
                    slot = candidates[0]
                item, file, _ = self.file(key, current["id"], slot)
                if item["format"] != ".tb":
                    raise ValueError("Dieses Tablet-Preset verwendet den Teilen-Dialog der TourBox-App.")
                self.input = layout(self.preferences()["layout"])
                self.input_at = time.monotonic()
                repaired, repairs = self.photoshop_repair(label, key, current["id"], item)
            result = console_install.install(repaired or file.read_bytes(), label, processes, target)
            with self.lock:
                self.next_console_check = 0
            return {**result, "repairs": repairs} if repairs else result
        finally:
            self.console_lock.release()

    def check_blender(self, key, slot):
        source = self.get_source(key)
        with self.lock:
            label = self.state["profiles"].get(key, {}).get("metadata", {}).get("app") or source["app"]
        if label != "Blender":
            raise ValueError("Der automatische App-Abgleich ist derzeit für Blender verfügbar.")
        if not self.testing.acquire(blocking=False):
            raise ValueError("Blender wird bereits geprüft.")
        try:
            file, _, digest = self.file(key, None, slot)
            result = blender_check(file, starter=key == "blender-starter")
            with self.lock:
                self.app_version["Blender"] = result["version"]
                self.state["profiles"][key]["test"] = {
                    **result, "digest": digest, "slot": slot, "date": now(), "layout": self.input["effective"],
                }
                self.save()
            return result
        finally:
            self.testing.release()

    def check_photoshop(self, key, slot):
        source = self.get_source(key)
        with self.lock:
            profile = self.state["profiles"].get(key, {})
            label = profile.get("metadata", {}).get("app") or source["app"]
            if app_key(label) != "photoshop":
                raise ValueError("Diese Prüfung ist für Photoshop-Presets verfügbar.")
            item, path, digest = self.file(key, None, slot)
            if item["format"] != ".tb":
                raise ValueError("Wähle ein Photoshop-Preset für den Desktop.")
            keyboard = layout(self.preferences()["layout"])["effective"]
            language = self.photoshop_language()
            version, results = photoshop.check_bindings(path, keyboard, OS, language)
            try:
                active = console_install.active_table(self.console[0], self.console_targets.get("photoshop", ())) if self.console else None
            except (OSError, ValueError, ParseError):
                active = None
            for row in results:
                row["active"] = (active[row["code"]].hex() == row["planned"]) if active else None
            report = {"digest": digest, "slot": slot, "layout": keyboard, "language": language,
                      "version": version, "results": results, "date": now(), "manual": {}}
            previous = profile.get("brushCheck", {})
            if all(previous.get(field) == report[field] for field in ("digest", "slot", "layout", "language", "version", "results")):
                report["manual"] = previous.get("manual", {})
            profile["brushCheck"] = report
            self.save()
            return report

    def confirm_brush(self, key, slot, code, works):
        with self.lock:
            _, _, digest = self.file(key, None, slot)
            report = self.state["profiles"][key].get("brushCheck", {})
            if (report.get("digest") != digest or report.get("slot") != slot
                    or report.get("language") != self.photoshop_language()
                    or report.get("layout") != layout(self.preferences()["layout"])["effective"]
                    or not any(row["code"] == code for row in report.get("results", ()))):
                raise ValueError("Prüfe das Photoshop-Preset erneut.")
            report["manual"][str(code)] = bool(works)
            self.save()

    def mark_control(self, key, slot, button, works):
        if button not in BUTTONS:
            raise ValueError("Dieses Bedienelement ist unbekannt.")
        _, _, digest = self.file(key, None, slot)
        with self.lock:
            layout_key = self.input["effective"]
            marks = self.state["profiles"][key].setdefault("manual", {})
            marks[digest + ":" + str(slot) + ":" + layout_key + ":" + button] = bool(works)
            self.save()


def make_handler(library, token):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            pass

        def send_payload(self, data, status=200, mime="application/json; charset=utf-8", filename=None,
                         cache_control="no-store"):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", cache_control)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
            if filename:
                self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(filename, safe=""))
            self.end_headers()
            self.wfile.write(data)

        def reply(self, body, status=200):
            self.send_payload(json.dumps(body, ensure_ascii=False).encode(), status)

        def host_allowed(self):
            return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

        def do_GET(self):
            if not self.host_allowed():
                return self.reply({"error": "Nur lokaler Zugriff ist verfügbar."}, 403)
            route = urlsplit(self.path).path
            if route == "/api/state":
                return self.reply({**library.snapshot(), "token": token})
            icon = re.fullmatch(r"/api/icon/([a-f0-9]{32})", route)
            if icon:
                data = library.app_icon(icon[1])
                return self.send_payload(data or b"", 200 if data else 404, mime="image/png",
                                         cache_control="private, max-age=3600" if data else "no-store")
            item = re.fullmatch(r"/api/file/([a-z0-9-]+)/([a-f0-9]{64})/(\d{1,2})", route)
            if item:
                try:
                    filename, payload = library.preset_payload(item[1], item[2], int(item[3]),
                                                                adapted=urlsplit(self.path).query == "adapted=1")
                    return self.send_payload(payload, mime="application/octet-stream", filename=filename)
                except (ValueError, OSError):
                    return self.reply({"error": "Datei nicht gefunden."}, 404)
            assets = {"/": ("index.html", "text/html"), "/ui.css": ("ui.css", "text/css"),
                      "/i18n.js": ("i18n.js", "text/javascript"),
                      "/app.js": ("app.js", "text/javascript")}
            if route in assets:
                name, mime = assets[route]
                return self.send_payload((ROOT / "web" / name).read_bytes(), mime=mime + "; charset=utf-8")
            self.reply({"error": "Seite nicht gefunden."}, 404)

        def do_POST(self):
            if not self.host_allowed() or not secrets.compare_digest(self.headers.get("X-Profile-Token", ""), token):
                return self.reply({"error": "Lokale Sitzung ungültig."}, 403)
            route = urlsplit(self.path).path
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 <= length <= MAX_DOWNLOAD:
                    raise ValueError("Die Anfrage ist zu groß.")
                data = self.rfile.read(length)
                if route == "/api/local":
                    from urllib.parse import unquote
                    key = library.local(unquote(self.headers.get("X-Filename", "")), data,
                                        unquote(self.headers.get("X-App", "")))
                    return self.reply({"id": key})
                fields = json.loads(data or b"{}")
                key = fields.get("id")
                if route == "/api/refresh":
                    with library.lock:
                        library.load_console_sources()
                    gallery = library.refresh_gallery(force=True) if not key else False
                    downloads = library.refresh(force=True, key=key)
                    return self.reply({"started": gallery or downloads})
                if route == "/api/scan":
                    with library.lock:
                        library.apps, library.icon_paths, library.icon_urls = library.scan_apps()
                        library.console_targets = console_install.installed_targets(library.apps)
                        library.next_console_check = 0
                    return self.reply({"ok": True})
                if route == "/api/settings":
                    library.settings(fields)
                elif route == "/api/add":
                    key = library.add(fields)
                    return self.reply({"id": key, "started": library.refresh(force=True, key=key)})
                elif route == "/api/follow":
                    source = library.get_source(key)
                    if source["provider"] in {"bundled", "local", "console"}:
                        raise ValueError("Lokale Dateien haben kein Abonnement.")
                    with library.lock:
                        library.state["subscriptions"][key] = bool(fields.get("enabled"))
                        library.save()
                    if fields.get("enabled"):
                        library.refresh(force=True, key=key)
                elif route == "/api/version":
                    library.switch(key, fields["version"])
                elif route == "/api/test":
                    return self.reply(library.check_blender(key, int(fields.get("slot", 0))))
                elif route == "/api/check-photoshop":
                    return self.reply(library.check_photoshop(key, int(fields.get("slot", 0))))
                elif route == "/api/confirm-brush":
                    library.confirm_brush(key, int(fields.get("slot", 0)), int(fields["code"]), fields["works"])
                elif route == "/api/handoff":
                    return self.reply(library.prepare_import(key, int(fields.get("slot", 0))))
                elif route == "/api/install":
                    slot = fields.get("slot")
                    return self.reply(library.install(key, None if slot is None else int(slot), fields.get("version")))
                elif route == "/api/mark":
                    library.mark_control(key, int(fields.get("slot", 0)), fields["button"], fields["works"])
                elif route == "/api/quit":
                    threading.Thread(target=self.server.shutdown, daemon=True).start()
                else:
                    return self.reply({"error": "Aktion nicht gefunden."}, 404)
                self.reply({"ok": True})
            except (OSError, ValueError, KeyError, TypeError, RuntimeError, BadZipFile, ParseError) as error:
                self.reply({"error": str(error)[:240]}, 400)
            except Exception:
                self.reply({"error": "Die Aktion konnte nicht abgeschlossen werden."}, 500)
                raise
    return Handler


def main():
    parser = argparse.ArgumentParser(description="Lokale Preset-Bibliothek für TourBox")
    parser.add_argument("--data-dir", type=Path, default=default_data_dir())
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--launcher", action="store_true")
    args = parser.parse_args()
    connection = args.data_dir / "session.url"
    with lock_library(args.data_dir) as acquired:
        if not acquired:
            for _ in range(25):
                if connection.exists():
                    url = connection.read_text(encoding="ascii").strip()
                    if url.startswith("http://127.0.0.1:"):
                        print(url, flush=True)
                        if not args.no_browser and not args.launcher:
                            webbrowser.open(url)
                        return
                time.sleep(0.1)
            raise SystemExit("Das Programm wird bereits gestartet.")
        connection.unlink(missing_ok=True)
        try:
            serve(args, connection)
        finally:
            connection.unlink(missing_ok=True)


def serve(args, connection):
    library = Library(args.data_dir)
    token = secrets.token_urlsafe(24)
    stopped = threading.Event()
    with ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(library, token)) as server:
        url = f"http://127.0.0.1:{server.server_port}/"
        temporary = connection.with_suffix(".tmp")
        temporary.write_text(url, encoding="ascii")
        temporary.replace(connection)
        print(url, flush=True)

        def updates():
            detected_versions = app_versions()
            with library.lock:
                library.app_version = detected_versions
            library.refresh_gallery()
            while not stopped.is_set():
                if library.preferences()["auto"]:
                    library.refresh_gallery()
                    library.refresh()
                stopped.wait(45)

        threading.Thread(target=updates, daemon=True).start()
        try:
            if args.launcher:
                from launcher_windows import run_launcher
                service = threading.Thread(target=server.serve_forever, daemon=True)
                service.start()
                try:
                    run_launcher(url)
                finally:
                    server.shutdown()
                    service.join()
            else:
                if not args.no_browser:
                    threading.Thread(target=webbrowser.open, args=(url,), daemon=True).start()
                server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stopped.set()
            with library.refresh_lock:
                pass
            with library.gallery_lock:
                pass
            with library.console_lock:
                pass

if __name__ == "__main__":
    main()
