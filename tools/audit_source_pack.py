#!/usr/bin/env python3
"""Phase 1 source audit for the Personal Software Engineering Playbook.

Read-only: hashes and parses the downloaded standards pack, never modifies it.
Outputs:
  sources/source-manifest.csv   one row per file (path, size, sha256, kind)
  audit/source-audit.json       machine-readable audit findings

Usage:
  python tools/audit_source_pack.py [--pack DIR] [--with-yaml]
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

_VENDOR = Path(__file__).resolve().parent / "_vendor"
if _VENDOR.exists():
    sys.path.insert(0, str(_VENDOR))

TEXT_EXT = {".md", ".markdown", ".json", ".csv", ".yml", ".yaml", ".txt"}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def walk(pack: Path):
    for root, dirs, files in os.walk(pack):
        dirs.sort()
        for name in sorted(files):
            p = Path(root) / name
            yield p, p.relative_to(pack).as_posix()


def read_text(p: Path) -> tuple[str, dict]:
    raw = p.read_bytes()
    info = {"bytes": len(raw), "bom_utf8": raw.startswith(b"\xef\xbb\xbf")}
    try:
        text = raw.decode("utf-8-sig")
        info["utf8_ok"] = True
    except UnicodeDecodeError as exc:
        text = raw.decode("utf-8", errors="replace")
        info["utf8_ok"] = False
        info["utf8_error"] = str(exc)
    return text, info


def audit_asvs_json(path: Path) -> dict:
    data = json.loads(read_text(path)[0])
    reqs, ids, levels = [], [], Counter()
    dup = []
    seen = set()
    chapters = []
    for ch in data["Requirements"]:
        chapters.append(
            {
                "shortcode": ch["Shortcode"],
                "name": ch["Name"],
                "sections": len(ch["Items"]),
                "requirements": sum(len(s["Items"]) for s in ch["Items"]),
            }
        )
        for sec in ch["Items"]:
            for r in sec["Items"]:
                sid = r["Shortcode"]
                if sid in seen:
                    dup.append(sid)
                seen.add(sid)
                ids.append(sid)
                levels[str(r["L"])] += 1
                reqs.append(r)
    desc_chars = sum(len(r["Description"]) for r in reqs)
    return {
        "file": path.name,
        "version": data.get("Version"),
        "name": data.get("Name"),
        "chapters": len(data["Requirements"]),
        "sections": sum(c["sections"] for c in chapters),
        "requirements": len(reqs),
        "unique_ids": len(set(ids)),
        "duplicate_ids": sorted(set(dup)),
        "levels": dict(sorted(levels.items())),
        "description_chars": desc_chars,
        "chapter_table": chapters,
    }


def audit_asvs_csv(path: Path, json_ids: list[str]) -> dict:
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    header = list(rows[0].keys()) if rows else []
    ids = [r.get("#", r.get("Shortcode", "")) or "" for r in rows]

    def pick(r, *names):
        for n in names:
            if n in r and r[n] is not None:
                return r[n]
        return ""

    cmp = {"id_only_in_csv": [], "id_only_in_json": [], "description_mismatch": [], "level_mismatch": []}
    return {
        "file": path.name,
        "bom": bom,
        "header": header,
        "rows": len(rows),
        "duplicate_ids": sorted({i for i, c in Counter(ids).items() if c > 1 and i}),
        "comparison_vs_json": cmp,
        "_rows": rows,
        "_pick": None,
    }


def compare_asvs(csv_rows: list[dict], json_reqs: list[dict]) -> dict:
    def norm(s: str) -> str:
        return re.sub(r"\s+", " ", (s or "")).strip()

    def pick(row: dict, *names: str) -> str:
        for n in names:
            if n in row and row[n] is not None:
                return str(row[n])
        return ""

    csv_map = {}
    for r in csv_rows:
        rid = pick(r, "req_id", "#", "Shortcode", "id").strip()
        if rid:
            csv_map[rid] = r
    json_map = {r["Shortcode"].strip(): r for r in json_reqs}
    only_csv = sorted(set(csv_map) - set(json_map))
    only_json = sorted(set(json_map) - set(csv_map))
    desc_mis, level_mis = [], []
    for rid in sorted(set(csv_map) & set(json_map)):
        c, j = csv_map[rid], json_map[rid]
        if norm(pick(c, "req_description", "Description")) != norm(j["Description"]):
            desc_mis.append(rid)
        if pick(c, "L", "Level").strip() != str(j["L"]).strip():
            level_mis.append((rid, pick(c, "L", "Level"), j["L"]))
    return {
        "rows": len(csv_rows),
        "json_requirements": len(json_map),
        "id_only_in_csv": only_csv,
        "id_only_in_json": only_json,
        "description_mismatch": desc_mis,
        "level_mismatch": level_mis,
        "all_descriptions_identical": not desc_mis,
        "all_levels_identical": not level_mis,
    }


def audit_asvs_md(path: Path, json_count: int) -> dict:
    text, info = read_text(path)
    bullets = re.findall(r"^- \*\*(V\d+\.\d+\.\d+)\*\* \(Level (\d+)\):", text, flags=re.M)
    chapters = re.findall(r"^## (V\d+):", text, flags=re.M)
    return {
        "file": path.name,
        "bytes": info["bytes"],
        "requirements_rendered": len(bullets),
        "json_requirements": json_count,
        "matches_json_count": len(bullets) == json_count,
        "chapters_rendered": len(chapters),
    }


def audit_nist_community_md(path: Path) -> dict:
    text, info = read_text(path)
    lines = text.splitlines()
    task_ids = re.findall(r"\b(PO|PS|PW|RV)\.\d+\.\d+\b", text)
    practice_ids = re.findall(r"\((PO|PS|PW|RV)\.\d+\)", text)
    pointer = re.findall(r"\[nist-ssdf-practices\.md\]\(([^)]+)\)", text)
    headings = [l.strip("# ").strip() for l in lines if l.startswith("#")]
    phrase_hits = {
        p: text.count(p)
        for p in (
            "Table 1: The Secure Software Development Framework (SSDF) Version 1.1",
            "Removed in this Markdown Version",
            "This document defines version 1.1",
            "February 2022",
        )
    }
    return {
        "file": path.name,
        "bytes": info["bytes"],
        "lines": len(lines),
        "utf8_ok": info["utf8_ok"],
        "headings": len(headings),
        "has_table1_pointer": bool(pointer),
        "table1_pointer_target": pointer[0] if pointer else None,
        "task_id_occurrences": len(task_ids),
        "practice_id_occurrences": len(practice_ids),
        "phrase_hits": phrase_hits,
    }


def audit_nist_xlsx(path: Path) -> dict:
    import openpyxl

    wb = openpyxl.load_workbook(path, data_only=True)
    out = {"file": path.name, "sheets": wb.sheetnames}
    ws = wb["SSDF"]
    tasks, current_practice = [], None
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    for row_idx, row in enumerate(rows, start=2):
        practice_cell = (row[0] or "").strip() if isinstance(row[0], str) else row[0]
        task_cell = row[1] or ""
        if practice_cell:
            current_practice = practice_cell
        m = re.match(r"^((?:PO|PS|PW|RV)\.\d+\.\d+):", str(task_cell).strip())
        if m:
            tasks.append(
                {
                    "task_id": m.group(1),
                    "sheet_row": row_idx,
                    "practice": current_practice,
                    "text_chars": len(str(task_cell)),
                    "text_head": re.sub(r"\s+", " ", str(task_cell).strip())[:160],
                    "examples_chars": len(str(row[2] or "")),
                    "references_chars": len(str(row[3] or "")),
                }
            )
    ids = [t["task_id"] for t in tasks]
    groups = Counter(i.split(".")[0] for i in ids)
    practices = [r[0] for r in wb["Practices"].iter_rows(min_row=2, values_only=True) if r[0]]
    refs = [r[0] for r in wb["References"].iter_rows(min_row=2, values_only=True) if r[0]]
    group_rows = [r[0] for r in wb["Groups"].iter_rows(values_only=True) if r[0]]
    out.update(
        {
            "tasks": len(tasks),
            "unique_task_ids": len(set(ids)),
            "duplicate_task_ids": sorted({i for i, c in Counter(ids).items() if c > 1}),
            "groups": dict(sorted(groups.items())),
            "practices": len(practices),
            "references": len(refs),
            "group_descriptions": len(group_rows),
            "task_ids": ids,
            "task_table": tasks,
            "sheet_rows": {s.title: s.max_row for s in wb.worksheets},
        }
    )
    return out


def audit_samm_ai_md(path: Path) -> dict:
    text, info = read_text(path)
    lines = text.splitlines()
    fm = {}
    if lines and lines[0].strip() == "---":
        for line in lines[1:]:
            if line.strip() == "---":
                break
            if ":" in line:
                k, v = line.split(":", 1)
                fm[k.strip()] = v.strip()
    headings = [l.strip("# ").strip() for l in lines if re.match(r"^#{1,3} ", l)]
    links = sorted(set(re.findall(r"\]\((/[^)\s]+)\)", text)))
    kw = {
        "agent": len(re.findall(r"\bagent", text, flags=re.I)),
        "prompt injection": len(re.findall(r"prompt injection", text, flags=re.I)),
        "permission": len(re.findall(r"permission", text, flags=re.I)),
        "review": len(re.findall(r"\breview", text, flags=re.I)),
        "MUST": len(re.findall(r"\bMUST\b", text)),
    }
    return {
        "file": path.name,
        "bytes": info["bytes"],
        "lines": len(lines),
        "front_matter": fm,
        "headings": len(headings),
        "internal_links": len(links),
        "keywords": kw,
    }


def resolve_google_root(pack: Path) -> Path:
    """The GitHub zip contains one wrapper dir; locate the real repo root."""
    candidates = [pack / "Google-Engineering-Practices-Markdown"]
    candidates += sorted(p for p in (pack / "Google-Engineering-Practices-Markdown").glob("*") if p.is_dir())
    for c in candidates:
        if (c / "LICENSE").exists() or (c / "review").exists():
            return c
    raise SystemExit("Google eng-practices repo root not found")


def audit_google_repo(root: Path) -> dict:
    mds = sorted(root.rglob("*.md"))
    files = []
    internal_links, broken = [], []
    for p in mds:
        text, info = read_text(p)
        rel = p.relative_to(root).as_posix()
        words = len(re.findall(r"\S+", text))
        fm = text.startswith("---")
        files.append({"path": rel, "bytes": info["bytes"], "words": words, "front_matter": fm})
        for target in re.findall(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)", text):
            if target.startswith("http"):
                continue
            internal_links.append((rel, target))
            resolved = (p.parent / target).resolve()
            try:
                resolved.relative_to(root.resolve())
            except ValueError:
                continue
            if not resolved.exists():
                broken.append({"from": rel, "target": target})
    license_text = (root / "LICENSE").read_text(encoding="utf-8", errors="replace")[:1600]
    return {
        "markdown_files": len(files),
        "files": files,
        "internal_md_links": len(internal_links),
        "broken_internal_md_links": broken,
        "license_head": license_text.strip().splitlines()[0] if license_text.strip() else "",
        "has_readme": (root / "README.md").exists(),
        "readme_excerpt": (root / "README.md").read_text(encoding="utf-8", errors="replace")[:800]
        if (root / "README.md").exists()
        else "",
    }


def audit_samm_yaml(root: Path) -> dict:
    try:
        import yaml  # type: ignore
    except ModuleNotFoundError:
        return {"available": False, "reason": "PyYAML not installed"}
    model = root / "model"
    docs = {}
    parse_errors = []
    for p in sorted(model.rglob("*.yml")):
        try:
            docs[p.relative_to(model).as_posix()] = yaml.safe_load(p.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            parse_errors.append({"file": p.name, "error": str(exc)})
    by_kind = Counter(k.split("/")[0] for k in docs)
    ids = {}
    id_kind = {}
    dup_ids = []
    for k, d in docs.items():
        ident = (d or {}).get("id")
        if ident:
            if ident in ids:
                dup_ids.append((ident, ids[ident], k))
            ids[ident] = k
            id_kind[ident] = k.split("/")[0]
    # cross-reference validation
    refs_bad = []
    for k, d in docs.items():
        if not isinstance(d, dict):
            continue
        for field in ("function", "practice", "maturityLevel", "stream", "activity", "practiceLevel", "answerSet"):
            val = d.get(field)
            if isinstance(val, str) and re.fullmatch(r"[0-9a-f]{32}", val) and val not in ids:
                refs_bad.append({"file": k, "field": field, "target": val})
        related = d.get("relatedActivities")
        if isinstance(related, list):
            for r in related:
                if isinstance(r, str) and re.fullmatch(r"[0-9a-f]{32}", r) and r not in ids:
                    refs_bad.append({"file": k, "field": "relatedActivities", "target": r})
                elif isinstance(r, str) and id_kind.get(r) != "activities":
                    refs_bad.append({"file": k, "field": "relatedActivities(not-activity)", "target": r})
    counts = {
        "business_functions": len(list((model / "business_functions").glob("*.yml"))),
        "security_practices": len(list((model / "security_practices").glob("*.yml"))),
        "practice_levels": len(list((model / "practice_levels").glob("*.yml"))),
        "streams": len(list((model / "streams").glob("*.yml"))),
        "maturity_levels": len(list((model / "maturity_levels").glob("*.yml"))),
        "activities": len(list((model / "activities").glob("*.yml"))),
        "questions": len(list((model / "questions").glob("*.yml"))),
        "answer_sets": len(list((model / "answer_sets").glob("*.yml"))),
    }
    # structural counts: each practice level should carry two activities (A/B),
    # each practice two streams, each activity one question.
    activities = {k: d for k, d in docs.items() if k.startswith("activities/") and isinstance(d, dict)}
    questions = {k: d for k, d in docs.items() if k.startswith("questions/") and isinstance(d, dict)}
    acts_per_level = Counter(d.get("level") for d in activities.values())
    act_ids = {d.get("id"): k for k, d in activities.items()}
    q_act = Counter(d.get("activity") for d in questions.values())
    practices = {d.get("id"): d.get("name") for k, d in docs.items() if k.startswith("security_practices/") and isinstance(d, dict)}
    streams = {d.get("id"): d for k, d in docs.items() if k.startswith("streams/") and isinstance(d, dict)}
    per_practice = {}
    for pid, pname in practices.items():
        s_ids = [sid for sid, s in streams.items() if s.get("practice") == pid]
        s_acts = {sid: 0 for sid in s_ids}
        for aid, a in activities.items():
            if a.get("stream") in s_acts:
                s_acts[a["stream"]] += 1
        per_practice[pname or pid] = {
            "streams": len(s_ids),
            "activities_per_stream": sorted(s_acts.values()),
        }
    return {
        "available": True,
        "parsed_files": len(docs),
        "parse_errors": parse_errors,
        "by_kind": dict(sorted(by_kind.items())),
        "counts": counts,
        "duplicate_ids": dup_ids,
        "broken_references": refs_bad,
        "activities_per_practice_level": dict(acts_per_level),
        "questions_per_activity_distribution": dict(Counter(q_act.values())),
        "activities_without_question": sorted(act_ids[i] for i in act_ids if q_act.get(i, 0) == 0),
        "practice_structure": per_practice,
        "top_level_keys": {
            kind: sorted({key for k, d in docs.items() if k.startswith(kind) and isinstance(d, dict) for key in d})
            for kind in ("business_functions", "security_practices", "practice_levels", "streams", "activities", "questions", "answer_sets")
        },
    }


def audit_text_encodings(pack: Path) -> dict:
    stats = Counter()
    bad = []
    bom = []
    for p, rel in walk(pack):
        if p.suffix.lower() not in TEXT_EXT:
            stats["non_text_files"] += 1
            continue
        raw = p.read_bytes()
        stats["text_files"] += 1
        if raw.startswith(b"\xef\xbb\xbf"):
            bom.append(rel)
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            bad.append(rel)
            continue
        if "\r\n" in text:
            stats["crlf_files"] += 1
        if "\ufffd" in text:
            stats["replacement_char_files"] += 1
    return {
        "text_files": stats["text_files"],
        "non_text_files": stats["non_text_files"],
        "utf8_invalid": bad,
        "utf8_bom": bom,
        "files_with_crlf": stats["crlf_files"],
        "files_with_replacement_char": stats["replacement_char_files"],
    }


def compare_xlsx_to_pdf(xlsx: dict, pdf_text: str) -> dict:
    """Presence check only: every significant word of each task summary appears in the PDF text.

    PDF text extraction wraps and hyphenates lines, so ordered-substring matching is unreliable;
    this is a conservative content-presence check, not an exact text comparison.
    """
    words = set(re.findall(r"[a-z]{4,}", pdf_text.lower()))
    tasks = xlsx.get("task_table") or []
    weak = []
    for task in tasks:
        head = task["text_head"].split(":", 1)[1] if ":" in task["text_head"] else task["text_head"]
        toks = [w for w in re.findall(r"[a-z]{4,}", head.lower())][:12]
        missing = [w for w in toks if w not in words]
        if missing:
            weak.append({"task_id": task["task_id"], "missing_words": missing})
    return {
        "checked": len(tasks),
        "method": "bag-of-words presence in extracted PDF text (PDF line wrapping breaks exact substring matching)",
        "tasks_with_missing_words": weak,
        "all_present": not weak,
    }



def audit_pdf(path: Path) -> dict:
    """Verify the official PDF identity: metadata, page count, extractable text."""
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    meta = {k: str(v) for k, v in (reader.metadata or {}).items()}
    text = "\n".join((pg.extract_text() or "") for pg in reader.pages)
    words = len(re.findall(r"\S+", text))
    task_ids = sorted(set(re.findall(r"\b(?:PO|PS|PW|RV)\.\d+\.\d+\b", text)))
    return {
        "file": path.name,
        "pages": len(reader.pages),
        "metadata": meta,
        "text_chars": len(text),
        "text_words": words,
        "task_ids_found": len(task_ids),
        "sample_task_ids": task_ids[:10],
        "is_text_pdf": words > 2000,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--pack",
        default=r"D:\AI\AI\dsh-blue\开发协议\engineering_standards_download_helper\engineering_source_helper\engineering-standards-sources",
    )
    ap.add_argument("--out-dir", default=r"D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook")
    ap.add_argument("--with-yaml", action="store_true")
    args = ap.parse_args()

    pack = Path(args.pack)
    out_dir = Path(args.out_dir)
    (out_dir / "sources").mkdir(parents=True, exist_ok=True)
    (out_dir / "audit").mkdir(parents=True, exist_ok=True)

    manifest = []
    hashes = Counter()
    for p, rel in walk(pack):
        digest = sha256_file(p)
        hashes[digest] += 1
        kind = "dir" if p.is_dir() else ("text" if p.suffix.lower() in TEXT_EXT else "binary")
        manifest.append(
            {
                "path": rel,
                "ext": p.suffix.lower(),
                "bytes": p.stat().st_size,
                "sha256": digest,
                "kind": kind,
                "mtime": p.stat().st_mtime_ns,
            }
        )

    duplicates = [
        {"sha256": h, "paths": [m["path"] for m in manifest if m["sha256"] == h], "count": n}
        for h, n in hashes.items()
        if n > 1
    ]

    asvs_dir = pack
    json_path = asvs_dir / "OWASP-ASVS-5.0.0-en.json"
    csv_path = asvs_dir / "OWASP-ASVS-5.0.0-en.csv"
    md_path = asvs_dir / "OWASP-ASVS-5.0.0-en.md"

    asvs_json = audit_asvs_json(json_path)
    asvs_csv_rows = list(csv.DictReader(io.StringIO(read_text(csv_path)[0])))
    asvs_csv_meta = audit_asvs_csv(csv_path, [])
    json_reqs = [
        r
        for ch in json.loads(read_text(json_path)[0])["Requirements"]
        for s in ch["Items"]
        for r in s["Items"]
    ]
    asvs_csv_meta.pop("_rows", None)
    asvs_csv_meta.pop("_pick", None)
    asvs_csv_meta["comparison_vs_json"] = compare_asvs(asvs_csv_rows, json_reqs)
    asvs_md = audit_asvs_md(md_path, asvs_json["requirements"])

    result = {
        "pack_root": str(pack),
        "file_count": len(manifest),
        "total_bytes": sum(m["bytes"] for m in manifest),
        "duplicate_content": duplicates,
        "asvs": {"json": asvs_json, "csv": asvs_csv_meta, "markdown": asvs_md},
        "nist_community_markdown": audit_nist_community_md(pack / "NIST-SSDF-1.1-community-markdown.md"),
        "samm_ai_markdown": audit_samm_ai_md(pack / "OWASP-SAMM-AI-Assisted-Development.md"),
        "google": audit_google_repo(resolve_google_root(pack)),
    }
    official_dir = out_dir / "sources" / "official"
    xlsx = official_dir / "NIST.SP.800-218.ssdf-table.xlsx"
    if xlsx.exists():
        result["nist_official_xlsx"] = audit_nist_xlsx(xlsx)
    pdf = official_dir / "NIST.SP.800-218.pdf"
    if pdf.exists():
        try:
            result["nist_official_pdf"] = audit_pdf(pdf)
        except Exception as exc:  # noqa: BLE001
            result["nist_official_pdf"] = {"error": f"{type(exc).__name__}: {exc}"}
    txt = out_dir / "sources" / "derived" / "NIST.SP.800-218.extracted.txt"
    if txt.exists() and "nist_official_xlsx" in result:
        result["nist_xlsx_vs_pdf"] = compare_xlsx_to_pdf(
            result["nist_official_xlsx"], txt.read_text(encoding="utf-8")
        )

    result["text_encodings"] = audit_text_encodings(pack)

    if args.with_yaml:
        samm_root = pack / "OWASP-SAMM-core-YAML-source" / "core-develop"
        result["samm_yaml"] = audit_samm_yaml(samm_root)

    # manifest csv
    mpath = out_dir / "sources" / "source-manifest.csv"
    with mpath.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["path", "ext", "bytes", "sha256", "kind", "mtime"])
        w.writeheader()
        w.writerows(manifest)

    apath = out_dir / "audit" / "source-audit.json"
    apath.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k not in ("asvs", "google")}, indent=2)[:4000])
    print(f"\nwrote {mpath}\nwrote {apath}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

