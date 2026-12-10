"""Read application icons from the local inventory."""
from __future__ import annotations

import ctypes
import os
import subprocess
from functools import lru_cache

from system_info import OS


@lru_cache(maxsize=256)
def icon_png(path, index, modified, helper):
    if OS == "macOS" and helper:
        result = subprocess.run([helper, "--application-icon", str(path)], capture_output=True,
                                timeout=5, check=True)
        return result.stdout
    if OS == "Windows":
        return windows_png(path, index)
    return None


def windows_png(path, index):
    # The Windows launcher already includes the .NET bridge for WebView2.
    import clr
    from ctypes import wintypes

    clr.AddReference("System.Drawing")
    from System import IntPtr
    from System.Drawing import Icon
    from System.Drawing.Imaging import ImageFormat
    from System.IO import MemoryStream

    shell = ctypes.WinDLL("shell32")
    user = ctypes.WinDLL("user32")
    shell.ExtractIconExW.argtypes = [wintypes.LPCWSTR, ctypes.c_int, ctypes.POINTER(wintypes.HICON),
                                    ctypes.POINTER(wintypes.HICON), wintypes.UINT]
    shell.ExtractIconExW.restype = wintypes.UINT
    user.DestroyIcon.argtypes = [wintypes.HICON]
    user.DestroyIcon.restype = wintypes.BOOL
    handle = wintypes.HICON()
    if path.suffix.casefold() != ".ico" and (
        shell.ExtractIconExW(os.fspath(path), index, ctypes.byref(handle), None, 1) != 1 or not handle.value
    ):
        return None
    try:
        icon = Icon.FromHandle(IntPtr(handle.value)) if handle.value else Icon(os.fspath(path), 32, 32)
        try:
            bitmap = icon.ToBitmap()
            stream = MemoryStream()
            try:
                bitmap.Save(stream, ImageFormat.Png)
                return bytes(stream.ToArray())
            finally:
                stream.Dispose()
                bitmap.Dispose()
        finally:
            icon.Dispose()
    finally:
        if handle.value:
            user.DestroyIcon(handle)
