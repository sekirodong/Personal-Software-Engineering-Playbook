"""Human-only interactive CLI for managing cryptographic high-risk approvals.

MUST be executed by the accountable human in their own terminal (never by AI).
Uses native OpenSSH Ed25519 signing (`ssh-keygen -Y sign`) with a passphrase-protected
private key stored outside the project workspace (`~/.playbook-auth/approver_ed25519`).

Subcommands:
  python automation/approve.py init-key --approver "human:alice" [--project .]
  python automation/approve.py grant --project . --plan plan.md --files app/auth.py --ops modify_code [--ttl-hours 4]
  python automation/approve.py revoke --project . --id apr-20261130-xxxxxx [--reason "..."]
  python automation/approve.py status --project .
"""
from __future__ import annotations

import argparse
import getpass
import json
import os
import secrets
import subprocess
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import approval  # noqa: E402
import risk_classifier  # noqa: E402

DEFAULT_KEY_PATH = Path.home() / ".playbook-auth" / "approver_ed25519"


def _require_tty(non_interactive_test: bool) -> None:
    if non_interactive_test:
        return
    if not sys.stdin.isatty():
        raise SystemExit(
            "拒绝执行：approve.py 必须由人工在交互式终端中亲自运行，禁止在非交互式管道或 AI 子进程中自动签发审批。"
        )


def _key_fingerprint(keygen: str, pub_path: Path) -> str:
    proc = subprocess.run([keygen, "-lf", str(pub_path)], capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        return ""
    for token in (proc.stdout or "").split():
        if token.startswith("SHA256:"):
            return token
    return ""


def _upsert_allowed_signer(signers_path: Path, approver: str, pub_line: str) -> None:
    parts = pub_line.strip().split()
    if len(parts) < 2:
        raise SystemExit(f"公钥格式无效: {pub_line}")
    key_type, key_blob = parts[0], parts[1]
    entry = f'{approver} namespaces="{approval.SIGN_NAMESPACE}" {key_type} {key_blob}'
    signers_path.parent.mkdir(parents=True, exist_ok=True)
    existing: list[str] = []
    if signers_path.exists():
        existing = [ln.rstrip("\r\n") for ln in signers_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    filtered = [ln for ln in existing if not (ln.startswith(f"{approver} ") and key_blob in ln)]
    filtered.append(entry)
    signers_path.write_text("\n".join(filtered) + "\n", encoding="utf-8", newline="\n")


def cmd_init_key(args: argparse.Namespace) -> int:
    _require_tty(args.allow_ephemeral_test_key)
    keygen = approval.find_ssh_keygen()
    if not keygen:
        raise SystemExit("未找到 ssh-keygen，请确认已安装 OpenSSH Client。")

    key_path = Path(args.key_path).expanduser().resolve()
    pub_path = Path(str(key_path) + ".pub")
    project = Path(args.project).resolve()

    if key_path.exists() and not args.force:
        if not pub_path.exists():
            raise SystemExit(f"私钥已存在但缺少公钥 {pub_path}；如需重建请传 --force。")
        print(f"复用已有人工签名密钥: {key_path}")
    else:
        key_path.parent.mkdir(parents=True, exist_ok=True)
        if key_path.exists():
            key_path.unlink()
        if pub_path.exists():
            pub_path.unlink()

        if args.allow_ephemeral_test_key:
            passphrase = ""
        else:
            print("正在生成人工专属 Ed25519 审批私钥（存放在项目工作区之外）。")
            print("安全提示：因为沙箱不阻止读取工作区外文件，私钥【必须设置非空口令】以防 AI 盗签！")
            p1 = getpass.getpass("请输入私钥口令（至少 6 位，不可为空）: ")
            if len(p1) < 6:
                raise SystemExit("口令过短（至少 6 位），已中止。")
            p2 = getpass.getpass("请再次输入私钥口令确认: ")
            if p1 != p2:
                raise SystemExit("两次输入的口令不一致，已中止。")
            passphrase = p1

        proc = subprocess.run(
            [keygen, "-t", "ed25519", "-C", args.approver, "-N", passphrase, "-f", str(key_path)],
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode != 0:
            raise SystemExit(f"ssh-keygen 生成密钥失败: {proc.stderr or proc.stdout}")

        if os.name != "nt":
            os.chmod(key_path, 0o600)

    pub_line = pub_path.read_text(encoding="utf-8").strip()
    fp = _key_fingerprint(keygen, pub_path)
    signers_path = project / approval.ALLOWED_SIGNERS_REL
    _upsert_allowed_signer(signers_path, args.approver, pub_line)

    print(
        json.dumps(
            {
                "status": "ok",
                "approver": args.approver,
                "private_key": str(key_path),
                "public_key": str(pub_path),
                "fingerprint": fp,
                "allowed_signers": str(signers_path),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def _sign_bytes(keygen: str, key_path: Path, payload_bytes: bytes) -> str:
    with tempfile.TemporaryDirectory(prefix="playbook-sign-") as td:
        payload_file = Path(td) / "payload.json"
        payload_file.write_bytes(payload_bytes)
        # Do NOT capture stdin/stdout/stderr when interactive so OpenSSH can prompt for the human passphrase on TTY!
        interactive = sys.stdin.isatty()
        proc = subprocess.run(
            [keygen, "-Y", "sign", "-f", str(key_path), "-n", approval.SIGN_NAMESPACE, str(payload_file)],
            capture_output=not interactive,
            timeout=120,
        )
        if proc.returncode != 0:
            err = ""
            if not interactive:
                err = (proc.stderr or b"").decode("utf-8", errors="replace").strip()
            raise SystemExit(f"ssh-keygen 签名失败（口令错误或已取消）: {err}")
        sig_file = Path(str(payload_file) + ".sig")
        if not sig_file.exists():
            raise SystemExit("未生成签名文件")
        return sig_file.read_text(encoding="utf-8").strip()


def cmd_grant(args: argparse.Namespace) -> int:
    _require_tty(args.non_interactive_test)
    keygen = approval.find_ssh_keygen()
    if not keygen:
        raise SystemExit("未找到 ssh-keygen，无法签发加密审批。")

    project = Path(args.project).resolve()
    key_path = Path(args.key_path).expanduser().resolve()
    pub_path = Path(str(key_path) + ".pub")
    if not key_path.exists() or not pub_path.exists():
        raise SystemExit(
            f"未找到人工签名密钥 {key_path}。请先运行:\n"
            f'  python automation/approve.py init-key --approver "{args.approver}" --project "{project}"'
        )

    signers_path = project / approval.ALLOWED_SIGNERS_REL
    if not signers_path.exists():
        raise SystemExit(
            f"项目缺少 {approval.ALLOWED_SIGNERS_REL}。请先运行 init-key 注册受信任审批人公钥。"
        )

    plan_rel = risk_classifier.normalize_rel_path(args.plan, project)
    plan_file = project / plan_rel
    if not plan_file.exists():
        raise SystemExit(f"方案文件 {plan_rel} 不存在；高风险变更必须先写方案再审批。")

    if not (0.05 <= args.ttl_hours <= approval.MAX_TTL_HOURS):
        raise SystemExit(f"--ttl-hours 必须在 0.05 到 {approval.MAX_TTL_HOURS} 小时之间。")

    allowed_files: list[str] = []
    for raw_f in args.files:
        norm = risk_classifier.normalize_rel_path(raw_f, project)
        if any(ch in norm for ch in "*?["):
            raise SystemExit(f"禁止在 --files 中使用通配符 ({raw_f!r})，必须明确列出具体文件。")
        if risk_classifier.is_tamper_protected(norm, raw_path=raw_f):
            raise SystemExit(f"禁止将受防篡改保护的文件 ({norm}) 列入 AI 可写批准范围。")
        if norm and norm not in allowed_files:
            allowed_files.append(norm)

    allowed_ops = [op.strip() for op in args.ops if op.strip()]
    if not allowed_ops:
        raise SystemExit("必须至少指定一个 --ops 操作类型（例如 modify_code）。")

    rules_data = approval.load_rules_yaml(project)
    classified = risk_classifier.classify_files(allowed_files, project=project, rules_data=rules_data)
    detected_cats = sorted({c for cls in classified.values() for c in cls.categories})
    for extra_cat in args.risk_categories or []:
        if extra_cat not in detected_cats:
            detected_cats.append(extra_cat)

    plan_sha = approval.hash_plan_file(plan_file)
    base_commit = approval.git_output(project, "rev-parse", "HEAD")
    now = approval.utc_now()
    expires = now + timedelta(hours=args.ttl_hours)
    approval_id = f"apr-{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}"
    fp = _key_fingerprint(keygen, pub_path)

    record = {
        "schema_version": approval.SCHEMA_VERSION,
        "approval_id": approval_id,
        "task_id": args.task_id or f"task-{now.strftime('%Y%m%d-%H%M%S')}",
        "decision": "approved",
        "approved_by": args.approver,
        "approver_key_fingerprint": fp,
        "approved_at": approval.iso_utc(now),
        "expires_at": approval.iso_utc(expires),
        "single_use_commit": not args.multi_commit,
        "base_commit": base_commit,
        "plan_path": plan_rel,
        "plan_sha256": plan_sha,
        "risk_categories": detected_cats,
        "scope": {
            "allowed_files": allowed_files,
            "allowed_operations": allowed_ops,
            "forbidden_operations": [
                op for op in ("tamper_or_bypass", "git_history_rewrite", "prod_deploy", "delete_data") if op not in allowed_ops
            ],
        },
        "notes": args.notes or "",
    }

    if not args.non_interactive_test:
        print("=" * 64)
        print("人工高风险操作审批确认单")
        print("=" * 64)
        print(f"审批人      : {args.approver} ({fp})")
        print(f"方案文件    : {plan_rel} (SHA256: {plan_sha[:16]}...)")
        print(f"基准提交    : {base_commit or '(非 Git 仓库或尚无提交)'}")
        print(f"风险分类    : {', '.join(detected_cats) or 'manual'}")
        print(f"允许文件    : {', '.join(allowed_files) or '(仅限非文件命令)'}")
        print(f"允许操作    : {', '.join(allowed_ops)}")
        print(f"有效期至    : {record['expires_at']} ({args.ttl_hours} 小时)")
        print(f"单次提交绑定: {'是' if record['single_use_commit'] else '否'}")
        print("=" * 64)
        ans = input("确认已阅读方案并亲自批准以上范围？输入 YES 继续: ").strip()
        if ans != "YES":
            raise SystemExit("人工已取消审批。")

    payload_bytes = approval.canonical_payload_bytes(record)
    sshsig = _sign_bytes(keygen, key_path, payload_bytes)
    record["signature"] = {
        "algorithm": "ssh-ed25519",
        "namespace": approval.SIGN_NAMESPACE,
        "payload_sha256": approval.sha256_bytes(payload_bytes),
        "sshsig": sshsig,
    }

    # Immediate self-verification before writing!
    ok, verified_fp, detail = approval.verify_ssh_signature(signers_path, args.approver, payload_bytes, sshsig)
    if not ok:
        raise SystemExit(
            f"签发后本地验签失败（请确认 {args.approver} 的公钥已写入 {approval.ALLOWED_SIGNERS_REL}）: {detail}"
        )

    approval_file = project / approval.APPROVAL_FILE_REL
    archive_file = project / "artifacts" / "approvals" / f"{approval_id}.json"
    approval_file.parent.mkdir(parents=True, exist_ok=True)
    archive_file.parent.mkdir(parents=True, exist_ok=True)
    rendered = json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    approval_file.write_text(rendered, encoding="utf-8", newline="\n")
    archive_file.write_text(rendered, encoding="utf-8", newline="\n")

    approval.append_audit_event(
        project,
        {
            "phase": "human_grant",
            "approval_id": approval_id,
            "approved_by": args.approver,
            "approver_fingerprint": verified_fp or fp,
            "approved_at": record["approved_at"],
            "expires_at": record["expires_at"],
            "plan_path": plan_rel,
            "plan_sha256": plan_sha,
            "base_commit": base_commit,
            "risk_categories": detected_cats,
            "allowed_files": allowed_files,
            "allowed_operations": allowed_ops,
            "notes": record["notes"],
        },
    )

    print(f"已签发加密人工审批: {approval_id} -> {approval_file}")
    return 0


def cmd_revoke(args: argparse.Namespace) -> int:
    _require_tty(args.non_interactive_test)
    project = Path(args.project).resolve()
    rev_file = project / approval.REVOCATIONS_REL
    rev_file.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "approval_id": args.id,
        "revoked_by": args.approver,
        "revoked_at": approval.iso_utc(),
        "reason": args.reason or "人工主动撤销",
    }
    with rev_file.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    approval.append_audit_event(project, {"phase": "human_revoke", **entry})
    print(f"已撤销审批: {args.id}")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    project = Path(args.project).resolve()
    ap_file = project / approval.APPROVAL_FILE_REL
    if not ap_file.exists():
        print("当前无 artifacts/approval.json。")
        return 1
    try:
        rec = json.loads(ap_file.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"approval.json 读取失败: {exc}")
        return 1

    scope = rec.get("scope") if isinstance(rec, dict) else {}
    files = scope.get("allowed_files", []) if isinstance(scope, dict) else []
    ops = scope.get("allowed_operations", ["modify_code"]) if isinstance(scope, dict) else ["modify_code"]
    vr = approval.verify_approval(
        project,
        high_risk_files=files if isinstance(files, list) else [],
        operation=ops[0] if isinstance(ops, list) and ops else "modify_code",
        mode="pre_exec",
    )
    print(json.dumps(vr.to_dict(), indent=2, ensure_ascii=False))
    return 0 if vr.valid else 1


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    ap = argparse.ArgumentParser(description="Human-only cryptographic approval CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-key", help="Generate passphrase-protected Ed25519 approver key")
    p_init.add_argument("--approver", default="human:project-owner")
    p_init.add_argument("--project", default=".")
    p_init.add_argument("--key-path", default=str(DEFAULT_KEY_PATH))
    p_init.add_argument("--force", action="store_true")
    p_init.add_argument("--allow-ephemeral-test-key", action="store_true", help=argparse.SUPPRESS)

    p_grant = sub.add_parser("grant", help="Sign a scoped, time-bound approval.json")
    p_grant.add_argument("--project", default=".")
    p_grant.add_argument("--plan", default="plan.md")
    p_grant.add_argument("--approver", default="human:project-owner")
    p_grant.add_argument("--key-path", default=str(DEFAULT_KEY_PATH))
    p_grant.add_argument("--files", nargs="*", default=[])
    p_grant.add_argument("--ops", nargs="+", default=["modify_code"])
    p_grant.add_argument("--risk-categories", nargs="*", default=[])
    p_grant.add_argument("--ttl-hours", type=float, default=4.0)
    p_grant.add_argument("--task-id", default="")
    p_grant.add_argument("--notes", default="")
    p_grant.add_argument("--multi-commit", action="store_true")
    p_grant.add_argument("--non-interactive-test", action="store_true", help=argparse.SUPPRESS)

    p_rev = sub.add_parser("revoke", help="Revoke an issued approval_id")
    p_rev.add_argument("--project", default=".")
    p_rev.add_argument("--id", required=True)
    p_rev.add_argument("--approver", default="human:project-owner")
    p_rev.add_argument("--reason", default="")
    p_rev.add_argument("--non-interactive-test", action="store_true", help=argparse.SUPPRESS)

    p_st = sub.add_parser("status", help="Inspect and verify current approval.json")
    p_st.add_argument("--project", default=".")

    args = ap.parse_args()
    if args.cmd == "init-key":
        return cmd_init_key(args)
    if args.cmd == "grant":
        return cmd_grant(args)
    if args.cmd == "revoke":
        return cmd_revoke(args)
    if args.cmd == "status":
        return cmd_status(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
