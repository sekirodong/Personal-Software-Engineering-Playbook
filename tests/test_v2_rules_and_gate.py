"""M3 verification tests: rules.yaml v2, 4 project profiles, policy.unsafe_deserialize,
gate.py (types.mypy & gate.artifacts), and ai-app security simulation.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PLAYBOOK_ROOT = Path(__file__).resolve().parent.parent
AUTOMATION_DIR = PLAYBOOK_ROOT / "automation"
VENDOR_DIR = PLAYBOOK_ROOT / "tools" / "_vendor"

if str(AUTOMATION_DIR) not in sys.path:
    sys.path.insert(0, str(AUTOMATION_DIR))
if VENDOR_DIR.exists() and str(VENDOR_DIR) not in sys.path:
    sys.path.insert(0, str(VENDOR_DIR))

import policy  # noqa: E402
import yaml  # type: ignore  # noqa: E402


def _run_bootstrap(target: Path, name: str, profile: str) -> dict:
    proc = subprocess.run(
        [
            sys.executable,
            str(PLAYBOOK_ROOT / "deploy" / "bootstrap.py"),
            "--target",
            str(target),
            "--name",
            name,
            "--profile",
            profile,
            "--no-git",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return json.loads(proc.stdout)


def test_policy_unsafe_deserialize_catches_bad_and_allows_safe(tmp_path: Path):
    app = tmp_path / "app"
    app.mkdir()
    (app / "bad.py").write_text(
        "import pickle, yaml\n"
        "def f1(raw): return pickle.loads(raw)\n"
        "def f2(txt): return yaml.load(txt)\n",
        encoding="utf-8",
    )
    (app / "good.py").write_text(
        "import json, yaml\n"
        "def g1(raw): return json.loads(raw)\n"
        "def g2(txt): return yaml.safe_load(txt)\n"
        "def g3(txt): return yaml.load(txt, Loader=yaml.SafeLoader)\n",
        encoding="utf-8",
    )

    findings = policy.unsafe_deserialize(tmp_path)
    assert len(findings) == 2
    assert all(f.rule == "SEC-016" for f in findings)
    assert all(f.file == "app/bad.py" for f in findings)


def test_bootstrap_supports_all_four_profiles(tmp_path: Path):
    expected_rules = {
        "web": ("SEC-008", "API-001", "DAT-001"),
        "ai-app": ("AIA-005", "AIA-006", "AIA-007", "API-001"),
        "cli": ("API-002", "OPS-001", "SEC-016"),
        "lib": ("ARC-001", "QUA-004", "SEC-016"),
    }
    for profile, must_have in expected_rules.items():
        target = tmp_path / f"proj-{profile}"
        info = _run_bootstrap(target, f"Demo-{profile}", profile)
        assert info["profile"] == profile
        assert info["skills"] == 8

        deployed_rules = yaml.safe_load((target / "docs" / "standards" / "rules.yaml").read_text(encoding="utf-8"))
        rule_ids = {r["id"] for r in deployed_rules["rules"]}
        for rid in must_have:
            assert rid in rule_ids, f"{profile} missing expected rule {rid}"

        agents_md = (target / "AGENTS.md").read_text(encoding="utf-8")
        assert f"Demo-{profile}" in agents_md

    # Verify lib profile excludes web-only Cookie rule SEC-008 and ai-app runtime rules
    lib_rules = yaml.safe_load((tmp_path / "proj-lib" / "docs" / "standards" / "rules.yaml").read_text(encoding="utf-8"))
    lib_ids = {r["id"] for r in lib_rules["rules"]}
    assert "SEC-008" not in lib_ids
    assert "AIA-005" not in lib_ids


def test_ai_app_simulation_gate_blocks_insecure_llm_patterns_and_checks_mypy_and_evidence(tmp_path: Path):
    proj = tmp_path / "ai-demo"
    _run_bootstrap(proj, "AIDemo", "ai-app")

    app = proj / "app"
    app.mkdir()
    (app / "__init__.py").write_text("", encoding="utf-8")
    # Bad AI-app patterns: hardcoded model API key, eval() on LLM output, unsafe yaml.load
    (app / "llm_client.py").write_text(
        'import yaml\n'
        'API_KEY = "sk-simulated-hardcoded-key-1234567890"\n'
        'def run_llm_code(reply: str):\n'
        '    cfg = yaml.load(reply)\n'
        '    return eval(reply), cfg\n',
        encoding="utf-8",
    )

    env = os.environ.copy()
    env["PLAYBOOK_TOOLS"] = str(PLAYBOOK_ROOT / "tools" / "bin")
    env["PLAYBOOK_VENDOR"] = str(VENDOR_DIR)
    proc = subprocess.run(
        [sys.executable, str(proj / "automation" / "gate.py"), "--project", str(proj), "--all", "--require-review"],
        cwd=proj,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    assert proc.returncode != 0
    report = json.loads((proj / "artifacts" / "last-gate.json").read_text(encoding="utf-8"))
    checks = {c["id"]: c for c in report["checks"]}

    # Caught all 3 policy violations!
    assert checks["policy.SEC-001"]["status"] == "fail"
    assert checks["policy.SEC-012"]["status"] == "fail"
    assert checks["policy.SEC-016"]["status"] == "fail"
    # types.mypy ran and cleanly skipped (not configured in pyproject.toml)
    assert checks["types.mypy"]["status"] == "skip"
    # gate.artifacts enforced missing review.json under --require-review
    assert checks["gate.artifacts"]["status"] == "fail"
