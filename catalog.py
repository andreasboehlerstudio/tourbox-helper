from __future__ import annotations

import ipaddress
import json
import re
import socket
from pathlib import PurePosixPath
from urllib.error import HTTPError
from urllib.parse import parse_qs, quote, unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from presets import DESKTOP_STARTERS

MAX_DOWNLOAD = 8 * 1024 * 1024
VENDOR = "https://www.tourboxtech.com"
GALLERY = VENDOR + "/de/presets/"
MODELS = ("Elite", "NEO", "Elite Plus")
ASSET_TYPES = (".tb", ".tbx", ".zip")


def gallery_entry(identifier, app, title, author, systems=("macOS", "Windows")):
    return {"id": "gallery-" + identifier, "provider": "gallery", "ref": identifier,
            "app": app, "title": title, "author": author, "systems": systems, "models": (),
            "page": GALLERY + "?presetShareId=" + identifier, "layout": "unknown", "starter": True}


MODEL_NAMES = re.compile(r"\b(elite\s+plus|elite\+|elite|neo|lite|original)\b(?!\+)", re.I)
MODEL_LABELS = {"elite plus": "Elite Plus", "elite+": "Elite Plus", "elite": "Elite",
                "eliteplus": "Elite Plus", "neo": "NEO", "lite": "Lite", "original": "Original"}
TITLE_MODEL = r"elite(?:\s*plus|\+)?|neo|lite"
TITLE_MODELS = re.compile(
    rf"(?<![a-z])(?:tourbox[ \t-]*|for[ \t]+)(?:青春版\s*)?((?:{TITLE_MODEL})"
    rf"(?:\s*(?:[/,&·]|and|und|和)\s*(?:{TITLE_MODEL}|plus))*)(?![a-z])", re.I)


def gallery_models(values, title):
    models = []
    for row in values or ():
        name = row.get("name", "") if isinstance(row, dict) else row
        if isinstance(name, str):
            name = re.sub(r"^tourbox\s*", "", name.strip(), flags=re.I)
            model = MODEL_LABELS.get(" ".join(name.casefold().split()))
            if model and model not in models:
                models.append(model)
    if models:
        return {"models": models, "modelSource": "TourBox-Galerie"}
    # A model in the title is useful as a hint. It may describe the creator's device.
    for group in TITLE_MODELS.findall(title):
        names = re.findall(rf"(?<![a-z])(?:{TITLE_MODEL}|plus)(?![a-z])", group, re.I)
        models.extend(MODEL_LABELS.get(" ".join(name.casefold().split()), "Elite Plus") for name in names)
    return {"modelHint": list(dict.fromkeys(models))} if models else {}


SOURCES = [
    {"id": "blender-starter", "provider": "bundled", "app": "Blender",
     "title": "Modellierung", "author": "Starter-Kit", "systems": ("macOS", "Windows"),
     "models": MODELS, "layout": "shared", "starter": True},
    *({"id": key, "provider": "bundled", "app": app, "title": title, "author": "Starter-Kit",
       "systems": ("macOS", "Windows"), "models": MODELS, "layout": "shared", "starter": True}
      for key, (app, title, _) in DESKTOP_STARTERS.items()),
    gallery_entry("1109864615698894848", "Blender", "Allgemeine Shortcuts", "lewdlime"),
    gallery_entry("1214217505669779456", "Premiere Pro", "Schnitt", "Film Riot"),
    gallery_entry("1075070736139423744", "DaVinci Resolve", "Schnitt & Farbkorrektur", "Vladislav Novickij", ("macOS",)),
    gallery_entry("1074812263266914304", "Photoshop", "Zeichnen & Pinsel", "Jenny Li"),
    gallery_entry("1075054475254829056", "After Effects", "Timeline & Keyframes", "xiaobao", ("macOS",)),
    gallery_entry("1074848199287640064", "Lightroom Classic", "Sichten & Entwickeln", "Kien Lam", ("macOS",)),
    gallery_entry("1099785719171387392", "Illustrator", "Pfade & Ansichten", "Studio mei design", ("macOS",)),
    gallery_entry('1099771530411380736', 'InDesign', 'Layout', 'macmonkey'),
    gallery_entry('1100048884526354432', 'Audition', 'Audiobearbeitung', 'Nathan J. Norman'),
    gallery_entry('1099792615051759616', 'Bridge', 'Dateien sichten', 'Tom'),
    gallery_entry('1176518762153775104', 'Chrome', 'Browsersteuerung', 'Pawuk', ("macOS",)),
    gallery_entry('1100133331149918208', 'Firefox', 'Browsersteuerung', 'RAFF', ("macOS",)),
    gallery_entry('1140788448374951936', 'Safari', 'Browsersteuerung', 'Andre', ("macOS",)),
    gallery_entry('1176517975914713088', 'Microsoft Teams', 'Microsoft Teams', 'Pawuk', ("macOS",)),
    gallery_entry('1176517442239860736', 'Microsoft Outlook', 'Outlook für Mac', 'Pawuk', ("macOS",)),
    gallery_entry('1100105087713415168', 'Microsoft PowerPoint', 'Präsentieren', 'Wonvy'),
    gallery_entry('1194547946201419776', 'Spotify', 'Wiedergabe', 'Blake Rea', ("macOS",)),
    {"id": "logic-yuichi", "provider": "direct", "app": "Logic Pro", "title": "Logic Pro",
     "author": "yuichibass", "systems": ("macOS",), "models": (), "layout": "jp",
     "ref": "https://raw.githubusercontent.com/yuichibass/tourboxlogic01/master/Logic_01.tb",
     "page": "https://github.com/yuichibass/tourboxlogic01", "starter": False},
    {"id": "monochrome-lab", "provider": "direct", "app": "Monochrome Lab Pro", "title": "Entwickeln",
     "author": "Monochrome Lab Pro", "systems": ("macOS",), "models": (),
     "layout": "unknown", "ref": "https://monochromelab.app/resources/downloads/Monochrome-Lab-Pro-TourBox.tb",
     "page": "https://monochromelab.app/resources/", "starter": False},
]


def require_public_https(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Bitte einen öffentlichen HTTPS-Link verwenden.")
    if parsed.port not in (443, None):
        raise ValueError("Die Quelle muss HTTPS über den Standardport anbieten.")
    if parsed.hostname.endswith((".local", ".internal", ".localhost")) or parsed.hostname == "localhost":
        raise ValueError("Die Quelle muss öffentlich erreichbar sein.")
    addresses = socket.getaddrinfo(parsed.hostname, 443, type=socket.SOCK_STREAM)
    if not addresses or any(not ipaddress.ip_address(row[4][0].split("%")[0]).is_global for row in addresses):
        raise ValueError("Die Quelle muss öffentlich erreichbar sein.")
    return parsed


class PublicRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, message, headers, new_url):
        require_public_https(new_url)
        return super().redirect_request(req, fp, code, message, headers, new_url)


def fetch(url, *, data=None, cache=None, accept=None):
    require_public_https(url)
    headers = {"User-Agent": "Profile-for-TourBox/0.1"}
    if data is not None:
        headers.update({"Content-Type": "application/json", "local": "en_US"})
    if accept:
        headers["Accept"] = accept
    if cache and cache.get("url") == url:
        if cache.get("etag"):
            headers["If-None-Match"] = cache["etag"]
        if cache.get("modified"):
            headers["If-Modified-Since"] = cache["modified"]
    request = Request(url, data=data, headers=headers)
    try:
        with build_opener(PublicRedirect()).open(request, timeout=14) as response:
            payload = response.read(MAX_DOWNLOAD + 1)
            if len(payload) > MAX_DOWNLOAD:
                raise ValueError("Der Preset-Download ist größer als 8 MB.")
            return payload, {"url": url, "etag": response.headers.get("ETag"),
                             "modified": response.headers.get("Last-Modified")}
    except HTTPError as error:
        if error.code == 304 and cache:
            return None, cache
        raise


def vendor_json(route, data):
    raw, _ = fetch(VENDOR + "/tbmall/preset/" + route, data=json.dumps(data).encode())
    result = json.loads(raw)
    if result.get("code") != 0:
        raise ValueError("Die TourBox-Galerie liefert derzeit keine Daten.")
    return result["result"]


def gallery_sources(records):
    seen = {source["id"] for source in SOURCES}
    sources = []
    for row in records:
        if not isinstance(row, dict):
            continue
        ref = str(row.get("presetId", ""))
        app, title, author = (row.get(key) for key in ("appName", "presetTitle", "author"))
        if not re.fullmatch(r"\d{10,22}", ref) or any(not isinstance(value, str) or not value.strip()
                                                   for value in (app, title)):
            continue
        systems = tuple(item for item in (row.get("systemList") or ()) if item in ("macOS", "Windows"))
        entry = gallery_entry(ref, app.strip()[:100], title.strip()[:180], str(author or "Community")[:100], systems)
        if entry["id"] in seen:
            continue
        seen.add(entry["id"])
        downloads = row.get("download")
        entry.update(starter=False, downloads=downloads if isinstance(downloads, int) else 0,
                     **gallery_models(row.get("deviceInfoList") or row.get("deviceList"), title))
        sources.append(entry)
    return sorted(sources, key=lambda source: -source["downloads"])


def fetch_gallery():
    records = []
    for page in range(1, 21):
        response = vendor_json("allPreset", {"page": page, "size": 200})
        items = response["records"]
        if not isinstance(items, list):
            raise ValueError("Die TourBox-Galerie lieferte eine ungültige Liste.")
        records.extend(items)
        if len(records) >= response["total"]:
            sources = gallery_sources(records)
            if not sources:
                raise ValueError("Die TourBox-Galerie lieferte keine Presets.")
            return sources
        if not items:
            break
    raise ValueError("Die TourBox-Galerie lieferte eine unvollständige Liste.")


def resolve(source):
    metadata = {}
    if source["provider"] == "gallery":
        info = vendor_json("presetDetail/" + source["ref"], {})
        target = info.get("fileS3") or info.get("fileOss")
        if not target:
            raise ValueError("Für dieses Preset ist kein Download verfügbar.")
        hostname = urlsplit(target).hostname
        if hostname not in {"cdn.tourboxtech.com", "cdn.tourboxtech.cn", "r.tourboxtech.com",
                            "tourbox-web-files.s3.us-west-2.amazonaws.com", "tourbox-files.oss-cn-hangzhou.aliyuncs.com"}:
            raise ValueError("Die TourBox-Galerie meldet eine unbekannte Download-Domain.")
        metadata = {"remoteTitle": info.get("presetTitle", "").strip(), "author": info.get("author") or source["author"]}
        if source["app"] == "Unbekannt":
            metadata["app"] = (info.get("appInfo") or {}).get("name") or source["app"]
        metadata["languages"] = [row["name"] for row in (info.get("langInfoList") or [])
                                 if isinstance(row, dict) and isinstance(row.get("name"), str)]
        metadata.update(gallery_models(info.get("deviceInfoList"), metadata["remoteTitle"]))
        return quote(target, safe=":/?%&=+#"), metadata

    if source["provider"] == "release":
        raw, _ = fetch("https://api.github.com/repos/" + source["ref"] + "/releases/latest",
                       accept="application/vnd.github+json")
        release = json.loads(raw)
        assets = [asset for asset in release.get("assets", []) if asset["name"].lower().endswith(ASSET_TYPES)]
        if source.get("asset"):
            assets = [asset for asset in assets if asset["name"] == source["asset"]]
        if len(assets) != 1:
            raise ValueError("Bitte den Dateinamen eines Preset-Assets im Release angeben.")
        return assets[0]["browser_download_url"], {"remoteVersion": release["tag_name"]}

    return source["ref"], metadata


def custom_source(fields):
    url = str(fields.get("url", "")).strip()
    parsed = require_public_https(url)
    title = str(fields.get("title", "")).strip()[:100]
    app = str(fields.get("app", "")).strip()[:65] or "Unbekannt"
    identifier = parse_qs(parsed.query).get("presetShareId", [""])[0]
    info = {"app": app, "author": "Community", "page": url, "ref": url,
            "layout": "unknown", "systems": (), "models": (), "starter": False}
    release = re.fullmatch(r"/([\w.-]+)/([\w.-]+)/releases(?:/latest)?/?", parsed.path)
    if parsed.hostname in {"www.tourboxtech.com", "tourboxtech.com"} and re.fullmatch(r"\d{10,22}", identifier):
        info.update({"provider": "gallery", "ref": identifier, "title": title or "TourBox-Galerie"})
    elif parsed.hostname == "github.com" and release:
        info.update({"provider": "release", "ref": "/".join(release.groups()), "title": title or release[2],
                     "asset": str(fields.get("asset", "")).strip()[:120]})
    elif parsed.path.lower().endswith(ASSET_TYPES):
        info.update({"provider": "direct", "title": title or unquote(PurePosixPath(parsed.path).stem)})
    else:
        raise ValueError("Verwende einen TourBox-Teil-Link, einen .tb/.tbx/.zip-Download oder eine GitHub-Releases-Seite.")
    return info
