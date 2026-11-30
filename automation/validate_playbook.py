"""Validate the playbook artifacts before deployment.

Checks rules.yaml, skills/*/SKILL.md frontmatter and required sections, and required
instruction files. Exit 1 on any error. Writes artifacts/validation.json.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENDOR = ROOT / "tools" / "_vendor"
if VENDOR.exists():
    sys.path.insert(0, str(VENDOR))
import yaml  # noqa: E402

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED_SECTIONS = [
    "适用场景",
    "执行条件",
    "操作步骤",
    "需要读取的规范资料",
    "检查项目",
    "工具调用要求",
    "验收标准",
    "失败处理",
]
RULE_FIELDS = [
    "id",
    "domain",
    "title",
    "plain_explanation",
    "level",
    "statement",
    "rationale",
    "risk",
    "source",
    "scope",
    "applies_to",
    "priority",
    "enforcement",
    "execution_layer",
    "check",
    "manual_check",
    "acceptance",
    "on_fail",
]
REQUIRED_PROFILES = ("web", "ai-app", "cli", "lib")
IMPLEMENTED_GATE_CHECKS = {
    "secrets.gitleaks",
    "policy.secret_patterns",
    "policy.password_hash",
    "policy.cookie_flags",
    "policy.tls_verify",
    "policy.sql_concat",
    "policy.xss_sinks",
    "policy.unsafe_exec",
    "policy.unsafe_deserialize",
    "policy.log_sensitive",
    "policy.debug_errors",
    "deps.osv",
    "lint.ruff",
    "tests.pytest",
    "types.mypy",
    "diff.scope",
    "review.artifact",
    "plan.artifact",
    "approval.artifact",
    "gate.artifacts",
}
SKILLS = [
    "feature-planning",
    "architecture-review",
    "secure-coding",
    "code-review",
    "security-audit",
    "testing",
    "release-check",
    "incident-response",
]


def parse_frontmatter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        raise ValueError("missing frontmatter")
    parts = text.split("---", 2)
    if len(parts) < 3:
        raise ValueError("unterminated frontmatter")
    return yaml.safe_load(parts[1]) or {}, parts[2]


def validate_rules(errors: list[str]) -> dict:
    path = ROOT / "rules" / "rules.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    ids = [r["id"] for r in data["rules"]]
    if len(ids) != len(set(ids)):
        errors.append("rules.yaml: duplicate rule ids")
    for r in data["rules"]:
        for f in RULE_FIELDS:
            if f not in r or r[f] in (None, "", []):
                errors.append(f"rules.yaml: {r.get('id')} missing {f}")
        if r.get("level") not in {"MUST", "SHOULD", "MAY"}:
            errors.append(f"rules.yaml: {r.get('id')} invalid level")
        if r.get("enforcement") not in {"gate", "review", "human"}:
            errors.append(f"rules.yaml: {r.get('id')} invalid enforcement")
        if r.get("enforcement") == "gate" and r.get("check") not in IMPLEMENTED_GATE_CHECKS:
            errors.append(f"rules.yaml: {r.get('id')} declares unimplemented gate check {r.get('check')!r}")
        mc = r.get("manual_check")
        if not isinstance(mc, dict) or not all(mc.get(k) for k in ("who", "when", "what", "record")):
            errors.append(f"rules.yaml: {r.get('id')} manual_check incomplete (requires who/when/what/record)")
        for s in r.get("source") or []:
            if not s.get("standard") or not s.get("version") or not s.get("ref"):
                errors.append(f"rules.yaml: {r.get('id')} source incomplete")
    profiles = data.get("profiles", {})
    for req_p in REQUIRED_PROFILES:
        if req_p not in profiles or not profiles[req_p]:
            errors.append(f"rules.yaml: missing required profile {req_p}")
    for profile, members in profiles.items():
        for m in members:
            if m not in ids:
                errors.append(f"rules.yaml: profile {profile} references unknown {m}")
    domains = sorted({r.get("domain") for r in data["rules"] if r.get("domain")})
    return {
        "rules": len(ids),
        "domains": len(domains),
        "profiles": {k: len(v) for k, v in profiles.items()},
    }


def validate_skills(errors: list[str]) -> list[dict]:
    out = []
    for name in SKILLS:
        p = ROOT / "skills" / name / "SKILL.md"
        if not p.exists():
            errors.append(f"missing skill: {name}")
            continue
        fm, body = parse_frontmatter(p.read_text(encoding="utf-8"))
        if fm.get("name") != name:
            errors.append(f"{name}: frontmatter name mismatch ({fm.get('name')})")
        if not NAME_RE.match(str(fm.get("name", ""))):
            errors.append(f"{name}: invalid name format")
        desc = str(fm.get("description", ""))
        if not (10 <= len(desc) <= 1024):
            errors.append(f"{name}: description length {len(desc)} not in 10..1024")
        for section in REQUIRED_SECTIONS:
            if f"## {section}" not in body and f"# {section}" not in body:
                errors.append(f"{name}: missing section {section}")
        if not fm.get("metadata", {}).get("rules"):
            errors.append(f"{name}: metadata.rules missing")
        out.append(
            {
                "name": name,
                "description_len": len(desc),
                "sections": sum(1 for s in REQUIRED_SECTIONS if f"## {s}" in body),
            }
        )
    return out


def main() -> int:
    errors: list[str] = []
    rules = validate_rules(errors)
    skills = validate_skills(errors)
    for f in ["agent-rules/AGENTS.global.md", "agent-rules/AGENTS.project-template.md"]:
        if not (ROOT / f).exists():
            errors.append(f"missing {f}")
    for f in ["automation/gate.py", "automation/dep_scan.py", "automation/hooks/pre-commit"]:
        if not (ROOT / f).exists():
            errors.append(f"missing {f}")
    result = {
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "ok": not errors,
        "errors": errors,
        "rules": rules,
        "skills": skills,
    }
    out = ROOT / "artifacts"
    out.mkdir(exist_ok=True)
    (out / "validation.json").write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
