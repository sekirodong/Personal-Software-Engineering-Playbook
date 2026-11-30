"""Quality gate orchestrator for the Personal Software Engineering Playbook.

Runs deterministic checks over a project and writes an auditable JSON record.
AI instructions are not a security guarantee: this script is the enforcement layer.

Usage:
  python automation/gate.py --staged            # pre-commit
  python automation/gate.py --all               # full working tree
  python automation/gate.py --all --require-review --strict   # CI / pre-push
  python automation/gate.py --self-test         # validate the environment
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent

_pythonpath = os.environ.get("PLAYBOOK_VENDOR")
if _pythonpath and _pythonpath not in sys.path:
    sys.path.insert(0, _pythonpath)
try:
    import yaml  # type: ignore
except ModuleNotFoundError:  # pragma: no cover
    yaml = None


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_yaml(path: Path):
    if yaml is None:
        raise SystemExit(
            "PyYAML is required. Install it (`pip install pyyaml`) or set PLAYBOOK_VENDOR "
            "to a directory containing PyYAML."
        )
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def find_tool(name: str, project: Path) -> str | None:
    exe = name + (".exe" if os.name == "nt" else "")
    candidates = [
        project / "automation" / "bin" / exe,
        Path(os.environ["PLAYBOOK_TOOLS"]) / exe if os.environ.get("PLAYBOOK_TOOLS") else None,
        Path.home() / ".dsh" / "playbook-tools" / exe,
    ]
    for c in candidates:
        if c and c.exists():
            return str(c)
    return shutil.which(name)


def run(cmd: list[str], cwd: Path, timeout: int = 900, extra_env: dict | None = None) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env=env,
    )


def git(project: Path, *args: str) -> str:
    try:
        p = run(["git", *args], project, timeout=60)
        return p.stdout.strip() if p.returncode == 0 else ""
    except Exception:
        return ""


def changed_files(project: Path, staged: bool) -> list[str]:
    if staged:
        out = git(project, "diff", "--cached", "--name-only", "--diff-filter=ACMR")
    else:
        out = git(project, "status", "--porcelain", "-uall")
        if out:
            files = []
            for line in out.splitlines():
                if len(line) < 4:
                    continue
                path = line[3:].strip().strip('"')
                if " -> " in path:
                    path = path.split(" -> ")[-1]
                files.append(path)
            out = "\n".join(files)
    return [f.replace("\\", "/") for f in out.splitlines() if f.strip()]


def is_high_risk(files: list[str], patterns: list[str]) -> list[str]:
    hits = []
    for f in files:
        if any(fnmatch.fnmatch(f, pat) for pat in patterns):
            hits.append(f)
    return sorted(set(hits))


class Gate:
    def __init__(self, project: Path, rules_path: Path):
        self.project = project
        self.records: list[dict] = []
        self.degraded: list[str] = []
        data = load_yaml(rules_path)
        self.rules = {r["id"]: r for r in data["rules"]}
        self.risk_paths = data.get("risk_paths", {}).get("high", [])
        self.enabled = set(self.rules)
        project_rules = project / "docs" / "standards" / "rules.yaml"
        if project_rules.exists():
            self.enabled = {r["id"] for r in load_yaml(project_rules)["rules"]}

    def add(self, cid: str, status: str, blocking: bool, summary: str, findings=None, detail="", duration=0.0):
        self.records.append(
            {
                "id": cid,
                "status": status,
                "blocking": bool(blocking and status in {"fail", "degraded"}),
                "summary": summary,
                "findings": findings or [],
                "detail": detail,
                "duration_ms": int(duration * 1000),
            }
        )

    def enabled_rule(self, *ids: str) -> bool:
        return any(i in self.enabled for i in ids)

    # ---------- checks ----------
    def check_gitleaks(self, staged: bool):
        start = time.time()
        if not self.enabled_rule("SEC-001"):
            return
        tool = find_tool("gitleaks", self.project)
        if not tool:
            self.add("secrets.gitleaks", "degraded", True, "gitleaks 未安装，密钥扫描未执行", duration=time.time() - start)
            self.degraded.append("gitleaks missing")
            return
        report = self.project / "artifacts" / "gitleaks.json"
        report.parent.mkdir(parents=True, exist_ok=True)
        if staged:
            cmd = [tool, "protect", "--staged", "--redact", "-f", "json", "-r", str(report), "--source", str(self.project)]
        else:
            cmd = [tool, "detect", "--redact", "-f", "json", "-r", str(report), "--no-git", "--source", str(self.project)]
        config = self.project / ".gitleaks.toml"
        if config.exists():
            cmd += ["--config", str(config)]
        p = run(cmd, self.project, timeout=300)
        findings = []
        if report.exists():
            try:
                raw = json.loads(report.read_text(encoding="utf-8") or "[]")
                for item in raw:
                    findings.append(
                        {
                            "rule": "SEC-001",
                            "file": item.get("File", ""),
                            "line": item.get("StartLine", 0),
                            "message": item.get("Description", "secret detected"),
                            "snippet": (item.get("Match") or "")[:120],
                        }
                    )
            except json.JSONDecodeError:
                pass
        if findings:
            status, summary = "fail", f"{len(findings)} 个疑似密钥"
        elif p.returncode in (0, 1):
            status, summary = "pass", "未发现密钥"
        else:
            status, summary = "degraded", f"gitleaks 退出码 {p.returncode}"
            self.degraded.append("gitleaks error")
        self.add("secrets.gitleaks", status, True, summary, findings, (p.stderr or "")[:500], time.time() - start)

    def check_policy(self):
        start = time.time()
        try:
            sys.path.insert(0, str(HERE))
            import policy
        except Exception as exc:  # noqa: BLE001
            self.add("policy", "degraded", True, f"策略模块加载失败: {exc}", duration=time.time() - start)
            return
        findings = [f.to_dict() for f in policy.run_policy_checks(self.project)]
        findings = [f for f in findings if f["rule"] in self.enabled]
        by_rule: dict[str, list] = {}
        for f in findings:
            by_rule.setdefault(f["rule"], []).append(f)
        for rule in sorted(by_rule):
            self.add(
                "policy." + rule,
                "fail",
                True,
                f"{len(by_rule[rule])} 处命中 {rule}",
                by_rule[rule],
                duration=time.time() - start,
            )
        if not findings:
            self.add("policy", "pass", False, "策略模式扫描无命中", duration=time.time() - start)

    def check_ruff(self):
        start = time.time()
        if not self.enabled_rule("QUA-001"):
            return
        tool = find_tool("ruff", self.project)
        if not tool:
            self.add("lint.ruff", "degraded", True, "ruff 未安装，静态检查未执行", duration=time.time() - start)
            self.degraded.append("ruff missing")
            return
        p = run([tool, "check", "--no-cache", "--output-format", "concise", "."], self.project, timeout=300)
        findings = []
        for line in (p.stdout or "").splitlines():
            if p.returncode != 0 and ":" in line:
                findings.append({"rule": "QUA-001", "message": line.strip()[:300]})
        self.add(
            "lint.ruff",
            "pass" if p.returncode == 0 else "fail",
            True,
            "ruff 通过" if p.returncode == 0 else "ruff 发现问题",
            findings,
            (p.stderr or "")[:500],
            time.time() - start,
        )

    def check_pytest(self):
        start = time.time()
        if not self.enabled_rule("QUA-002"):
            return
        env = {}
        if os.environ.get("PLAYBOOK_VENDOR"):
            env["PYTHONPATH"] = os.environ["PLAYBOOK_VENDOR"]
        if not (self.project / "tests").exists():
            self.add("tests.pytest", "skip", False, "项目没有 tests/ 目录", duration=time.time() - start)
            return
        p = run([sys.executable, "-m", "pytest", "-q"], self.project, timeout=900, extra_env=env)
        tail = ((p.stdout or "") + "\n" + (p.stderr or "")).strip().splitlines()[-8:]
        self.add(
            "tests.pytest",
            "pass" if p.returncode == 0 else "fail",
            True,
            "测试通过" if p.returncode == 0 else "测试失败",
            [],
            "\n".join(tail)[:1500],
            time.time() - start,
        )

    def check_deps(self, strict: bool):
        start = time.time()
        if not self.enabled_rule("DEP-001"):
            return
        req = self.project / "requirements.txt"
        if not req.exists():
            self.add("deps.osv", "skip", False, "没有 requirements.txt，跳过依赖扫描", duration=time.time() - start)
            return
        scanner = HERE / "dep_scan.py"
        env = {}
        if os.environ.get("PLAYBOOK_VENDOR"):
            env["PYTHONPATH"] = os.environ["PLAYBOOK_VENDOR"]
        p = run([sys.executable, str(scanner), "--file", str(req), "--json"], self.project, timeout=180, extra_env=env)
        findings = []
        try:
            data = json.loads((self.project / "artifacts" / "deps-osv.json").read_text(encoding="utf-8"))
            for f in data.get("findings", []):
                findings.append(
                    {
                        "rule": "DEP-001",
                        "package": f.get("package"),
                        "version": f.get("version"),
                        "id": f.get("id"),
                        "severity": f.get("severity"),
                        "message": f"{f.get('package')}=={f.get('version')} {f.get('id')} [{f.get('severity')}] {f.get('summary', '')[:120]}",
                    }
                )
        except Exception:  # noqa: BLE001
            pass
        if p.returncode == 3:
            self.add("deps.osv", "degraded", strict, "依赖扫描无法联网，未验证", findings, (p.stderr or "")[:500], time.time() - start)
            self.degraded.append("osv offline")
            return
        self.add(
            "deps.osv",
            "pass" if p.returncode == 0 else "fail",
            True,
            f"{len(findings)} 个已知漏洞" if findings else "依赖扫描通过",
            findings,
            (p.stderr or "")[:500],
            time.time() - start,
        )

    def check_scope(self, files: list[str]):
        start = time.time()
        if not self.enabled_rule("QUA-005"):
            return
        if not files:
            self.add("diff.scope", "skip", False, "没有变更文件", duration=time.time() - start)
            return
        lines = 0
        for f in files:
            path = self.project / f
            if path.exists() and path.is_file():
                try:
                    lines += len(path.read_text(encoding="utf-8", errors="replace").splitlines())
                except OSError:
                    pass
        status = "warn" if (len(files) > 20 or lines > 1200) else "pass"
        self.add(
            "diff.scope",
            status,
            False,
            f"变更 {len(files)} 个文件 / 约 {lines} 行；超过阈值 20 文件或 1200 行，建议拆分（不阻断）"
            if status == "warn"
            else f"变更 {len(files)} 个文件 / 约 {lines} 行；阈值 20 文件或 1200 行",
            duration=time.time() - start,
        )

    def check_artifacts(self, high_risk: list[str], require_review: bool):
        start = time.time()
        arts = self.project / "artifacts"
        if high_risk and self.enabled_rule("REV-002"):
            if (self.project / "plan.md").exists():
                self.add("plan.artifact", "pass", False, "plan.md 存在", duration=time.time() - start)
            else:
                self.add(
                    "plan.artifact",
                    "fail",
                    True,
                    "高风险变更缺少 plan.md",
                    [{"rule": "REV-002", "message": "涉及: " + ", ".join(high_risk[:10])}],
                    duration=time.time() - start,
                )
        if high_risk and self.enabled_rule("AIA-003"):
            approval = arts / "approval.json"
            ok, msg = False, "缺少 artifacts/approval.json"
            if approval.exists():
                try:
                    a = json.loads(approval.read_text(encoding="utf-8"))
                    ok = bool(a.get("approved_by")) and bool(a.get("timestamp"))
                    msg = (
                        "检测到 approval.json（程序不验证批准人身份，不能视为真实人工批准）"
                        if ok
                        else "approval.json 缺少 approved_by/timestamp"
                    )
                except json.JSONDecodeError:
                    msg = "approval.json 不是合法 JSON"
            self.add(
                "approval.artifact",
                "pass" if ok else "fail",
                True,
                msg,
                [] if ok else [{"rule": "AIA-003", "message": msg}],
                duration=time.time() - start,
            )
        if require_review and self.enabled_rule("REV-001"):
            review = arts / "review.json"
            ok, msg, findings = False, "缺少 artifacts/review.json", []
            if review.exists():
                try:
                    r = json.loads(review.read_text(encoding="utf-8"))
                    same = str(r.get("reviewer", "")) == str(r.get("author", ""))
                    approve = r.get("verdict") == "approve"
                    blocking = r.get("blocking") or []
                    ok = bool(r.get("reviewer")) and not same and approve and not blocking
                    msg = (
                        "检测到 review.json（字段校验通过，未验证审查者独立身份）"
                        if ok
                        else f"review 无效 (same_author={same}, verdict={r.get('verdict')}, blocking={len(blocking)})"
                    )
                    findings = blocking
                except json.JSONDecodeError:
                    msg = "review.json 不是合法 JSON"
            self.add("review.artifact", "pass" if ok else "fail", True, msg, findings, duration=time.time() - start)

    def check_self_test(self):
        start = time.time()
        errors = []
        for tool in ("gitleaks", "ruff"):
            if not find_tool(tool, self.project):
                errors.append(f"{tool} missing")
        if not (self.project / "tests").exists():
            errors.append("tests/ missing")
        self.add("self-test", "fail" if errors else "pass", True, "; ".join(errors) or "环境齐全", duration=time.time() - start)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=str(PROJECT))
    ap.add_argument("--staged", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--require-review", action="store_true")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--json", dest="json_out", default="")
    args = ap.parse_args()

    project = Path(args.project).resolve()
    rules_path = project / "docs" / "standards" / "rules.yaml"
    if not rules_path.exists():
        rules_path = PROJECT / "rules" / "rules.yaml"
    gate = Gate(project, rules_path)
    staged = args.staged and not args.all
    files = changed_files(project, staged)
    high_risk = is_high_risk(files, gate.risk_paths)

    if args.self_test:
        gate.check_self_test()
    else:
        gate.check_gitleaks(staged)
        gate.check_policy()
        gate.check_ruff()
        gate.check_pytest()
        gate.check_deps(strict=args.strict)
        gate.check_scope(files)
        gate.check_artifacts(high_risk, require_review=args.require_review or args.strict)

    blocking_failures = [r for r in gate.records if r["blocking"]]
    verdict = "fail" if blocking_failures else "pass"
    record = {
        "version": 1,
        "timestamp": now(),
        "project": str(project),
        "mode": "self-test" if args.self_test else ("staged" if staged else "all"),
        "changed_files": files,
        "high_risk_files": high_risk,
        "degraded": gate.degraded,
        "checks": gate.records,
        "verdict": verdict,
    }
    out = Path(args.json_out) if args.json_out else project / "artifacts" / f"gate-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    (project / "artifacts" / "last-gate.json").write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"gate: {verdict.upper()}  ({out})")
    for r in gate.records:
        mark = {"pass": "PASS", "warn": "WARN", "fail": "FAIL", "skip": "SKIP", "degraded": "DEGRADED"}[r["status"]]
        print(f"  [{mark}] {r['id']}: {r['summary']}")
        for f in r["findings"][:5]:
            loc = f.get("file", "")
            if f.get("line"):
                loc += f":{f['line']}"
            print(f"        {f.get('rule', '')} {loc} {f.get('message', '')}".rstrip())
    if gate.degraded:
        print("  degraded:", ", ".join(gate.degraded))
    return 0 if verdict == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
