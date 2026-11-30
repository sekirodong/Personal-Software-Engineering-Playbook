"""Bootstrap a project with the playbook: rules subset, skills, gate, hooks, tests.

Non-destructive: existing application files are never overwritten. Deployment files
(rules, skills, automation) are refreshed; AGENTS.md is only written when missing
unless --force-agents is given.

Usage:
  python deploy/bootstrap.py --target <dir> --name Demo --profile web [--force]
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PLAYBOOK = Path(__file__).resolve().parent.parent
VENDOR = PLAYBOOK / "tools" / "_vendor"
if VENDOR.exists():
    sys.path.insert(0, str(VENDOR))
import yaml  # noqa: E402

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


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def write_if_missing(src: Path, dst: Path) -> bool:
    if dst.exists():
        return False
    copy_file(src, dst)
    return True


def filter_rules(profile: str, target: Path) -> int:
    data = yaml.safe_load((PLAYBOOK / "rules" / "rules.yaml").read_text(encoding="utf-8"))
    ids = data["profiles"].get(profile)
    if not ids:
        raise SystemExit(f"unknown profile: {profile}")
    selected = [r for r in data["rules"] if r["id"] in ids]
    out = {
        "version": data["version"],
        "status": data["status"],
        "profile": profile,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "notes": "Filtered subset of the playbook rules; every rule keeps its standard source.",
        "risk_paths": data.get("risk_paths", {}),
        "rules": selected,
    }
    dst = target / "docs" / "standards" / "rules.yaml"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(yaml.safe_dump(out, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return len(selected)


def write_gate_env(target: Path) -> None:
    lines = [
        f'export PLAYBOOK_TOOLS="{PLAYBOOK.as_posix()}/tools/bin"',
        f'export PLAYBOOK_VENDOR="{PLAYBOOK.as_posix()}/tools/_vendor"',
        f'export DSH_PYTHON="{sys.executable.replace(os.sep, "/")}"',
    ]
    (target / ".githooks").mkdir(parents=True, exist_ok=True)
    (target / ".githooks" / "gate.env").write_text("\n".join(lines) + "\n", encoding="utf-8")


def render_agents(target: Path, name: str, profile: str, force: bool) -> bool:
    dst = target / "AGENTS.md"
    if dst.exists() and not force:
        return False
    template = (PLAYBOOK / "agent-rules" / "AGENTS.project-template.md").read_text(encoding="utf-8")
    values = {
        "{{PROJECT_NAME}}": name,
        "{{PROJECT_PURPOSE}}": "由 playbook 模板创建；请补充业务目标。",
        "{{STACK}}": "Python 3.11+ / pytest / ruff",
        "{{RUN_COMMAND}}": "python -m app",
        "{{TEST_COMMAND}}": "python -m pytest -q",
        "{{TREE}}": "app/\n  auth.py\n  db.py\n  api_client.py\n  service.py\ntests/\nautomation/\ndocs/standards/",
        "{{DEPENDENCY_RULE}}": "app 只能依赖同层或更底层模块；入口不得直接访问数据库。",
        "{{ENTRYPOINTS}}": "app/service.py",
        "{{AUTH_MECHANISM}}": "邮箱 + 密码（scrypt），会话令牌",
        "{{AUTHZ_MODEL}}": "服务端按会话用户校验资源归属",
        "{{DB}}": "SQLite（参数化查询）",
        "{{THIRD_PARTY}}": "HTTPS JSON API，超时 5s，失败转 ApiError",
        "{{HIGH_RISK_PATHS}}": "app/auth.py, app/db.py, app/settings.py, app/api_client.py",
    }
    text = template
    for k, v in values.items():
        text = text.replace(k, v)
    dst.write_text(text, encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", required=True)
    ap.add_argument("--name", default=Path(".").name)
    ap.add_argument("--profile", default="web", choices=["web", "cli"])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--force-agents", action="store_true")
    ap.add_argument("--no-git", action="store_true")
    args = ap.parse_args()
    target = Path(args.target).resolve()
    target.mkdir(parents=True, exist_ok=True)

    created = []
    for rel in ["pyproject.toml", ".gitignore", ".gitleaks.toml", ".env.example"]:
        if write_if_missing(PLAYBOOK / "template" / rel, target / rel):
            created.append(rel)
    if not (target / "tests").exists():
        (target / "tests").mkdir(parents=True)
        copy_file(PLAYBOOK / "template" / "tests" / "test_smoke.py", target / "tests" / "test_smoke.py")
        created.append("tests/test_smoke.py")

    n_rules = filter_rules(args.profile, target)
    for skill in SKILLS:
        for root in (target / ".dsh" / "skills", target / ".agents" / "skills"):
            dst = root / skill / "SKILL.md"
            dst.parent.mkdir(parents=True, exist_ok=True)
            copy_file(PLAYBOOK / "skills" / skill / "SKILL.md", dst)

    for name in ("gate.py", "dep_scan.py", "policy.py", "risk_classifier.py", "approval.py", "approve.py", "pre_tool_hook.py"):
        copy_file(PLAYBOOK / "automation" / name, target / "automation" / name)
    for name in ("pre-commit", "pre-push"):
        copy_file(PLAYBOOK / "automation" / "hooks" / name, target / ".githooks" / name)
    write_gate_env(target)

    (target / "artifacts").mkdir(exist_ok=True)
    (target / "docs" / "standards").mkdir(parents=True, exist_ok=True)
    deployment = {
        "playbook_root": str(PLAYBOOK),
        "profile": args.profile,
        "rules": n_rules,
        "skills": SKILLS,
        "deployed_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rules_source": str(PLAYBOOK / "rules" / "rules.yaml"),
    }
    (target / "docs" / "standards" / "DEPLOYMENT.json").write_text(
        json.dumps(deployment, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    agents_written = render_agents(target, args.name, args.profile, args.force_agents)

    git_ok = False
    if not args.no_git:
        if not (target / ".git").exists():
            subprocess.run(["git", "init", "-q"], cwd=target, check=False)
            created.append(".git")
        p = subprocess.run(["git", "config", "core.hooksPath", ".githooks"], cwd=target, check=False)
        git_ok = p.returncode == 0

    print(json.dumps({
        "target": str(target),
        "profile": args.profile,
        "rules": n_rules,
        "skills": len(SKILLS),
        "agents_md": "written" if agents_written else "kept",
        "git_hooks": git_ok,
        "created": created,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
