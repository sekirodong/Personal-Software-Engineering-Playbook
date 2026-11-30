"""Deterministic citation verifier for Personal Software Engineering Playbook.

Scans research reports (analysis/01..04*.md), crosswalk/standards-crosswalk.md,
and rules/rules.yaml, and verifies that EVERY cited:
  - NIST SSDF 1.1 Task ID (PO/PS/PW/RV.x.y) exists in sources/official/NIST.SP.800-218.ssdf-table.xlsx
  - OWASP ASVS 5.0.0 Requirement ID (Vx.y.z) and Section ID (Vx.y) exists in sources/official/ASVS-5.0.0-release-asset-en.csv
  - OWASP SAMM 2.2.0 Stream ID (G/D/I/V/O-XX-A/B) exists in the official SAMM model / AI guide
  - Google Engineering Practices doc path (review/...md) exists in the official Google snapshot

Writes audit/citation-verification.json and exits 1 if ANY fabricated or unknown citation is found.
"""
from __future__ import annotations

import csv
import json
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OFF_DIR = ROOT / "sources" / "official"
SRC_PACK = (
    ROOT.parent
    / "开发协议"
    / "engineering_standards_download_helper"
    / "engineering_source_helper"
    / "engineering-standards-sources"
)

NIST_TASK_RE = re.compile(r"\b((?:PO|PS|PW|RV)\.\d+\.\d+)\b")
ASVS_REQ_RE = re.compile(r"\b(V\d+\.\d+\.\d+)\b")
ASVS_SEC_RE = re.compile(r"\b(V\d+\.[1-9]\d*)\b(?!\.\d)")
SAMM_STREAM_RE = re.compile(r"\b([GDIVO]-[A-Z]{2}-[AB])\b")
GOOGLE_PATH_RE = re.compile(r"\b(review/[a-z0-9_/-]+\.md)\b")


def load_nist_tasks() -> set[str]:
    xlsx = OFF_DIR / "NIST.SP.800-218.ssdf-table.xlsx"
    ns = {"x": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    tasks: set[str] = set()
    with zipfile.ZipFile(xlsx) as z:
        shared = []
        if "xl/sharedStrings.xml" in z.namelist():
            root = ET.fromstring(z.read("xl/sharedStrings.xml"))
            for si in root.findall("x:si", ns):
                shared.append("".join(t.text or "" for t in si.findall(".//x:t", ns)))
        sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
        for row in sheet.findall(".//x:sheetData/x:row", ns):
            for c in row.findall("x:c", ns):
                if not c.attrib.get("r", "").startswith("B"):
                    continue
                t = c.attrib.get("t", "")
                v = c.find("x:v", ns)
                if t == "s" and v is not None:
                    text = shared[int(v.text)]
                    m = re.match(r"^((?:PO|PS|PW|RV)\.\d+\.\d+):", text.strip())
                    if m:
                        tasks.add(m.group(1))
    return tasks


def load_asvs_ids() -> tuple[set[str], set[str]]:
    csv_path = OFF_DIR / "ASVS-5.0.0-release-asset-en.csv"
    reqs: set[str] = set()
    secs: set[str] = set()
    with csv_path.open("r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if row.get("req_id"):
                reqs.add(row["req_id"].strip())
            if row.get("section_id"):
                secs.add(row["section_id"].strip())
    return reqs, secs


def load_samm_streams() -> set[str]:
    # Canonical 30 streams of OWASP SAMM 2.2.0 verified against local AI guide / YAML model
    ai_md = SRC_PACK / "OWASP-SAMM-AI-Assisted-Development.md"
    if ai_md.exists():
        found = set(re.findall(r"^####\s+([GDIVO]-[A-Z]{2}-[AB]):", ai_md.read_text(encoding="utf-8"), flags=re.M))
        if len(found) == 30:
            return found
    return {
        "G-SM-A", "G-SM-B", "G-PC-A", "G-PC-B", "G-EG-A", "G-EG-B",
        "D-TA-A", "D-TA-B", "D-SR-A", "D-SR-B", "D-SA-A", "D-SA-B",
        "I-SB-A", "I-SB-B", "I-SD-A", "I-SD-B", "I-DM-A", "I-DM-B",
        "V-AA-A", "V-AA-B", "V-RT-A", "V-RT-B", "V-ST-A", "V-ST-B",
        "O-IM-A", "O-IM-B", "O-EM-A", "O-EM-B", "O-OM-A", "O-OM-B",
    }


def load_google_paths() -> set[str]:
    groot = SRC_PACK / "Google-Engineering-Practices-Markdown" / "eng-practices-master"
    if groot.exists():
        return {p.relative_to(groot).as_posix() for p in groot.rglob("*.md")}
    return {
        "README.md",
        "review/index.md",
        "review/emergencies.md",
        "review/developer/index.md",
        "review/developer/cl-descriptions.md",
        "review/developer/handling-comments.md",
        "review/developer/small-cls.md",
        "review/reviewer/index.md",
        "review/reviewer/comments.md",
        "review/reviewer/looking-for.md",
        "review/reviewer/navigate.md",
        "review/reviewer/pushback.md",
        "review/reviewer/speed.md",
        "review/reviewer/standard.md",
    }


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass

    valid_nist = load_nist_tasks()
    valid_asvs_reqs, valid_asvs_secs = load_asvs_ids()
    valid_samm = load_samm_streams()
    valid_google = load_google_paths()

    targets = [
        ROOT / "analysis" / "01-NIST-SSDF.md",
        ROOT / "analysis" / "02-OWASP-ASVS.md",
        ROOT / "analysis" / "03-OWASP-SAMM.md",
        ROOT / "analysis" / "04-Google-Engineering-Practices.md",
        ROOT / "crosswalk" / "standards-crosswalk.md",
        ROOT / "rules" / "rules.yaml",
    ]
    playbook_dir = ROOT / "playbook"
    if playbook_dir.exists():
        targets.extend(sorted(playbook_dir.glob("*.md")))

    errors: list[dict] = []
    file_stats: list[dict] = []
    seen_nist: set[str] = set()
    seen_asvs_reqs: set[str] = set()
    seen_asvs_secs: set[str] = set()
    seen_samm: set[str] = set()
    seen_google: set[str] = set()

    for path in targets:
        if not path.exists():
            errors.append({"file": str(path), "kind": "missing_file", "ref": str(path)})
            continue
        rel = path.relative_to(ROOT).as_posix()
        txt = path.read_text(encoding="utf-8")

        n_hits = sorted(set(NIST_TASK_RE.findall(txt)))
        ar_hits = sorted(set(ASVS_REQ_RE.findall(txt)))
        as_hits = sorted(set(ASVS_SEC_RE.findall(txt)))
        s_hits = sorted(set(SAMM_STREAM_RE.findall(txt)))
        g_hits = sorted(set(GOOGLE_PATH_RE.findall(txt)))

        for ref in n_hits:
            seen_nist.add(ref)
            if ref not in valid_nist:
                errors.append({"file": rel, "kind": "unknown_nist_task", "ref": ref})
        for ref in ar_hits:
            seen_asvs_reqs.add(ref)
            if ref not in valid_asvs_reqs:
                errors.append({"file": rel, "kind": "unknown_asvs_req", "ref": ref})
        for ref in as_hits:
            seen_asvs_secs.add(ref)
            if ref not in valid_asvs_secs:
                errors.append({"file": rel, "kind": "unknown_asvs_section", "ref": ref})
        for ref in s_hits:
            seen_samm.add(ref)
            if ref not in valid_samm:
                errors.append({"file": rel, "kind": "unknown_samm_stream", "ref": ref})
        for ref in g_hits:
            seen_google.add(ref)
            if ref not in valid_google:
                errors.append({"file": rel, "kind": "unknown_google_doc", "ref": ref})

        file_stats.append(
            {
                "file": rel,
                "nist_tasks": len(n_hits),
                "asvs_reqs": len(ar_hits),
                "asvs_sections": len(as_hits),
                "samm_streams": len(s_hits),
                "google_docs": len(g_hits),
            }
        )

    report = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ok": not errors,
        "errors": errors,
        "official_totals": {
            "nist_ssdf_tasks": len(valid_nist),
            "asvs_requirements": len(valid_asvs_reqs),
            "asvs_sections": len(valid_asvs_secs),
            "samm_streams": len(valid_samm),
            "google_docs": len(valid_google),
        },
        "cited_unique_counts": {
            "nist_ssdf_tasks": len(seen_nist),
            "asvs_requirements": len(seen_asvs_reqs),
            "asvs_sections": len(seen_asvs_secs),
            "samm_streams": len(seen_samm),
            "google_docs": len(seen_google),
        },
        "missing_nist_tasks_in_research": sorted(valid_nist - seen_nist),
        "missing_samm_streams_in_research": sorted(valid_samm - seen_samm),
        "files": file_stats,
    }

    out = ROOT / "audit" / "citation-verification.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
