"""Bundle the 64-bit Windows runtime next to the shared app resources."""
import concurrent.futures
import hashlib
import io
import json
import tarfile
import urllib.request
from zipfile import ZipFile

PYTHON_PATH = "python313.zip\n.\nsite-packages\n../TourBox Helper.app/Contents/Resources\nimport site\n"
PACKAGES = (
    ("pywebview", "6.2.1", "py3-none-any.whl"),
    ("pythonnet", "3.2.1", "none-any.whl"),
    ("bottle", "0.13.5", "none-any.whl"),
    ("proxy-tools", "0.1.0", "tar.gz"),
    ("typing-extensions", "4.16.0", "none-any.whl"),
    ("clr-loader", "0.3.1", "none-any.whl"),
    ("cffi", "2.1.1", "cp313-cp313-win_amd64.whl"),
    ("pycparser", "3.12", "none-any.whl"),
)


def obtain(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read()


def wheel(package):
    name, version, suffix = package
    metadata = json.loads(obtain(f"https://pypi.org/pypi/{name}/{version}/json"))
    item = next(entry for entry in metadata["urls"] if entry["filename"].endswith(suffix))
    contents = obtain(item["url"])
    if hashlib.sha256(contents).hexdigest() != item["digests"]["sha256"]:
        raise ValueError(f"{name} download hash did not match PyPI")
    return name, item["filename"], contents


def build_runtime(destination):
    distribution = obtain("https://www.python.org/ftp/python/3.13.17/python-3.13.17-embed-amd64.zip")
    if hashlib.sha256(distribution).hexdigest() != "9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38":
        raise ValueError("Python download did not match the published archive checksum")
    print("Python distribution SHA-256", hashlib.sha256(distribution).hexdigest())
    destination.mkdir(parents=True, exist_ok=True)
    with ZipFile(io.BytesIO(distribution)) as archive:
        archive.extractall(destination)
    (destination / "python313._pth").write_text(PYTHON_PATH, encoding="ascii")
    site = destination / "site-packages"
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        for name, filename, content in pool.map(wheel, PACKAGES):
            if filename.endswith(".whl"):
                with ZipFile(io.BytesIO(content)) as archive:
                    archive.extractall(site)
            else:
                with tarfile.open(fileobj=io.BytesIO(content)) as archive:
                    prefix = "proxy_tools-0.1.0/"
                    for item in archive.getmembers():
                        relative = item.name.removeprefix(prefix)
                        if not item.isfile() or not (relative in {"LICENSE", "COPYING"} or relative.startswith("proxy_tools/")):
                            continue
                    file = site / (relative if relative.startswith("proxy_tools/") else "proxy_tools/" + relative)
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.write_bytes(archive.extractfile(item).read())
            print(name, filename)
