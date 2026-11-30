"""Dependency vulnerability scan via OSV.dev (offline-tolerant).

Parses pinned requirements, queries https://api.osv.dev/v1/querybatch, and writes
artifacts/deps-osv.json. Exit codes: 0 clean, 1 findings, 3 network/unavailable.
"""
from __future__ import annotations

import argparse
import json
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

OSV = "https://api.osv.dev/v1/querybatch"
PIN = re.compile(r"^\s*([A-Za-z0-9_.\-]+)\s*==\s*([A-Za-z0-9_.\-+]+)\s*(?:#.*)?$")


def parse_requirements(path: Path) -> list[tuple[str, str]]:
    deps = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip() or line.strip().startswith("#") or line.startswith(("-", "git+", "http")):
            continue
        m = PIN.match(line)
        if m:
            deps.append((m.group(1), m.group(2)))
    return deps


def severity_of(v: dict) -> str:
    db = (v.get("database_specific") or {}).get("severity")
    if isinstance(db, str) and db:
        return db.upper()
    for s in v.get("severity") or []:
        score = str(s.get("score", ""))
        if score:
            return "CVSS " + score[:60]
    return "UNKNOWN"


def query(deps: list[tuple[str, str]]) -> list[dict]:
    queries = [{"package": {"name": n, "ecosystem": "PyPI"}, "version": ver} for n, ver in deps]
    body = json.dumps({"queries": queries}).encode()
    req = urllib.request.Request(OSV, data=body, headers={"Content-Type": "application/json", "User-Agent": "playbook-dep-scan"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode())
    findings = []
    for (name, version), res in zip(deps, data.get("results", [])):
        for v in res.get("vulns", []) or []:
            findings.append(
                {
                    "package": name,
                    "version": version,
                    "id": v.get("id"),
                    "aliases": v.get("aliases", []),
                    "summary": (v.get("summary") or "")[:300],
                    "severity": severity_of(v),
                }
            )
    return findings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="requirements.txt")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out", default="artifacts/deps-osv.json")
    args = ap.parse_args()

    req = Path(args.file)
    if not req.exists():
        print(f"requirements file not found: {req}", flush=True)
        return 3
    deps = parse_requirements(req)
    out = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "file": str(req),
        "packages": len(deps),
        "source": OSV,
        "findings": [],
        "status": "ok",
    }
    try:
        out["findings"] = query(deps) if deps else []
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        out["status"] = "unavailable"
        out["error"] = f"{type(exc).__name__}: {exc}"
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"OSV unavailable: {out['error']}", flush=True)
        return 3

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    if out["findings"]:
        print(f"{len(out['findings'])} vulnerabilities in {len(deps)} pinned packages", flush=True)
        for f in out["findings"][:20]:
            print(f"  {f['package']}=={f['version']} {f['id']} [{f['severity']}] {f['summary'][:80]}", flush=True)
        return 1
    print(f"no known vulnerabilities in {len(deps)} pinned packages", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
