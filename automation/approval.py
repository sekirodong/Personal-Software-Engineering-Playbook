"""Cryptographic human approval verification, pre-execution decision engine, and audit ledger.

Works with ANY AI agent (DSH, Claude Code, Codex, Antigravity, Cursor, or CLI) and CI:
- Verifies OpenSSH Ed25519 signatures (`ssh-keygen -Y verify`) against `docs/standards/approvers.allowed_signers`.
- Rejects unsigned or AI-fabricated `approval.json` files unconditionally.
- Enforces TTL expiry, `plan.md` SHA-256 integrity, single-task anti-replay (`base_commit` + revocation),
  and strict file/operation scope without wildcards.
- Writes append-only audit records to `artifacts/approval-audit.jsonl`.

CLI usage:
  python automation/approval.py pre-exec --project . --tool write --target app/auth.py [--on-missing-grant ask|deny]
  python automation/approval.py pre-exec --project . --tool pwsh --command "DROP TABLE users"
  python automation/approval.py verify --project . --files app/auth.py [--mode staged|commit]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import risk_classifier  # noqa: E402

SCHEMA_VERSION = 2
SIGN_NAMESPACE = "playbook-approval"
ALLOWED_SIGNERS_REL = "docs/standards/approvers.allowed_signers"
APPROVAL_FILE_REL = "artifacts/approval.json"
AUDIT_LOG_REL = "artifacts/approval-audit.jsonl"
REVOCATIONS_REL = "artifacts/approval-revocations.jsonl"
MAX_TTL_HOURS = 24

_WILDCARD_CHARS = set("*?[")
_FINGERPRINT_RE = re.compile(r"(SHA256:[A-Za-z0-9+/=]+)")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(dt: datetime | None = None) -> str:
    return (dt or utc_now()).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso_utc(raw: str) -> datetime | None:
    text = str(raw or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_plan_file(plan_path: Path) -> str:
    """Hash plan.md after normalizing CRLF -> LF for cross-platform determinism."""
    raw = plan_path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    return sha256_bytes(raw.encode("utf-8"))


def canonical_payload_dict(record: dict[str, Any]) -> dict[str, Any]:
    """Return the signed portion of approval.json (all fields except `signature`)."""
    return {k: v for k, v in record.items() if k != "signature"}


def canonical_payload_bytes(record: dict[str, Any]) -> bytes:
    payload = canonical_payload_dict(record)
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def find_ssh_keygen() -> str | None:
    found = shutil.which("ssh-keygen")
    if found:
        return found
    win_default = Path(r"C:\Windows\System32\OpenSSH\ssh-keygen.exe")
    if win_default.exists():
        return str(win_default)
    return None


def git_output(project: Path, *args: str) -> str:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=project,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        return proc.stdout.strip() if proc.returncode == 0 else ""
    except Exception:
        return ""


def load_rules_yaml(project: Path) -> dict[str, Any] | None:
    vendor = os.environ.get("PLAYBOOK_VENDOR")
    if vendor and vendor not in sys.path:
        sys.path.insert(0, vendor)
    playbook_vendor = HERE.parent / "tools" / "_vendor"
    if playbook_vendor.exists() and str(playbook_vendor) not in sys.path:
        sys.path.insert(0, str(playbook_vendor))
    try:
        import yaml  # type: ignore
    except ModuleNotFoundError:
        return None
    for candidate in (
        project / "docs" / "standards" / "rules.yaml",
        HERE.parent / "rules" / "rules.yaml",
    ):
        if candidate.exists():
            try:
                return yaml.safe_load(candidate.read_text(encoding="utf-8")) or {}
            except Exception:
                return None
    return None


def load_revoked_ids(project: Path) -> set[str]:
    rev_file = project / REVOCATIONS_REL
    if not rev_file.exists():
        return set()
    revoked: set[str] = set()
    try:
        for line in rev_file.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
                aid = str(item.get("approval_id", "")).strip()
                if aid:
                    revoked.add(aid)
            except json.JSONDecodeError:
                continue
    except OSError:
        pass
    return revoked


def append_audit_event(project: Path, event: dict[str, Any]) -> None:
    """Append a structured audit event to artifacts/approval-audit.jsonl."""
    audit_path = project / AUDIT_LOG_REL
    try:
        audit_path.parent.mkdir(parents=True, exist_ok=True)
        entry = {"timestamp": iso_utc(), **event}
        with audit_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        # Never crash verification if audit file is temporarily read-only; caller still enforces verdict.
        pass


def verify_ssh_signature(
    allowed_signers_path: Path,
    principal: str,
    payload_bytes: bytes,
    sshsig: str,
) -> tuple[bool, str, str]:
    """Verify an SSHSIG block using OpenSSH `ssh-keygen -Y verify`.

    Returns (ok, fingerprint_or_empty, detail_message).
    """
    keygen = find_ssh_keygen()
    if not keygen:
        return False, "", "系统未找到 ssh-keygen，无法验证人工签名（fail-closed）"
    if not allowed_signers_path.exists():
        return False, "", f"缺少受信任审批人公钥文件: {ALLOWED_SIGNERS_REL}"
    if not principal or not sshsig.strip().startswith("-----BEGIN SSH SIGNATURE-----"):
        return False, "", "审批签名格式无效或缺失 SSH SIGNATURE"

    with tempfile.TemporaryDirectory(prefix="playbook-verify-") as td:
        sig_path = Path(td) / "approval.sig"
        sig_path.write_text(sshsig.strip() + "\n", encoding="utf-8", newline="\n")
        proc = subprocess.run(
            [
                keygen,
                "-Y",
                "verify",
                "-f",
                str(allowed_signers_path),
                "-I",
                principal,
                "-n",
                SIGN_NAMESPACE,
                "-s",
                str(sig_path),
            ],
            input=payload_bytes,
            capture_output=True,
            timeout=30,
        )
        stdout = (proc.stdout or b"").decode("utf-8", errors="replace").strip()
        stderr = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
        if proc.returncode == 0 and f'Good "{SIGN_NAMESPACE}" signature' in stdout:
            m = _FINGERPRINT_RE.search(stdout)
            fp = m.group(1) if m else ""
            return True, fp, stdout
        return False, "", (stderr or stdout or f"ssh-keygen exited with {proc.returncode}")


@dataclass
class VerificationResult:
    valid: bool
    code: str
    message: str
    approval_id: str = ""
    approved_by: str = ""
    approver_fingerprint: str = ""
    approved_at: str = ""
    expires_at: str = ""
    plan_sha256: str = ""
    allowed_files: list[str] = field(default_factory=list)
    allowed_operations: list[str] = field(default_factory=list)
    out_of_scope_files: list[str] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def verify_approval(
    project: Path,
    high_risk_files: list[str],
    operation: str = "modify_code",
    mode: str = "staged",
    commit_ref: str = "HEAD",
    all_changed_files: list[str] | None = None,
    now_dt: datetime | None = None,
) -> VerificationResult:
    """Deterministically verify artifacts/approval.json for a high-risk operation.

    Modes:
      - "pre_exec": pre-execution check before disk write / command run (requires HEAD == base_commit)
      - "staged" / "all": working tree / pre-commit gate (requires HEAD == base_commit)
      - "commit": post-commit pre-push / CI gate on `commit_ref` (requires commit_ref^ == base_commit or commit_ref == base_commit)
    """
    project = project.resolve()
    now = now_dt or utc_now()
    changed_all = [risk_classifier.normalize_rel_path(f, project) for f in (all_changed_files or high_risk_files)]

    # 0. Keyring tamper protection: never allow modifying allowed_signers in the same pending change.
    if ALLOWED_SIGNERS_REL in changed_all:
        return VerificationResult(
            valid=False,
            code="APPROVER_KEYRING_MODIFIED",
            message=f"检测到 {ALLOWED_SIGNERS_REL} 在本次变更中被修改；禁止与业务高风险变更同时修改审批人公钥库",
        )

    approval_path = project / APPROVAL_FILE_REL
    if not approval_path.exists():
        return VerificationResult(
            valid=False,
            code="MISSING_APPROVAL",
            message=f"缺少人工签名审批文件 {APPROVAL_FILE_REL}（请由人工在终端执行 python automation/approve.py grant）",
        )

    try:
        record = json.loads(approval_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return VerificationResult(
            valid=False,
            code="INVALID_APPROVAL_JSON",
            message=f"{APPROVAL_FILE_REL} 无法解析为合法 JSON: {exc}",
        )

    if not isinstance(record, dict):
        return VerificationResult(valid=False, code="INVALID_APPROVAL_JSON", message="approval.json 根节点必须是 JSON 对象")

    # 1. Schema version & signature presence (unconditionally rejects v1 / unsigned AI-created files!)
    if record.get("schema_version") != SCHEMA_VERSION:
        return VerificationResult(
            valid=False,
            code="UNSIGNED_OR_LEGACY_APPROVAL",
            message="approval.json 为旧版或无签名自声明格式（AI 可自行伪造），已拒绝；必须由人工使用 approve.py 签发 v2 加密签名授权",
        )

    sig_block = record.get("signature")
    if not isinstance(sig_block, dict) or sig_block.get("algorithm") != "ssh-ed25519" or not sig_block.get("sshsig"):
        return VerificationResult(
            valid=False,
            code="UNSIGNED_APPROVAL",
            message="approval.json 缺少有效的 ssh-ed25519 人工签名，不得视为人工批准",
        )

    if sig_block.get("namespace") != SIGN_NAMESPACE:
        return VerificationResult(
            valid=False,
            code="INVALID_SIGNATURE_NAMESPACE",
            message=f"签名命名空间错误（期望 {SIGN_NAMESPACE}）",
        )

    # 2. Decision check
    if record.get("decision") != "approved":
        return VerificationResult(
            valid=False,
            code="APPROVAL_NOT_APPROVED",
            message=f"审批结论为 {record.get('decision')!r}，非 approved",
        )

    approval_id = str(record.get("approval_id") or "").strip()
    approved_by = str(record.get("approved_by") or "").strip()
    if not approval_id or not approved_by:
        return VerificationResult(
            valid=False,
            code="MISSING_REQUIRED_FIELDS",
            message="approval.json 缺少 approval_id 或 approved_by",
        )

    # 3. Payload hash integrity check
    payload_bytes = canonical_payload_bytes(record)
    computed_payload_sha = sha256_bytes(payload_bytes)
    if sig_block.get("payload_sha256") != computed_payload_sha:
        return VerificationResult(
            valid=False,
            code="PAYLOAD_TAMPERED",
            message="approval.json 内容与签名载荷哈希不一致（疑似被篡改）",
            approval_id=approval_id,
            approved_by=approved_by,
        )

    # 4. Cryptographic OpenSSH Ed25519 verification against trusted allowed_signers
    signers_path = project / ALLOWED_SIGNERS_REL
    sig_ok, verified_fp, sig_detail = verify_ssh_signature(
        signers_path,
        approved_by,
        payload_bytes,
        str(sig_block.get("sshsig") or ""),
    )
    if not sig_ok:
        return VerificationResult(
            valid=False,
            code="SIGNATURE_INVALID",
            message=f"人工密码学签名校验失败（拒绝伪造或未授权的审批记录）: {sig_detail}",
            approval_id=approval_id,
            approved_by=approved_by,
        )

    declared_fp = str(record.get("approver_key_fingerprint") or "").strip()
    if declared_fp and verified_fp and declared_fp != verified_fp:
        return VerificationResult(
            valid=False,
            code="FINGERPRINT_MISMATCH",
            message=f"签名公钥指纹不匹配（声明 {declared_fp}，实际 {verified_fp}）",
            approval_id=approval_id,
            approved_by=approved_by,
        )

    # 5. Revocation check
    if approval_id in load_revoked_ids(project):
        return VerificationResult(
            valid=False,
            code="APPROVAL_REVOKED",
            message=f"审批记录 {approval_id} 已被人工撤销",
            approval_id=approval_id,
            approved_by=approved_by,
            approver_fingerprint=verified_fp,
        )

    # 6. Timestamp & TTL expiry check
    approved_at_raw = str(record.get("approved_at") or "")
    expires_at_raw = str(record.get("expires_at") or "")
    approved_dt = parse_iso_utc(approved_at_raw)
    expires_dt = parse_iso_utc(expires_at_raw)
    if not approved_dt or not expires_dt:
        return VerificationResult(
            valid=False,
            code="INVALID_TIMESTAMPS",
            message="approval.json 缺少合法的 approved_at 或 expires_at 时间戳",
            approval_id=approval_id,
            approved_by=approved_by,
        )
    if expires_dt <= approved_dt:
        return VerificationResult(
            valid=False,
            code="INVALID_TTL",
            message="expires_at 必须晚于 approved_at",
            approval_id=approval_id,
            approved_by=approved_by,
        )
    if (expires_dt - approved_dt).total_seconds() > MAX_TTL_HOURS * 3600 + 60:
        return VerificationResult(
            valid=False,
            code="TTL_EXCEEDS_MAX",
            message=f"授权有效期超过允许上限（最多 {MAX_TTL_HOURS} 小时）",
            approval_id=approval_id,
            approved_by=approved_by,
        )
    if now > expires_dt:
        return VerificationResult(
            valid=False,
            code="APPROVAL_EXPIRED",
            message=f"审批 {approval_id} 已于 {expires_at_raw} 过期，不得继续使用旧授权，请重新申请人工审批",
            approval_id=approval_id,
            approved_by=approved_by,
            approver_fingerprint=verified_fp,
            approved_at=approved_at_raw,
            expires_at=expires_at_raw,
        )
    if now < approved_dt:
        # Allow minor clock skew (<= 60s)
        if (approved_dt - now).total_seconds() > 60:
            return VerificationResult(
                valid=False,
                code="APPROVAL_NOT_YET_VALID",
                message=f"审批生效时间 {approved_at_raw} 晚于当前时间",
                approval_id=approval_id,
                approved_by=approved_by,
            )

    # 7. Plan integrity check (plan.md must exist and match plan_sha256)
    plan_rel = str(record.get("plan_path") or "plan.md").strip()
    plan_sha_expected = str(record.get("plan_sha256") or "").strip()
    plan_file = project / plan_rel
    if not plan_file.exists():
        return VerificationResult(
            valid=False,
            code="PLAN_MISSING",
            message=f"审批绑定的方案文件 {plan_rel} 不存在",
            approval_id=approval_id,
            approved_by=approved_by,
        )
    actual_plan_sha = hash_plan_file(plan_file)
    if not plan_sha_expected or actual_plan_sha != plan_sha_expected:
        return VerificationResult(
            valid=False,
            code="PLAN_HASH_MISMATCH",
            message=f"方案文件 {plan_rel} 在审批后已发生变化（哈希不匹配），旧授权自动作废，请重新申请审批",
            approval_id=approval_id,
            approved_by=approved_by,
            approver_fingerprint=verified_fp,
            approved_at=approved_at_raw,
            expires_at=expires_at_raw,
            plan_sha256=plan_sha_expected,
            details={"expected_plan_sha256": plan_sha_expected, "actual_plan_sha256": actual_plan_sha},
        )

    # 8. Single-use / Anti-replay check via Git base_commit
    base_commit = str(record.get("base_commit") or "").strip()
    single_use = bool(record.get("single_use_commit", True))
    current_head = git_output(project, "rev-parse", "HEAD")
    if single_use and current_head:
        if not base_commit:
            return VerificationResult(
                valid=False,
                code="MISSING_BASE_COMMIT",
                message="单次授权缺少 base_commit 绑定，拒绝复用",
                approval_id=approval_id,
                approved_by=approved_by,
            )
        if mode == "commit":
            target_commit = git_output(project, "rev-parse", commit_ref) or current_head
            parent_commit = git_output(project, "rev-parse", f"{target_commit}^")
            if base_commit not in {parent_commit, target_commit}:
                return VerificationResult(
                    valid=False,
                    code="APPROVAL_STALE_BASE_COMMIT",
                    message=(
                        f"审批 {approval_id} 绑定的基准提交 ({base_commit[:10]}) 与当前待推提交不匹配"
                        f"（旧授权已被之前的提交消耗，禁止跨任务复用）"
                    ),
                    approval_id=approval_id,
                    approved_by=approved_by,
                    approver_fingerprint=verified_fp,
                )
        else:
            # pre_exec / staged / all: HEAD must still equal base_commit (once committed, HEAD advances and invalidates old grant!)
            if current_head != base_commit:
                return VerificationResult(
                    valid=False,
                    code="APPROVAL_STALE_BASE_COMMIT",
                    message=(
                        f"审批 {approval_id} 绑定的基准提交为 {base_commit[:10]}，而当前 HEAD 已推进至 {current_head[:10]}；"
                        "单次授权不可跨提交重复使用，请重新申请审批"
                    ),
                    approval_id=approval_id,
                    approved_by=approved_by,
                    approver_fingerprint=verified_fp,
                    approved_at=approved_at_raw,
                    expires_at=expires_at_raw,
                    plan_sha256=plan_sha_expected,
                )

    # 9. Scope validation (allowed_files & allowed_operations)
    scope = record.get("scope")
    if not isinstance(scope, dict):
        return VerificationResult(
            valid=False,
            code="INVALID_SCOPE",
            message="approval.json 缺少结构化 scope 字段",
            approval_id=approval_id,
            approved_by=approved_by,
        )

    raw_allowed_files = scope.get("allowed_files") or []
    raw_allowed_ops = scope.get("allowed_operations") or []
    raw_forbidden_ops = scope.get("forbidden_operations") or []

    if not isinstance(raw_allowed_files, list) or not isinstance(raw_allowed_ops, list):
        return VerificationResult(
            valid=False,
            code="INVALID_SCOPE",
            message="scope.allowed_files 与 scope.allowed_operations 必须为数组",
            approval_id=approval_id,
            approved_by=approved_by,
        )

    allowed_files: list[str] = []
    for item in raw_allowed_files:
        norm_item = risk_classifier.normalize_rel_path(str(item), project)
        if any(ch in norm_item for ch in _WILDCARD_CHARS):
            return VerificationResult(
                valid=False,
                code="WILDCARD_SCOPE_FORBIDDEN",
                message=f"scope.allowed_files 禁止使用通配符 ({item!r})，必须明确列出具体文件",
                approval_id=approval_id,
                approved_by=approved_by,
            )
        if norm_item:
            allowed_files.append(norm_item)

    allowed_ops = [str(op).strip() for op in raw_allowed_ops if str(op).strip()]
    forbidden_ops = {str(op).strip() for op in raw_forbidden_ops if str(op).strip()}

    if operation in forbidden_ops or operation not in allowed_ops:
        return VerificationResult(
            valid=False,
            code="OPERATION_NOT_APPROVED",
            message=f"操作类型 {operation!r} 未在本次批准范围 {allowed_ops} 内（或被明确禁止），请重新申请审批",
            approval_id=approval_id,
            approved_by=approved_by,
            approver_fingerprint=verified_fp,
            approved_at=approved_at_raw,
            expires_at=expires_at_raw,
            plan_sha256=plan_sha_expected,
            allowed_files=allowed_files,
            allowed_operations=allowed_ops,
        )

    norm_hr = [risk_classifier.normalize_rel_path(f, project) for f in high_risk_files if str(f).strip()]
    allowed_set = set(allowed_files)
    out_of_scope = sorted({f for f in norm_hr if f not in allowed_set})
    if out_of_scope:
        return VerificationResult(
            valid=False,
            code="OUT_OF_APPROVED_SCOPE",
            message=(
                f"以下高风险文件超出审批 {approval_id} 的允许范围: {', '.join(out_of_scope)} "
                f"（仅批准: {', '.join(allowed_files) or '无'}），必须重新申请人工审批"
            ),
            approval_id=approval_id,
            approved_by=approved_by,
            approver_fingerprint=verified_fp,
            approved_at=approved_at_raw,
            expires_at=expires_at_raw,
            plan_sha256=plan_sha_expected,
            allowed_files=allowed_files,
            allowed_operations=allowed_ops,
            out_of_scope_files=out_of_scope,
        )

    return VerificationResult(
        valid=True,
        code="APPROVED",
        message=f"人工签名授权校验通过 ({approval_id} by {approved_by}, fp={verified_fp})",
        approval_id=approval_id,
        approved_by=approved_by,
        approver_fingerprint=verified_fp,
        approved_at=approved_at_raw,
        expires_at=expires_at_raw,
        plan_sha256=plan_sha_expected,
        allowed_files=allowed_files,
        allowed_operations=allowed_ops,
    )


# ---------- Pre-Execution Decision Engine (Universal for DSH / Claude Code / Codex / Any Agent) ----------

HARD_DENY_VERIFICATION_CODES = frozenset(
    {
        "UNSIGNED_OR_LEGACY_APPROVAL",
        "UNSIGNED_APPROVAL",
        "INVALID_SIGNATURE_NAMESPACE",
        "PAYLOAD_TAMPERED",
        "SIGNATURE_INVALID",
        "FINGERPRINT_MISMATCH",
        "APPROVER_KEYRING_MODIFIED",
        "WILDCARD_SCOPE_FORBIDDEN",
        "APPROVAL_REVOKED",
    }
)


def evaluate_pre_exec(
    project: Path,
    tool_name: str,
    targets: list[str] | None = None,
    command: str | None = None,
    operation: str | None = None,
    on_missing_grant: str = "ask",
    write_audit: bool = True,
    now_dt: datetime | None = None,
) -> dict[str, Any]:
    """Evaluate a tool call BEFORE execution.

    Returns a dictionary:
      {
        "decision": "allow" | "deny" | "ask",
        "code": "...",
        "reason": "...",
        "displayReason": "...",
        "risk_categories": [...],
        "targets": [...],
        "approval_id": "...",
        "approved_by": "...",
      }
    """
    project = project.resolve()
    rules_data = load_rules_yaml(project)
    targets_list = [t for t in (targets or []) if str(t).strip()]

    # Case 1: Shell command evaluation
    if command is not None and str(command).strip():
        cmd_cls = risk_classifier.classify_command(command)
        if cmd_cls.is_hard_deny:
            result = {
                "decision": "deny",
                "code": "HARD_DENY_COMMAND",
                "reason": f"高风险/绕过命令被硬拒绝: {cmd_cls.reason}",
                "displayReason": f"【硬拒绝】{cmd_cls.reason}",
                "risk_categories": cmd_cls.categories,
                "targets": [],
                "operation": cmd_cls.operation,
                "command_preview": cmd_cls.command[:180],
            }
            if write_audit:
                append_audit_event(project, {"phase": "pre_exec", "tool": tool_name, **result})
            return result

        if not cmd_cls.is_high_risk:
            return {
                "decision": "allow",
                "code": "LOW_RISK_COMMAND",
                "reason": "低风险或只读命令，直接放行",
                "displayReason": "",
                "risk_categories": [],
                "targets": [],
                "operation": cmd_cls.operation,
            }

        # High-risk shell command -> check signed grant first
        op_name = operation or cmd_cls.operation
        vr = verify_approval(project, high_risk_files=[], operation=op_name, mode="pre_exec", now_dt=now_dt)
        if vr.valid:
            result = {
                "decision": "allow",
                "code": "APPROVED_BY_SIGNED_GRANT",
                "reason": vr.message,
                "displayReason": "",
                "risk_categories": cmd_cls.categories,
                "targets": [],
                "operation": op_name,
                "approval_id": vr.approval_id,
                "approved_by": vr.approved_by,
                "plan_sha256": vr.plan_sha256,
                "command_preview": cmd_cls.command[:180],
            }
            if write_audit:
                append_audit_event(project, {"phase": "pre_exec", "tool": tool_name, **result})
            return result

        # Forged/tampered approval -> ALWAYS hard DENY
        if vr.code in HARD_DENY_VERIFICATION_CODES:
            decision = "deny"
        else:
            decision = "ask" if on_missing_grant == "ask" else "deny"

        result = {
            "decision": decision,
            "code": vr.code,
            "reason": f"{cmd_cls.reason}；{vr.message}",
            "displayReason": (
                f"【高风险命令拦截】{cmd_cls.reason}\n"
                f"原因: {vr.message}\n"
                f"命令: {cmd_cls.command[:180]}\n"
                "提示: 允许仅放行本次单次执行，或在独立终端用 approve.py 签发范围授权。"
            ),
            "risk_categories": cmd_cls.categories,
            "targets": [],
            "operation": op_name,
            "command_preview": cmd_cls.command[:180],
        }
        if write_audit:
            append_audit_event(project, {"phase": "pre_exec", "tool": tool_name, **result})
        return result

    # Case 2: File mutation evaluation
    high_risk_hits: list[risk_classifier.PathClassification] = []
    for raw_t in targets_list:
        cls = risk_classifier.classify_path(raw_t, project=project, rules_data=rules_data)
        if cls.is_tamper_protected:
            result = {
                "decision": "deny",
                "code": "TAMPER_PROTECTED_PATH",
                "reason": f"禁止 AI 创建、修改或删除受保护审批/公钥文件: {cls.path}（{cls.reason}）",
                "displayReason": f"【硬拒绝】禁止 AI 修改受保护文件 {cls.path}",
                "risk_categories": cls.categories,
                "targets": [cls.path],
                "operation": operation or "modify_code",
            }
            if write_audit:
                append_audit_event(project, {"phase": "pre_exec", "tool": tool_name, **result})
            return result
        if cls.is_high_risk:
            high_risk_hits.append(cls)

    if not high_risk_hits:
        return {
            "decision": "allow",
            "code": "LOW_RISK_PATH",
            "reason": "普通低风险文件变更，免审批直接放行",
            "displayReason": "",
            "risk_categories": [],
            "targets": [risk_classifier.normalize_rel_path(t, project) for t in targets_list],
            "operation": operation or "modify_code",
        }

    hr_paths = [h.path for h in high_risk_hits]
    all_cats = sorted({c for h in high_risk_hits for c in h.categories})
    op_name = operation or "modify_code"
    vr = verify_approval(
        project,
        high_risk_files=hr_paths,
        operation=op_name,
        mode="pre_exec",
        all_changed_files=hr_paths,
        now_dt=now_dt,
    )

    if vr.valid:
        result = {
            "decision": "allow",
            "code": "APPROVED_BY_SIGNED_GRANT",
            "reason": vr.message,
            "displayReason": "",
            "risk_categories": all_cats,
            "targets": hr_paths,
            "operation": op_name,
            "approval_id": vr.approval_id,
            "approved_by": vr.approved_by,
            "plan_sha256": vr.plan_sha256,
        }
        if write_audit:
            append_audit_event(project, {"phase": "pre_exec", "tool": tool_name, **result})
        return result

    # Decide DENY vs ASK:
    # - Forged/unsigned/tampered approval.json -> ALWAYS DENY
    # - Missing plan.md -> ALWAYS DENY (enforces Plan -> Risk -> Approval -> Execute!)
    # - Otherwise (plan.md exists, missing grant / out-of-scope / expired) -> ASK if configured, else DENY
    plan_exists = (project / "plan.md").exists()
    if vr.code in HARD_DENY_VERIFICATION_CODES:
        decision = "deny"
    elif not plan_exists:
        decision = "deny"
        vr = VerificationResult(
            valid=False,
            code="PLAN_REQUIRED_BEFORE_EXECUTION",
            message=(
                f"修改高风险文件 ({', '.join(hr_paths)}) 前必须先完成 plan.md 方案与风险分析，"
                "并获得真实人工授权；请先写 plan.md，不得直接改高风险代码"
            ),
        )
    else:
        decision = "ask" if on_missing_grant == "ask" else "deny"

    cat_labels = [risk_classifier.DEFAULT_RISK_CATEGORIES.get(c, {}).get("label", c) for c in all_cats]
    result = {
        "decision": decision,
        "code": vr.code,
        "reason": f"高风险文件修改拦截 [{', '.join(cat_labels)}] ({', '.join(hr_paths)}): {vr.message}",
        "displayReason": (
            f"【高风险文件修改拦截】\n"
            f"分类: {', '.join(cat_labels)}\n"
            f"目标文件: {', '.join(hr_paths)}\n"
            f"原因: {vr.message}\n"
            "提示: 点击“允许”仅放行本次单次修改；多文件/持续任务请人工在独立终端运行 python automation/approve.py grant。"
        ),
        "risk_categories": all_cats,
        "targets": hr_paths,
        "operation": op_name,
    }
    if write_audit:
        append_audit_event(project, {"phase": "pre_exec", "tool": tool_name, **result})
    return result


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    ap = argparse.ArgumentParser(description="Playbook cryptographic approval verifier & pre-exec guard")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_pre = sub.add_parser("pre-exec", help="Evaluate a tool invocation before execution")
    p_pre.add_argument("--project", default=".")
    p_pre.add_argument("--tool", required=True)
    p_pre.add_argument("--target", action="append", default=[])
    p_pre.add_argument("--command", default=None)
    p_pre.add_argument("--operation", default=None)
    p_pre.add_argument("--on-missing-grant", choices=["ask", "deny"], default="ask")
    p_pre.add_argument("--no-audit", action="store_true")

    p_ver = sub.add_parser("verify", help="Verify artifacts/approval.json for given high-risk files")
    p_ver.add_argument("--project", default=".")
    p_ver.add_argument("--files", nargs="*", default=[])
    p_ver.add_argument("--operation", default="modify_code")
    p_ver.add_argument("--mode", choices=["pre_exec", "staged", "all", "commit"], default="staged")
    p_ver.add_argument("--commit-ref", default="HEAD")

    args = ap.parse_args()
    project = Path(args.project).resolve()

    if args.cmd == "pre-exec":
        res = evaluate_pre_exec(
            project=project,
            tool_name=args.tool,
            targets=args.target,
            command=args.command,
            operation=args.operation,
            on_missing_grant=args.on_missing_grant,
            write_audit=not args.no_audit,
        )
        print(json.dumps(res, ensure_ascii=False))
        if res["decision"] == "allow":
            return 0
        return 3 if res["decision"] == "ask" else 2

    if args.cmd == "verify":
        vr = verify_approval(
            project=project,
            high_risk_files=args.files,
            operation=args.operation,
            mode=args.mode,
            commit_ref=args.commit_ref,
        )
        print(json.dumps(vr.to_dict(), indent=2, ensure_ascii=False))
        return 0 if vr.valid else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
