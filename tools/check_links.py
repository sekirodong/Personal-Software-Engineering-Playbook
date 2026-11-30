"""Validate relative Markdown links in the playbook docs (fenced/inline code ignored)."""
from __future__ import annotations

import os
import re
from pathlib import Path

PROJ = Path(__file__).resolve().parent.parent


def collect_docs() -> list[Path]:
    docs: list[Path] = []
    for p in sorted(PROJ.glob("*.md")):
        docs.append(p)
    for folder in ("analysis", "audit", "crosswalk", "playbook", "docs", "sources", "deployment", "dsh-approval-guard"):
        d = PROJ / folder
        if d.exists():
            docs.extend(sorted(d.glob("*.md")))
    return docs

LINK = re.compile(r"\]\(([^)]+)\)")


def strip_code(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", "", text)
    return text


def main() -> int:
    missing = []
    total = 0
    for p in collect_docs():
        doc = p.relative_to(PROJ).as_posix()
        text = strip_code(p.read_text(encoding="utf-8"))
        for m in LINK.finditer(text):
            target = m.group(1)
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            path = target.split("#")[0]
            if not path:
                continue
            total += 1
            full = (p.parent / path).resolve()
            if not full.exists():
                missing.append((doc, target))
    print(f"checked {total} relative links")
    print("missing:", missing or "none")
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())
