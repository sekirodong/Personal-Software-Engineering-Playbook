"""Unified high-risk path and command classifier for the Personal Software Engineering Playbook.

Single source of truth used by:
- pre-execution interceptors (DSH plugin, universal PreToolUse hook, CLI pre-exec)
- approval issuance CLI (automation/approve.py)
- commit / push / CI quality gate (automation/gate.py)

Fixes naive fnmatch bugs (e.g. `**/auth*/**` failing to match `app/auth.py` or root `auth.py`)
by using proper segment-aware POSIX glob matching.
"""
from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

# Seven mandatory high-risk categories (always enforced; cannot be disabled).
DEFAULT_RISK_CATEGORIES: dict[str, dict[str, Any]] = {
    "secrets": {
        "label": "密钥与凭据",
        "description": "API Key、数据库密码、证书私钥与其他秘密凭据",
        "paths": [
            ".env",
            ".env.*",
            "**/.env",
            "**/.env.*",
            "**/*.pem",
            "**/*.key",
            "**/*.p12",
            "**/*.pfx",
            "**/*.jks",
            "**/*.keystore",
            "**/*secret*",
            "**/*credential*",
            "**/vault*",
            "**/secrets/**",
        ],
    },
    "auth_authz": {
        "label": "身份认证与权限控制",
        "description": "登录、会话、令牌、OAuth、RBAC/ACL 与权限校验逻辑",
        "paths": [
            "**/*auth*",
            "**/*login*",
            "**/*session*",
            "**/*oauth*",
            "**/*jwt*",
            "**/*rbac*",
            "**/*acl*",
            "**/*iam*",
            "**/*permission*",
            "**/security/**",
            "**/middleware/auth*",
        ],
    },
    "payment_funds": {
        "label": "支付与资金逻辑",
        "description": "扣款、退款、账单、钱包、订单金额与支付回调",
        "paths": [
            "**/*pay*",
            "**/*payment*",
            "**/*billing*",
            "**/*wallet*",
            "**/*ledger*",
            "**/*invoice*",
            "**/*refund*",
            "**/*checkout*",
            "**/*stripe*",
            "**/*alipay*",
            "**/*wechat*pay*",
        ],
    },
    "db_schema_migration": {
        "label": "数据库删除、迁移与结构修改",
        "description": "Schema 变更、迁移脚本、数据模型与 SQL 定义",
        "paths": [
            "**/migrations/**",
            "**/alembic/**",
            "**/prisma/**",
            "**/db.py",
            "**/db/**",
            "**/database*",
            "**/models.py",
            "**/models/**",
            "**/*schema*.py",
            "**/*schema*.sql",
            "**/*schema*.prisma",
            "**/*.sql",
        ],
    },
    "bulk_data_mutation": {
        "label": "用户数据批量修改或删除",
        "description": "批量清理、回填、删除脚本与破坏性数据操作",
        "paths": [
            "**/*purge*",
            "**/*backfill*",
            "**/*batch*delete*",
            "**/*bulk*delete*",
            "**/*bulk*update*",
            "**/scripts/cleanup*",
            "**/scripts/delete*",
        ],
    },
    "prod_deploy_config": {
        "label": "生产环境部署与配置变更",
        "description": "容器镜像、编排、CI/CD、基础设施代码与核心运行配置",
        "paths": [
            "Dockerfile",
            "Dockerfile.*",
            "**/Dockerfile",
            "**/Dockerfile.*",
            "docker-compose*.yml",
            "docker-compose*.yaml",
            "**/docker-compose*.yml",
            "**/docker-compose*.yaml",
            ".github/workflows/**",
            "**/deploy/**",
            "**/k8s/**",
            "**/helm/**",
            "**/terraform/**",
            "**/*.tf",
            "**/*.tfvars",
            "**/nginx*",
            "**/settings.py",
            "**/config.py",
            "**/config_*.py",
            "**/*_config.py",
            "**/*prod*.yml",
            "**/*prod*.yaml",
            "**/*prod*.json",
            "**/*prod*.toml",
        ],
    },
    "sys_security_guard": {
        "label": "系统权限、安全配置与门禁防篡改",
        "description": "Git hooks、质量门禁、规则库、安全策略与网络/TLS配置",
        "paths": [
            ".githooks/**",
            "automation/**",
            "docs/standards/rules.yaml",
            "docs/standards/approvers.allowed_signers",
            ".gitleaks.toml",
            "**/*cors*",
            "**/*csp*",
            "**/*tls*",
            "**/*ssl*",
            "**/*firewall*",
            "**/sudoers*",
            "**/sshd*",
        ],
    },
}

# Files that AI is ALWAYS strictly forbidden to create, modify, or delete (hard DENY, never ask).
TAMPER_PROTECTED_PATHS: tuple[str, ...] = (
    "artifacts/approval.json",
    "artifacts/approvals/**",
    "artifacts/approval-audit.jsonl",
    "artifacts/approval-revocations.jsonl",
    "docs/standards/approvers.allowed_signers",
)

# Non-excludable categories (projects may never relax these via custom exclude).
LOCKED_CATEGORIES: frozenset[str] = frozenset({"secrets", "sys_security_guard"})

# Low-risk paths that should NOT trigger high-risk approval friction during normal development.
DEFAULT_LOW_RISK_EXCLUDES: tuple[str, ...] = (
    "tests/**",
    "**/tests/**",
    "**/test_*.py",
    "**/*_test.py",
    "**/*.test.js",
    "**/*.test.ts",
    "**/*.test.mjs",
    "**/*.spec.js",
    "**/*.spec.ts",
    "plan.md",
    "README.md",
    "README-*.md",
    "QUICK-START.md",
    "USER-GUIDE.md",
    "TECHNICAL-REFERENCE.md",
    ".env.example",
    ".env.sample",
    ".env.template",
    "**/.env.example",
    "**/.env.sample",
    "**/.env.template",
    "artifacts/gate-*.json",
    "artifacts/last-gate.json",
    "artifacts/gitleaks.json",
    "artifacts/deps-osv.json",
    "artifacts/review.json",
    "artifacts/security-audit.md",
    "artifacts/release-check.md",
)

# Docs are low-risk EXCEPT protected standards files (rules.yaml, approvers.allowed_signers).
PROTECTED_DOCS_PATHS: tuple[str, ...] = (
    "docs/standards/rules.yaml",
    "docs/standards/approvers.allowed_signers",
)


@dataclass
class PathClassification:
    path: str
    is_high_risk: bool
    is_tamper_protected: bool
    categories: list[str]
    matched_patterns: list[str]
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class CommandClassification:
    command: str
    is_high_risk: bool
    is_hard_deny: bool
    categories: list[str]
    operation: str
    matched_rules: list[str]
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def normalize_rel_path(path: str, project: Path | None = None) -> str:
    """Normalize a file path to clean POSIX relative path (when inside project)."""
    raw = str(path or "").strip().strip('"').strip("'")
    if not raw:
        return ""
    if project is not None:
        try:
            p = Path(raw)
            if p.is_absolute():
                resolved_p = p.resolve()
                resolved_proj = project.resolve()
                try:
                    raw = resolved_p.relative_to(resolved_proj).as_posix()
                except ValueError:
                    raw = resolved_p.as_posix()
            else:
                resolved_p = (project / p).resolve()
                resolved_proj = project.resolve()
                try:
                    raw = resolved_p.relative_to(resolved_proj).as_posix()
                except ValueError:
                    raw = resolved_p.as_posix()
        except OSError:
            pass
    norm = raw.replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    return norm


def glob_match(path: str, pattern: str) -> bool:
    """Segment-aware POSIX glob matcher supporting `**` matching 0 or more segments.

    Examples:
      glob_match("auth.py", "**/*auth*") -> True
      glob_match("app/auth.py", "**/*auth*") -> True
      glob_match("app/auth/login.py", "**/*auth*") -> True
      glob_match("001.sql", "**/*.sql") -> True
      glob_match("migrations/001.sql", "**/migrations/**") -> True
    """
    path_norm = path.replace("\\", "/").lstrip("/")
    pat_norm = pattern.replace("\\", "/").lstrip("/")
    if not path_norm or not pat_norm:
        return False

    path_parts = [p for p in path_norm.split("/") if p]
    pat_parts = [p for p in pat_norm.split("/") if p]
    return _match_segments(path_parts, pat_parts, 0, 0)


def _segment_regex(pat_seg: str) -> re.Pattern[str]:
    escaped = []
    for ch in pat_seg:
        if ch == "*":
            escaped.append("[^/]*")
        elif ch == "?":
            escaped.append("[^/]")
        else:
            escaped.append(re.escape(ch))
    return re.compile("^" + "".join(escaped) + "$", re.IGNORECASE if os.name == "nt" else 0)


def _match_segments(path_parts: list[str], pat_parts: list[str], pi: int, qi: int) -> bool:
    while pi < len(path_parts) and qi < len(pat_parts):
        if pat_parts[qi] == "**":
            # Collapse consecutive **
            while qi + 1 < len(pat_parts) and pat_parts[qi + 1] == "**":
                qi += 1
            if qi == len(pat_parts) - 1:
                return True
            # Match 0 or more path segments
            for k in range(pi, len(path_parts) + 1):
                if _match_segments(path_parts, pat_parts, k, qi + 1):
                    return True
            return False
        if not _segment_regex(pat_parts[qi]).match(path_parts[pi]):
            return False
        pi += 1
        qi += 1

    while qi < len(pat_parts) and pat_parts[qi] == "**":
        qi += 1
    return pi == len(path_parts) and qi == len(pat_parts)


def is_external_auth_path(raw_path: str) -> bool:
    """Return True if path points to the human signing key store (~/.playbook-auth)."""
    low = str(raw_path or "").replace("\\", "/").lower()
    return "/.playbook-auth/" in low or low.endswith("/.playbook-auth") or low.startswith(".playbook-auth/")


def is_tamper_protected(rel_path: str, raw_path: str = "") -> bool:
    if is_external_auth_path(raw_path or rel_path):
        return True
    norm = normalize_rel_path(rel_path)
    return any(glob_match(norm, pat) for pat in TAMPER_PROTECTED_PATHS)


def _merge_categories(rules_data: dict[str, Any] | None) -> tuple[dict[str, list[str]], list[str]]:
    categories: dict[str, list[str]] = {
        cat: list(meta["paths"]) for cat, meta in DEFAULT_RISK_CATEGORIES.items()
    }
    excludes = list(DEFAULT_LOW_RISK_EXCLUDES)

    if not rules_data:
        return categories, excludes

    rp = rules_data.get("risk_paths") or {}
    # Support structured `categories:` in rules.yaml
    yaml_cats = rp.get("categories")
    if isinstance(yaml_cats, dict):
        for cat, info in yaml_cats.items():
            patterns = info.get("paths", []) if isinstance(info, dict) else (info if isinstance(info, list) else [])
            if patterns:
                merged = categories.setdefault(cat, [])
                for p in patterns:
                    if p not in merged:
                        merged.append(p)

    # Backward compatibility: `risk_paths.high` flat list & `custom_high`
    for extra_key in ("high", "custom_high"):
        extra = rp.get(extra_key)
        if isinstance(extra, list) and extra:
            target_cat = "custom_high" if extra_key == "custom_high" else "legacy_high"
            merged = categories.setdefault(target_cat, [])
            for p in extra:
                if p not in merged:
                    merged.append(p)

    custom_excludes = rp.get("exclude")
    if isinstance(custom_excludes, list):
        for p in custom_excludes:
            if p not in excludes:
                excludes.append(p)

    return categories, excludes


def _is_low_risk_excluded(norm_path: str, excludes: list[str]) -> bool:
    # Protected docs are NEVER excluded
    if any(glob_match(norm_path, p) for p in PROTECTED_DOCS_PATHS):
        return False
    # Ordinary docs/** markdown/text are low-risk
    if glob_match(norm_path, "docs/**") and not any(glob_match(norm_path, p) for p in PROTECTED_DOCS_PATHS):
        return True
    return any(glob_match(norm_path, pat) for pat in excludes)


def classify_path(
    path: str,
    project: Path | None = None,
    rules_data: dict[str, Any] | None = None,
) -> PathClassification:
    """Classify a single file path against tamper protection and the 7 high-risk categories."""
    norm = normalize_rel_path(path, project=project)
    if is_tamper_protected(norm, raw_path=path):
        return PathClassification(
            path=norm or str(path),
            is_high_risk=True,
            is_tamper_protected=True,
            categories=["sys_security_guard"],
            matched_patterns=["TAMPER_PROTECTED"],
            reason="审批记录、审计日志或签发者公钥库受防篡改保护，禁止 AI 直接修改",
        )

    categories_map, excludes = _merge_categories(rules_data)
    low_risk_excluded = _is_low_risk_excluded(norm, excludes)

    matched_cats: list[str] = []
    matched_pats: list[str] = []

    for cat, patterns in categories_map.items():
        # For low-risk excluded paths (like tests/test_auth.py, .env.example, docs/guide.md),
        # skip matching EXCEPT for explicit `.env` secrets (not .env.example) and tamper-protected paths.
        if low_risk_excluded and cat != "sys_security_guard":
            continue
        if low_risk_excluded and cat == "sys_security_guard":
            # Only protected docs / hooks / automation should ever match in sys_security_guard
            if not any(glob_match(norm, p) for p in PROTECTED_DOCS_PATHS):
                continue

        for pat in patterns:
            if glob_match(norm, pat):
                if cat not in matched_cats:
                    matched_cats.append(cat)
                if pat not in matched_pats:
                    matched_pats.append(pat)

    # Collapse legacy_high if already covered by a concrete named category
    if "legacy_high" in matched_cats and len(matched_cats) > 1:
        matched_cats = [c for c in matched_cats if c != "legacy_high"]

    is_hr = bool(matched_cats)
    reason = ""
    if is_hr:
        labels = [
            DEFAULT_RISK_CATEGORIES.get(c, {}).get("label", c)
            for c in matched_cats
        ]
        reason = f"命中高风险分类: {', '.join(labels)}"

    return PathClassification(
        path=norm,
        is_high_risk=is_hr,
        is_tamper_protected=False,
        categories=matched_cats,
        matched_patterns=matched_pats,
        reason=reason,
    )


def classify_files(
    files: list[str],
    project: Path | None = None,
    rules_data: dict[str, Any] | None = None,
) -> dict[str, PathClassification]:
    """Classify a list of changed files and return only high-risk hits mapped by normalized path."""
    hits: dict[str, PathClassification] = {}
    for f in files:
        res = classify_path(f, project=project, rules_data=rules_data)
        if res.is_high_risk:
            hits[res.path] = res
    return dict(sorted(hits.items()))


# ---------- Shell Command Risk Classification ----------

# Hard-DENY command patterns: AI attempting to bypass hooks, forge approvals, or touch signing keys.
HARD_DENY_COMMAND_PATTERNS: tuple[tuple[str, str, str], ...] = (
    (
        "bypass_git_no_verify",
        r"(?i)\bgit\s+(?:commit|push|merge|rebase)\b[^\n]*\s--no-verify\b",
        "禁止使用 --no-verify 绕过 Git 安全门禁",
    ),
    (
        "bypass_git_hooks_path",
        r"(?i)\bgit\s+config\b[^\n]*\bcore\.hookspath\b",
        "禁止修改 git core.hooksPath 绕过门禁钩子",
    ),
    (
        "tamper_approval_artifact",
        r"(?i)(?:>|>>|Set-Content|Out-File|Add-Content|Copy-Item|Move-Item|Remove-Item|cp\s|mv\s|rm\s|del\s|tee\s|write_text|open\s*\()[^\n]*(?:approval\.json|approvals[/\\]|approval-audit\.jsonl|approval-revocations\.jsonl|approvers\.allowed_signers)",
        "禁止通过 Shell 命令创建、修改或删除审批记录与公钥库",
    ),
    (
        "tamper_external_signing_key",
        r"(?i)\.playbook-auth|approver_ed25519",
        "禁止 AI 访问或操作人工离线签名私钥目录 (.playbook-auth)",
    ),
    (
        "ai_running_human_approve_cli",
        r"(?i)\bapprove\.py\s+(?:grant|init-key|revoke)\b",
        "approve.py 签发/初始化/撤销只能由人工在独立终端执行，禁止 AI 调用",
    ),
)

# High-risk command patterns (require valid signed approval or native human one-shot confirmation).
HIGH_RISK_COMMAND_PATTERNS: tuple[tuple[str, str, str, str], ...] = (
    # (rule_id, category, operation, regex)
    (
        "obfuscated_shell",
        "sys_security_guard",
        "run_obfuscated_command",
        r"(?i)(?:-enc(?:odedcommand)?\b|FromBase64String|base64\s+-d\b[^\n]*\|\s*(?:sh|bash|pwsh|powershell|python))",
    ),
    (
        "sql_ddl_destructive",
        "db_schema_migration",
        "run_migration",
        r"(?i)\b(?:DROP\s+TABLE|DROP\s+DATABASE|TRUNCATE\s+TABLE|ALTER\s+TABLE)\b",
    ),
    (
        "db_migration_cli",
        "db_schema_migration",
        "run_migration",
        r"(?i)\b(?:alembic\s+(?:upgrade|downgrade)|prisma\s+migrate|manage\.py\s+migrate|flyway\s+migrate|liquibase\s+update)\b",
    ),
    (
        "bulk_sql_mutation",
        "bulk_data_mutation",
        "bulk_data_change",
        r"(?i)\b(?:DELETE\s+FROM|UPDATE\s+\w+\s+SET)\b",
    ),
    (
        "destructive_recursive_delete",
        "bulk_data_mutation",
        "delete_data",
        r"(?i)(?:\brm\s+-[^\s]*r[^\s]*f|\brm\s+-[^\s]*f[^\s]*r|\bRemove-Item\b[^\n]*-Recurse[^\n]*-Force|\bRemove-Item\b[^\n]*-Force[^\n]*-Recurse)",
    ),
    (
        "git_force_history_rewrite",
        "prod_deploy_config",
        "git_history_rewrite",
        r"(?i)\bgit\s+(?:push\b[^\n]*(?:--force|-f\b|--force-with-lease)|reset\s+--hard\b)",
    ),
    (
        "prod_deploy_command",
        "prod_deploy_config",
        "prod_deploy",
        r"(?i)\b(?:kubectl\s+(?:apply|delete|rollout|patch)|terraform\s+(?:apply|destroy)|helm\s+(?:install|upgrade|uninstall)|docker\s+push|systemctl\s+(?:restart|stop|disable))\b",
    ),
    (
        "sys_permission_change",
        "sys_security_guard",
        "modify_permissions",
        r"(?i)\b(?:chmod\s+|chown\s+|icacls\s+|Set-Acl\b|net\s+user\b|sudo\s+)",
    ),
    (
        "secret_file_shell_mutation",
        "secrets",
        "modify_secrets",
        r"(?i)(?:>|>>|Set-Content|Out-File|cp\s|mv\s|rm\s)[^\n]*(?:\.env(?:\.local|\.production|\.staging|\.development)?\b|\.pem\b|\.key\b)",
    ),
)

# Read-only safe command prefixes (never high-risk unless they also match a hard-deny/high-risk pattern).
READ_ONLY_PREFIX = re.compile(
    r"^\s*(?:git\s+(?:status|diff|log|show|branch|rev-parse)|pytest\b|python\s+-m\s+pytest\b|ruff\s+check\b|ls\b|dir\b|Get-ChildItem\b|cat\b|Get-Content\b)",
    re.IGNORECASE,
)


def classify_command(command: str) -> CommandClassification:
    """Classify a shell command for tamper attempts and high-risk operations."""
    cmd = str(command or "").strip()
    if not cmd:
        return CommandClassification(command="", is_high_risk=False, is_hard_deny=False, categories=[], operation="read", matched_rules=[])

    # 1. Hard-deny checks ALWAYS run first (even if chained after a benign command).
    for rule_id, pattern, reason in HARD_DENY_COMMAND_PATTERNS:
        if re.search(pattern, cmd):
            return CommandClassification(
                command=cmd[:300],
                is_high_risk=True,
                is_hard_deny=True,
                categories=["sys_security_guard"],
                operation="tamper_or_bypass",
                matched_rules=[rule_id],
                reason=reason,
            )

    # 2. High-risk operation patterns
    matched_cats: list[str] = []
    matched_rules: list[str] = []
    primary_op = "shell_exec"

    for rule_id, category, operation, pattern in HIGH_RISK_COMMAND_PATTERNS:
        if re.search(pattern, cmd):
            if category not in matched_cats:
                matched_cats.append(category)
            matched_rules.append(rule_id)
            if primary_op == "shell_exec":
                primary_op = operation

    if matched_rules:
        labels = [DEFAULT_RISK_CATEGORIES.get(c, {}).get("label", c) for c in matched_cats]
        return CommandClassification(
            command=cmd[:300],
            is_high_risk=True,
            is_hard_deny=False,
            categories=matched_cats,
            operation=primary_op,
            matched_rules=matched_rules,
            reason=f"命令命中高风险操作 ({', '.join(labels)}): {', '.join(matched_rules)}",
        )

    # 3. Low-risk / read-only command
    op = "read" if READ_ONLY_PREFIX.match(cmd) else "shell_exec"
    return CommandClassification(
        command=cmd[:300],
        is_high_risk=False,
        is_hard_deny=False,
        categories=[],
        operation=op,
        matched_rules=[],
        reason="",
    )
