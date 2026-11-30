"""Compare local source-pack snapshots against official release refs.

Checks:
1. ASVS local files came from branch `v5.0.0`; compare with tag `v5.0.0_release`.
2. SAMM local snapshot came from branch `develop`; compare with tag `v2.2.0`.

Read-only for the source pack. Writes audit/ref-comparison.json.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
import urllib.request
from pathlib import Path

PACK = Path(
    r"D:\AI\AI\dsh-blue\开发协议\engineering_standards_download_helper"
    r"\engineering_source_helper\engineering-standards-sources"
)
OUT = Path(r"D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook\audit\ref-comparison.json")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str) -> bytes | None:
    try:
        return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
    except Exception as exc:  # noqa: BLE001
        print("fetch failed", url, exc)
        return None


def asvs_compare() -> dict:
    base = "https://raw.githubusercontent.com/OWASP/ASVS/v5.0.0_release/5.0/docs_en"
    files = {
        "OWASP-ASVS-5.0.0-en.json": "OWASP_Application_Security_Verification_Standard_5.0.0_en.json",
        "OWASP-ASVS-5.0.0-en.csv": "OWASP_Application_Security_Verification_Standard_5.0.0_en.csv",
    }
    out = {}
    for local_name, remote_name in files.items():
        local = (PACK / local_name).read_bytes()
        remote = fetch(f"{base}/{remote_name}")
        out[local_name] = {
            "local_sha256": sha(local),
            "release_tag_sha256": sha(remote) if remote else None,
            "identical_to_release_tag": bool(remote) and sha(remote) == sha(local),
            "local_bytes": len(local),
            "release_bytes": len(remote) if remote else None,
        }
    return out


def git(*args: str, cwd: Path | None = None) -> str:
    proc = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=600)
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def tree_hashes(root: Path, sub: str) -> dict[str, str]:
    """Hash text files with line endings normalized (git core.autocrlf would otherwise skew this)."""
    base = root / sub
    out = {}
    for p in sorted(base.rglob("*")):
        if p.is_file():
            data = p.read_bytes().replace(b"\r\n", b"\n")
            out[p.relative_to(base).as_posix()] = sha(data)
    return out


def samm_compare() -> dict:
    develop_root = PACK / "OWASP-SAMM-core-YAML-source" / "core-develop"
    tmp_root = Path(r"D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook\tools\_tmp")
    tmp_root.mkdir(parents=True, exist_ok=True)
    tmp_p = tmp_root / "samm-core-v2.2.0"
    if tmp_p.exists():
        subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(tmp_p)], capture_output=True, text=True)
    try:
        git("clone", "--quiet", "--depth", "1", "--branch", "v2.2.0",
            "https://github.com/owaspsamm/core", str(tmp_p))
        head = git("rev-parse", "HEAD", cwd=tmp_p).strip()
        tag = "v2.2.0"
        dev_model = tree_hashes(develop_root, "model")
        rel_model = tree_hashes(tmp_p, "model")
        only_dev = sorted(set(dev_model) - set(rel_model))
        only_rel = sorted(set(rel_model) - set(dev_model))
        changed = sorted(k for k in set(dev_model) & set(rel_model) if dev_model[k] != rel_model[k])
        return {
            "release_tag": tag,
            "release_commit": head,
            "develop_files": len(dev_model),
            "release_files": len(rel_model),
            "identical_files": len(dev_model) - len(only_dev) - len(changed),
            "only_in_develop_snapshot": only_dev,
            "only_in_release_tag": only_rel,
            "changed_files": changed,
            "model_identical": not only_dev and not only_rel and not changed,
            "root_files_only_in_develop": sorted(
                p.name for p in develop_root.iterdir() if p.is_file() and not (tmp_p / p.name).exists()
            ),
            "root_files_only_in_release": sorted(
                p.name for p in tmp_p.iterdir() if p.is_file() and not (develop_root / p.name).exists()
            ),
        }
    finally:
        subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", str(tmp_p)], capture_output=True, text=True)


def main() -> None:
    result = {"asvs": asvs_compare()}
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        result["samm"] = samm_compare()
    except Exception as exc:  # noqa: BLE001
        result["samm"] = {"error": f"{type(exc).__name__}: {exc}"}
    OUT.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
