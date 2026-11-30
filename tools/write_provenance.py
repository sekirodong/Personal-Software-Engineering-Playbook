"""Write sources/official-provenance.json: provenance record for standards inputs.

Reads the source pack and official downloads; computes hashes; never modifies inputs.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

PROJ = Path(r"D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook")
PACK = Path(
    r"D:\AI\AI\dsh-blue\开发协议\engineering_standards_download_helper"
    r"\engineering_source_helper\engineering-standards-sources"
)
OUT = PROJ / "sources" / "official-provenance.json"


def fsha(p: Path) -> dict:
    b = p.read_bytes()
    return {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def tree_sha(root: Path) -> dict:
    rows = []
    for p in sorted(root.rglob("*")):
        if p.is_file():
            data = p.read_bytes().replace(b"\r\n", b"\n")
            rows.append(p.relative_to(root).as_posix() + "\0" + hashlib.sha256(data).hexdigest())
    blob = "\n".join(rows).encode("utf-8")
    return {"files": len(rows), "tree_sha256": hashlib.sha256(blob).hexdigest()}


samm_root = PACK / "OWASP-SAMM-core-YAML-source" / "core-develop" / "model"
google_root = PACK / "Google-Engineering-Practices-Markdown" / "eng-practices-master"

record = {
    "generated_at": "2026-11-25T21:00:00+08:00",
    "project_root": str(PROJ),
    "source_pack_root": str(PACK),
    "path_convention": "Paths starting with sources/ are project-relative; every other file path is relative to source_pack_root.",
    "note": "Originals under 开发协议/ were treated as read-only. Official supplements were downloaded from the URLs listed here.",
    "standards": [
        {
            "id": "nist-ssdf-1.1",
            "title": "NIST SP 800-218, Secure Software Development Framework (SSDF) Version 1.1",
            "version": "1.1 (final, February 2022)",
            "official_page": "https://csrc.nist.gov/pubs/sp/800/218/final",
            "doi": "10.6028/NIST.SP.800-218",
            "license": "US Government work; not subject to copyright in the United States (stated in the document front matter)",
            "files": {
                "pdf": {"path": "sources/official/NIST.SP.800-218.pdf",
                        "source_url": "https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf",
                        **fsha(PROJ / "sources/official/NIST.SP.800-218.pdf")},
                "table_xlsx": {"path": "sources/official/NIST.SP.800-218.ssdf-table.xlsx",
                               "source_url": "https://csrc.nist.gov/files/pubs/sp/800/218/final/docs/nist.sp.800-218.ssdf-table.xlsx",
                               **fsha(PROJ / "sources/official/NIST.SP.800-218.ssdf-table.xlsx")},
                "pack_community_markdown": {
                    "path": "NIST-SSDF-1.1-community-markdown.md",
                    "source_url": "https://raw.githubusercontent.com/time4tea/nist-ssdf-markdown/main/NIST.SP.800-218.md",
                    "authoritative": False,
                    "limitations": "Community transcription; Table 1 replaced by a missing nist-ssdf-practices.md pointer; Appendix A removed.",
                    **fsha(PACK / "NIST-SSDF-1.1-community-markdown.md")},
            },
            "verification": "CSRC page lists final 2022-02 (draft 2021-09-30, final 2022-02-03), supersedes CSWP 13; PDF metadata DOI/PublicationDate match; XLSX has 42 active tasks and 19 practices.",
        },
        {
            "id": "owasp-asvs-5.0.0",
            "title": "OWASP Application Security Verification Standard",
            "version": "5.0.0 (released 2025-05-30)",
            "official_page": "https://github.com/OWASP/ASVS/releases/tag/v5.0.0_release",
            "tag": "v5.0.0_release",
            "license": "CC BY-SA 4.0 (repository LICENSE.md)",
            "files": {
                "json": {"path": "OWASP-ASVS-5.0.0-en.json",
                         "source_url": "https://raw.githubusercontent.com/OWASP/ASVS/v5.0.0_release/5.0/docs_en/OWASP_Application_Security_Verification_Standard_5.0.0_en.json",
                         **fsha(PACK / "OWASP-ASVS-5.0.0-en.json")},
                "csv": {"path": "OWASP-ASVS-5.0.0-en.csv",
                        "source_url": "https://raw.githubusercontent.com/OWASP/ASVS/v5.0.0_release/5.0/docs_en/OWASP_Application_Security_Verification_Standard_5.0.0_en.csv",
                        **fsha(PACK / "OWASP-ASVS-5.0.0-en.csv")},
                "release_asset_csv": {"path": "sources/official/ASVS-5.0.0-release-asset-en.csv",
                                      "source_url": "https://github.com/OWASP/ASVS/releases/download/v5.0.0_release/OWASP_Application_Security_Verification_Standard_5.0.0_en.csv",
                                      **fsha(PROJ / "sources/official/ASVS-5.0.0-release-asset-en.csv")},
            },
            "verification": "Downloaded via branch ref v5.0.0; byte-identical to tag v5.0.0_release files. JSON/CSV/Markdown all 345 requirements with zero content differences.",
        },
        {
            "id": "owasp-samm-2.2.0",
            "title": "OWASP Software Assurance Maturity Model (SAMM)",
            "version": "core develop @ bc2b5474; latest release v2.2.0 (2026-07-06)",
            "official_page": "https://github.com/owaspsamm/core/releases/tag/v2.2.0",
            "license": "CC BY-SA 4.0",
            "files": {
                "model_tree": {"path": "OWASP-SAMM-core-YAML-source/core-develop/model",
                               **tree_sha(samm_root)},
                "ai_guide": {"path": "OWASP-SAMM-AI-Assisted-Development.md",
                             "source_url": "https://raw.githubusercontent.com/owaspsamm/website/main/content/en/docs/guides/ai-assisted-development.md",
                             "last_commit": "10aa06fee5ba72cb21d7f58758481ce5d205808a (2026-10-13)",
                             **fsha(PACK / "OWASP-SAMM-AI-Assisted-Development.md")},
            },
            "verification": "302 YAML files parse; no duplicate GUIDs; no broken references; 45 practice levels x 2 activities; 90 questions. Content equals v2.2.0 except 4 trailing-whitespace lines.",
        },
        {
            "id": "google-eng-practices",
            "title": "Google Engineering Practices Documentation (archived)",
            "version": "master, archived; last push 2024-09-19",
            "official_page": "https://github.com/google/eng-practices",
            "license": "CC BY 3.0",
            "files": {
                "repo_tree": {"path": "Google-Engineering-Practices-Markdown/eng-practices-master",
                              **tree_sha(google_root)},
            },
            "verification": "GitHub API archived=true; 14 Markdown files; 54 internal links, 0 broken. Archive date not exposed by API (SOURCE-README claim 2025-11-21 unverified).",
        },
    ],
}

OUT.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
print("wrote", OUT)
print(json.dumps({s["id"]: [k for k in s["files"]] for s in record["standards"]}, indent=1))
