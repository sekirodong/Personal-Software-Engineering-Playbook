"""Universal PreToolUse hook adapter for ANY hook-capable AI coding agent.

Compatible with:
- Claude Code (`PreToolUse` command hook via `.claude/settings.json` / `hooks.json`)
- Codex CLI (`PreToolUse` command hook)
- Cursor / Windsurf / custom agent runners that pipe tool-call JSON to stdin

Reads JSON from stdin:
  {
    "tool_name": "Write" | "Edit" | "MultiEdit" | "Bash" | "pwsh" | "write_file" | ...,
    "tool_input": { "file_path": "...", "command": "..." },
    "cwd": "/path/to/project"
  }

Outputs hook decision JSON on stdout and uses standard exit codes:
  - 0: allow (or ask via hookSpecificOutput.permissionDecision="ask")
  - 2: hard block / deny (stderr contains the blocking reason)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import approval  # noqa: E402

FILE_MUTATION_TOOLS = {
    "write",
    "edit",
    "multiedit",
    "write_file",
    "edit_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
    "apply_patch",
    "delete_file",
    "move_file",
    "str_replace_editor",
}

SHELL_TOOLS = {
    "bash",
    "pwsh",
    "powershell",
    "shell",
    "terminal",
    "run_command",
    "exec",
}


def extract_targets_and_command(tool_name: str, tool_input: dict[str, Any]) -> tuple[list[str], str | None]:
    low = tool_name.strip().lower()
    targets: list[str] = []
    command: str | None = None

    if low in SHELL_TOOLS:
        for key in ("command", "CommandLine", "cmd", "script"):
            val = tool_input.get(key)
            if isinstance(val, str) and val.strip():
                command = val
                break
        return targets, command

    if low in FILE_MUTATION_TOOLS:
        for key in ("file_path", "path", "Path", "TargetFile", "target", "source", "destination", "from", "to"):
            val = tool_input.get(key)
            if isinstance(val, str) and val.strip():
                targets.append(val.strip())
        # Support multi-file edit payloads
        edits = tool_input.get("edits") or tool_input.get("files")
        if isinstance(edits, list):
            for item in edits:
                if isinstance(item, dict):
                    for key in ("file_path", "path", "Path"):
                        val = item.get(key)
                        if isinstance(val, str) and val.strip():
                            targets.append(val.strip())
    return targets, command


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass
    ap = argparse.ArgumentParser(description="Universal PreToolUse hook adapter")
    ap.add_argument("--project", default="")
    ap.add_argument("--on-missing-grant", choices=["ask", "deny"], default="ask")
    args = ap.parse_args()

    raw = sys.stdin.read().strip()
    if not raw:
        return 0
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        return 0

    tool_name = str(payload.get("tool_name") or payload.get("tool") or "").strip()
    tool_input = payload.get("tool_input") or payload.get("arguments") or {}
    if not isinstance(tool_input, dict):
        tool_input = {}
    cwd = args.project or str(payload.get("cwd") or ".")
    project = Path(cwd).resolve()

    targets, command = extract_targets_and_command(tool_name, tool_input)
    if not targets and not command:
        return 0

    res = approval.evaluate_pre_exec(
        project=project,
        tool_name=tool_name,
        targets=targets,
        command=command,
        on_missing_grant=args.on_missing_grant,
        write_audit=True,
    )

    decision = res["decision"]
    if decision == "allow":
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "allow"}}, ensure_ascii=False))
        return 0

    if decision == "ask":
        print(
            json.dumps(
                {
                    "hookSpecificOutput": {
                        "hookEventName": "PreToolUse",
                        "permissionDecision": "ask",
                        "permissionDecisionReason": res.get("displayReason") or res.get("reason", ""),
                    }
                },
                ensure_ascii=False,
            )
        )
        return 0

    # Hard DENY -> exit code 2 blocks execution in Claude Code / Codex / dsh-hook-protocol
    reason = res.get("reason") or "高风险操作缺少有效人工审批，已阻断"
    print(
        json.dumps(
            {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": reason,
                }
            },
            ensure_ascii=False,
        )
    )
    sys.stderr.write(reason + "\n")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
