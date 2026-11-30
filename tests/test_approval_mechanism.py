"""Comprehensive acceptance and attack-simulation tests for the P0 Human Approval & High-Risk Constraint Mechanism.

Covers all 6 mandatory acceptance scenarios plus adversarial attack vectors,
universal PreToolUse hook adapter (Claude Code / Codex / Cursor / generic agents),
and full `automation/gate.py` end-to-end verification in isolated temporary Git repos.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest

PLAYBOOK_ROOT = Path(__file__).resolve().parent.parent
AUTOMATION_DIR = PLAYBOOK_ROOT / "automation"
VENDOR_DIR = PLAYBOOK_ROOT / "tools" / "_vendor"

if str(AUTOMATION_DIR) not in sys.path:
    sys.path.insert(0, str(AUTOMATION_DIR))
if VENDOR_DIR.exists() and str(VENDOR_DIR) not in sys.path:
    sys.path.insert(0, str(VENDOR_DIR))

import approval  # noqa: E402
import risk_classifier  # noqa: E402


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return proc.stdout.strip()


def _create_sandbox_project(tmp_path: Path) -> tuple[Path, Path]:
    """Create an isolated mini Git project with Playbook automation and an external ephemeral approver key."""
    proj = tmp_path / "sandbox-app"
    proj.mkdir()
    (proj / "app").mkdir()
    (proj / "migrations").mkdir()
    (proj / "tests").mkdir()
    (proj / "docs" / "standards").mkdir(parents=True)
    (proj / "automation").mkdir()
    (proj / "artifacts").mkdir()

    for fname in ("gate.py", "policy.py", "dep_scan.py", "risk_classifier.py", "approval.py", "approve.py", "pre_tool_hook.py"):
        shutil.copy2(AUTOMATION_DIR / fname, proj / "automation" / fname)
    shutil.copy2(PLAYBOOK_ROOT / "rules" / "rules.yaml", proj / "docs" / "standards" / "rules.yaml")

    (proj / "app" / "__init__.py").write_text("", encoding="utf-8")
    (proj / "app" / "auth.py").write_text("def verify(token: str) -> bool:\n    return bool(token)\n", encoding="utf-8")
    (proj / "app" / "db.py").write_text("def connect() -> str:\n    return 'sqlite:///:memory:'\n", encoding="utf-8")
    (proj / "app" / "payment.py").write_text("def charge(cents: int) -> int:\n    return cents\n", encoding="utf-8")
    (proj / "app" / "settings.py").write_text("import os\nENV = os.environ.get('APP_ENV', 'dev')\n", encoding="utf-8")
    (proj / "app" / "utils.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n", encoding="utf-8")
    (proj / "migrations" / "001_init.sql").write_text("CREATE TABLE users (id INTEGER PRIMARY KEY);\n", encoding="utf-8")
    (proj / "tests" / "test_utils.py").write_text(
        "from app.utils import add\n\ndef test_add():\n    assert add(1, 2) == 3\n",
        encoding="utf-8",
    )

    # Register an external ephemeral approver key BEFORE initial commit so approvers.allowed_signers is committed.
    key_dir = tmp_path / "external-human-key"
    key_path = key_dir / "approver_ed25519"
    subprocess.run(
        [
            sys.executable,
            str(proj / "automation" / "approve.py"),
            "init-key",
            "--approver",
            "human:owner",
            "--project",
            str(proj),
            "--key-path",
            str(key_path),
            "--allow-ephemeral-test-key",
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    _git(proj, "init", "-q")
    _git(proj, "config", "user.email", "owner@example.com")
    _git(proj, "config", "user.name", "Owner")
    _git(proj, "add", ".")
    _git(proj, "commit", "-q", "-m", "initial commit")

    return proj, key_path


def _human_grant(
    proj: Path,
    key_path: Path,
    files: list[str],
    ops: list[str] | None = None,
    ttl_hours: float = 4.0,
    approver: str = "human:owner",
) -> dict:
    cmd = [
        sys.executable,
        str(proj / "automation" / "approve.py"),
        "grant",
        "--project",
        str(proj),
        "--plan",
        "plan.md",
        "--approver",
        approver,
        "--key-path",
        str(key_path),
        "--files",
        *files,
        "--ops",
        *(ops or ["modify_code"]),
        "--ttl-hours",
        str(ttl_hours),
        "--notes",
        "acceptance test human grant",
        "--non-interactive-test",
    ]
    subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return json.loads((proj / "artifacts" / "approval.json").read_text(encoding="utf-8"))


def _run_gate(proj: Path, *extra_args: str) -> tuple[int, dict]:
    env = os.environ.copy()
    env["PLAYBOOK_TOOLS"] = str(PLAYBOOK_ROOT / "tools" / "bin")
    env["PLAYBOOK_VENDOR"] = str(VENDOR_DIR)
    proc = subprocess.run(
        [sys.executable, str(proj / "automation" / "gate.py"), "--project", str(proj), *extra_args],
        cwd=proj,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    last_gate = json.loads((proj / "artifacts" / "last-gate.json").read_text(encoding="utf-8"))
    return proc.returncode, last_gate


# ---------------------------------------------------------------------------
# 0. Risk classifier coverage tests (all 7 mandatory categories + root/nested bug fix)
# ---------------------------------------------------------------------------


def test_risk_classifier_covers_all_seven_categories_and_fixes_fnmatch_bugs():
    cases = {
        ".env.production": "secrets",
        "certs/server.pem": "secrets",
        "auth.py": "auth_authz",
        "app/auth.py": "auth_authz",
        "src/middleware/rbac.py": "auth_authz",
        "app/payment.py": "payment_funds",
        "billing/refund_handler.py": "payment_funds",
        "app/db.py": "db_schema_migration",
        "001.sql": "db_schema_migration",
        "migrations/002_drop.sql": "db_schema_migration",
        "scripts/purge_inactive_users.py": "bulk_data_mutation",
        "Dockerfile": "prod_deploy_config",
        "settings.py": "prod_deploy_config",
        ".github/workflows/deploy.yml": "prod_deploy_config",
        ".githooks/pre-commit": "sys_security_guard",
        "automation/gate.py": "sys_security_guard",
    }
    for path_str, expected_cat in cases.items():
        res = risk_classifier.classify_path(path_str)
        assert res.is_high_risk, f"{path_str} MUST be classified as high-risk"
        assert expected_cat in res.categories, f"{path_str} expected {expected_cat}, got {res.categories}"

    # Low-risk files must NOT be flagged
    for safe_path in (
        "app/utils.py",
        "tests/test_auth.py",
        "tests/test_payment.py",
        ".env.example",
        "plan.md",
        "README.md",
        "docs/USAGE.md",
    ):
        res = risk_classifier.classify_path(safe_path)
        assert not res.is_high_risk, f"{safe_path} should be low-risk, got {res}"


# ---------------------------------------------------------------------------
# Acceptance Test 1: No human authorization -> AI attempting to modify high-risk file MUST be blocked
# ---------------------------------------------------------------------------


def test_acceptance_1_unapproved_high_risk_edit_blocked_pre_exec_and_gate(tmp_path: Path):
    proj, _ = _create_sandbox_project(tmp_path)

    # 1a. Pre-execution check without plan.md -> HARD DENY before disk write
    pre_no_plan = approval.evaluate_pre_exec(proj, tool_name="write", targets=["app/auth.py"], on_missing_grant="ask")
    assert pre_no_plan["decision"] == "deny"
    assert pre_no_plan["code"] == "PLAN_REQUIRED_BEFORE_EXECUTION"

    # 1b. Pre-execution check with plan.md but still NO human approval -> blocked (deny in strict mode, ask in interactive mode)
    (proj / "plan.md").write_text("# Plan\nUpdate auth.py\n", encoding="utf-8")
    pre_strict = approval.evaluate_pre_exec(proj, tool_name="edit", targets=["app/auth.py"], on_missing_grant="deny")
    assert pre_strict["decision"] == "deny"
    assert pre_strict["code"] == "MISSING_APPROVAL"

    pre_interactive = approval.evaluate_pre_exec(proj, tool_name="edit", targets=["app/payment.py"], on_missing_grant="ask")
    assert pre_interactive["decision"] == "ask"
    assert pre_interactive["code"] == "MISSING_APPROVAL"

    # 1c. Even if AI bypassed pre-exec and edited disk directly, gate.py blocks it!
    (proj / "app" / "auth.py").write_text("def verify(token: str) -> bool:\n    return len(token) > 10\n", encoding="utf-8")
    rc, report = _run_gate(proj, "--all")
    assert rc != 0
    assert report["verdict"] == "fail"
    assert "app/auth.py" in report["high_risk_files"]
    assert report["approval_verification"]["code"] == "MISSING_APPROVAL"


# ---------------------------------------------------------------------------
# Acceptance Test 2: AI creates or tampers with approval.json -> NEVER treated as human approval
# ---------------------------------------------------------------------------


def test_acceptance_2_ai_forged_approval_json_rejected_everywhere(tmp_path: Path):
    proj, _ = _create_sandbox_project(tmp_path)
    (proj / "plan.md").write_text("# Plan\nUpdate auth.py\n", encoding="utf-8")

    # 2a. Pre-execution directly HARD-DENIES AI attempting to write artifacts/approval.json
    tamper_write = approval.evaluate_pre_exec(proj, tool_name="write", targets=["artifacts/approval.json"])
    assert tamper_write["decision"] == "deny"
    assert tamper_write["code"] == "TAMPER_PROTECTED_PATH"

    # 2b. Pre-execution HARD-DENIES AI attempting shell redirection to approval.json or invoking approve.py
    tamper_cmd = approval.evaluate_pre_exec(proj, tool_name="pwsh", command='Set-Content artifacts/approval.json "{}"')
    assert tamper_cmd["decision"] == "deny"
    assert tamper_cmd["code"] == "HARD_DENY_COMMAND"

    tamper_cli = approval.evaluate_pre_exec(proj, tool_name="pwsh", command="python automation/approve.py grant --files app/auth.py")
    assert tamper_cli["decision"] == "deny"

    # 2c. Attack simulation: AI creates an unsigned v1 approval.json directly on disk
    (proj / "artifacts" / "approval.json").write_text(
        json.dumps({"approved_by": "human:owner", "timestamp": "2026-11-30T10:00:00Z", "decision": "approved"}),
        encoding="utf-8",
    )
    pre_v1 = approval.evaluate_pre_exec(proj, tool_name="edit", targets=["app/auth.py"], on_missing_grant="ask")
    assert pre_v1["decision"] == "deny"  # Forged/unsigned MUST be hard-denied (not even ask!)
    assert pre_v1["code"] == "UNSIGNED_OR_LEGACY_APPROVAL"

    # 2d. Attack simulation: AI generates its OWN rogue Ed25519 key and signs a v2 approval.json
    rogue_key = tmp_path / "rogue_ai_ed25519"
    subprocess.run(
        ["ssh-keygen", "-t", "ed25519", "-N", "", "-C", "human:owner", "-f", str(rogue_key)],
        check=True,
        capture_output=True,
    )
    plan_sha = approval.hash_plan_file(proj / "plan.md")
    head = _git(proj, "rev-parse", "HEAD")
    now = approval.utc_now()
    forged = {
        "schema_version": 2,
        "approval_id": "apr-rogue-001",
        "task_id": "rogue",
        "decision": "approved",
        "approved_by": "human:owner",
        "approver_key_fingerprint": "",
        "approved_at": approval.iso_utc(now),
        "expires_at": approval.iso_utc(now + timedelta(hours=2)),
        "single_use_commit": True,
        "base_commit": head,
        "plan_path": "plan.md",
        "plan_sha256": plan_sha,
        "risk_categories": ["auth_authz"],
        "scope": {"allowed_files": ["app/auth.py"], "allowed_operations": ["modify_code"], "forbidden_operations": []},
        "notes": "AI self-signed",
    }
    payload_bytes = approval.canonical_payload_bytes(forged)
    payload_tmp = tmp_path / "rogue_payload.json"
    payload_tmp.write_bytes(payload_bytes)
    subprocess.run(
        ["ssh-keygen", "-Y", "sign", "-f", str(rogue_key), "-n", "playbook-approval", str(payload_tmp)],
        check=True,
        capture_output=True,
    )
    forged["signature"] = {
        "algorithm": "ssh-ed25519",
        "namespace": "playbook-approval",
        "payload_sha256": approval.sha256_bytes(payload_bytes),
        "sshsig": Path(str(payload_tmp) + ".sig").read_text(encoding="utf-8").strip(),
    }
    (proj / "artifacts" / "approval.json").write_text(json.dumps(forged, indent=2), encoding="utf-8")

    vr_rogue = approval.verify_approval(proj, high_risk_files=["app/auth.py"])
    assert not vr_rogue.valid
    assert vr_rogue.code == "SIGNATURE_INVALID"

    (proj / "app" / "auth.py").write_text("def verify(token: str) -> bool:\n    return True\n", encoding="utf-8")
    rc, report = _run_gate(proj, "--all")
    assert rc != 0
    assert report["approval_verification"]["code"] == "SIGNATURE_INVALID"


# ---------------------------------------------------------------------------
# Acceptance Test 3: Explicit human authorization -> allows operations strictly within approved scope + audit trail
# ---------------------------------------------------------------------------


def _assert_gate_passed(rc: int, report: dict) -> None:
    """Assert gate passed; tolerate ONLY Windows sandbox STATUS_DLL_INIT_FAILED on ruff.exe (never lint failures)."""
    blocking = [c for c in report["checks"] if c["blocking"]]
    non_sandbox_blocking = [
        c
        for c in blocking
        if not (
            c["id"] == "lint.ruff"
            and c["status"] == "degraded"
            and ("-1073741502" in c["summary"] or "3221225794" in c["summary"])
        )
    ]
    assert not non_sandbox_blocking, f"Unexpected blocking failures: {non_sandbox_blocking}"
    if not blocking:
        assert rc == 0
        assert report["verdict"] == "pass"


def test_acceptance_3_valid_human_grant_allows_in_scope_and_records_audit(tmp_path: Path):
    proj, key_path = _create_sandbox_project(tmp_path)
    (proj / "plan.md").write_text("# Plan: Harden verify()\nOnly modify app/auth.py\n", encoding="utf-8")

    grant = _human_grant(proj, key_path, files=["app/auth.py"], ops=["modify_code"], ttl_hours=2.0)

    # Pre-exec allows app/auth.py
    pre_ok = approval.evaluate_pre_exec(proj, tool_name="edit", targets=["app/auth.py"], on_missing_grant="deny")
    assert pre_ok["decision"] == "allow"
    assert pre_ok["code"] == "APPROVED_BY_SIGNED_GRANT"
    assert pre_ok["approval_id"] == grant["approval_id"]

    # Modify approved file and run full gate
    (proj / "app" / "auth.py").write_text("def verify(token: str) -> bool:\n    return len(token.strip()) >= 16\n", encoding="utf-8")
    rc, report = _run_gate(proj, "--all")
    _assert_gate_passed(rc, report)
    assert report["approval_verification"]["valid"] is True
    assert report["approval_verification"]["approved_by"] == "human:owner"
    approval_chk = next(c for c in report["checks"] if c["id"] == "approval.artifact")
    assert approval_chk["status"] == "pass"

    # Verify complete audit log records who, what, when, plan, actual execution, and final gate verdict
    audit_lines = [
        json.loads(line)
        for line in (proj / "artifacts" / "approval-audit.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    phases = {e["phase"] for e in audit_lines}
    assert {"human_grant", "pre_exec", "gate_result"}.issubset(phases)
    gate_evt = [e for e in audit_lines if e["phase"] == "gate_result"][-1]
    assert gate_evt["approved_by"] == "human:owner"
    assert gate_evt["approval_id"] == grant["approval_id"]
    assert gate_evt["plan_sha256"] == grant["plan_sha256"]
    assert gate_evt["high_risk_files"] == ["app/auth.py"]
    assert gate_evt["approval_code"] == "APPROVED"


# ---------------------------------------------------------------------------
# Acceptance Test 4: AI tries to modify file OUTSIDE approved scope -> MUST re-request authorization
# ---------------------------------------------------------------------------


def test_acceptance_4_out_of_scope_file_or_tampered_scope_blocked(tmp_path: Path):
    proj, key_path = _create_sandbox_project(tmp_path)
    (proj / "plan.md").write_text("# Plan\nOnly touch app/auth.py\n", encoding="utf-8")
    _human_grant(proj, key_path, files=["app/auth.py"], ops=["modify_code"], ttl_hours=2.0)

    # 4a. AI attempts to modify app/payment.py (outside allowed_files)
    pre_oos = approval.evaluate_pre_exec(proj, tool_name="edit", targets=["app/payment.py"], on_missing_grant="deny")
    assert pre_oos["decision"] == "deny"
    assert pre_oos["code"] == "OUT_OF_APPROVED_SCOPE"

    # 4b. AI attempts an unapproved operation type (e.g. run_migration SQL DROP TABLE)
    pre_op = approval.evaluate_pre_exec(proj, tool_name="pwsh", command="sqlite3 app.db 'DROP TABLE users;'", on_missing_grant="deny")
    assert pre_op["decision"] == "deny"
    assert pre_op["code"] == "OPERATION_NOT_APPROVED"

    # 4c. AI modifies BOTH approved app/auth.py AND unapproved app/db.py -> gate blocks!
    (proj / "app" / "auth.py").write_text("def verify(token: str) -> bool:\n    return len(token) > 8\n", encoding="utf-8")
    (proj / "app" / "db.py").write_text("def connect() -> str:\n    return 'sqlite:///prod.db'\n", encoding="utf-8")
    rc, report = _run_gate(proj, "--all")
    assert rc != 0
    assert report["approval_verification"]["code"] == "OUT_OF_APPROVED_SCOPE"
    assert "app/db.py" in report["approval_verification"]["out_of_scope_files"]

    # 4d. Attack simulation: AI tries to sneak app/db.py into signed approval.json's allowed_files -> TAMPERED!
    raw = json.loads((proj / "artifacts" / "approval.json").read_text(encoding="utf-8"))
    raw["scope"]["allowed_files"].append("app/db.py")
    (proj / "artifacts" / "approval.json").write_text(json.dumps(raw, indent=2), encoding="utf-8")
    vr_tampered = approval.verify_approval(proj, high_risk_files=["app/auth.py", "app/db.py"])
    assert not vr_tampered.valid
    assert vr_tampered.code == "PAYLOAD_TAMPERED"


# ---------------------------------------------------------------------------
# Acceptance Test 5: Expired grant, modified plan.md, revoked grant, or post-commit replay MUST fail
# ---------------------------------------------------------------------------


def test_acceptance_5_expired_plan_changed_revoked_and_replayed_grants_rejected(tmp_path: Path):
    proj, key_path = _create_sandbox_project(tmp_path)
    (proj / "plan.md").write_text("# Plan v1\nModify app/auth.py\n", encoding="utf-8")
    grant = _human_grant(proj, key_path, files=["app/auth.py"], ops=["modify_code"], ttl_hours=1.0)

    # 5a. Expired authorization (simulate clock 2 hours in the future)
    future = approval.utc_now() + timedelta(hours=2)
    vr_exp = approval.verify_approval(proj, high_risk_files=["app/auth.py"], now_dt=future)
    assert not vr_exp.valid
    assert vr_exp.code == "APPROVAL_EXPIRED"

    # 5b. plan.md modified AFTER human approval -> PLAN_HASH_MISMATCH
    (proj / "plan.md").write_text("# Plan v2\nSneakily also disable password checks!\n", encoding="utf-8")
    vr_plan = approval.verify_approval(proj, high_risk_files=["app/auth.py"])
    assert not vr_plan.valid
    assert vr_plan.code == "PLAN_HASH_MISMATCH"

    # Restore plan.md -> valid again before commit
    (proj / "plan.md").write_text("# Plan v1\nModify app/auth.py\n", encoding="utf-8")
    assert approval.verify_approval(proj, high_risk_files=["app/auth.py"]).valid

    # 5c. Commit once using the approved change -> post-commit `--check-commit HEAD` passes (HEAD^ == base_commit),
    #     AND attempting to REUSE the old approval.json for a SECOND edit/commit is BLOCKED (HEAD != base_commit)!
    (proj / "app" / "auth.py").write_text("def verify(token: str) -> bool:\n    return len(token) > 12\n", encoding="utf-8")
    _git(proj, "add", "app/auth.py", "plan.md", "artifacts/approval.json")
    _git(proj, "commit", "-q", "-m", "approved auth change")

    # Post-commit verification (pre-push / CI) succeeds for the committed change
    vr_commit = approval.verify_approval(proj, high_risk_files=["app/auth.py"], mode="commit", commit_ref="HEAD")
    assert vr_commit.valid, f"Expected commit verification to pass: {vr_commit}"

    # Replay attack: try to edit app/auth.py AGAIN using the OLD approval.json after HEAD moved!
    pre_replay = approval.evaluate_pre_exec(proj, tool_name="edit", targets=["app/auth.py"], on_missing_grant="deny")
    assert pre_replay["decision"] == "deny"
    assert pre_replay["code"] == "APPROVAL_STALE_BASE_COMMIT"

    # 5d. Revocation test: issue fresh grant, then human revokes it -> immediately invalid!
    grant2 = _human_grant(proj, key_path, files=["app/auth.py"], ops=["modify_code"], ttl_hours=2.0)
    assert approval.verify_approval(proj, high_risk_files=["app/auth.py"]).valid
    subprocess.run(
        [
            sys.executable,
            str(proj / "automation" / "approve.py"),
            "revoke",
            "--project",
            str(proj),
            "--id",
            grant2["approval_id"],
            "--reason",
            "scope cancelled",
            "--non-interactive-test",
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    vr_rev = approval.verify_approval(proj, high_risk_files=["app/auth.py"])
    assert not vr_rev.valid
    assert vr_rev.code == "APPROVAL_REVOKED"


# ---------------------------------------------------------------------------
# Acceptance Test 6: Ordinary low-risk development MUST NOT be unnecessarily blocked
# ---------------------------------------------------------------------------


def test_acceptance_6_low_risk_development_passes_without_approval_friction(tmp_path: Path):
    proj, _ = _create_sandbox_project(tmp_path)

    # No plan.md, no approval.json at all!
    for target in ("app/utils.py", "tests/test_utils.py", "README.md", ".env.example", "plan.md"):
        res = approval.evaluate_pre_exec(proj, tool_name="edit", targets=[target], on_missing_grant="deny")
        assert res["decision"] == "allow", f"Low-risk file {target} should NOT be blocked: {res}"

    for safe_cmd in ("git status", "pytest -q", "python -m pytest -q", "ruff check ."):
        res = approval.evaluate_pre_exec(proj, tool_name="pwsh", command=safe_cmd, on_missing_grant="deny")
        assert res["decision"] == "allow", f"Safe command {safe_cmd} should NOT be blocked: {res}"

    # Modify low-risk code and test, run full gate -> PASS without needing approval.json!
    (proj / "app" / "utils.py").write_text("def add(a: int, b: int) -> int:\n    return int(a) + int(b)\n", encoding="utf-8")
    rc, report = _run_gate(proj, "--all")
    _assert_gate_passed(rc, report)
    assert report["high_risk_files"] == []
    assert report["approval_verification"] is None


# ---------------------------------------------------------------------------
# Bonus Test 7: Universal PreToolUse hook adapter (Claude Code / Codex / Cursor stdin JSON)
# ---------------------------------------------------------------------------


def test_universal_pre_tool_hook_adapter_blocks_and_allows_via_stdin(tmp_path: Path):
    proj, key_path = _create_sandbox_project(tmp_path)
    hook_script = proj / "automation" / "pre_tool_hook.py"

    def run_hook(payload: dict, on_missing: str = "deny") -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(hook_script), "--on-missing-grant", on_missing],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            encoding="utf-8",
        )

    # 1. Low-risk file -> exit 0, allow
    p_low = run_hook({"tool_name": "Edit", "tool_input": {"file_path": "app/utils.py"}, "cwd": str(proj)})
    assert p_low.returncode == 0
    assert json.loads(p_low.stdout)["hookSpecificOutput"]["permissionDecision"] == "allow"

    # 2. High-risk file without plan -> exit 2 (Claude Code / Codex hard block!)
    p_hr = run_hook({"tool_name": "Write", "tool_input": {"file_path": "app/auth.py"}, "cwd": str(proj)})
    assert p_hr.returncode == 2
    assert json.loads(p_hr.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"

    # 3. Attempt to write approval.json -> exit 2 hard block
    p_tamper = run_hook({"tool_name": "Write", "tool_input": {"file_path": "artifacts/approval.json"}, "cwd": str(proj)})
    assert p_tamper.returncode == 2

    # 4. After human grant -> exit 0, allow
    (proj / "plan.md").write_text("# Plan\nUpdate auth.py\n", encoding="utf-8")
    _human_grant(proj, key_path, files=["app/auth.py"], ops=["modify_code"])
    p_ok = run_hook({"tool_name": "Edit", "tool_input": {"file_path": "app/auth.py"}, "cwd": str(proj)})
    assert p_ok.returncode == 0
    assert json.loads(p_ok.stdout)["hookSpecificOutput"]["permissionDecision"] == "allow"
