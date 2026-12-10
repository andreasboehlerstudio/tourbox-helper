"""Prepare the file for TourBox Console's documented desktop import dialog."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from system_info import OS, program_roots


def console_target():
    if OS == "macOS":
        return next((root / "TourBox Console.app" for root in program_roots()
                     if (root / "TourBox Console.app").is_dir()), None)
    if OS == "Windows":
        paths = ("TourBox*/TourBox Console.exe", "TourBox*/TourBoxConsole.exe",
                 "TourBox*/TourBox Console/TourBox Console.exe")
        matches = [path for root in program_roots() for pattern in paths for path in root.glob(pattern)
                   if path.is_file()]
        preferred = [path for path in matches if path.with_name("LibTW.dec").is_file()]
        return next(iter(preferred or matches), None)
    return None


def open_console():
    target = console_target()
    if not target:
        return False
    if OS == "macOS":
        result = subprocess.run(["/usr/bin/open", "-a", str(target)], capture_output=True, timeout=5)
        return result.returncode == 0
    if OS == "Windows":
        os.startfile(str(target))
        return True
    return False


def prepare_file(source: Path, destination: Path, original_name: str):
    destination.mkdir(parents=True, exist_ok=True)
    file_name = Path(original_name.replace("\\", "/")).name
    result = destination / file_name
    with tempfile.NamedTemporaryFile(dir=destination, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        shutil.copyfile(source, temporary)
        temporary.replace(result)
    finally:
        temporary.unlink(missing_ok=True)
    absolute = str(result.resolve())
    try:
        if OS == "macOS":
            copied = subprocess.run(["/usr/bin/pbcopy"], input=absolute.encode("utf-8"), timeout=3).returncode == 0
        elif OS == "Windows":
            copied = subprocess.run(["clip.exe"], input=absolute.encode("utf-16"), timeout=3).returncode == 0
        else:
            copied = False
    except (OSError, subprocess.SubprocessError):
        copied = False
    try:
        opened = open_console()
    except (OSError, subprocess.SubprocessError):
        opened = False
    return {"path": absolute, "opened": opened, "copied": copied}
