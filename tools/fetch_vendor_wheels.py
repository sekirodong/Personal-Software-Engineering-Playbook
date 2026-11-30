"""Fetch a pure-python or platform wheel from PyPI into tools/_vendor (no pip)."""
import io
import json
import os
import sys
import urllib.request
import zipfile

VENDOR = r"D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook\tools\_vendor"
os.makedirs(VENDOR, exist_ok=True)

def fetch(pkg: str, want: str) -> None:
    meta = json.load(urllib.request.urlopen(f"https://pypi.org/pypi/{pkg}/json", timeout=30))
    print(pkg, "latest", meta["info"]["version"])
    cands = [f for f in meta["urls"] if want in f["filename"]]
    if not cands:
        print("no wheel matching", want, [f["filename"] for f in meta["urls"]])
        return
    f = cands[0]
    print("downloading", f["filename"])
    data = urllib.request.urlopen(f["url"], timeout=120).read()
    print("bytes", len(data))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(VENDOR)
    print("extracted")

for pkg, want in [("PyYAML", "cp312-cp312-win_amd64"), ("pypdf", "py3-none-any")]:
    try:
        fetch(pkg, want)
    except Exception as exc:  # noqa: BLE001
        print("FAILED", pkg, type(exc).__name__, exc)

sys.path.insert(0, VENDOR)
try:
    import yaml
    print("yaml ok", yaml.__version__)
except Exception as exc:  # noqa: BLE001
    print("yaml import failed", exc)
try:
    import pypdf
    print("pypdf ok", pypdf.__version__)
except Exception as exc:  # noqa: BLE001
    print("pypdf import failed", exc)
