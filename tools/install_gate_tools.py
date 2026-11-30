"""Install local, project-scoped gate tools (no system changes).

- gitleaks.exe  -> tools/bin/gitleaks.exe
- ruff.exe      -> tools/bin/ruff.exe
- pytest + deps -> tools/_vendor

Downloads from GitHub Releases and PyPI. Re-runs are safe; existing files are replaced.
"""
from __future__ import annotations

import io
import json
import os
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(r"D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook")
BIN = ROOT / "tools" / "bin"
VENDOR = ROOT / "tools" / "_vendor"
BIN.mkdir(parents=True, exist_ok=True)
VENDOR.mkdir(parents=True, exist_ok=True)


def get(url: str, timeout: int = 120) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "dsh-playbook-installer"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def pypi_wheel(pkg: str, match: str) -> Path:
    meta = json.loads(get(f"https://pypi.org/pypi/{pkg}/json"))
    version = meta["info"]["version"]
    cands = [f for f in meta["urls"] if match in f["filename"] and f["filename"].endswith(".whl")]
    if not cands:
        raise SystemExit(f"no wheel for {pkg} matching {match}")
    f = cands[0]
    print(f"{pkg} {version}: {f['filename']}")
    data = get(f["url"])
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        z.extractall(VENDOR)
    return VENDOR


def ruff_binary() -> None:
    meta = json.loads(get("https://pypi.org/pypi/ruff/json"))
    version = meta["info"]["version"]
    cands = [f for f in meta["urls"] if f["filename"].endswith("win_amd64.whl")]
    f = cands[0]
    print(f"ruff {version}: {f['filename']}")
    with zipfile.ZipFile(io.BytesIO(get(f["url"]))) as z:
        for name in z.namelist():
            if name.endswith("ruff.exe"):
                (BIN / "ruff.exe").write_bytes(z.read(name))
                return
    raise SystemExit("ruff.exe not found in wheel")


def gitleaks_binary() -> None:
    rel = json.loads(get("https://api.github.com/repos/gitleaks/gitleaks/releases/latest"))
    tag = rel["tag_name"]
    asset = next(a for a in rel["assets"] if "windows" in a["name"] and a["name"].endswith("x64.zip"))
    print(f"gitleaks {tag}: {asset['name']}")
    with zipfile.ZipFile(io.BytesIO(get(asset["browser_download_url"]))) as z:
        exe = next(n for n in z.namelist() if n.endswith("gitleaks.exe"))
        (BIN / "gitleaks.exe").write_bytes(z.read(exe))


def main() -> int:
    for pkg, match in [
        ("pytest", "py3-none-any"),
        ("pluggy", "py3-none-any"),
        ("iniconfig", "py3-none-any"),
        ("packaging", "py3-none-any"),
        ("pygments", "py3-none-any"),
    ]:
        pypi_wheel(pkg, match)
    ruff_binary()
    gitleaks_binary()
    for f in ["ruff.exe", "gitleaks.exe"]:
        p = BIN / f
        print(f"{f}: {p.stat().st_size} bytes")
    sys.path.insert(0, str(VENDOR))
    import pytest  # noqa: F401

    print("pytest:", pytest.__version__)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

