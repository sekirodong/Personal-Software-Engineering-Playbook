"""Validate relative Markdown links in the playbook docs (fenced/inline code ignored)."""
from __future__ import annotations

import os
import re
from pathlib import Path

PROJ = Path(r"D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook")
DOCS = [
    "README.md",
    "README-FOR-BEGINNERS.md",
    "QUICK-START.md",
    "USER-GUIDE.md",
    "TECHNICAL-REFERENCE.md",
    "analysis/00-source-inventory.md",
    "sources/SOURCE-INVENTORY.md",
    "deployment/00-architecture-and-plan.md",
    "docs/DEPLOYMENT.md",
    "docs/USAGE.md",
    "docs/WORKFLOW.md",
    "docs/TEST-REPORT.md",
    "docs/TEST-REPORT-PLAIN.md",
    "docs/PLAIN-LANGUAGE-SKILL-USAGE.md",
    "docs/PLAIN-LANGUAGE-SKILL-TEST-REPORT.md",
    "docs/KNOWN-LIMITATIONS.md",
]

LINK = re.compile(r"\]\(([^)]+)\)")


def strip_code(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    text = re.sub(r"`[^`\n]*`", "", text)
    return text


def main() -> int:
    missing = []
    total = 0
    for doc in DOCS:
        p = PROJ / doc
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
