"""Deterministic policy checks for the playbook gate.

These are heuristic source-pattern checks, not a substitute for review or a full SAST.
Every hit carries the rule id and the standard source is kept in rules/rules.yaml.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from pathlib import Path

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "artifacts",
    ".dsh",
    ".agents",
    ".githooks",
    "automation",  # gate tooling contains the patterns themselves
    "docs",
}
CODE_SUFFIXES = {".py", ".js", ".ts", ".tsx", ".jsx", ".html", ".jinja", ".j2"}


@dataclass
class Finding:
    rule: str
    file: str
    line: int
    message: str
    snippet: str

    def to_dict(self) -> dict:
        return asdict(self)


def iter_code_files(root: Path):
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in CODE_SUFFIXES:
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if "tests" in p.parts or p.name.startswith("test_"):
            continue
        yield p


def _scan(root: Path, rule: str, pattern: re.Pattern, message: str) -> list[Finding]:
    out = []
    for p in iter_code_files(root):
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines, 1):
            if pattern.search(line):
                out.append(Finding(rule, p.relative_to(root).as_posix(), i, message, line.strip()[:200]))
    return out


SECRET_ASSIGN = re.compile(
    r"(?i)\b(api[_-]?key|secret|token|password|passwd|client[_-]?secret)\b\s*[:=]\s*[\"'][^\"']{8,}[\"']"
)
PLACEHOLDER = re.compile(r"(?i)(example|placeholder|changeme|your[_-]|<[^>]+>|\$\{|os\.environ|getenv|process\.env)")


def secret_assignments(root: Path) -> list[Finding]:
    out = []
    for p in iter_code_files(root):
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if SECRET_ASSIGN.search(line) and not PLACEHOLDER.search(line):
                out.append(
                    Finding(
                        "SEC-001",
                        p.relative_to(root).as_posix(),
                        i,
                        "疑似在代码中硬编码了秘密值（应改为环境变量/密钥服务）",
                        line.strip()[:200],
                    )
                )
    return out


def sql_concat(root: Path) -> list[Finding]:
    call_pat = re.compile(
        r"(?i)(execute|executemany)\s*\(\s*(f[\"'][^\"']*(select|insert|update|delete)[^\"']*\{|"
        r"[\"'][^\"']*(select|insert|update|delete)[^\"']*[\"']\s*\+|"
        r"[\"'][^\"']*(select|insert|update|delete)[^\"']*[\"']\s*%\s*)"
    )
    # f-string assignments also build SQL, e.g. query = f"SELECT ... '{email}'"
    fstring_pat = re.compile(r"(?i)\bf[\"'].*\b(select|insert|update|delete)\b.*\{")
    out = _scan(root, "SEC-010", call_pat, "SQL 查询疑似由字符串拼接/格式化构造，应使用参数化查询")
    for p in iter_code_files(root):
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if fstring_pat.search(line):
                out.append(
                    Finding(
                        "SEC-010",
                        p.relative_to(root).as_posix(),
                        i,
                        "SQL 语句使用 f-string 插值，应使用参数化查询",
                        line.strip()[:200],
                    )
                )
    return out


def unsafe_exec(root: Path) -> list[Finding]:
    pat = re.compile(r"(?<!literal_)\beval\s*\(|\bexec\s*\(|shell\s*=\s*True")
    return _scan(root, "SEC-012", pat, "不安全的动态求值或 shell 执行")


def xss_sinks(root: Path) -> list[Finding]:
    pat = re.compile(r"\.innerHTML\s*=|document\.write\s*\(|\|\s*safe\b")
    return _scan(root, "SEC-011", pat, "不可信数据可能直接进入 HTML/JS 上下文")


def log_sensitive(root: Path) -> list[Finding]:
    pat = re.compile(
        r"(?i)log(ger)?\.(debug|info|warning|warn|error|exception)\s*\([^)]*\b(password|passwd|token|secret|api[_-]?key|authorization)\b"
    )
    return _scan(root, "SEC-013", pat, "日志调用疑似记录敏感字段")


def debug_errors(root: Path) -> list[Finding]:
    pat = re.compile(r"(?i)\bdebug\s*=\s*True|\bapp\.run\([^)]*debug\s*=\s*True")
    return _scan(root, "SEC-014", pat, "调试模式开启，生产环境可能泄露堆栈")


def cookie_flags(root: Path) -> list[Finding]:
    out = []
    pat = re.compile(r"(?i)set_cookie\s*\(")
    for p in iter_code_files(root):
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if pat.search(line):
                low = line.lower()
                missing = [f for f in ("httponly", "secure", "samesite") if f not in low]
                if missing:
                    out.append(
                        Finding(
                            "SEC-008",
                            p.relative_to(root).as_posix(),
                            i,
                            "会话 Cookie 缺少属性: " + ", ".join(missing),
                            line.strip()[:200],
                        )
                    )
    return out


def tls_verify(root: Path) -> list[Finding]:
    out = []
    verify = re.compile(r"verify\s*=\s*False|_create_unverified_context|CERT_NONE")
    plain_http = re.compile(r"http://(?!localhost|127\.0\.0\.1|\[::1\])")
    for p in iter_code_files(root):
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if verify.search(line):
                out.append(Finding("SEC-009", p.relative_to(root).as_posix(), i, "TLS 证书校验被关闭", line.strip()[:200]))
            elif plain_http.search(line) and "http://" in line:
                out.append(
                    Finding("SEC-009", p.relative_to(root).as_posix(), i, "外部端点使用明文 HTTP", line.strip()[:200])
                )
    return out


def password_hash(root: Path) -> list[Finding]:
    out = []
    for p in iter_code_files(root):
        text = p.read_text(encoding="utf-8", errors="replace")
        if "password" not in text.lower():
            continue
        for i, line in enumerate(text.splitlines(), 1):
            if re.search(r"hashlib\.(md5|sha1)\s*\(|\bmd5\s*\(", line, re.I):
                out.append(
                    Finding("SEC-005", p.relative_to(root).as_posix(), i, "密码使用弱哈希（md5/sha1）", line.strip()[:200])
                )
    return out


def unsafe_deserialize(root: Path) -> list[Finding]:
    out = []
    pickle_pat = re.compile(r"\b(?:pickle|cPickle|dill)\.(?:loads|load)\s*\(|\bmarshal\.loads\s*\(")
    yaml_load_pat = re.compile(r"\byaml\.load\s*\(")
    safe_loader_pat = re.compile(r"(?:SafeLoader|CSafeLoader|BaseLoader)")
    for p in iter_code_files(root):
        for i, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if pickle_pat.search(line):
                out.append(
                    Finding(
                        "SEC-016",
                        p.relative_to(root).as_posix(),
                        i,
                        "不安全的二进制反序列化（pickle/marshal），请改用 JSON 或受控 Schema",
                        line.strip()[:200],
                    )
                )
            elif yaml_load_pat.search(line) and not safe_loader_pat.search(line):
                out.append(
                    Finding(
                        "SEC-016",
                        p.relative_to(root).as_posix(),
                        i,
                        "yaml.load 未显式指定 SafeLoader，请改用 yaml.safe_load",
                        line.strip()[:200],
                    )
                )
    return out


def run_policy_checks(root: Path) -> list[Finding]:
    findings: list[Finding] = []
    for fn in (
        secret_assignments,
        sql_concat,
        unsafe_exec,
        unsafe_deserialize,
        xss_sinks,
        log_sensitive,
        debug_errors,
        cookie_flags,
        tls_verify,
        password_hash,
    ):
        findings.extend(fn(root))
    return findings
