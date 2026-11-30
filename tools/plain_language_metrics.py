"""Compute simple readability metrics for the plain-language comparison.

Pairs:
  1. neural network: scenario-1-before.txt vs scenario-1-after.txt
  2. hooks/CI/gate: scenario-2-before.txt vs scenario-2-after.txt
  3. test report: docs/TEST-REPORT.md (prose only) vs docs/TEST-REPORT-PLAIN.md

Metrics are descriptive, not a quality score: chars, sentences, average sentence
length, unique Latin acronyms, example markers.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook")
OUT = ROOT / "audit" / "plain-language-metrics.json"


def strip_markdown(text: str) -> str:
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("|") or s.startswith("#") or s.startswith(">"):
            continue
        lines.append(s)
    return "\n".join(lines)


def metrics(text: str) -> dict:
    text = strip_markdown(text)
    body = re.sub(r"\s+", "", text)
    sentences = [s for s in re.split(r"[。！？!?]+", text) if s.strip()]
    acronyms = re.findall(r"\b[A-Z][A-Z0-9]{1,}\b", text)
    return {
        "chars_no_space": len(body),
        "sentences": len(sentences),
        "avg_sentence_chars": round(len(body) / max(1, len(sentences)), 1),
        "unique_acronyms": len(set(acronyms)),
        "acronyms": sorted(set(acronyms)),
        "example_markers": len(re.findall(r"比如|例如|例子|就像|类比", text)),
    }


def pair(name: str, before: Path, after: Path) -> dict:
    return {
        "name": name,
        "before": metrics(before.read_text(encoding="utf-8")),
        "after": metrics(after.read_text(encoding="utf-8")),
    }


def main() -> int:
    data = [
        pair(
            "scenario-1-neural-network",
            ROOT / "docs" / "plain-language-scenarios" / "scenario-1-before.txt",
            ROOT / "docs" / "plain-language-scenarios" / "scenario-1-after.txt",
        ),
        pair(
            "scenario-2-hook-ci-gate",
            ROOT / "docs" / "plain-language-scenarios" / "scenario-2-before.txt",
            ROOT / "docs" / "plain-language-scenarios" / "scenario-2-after.txt",
        ),
        pair(
            "scenario-3-test-report",
            ROOT / "docs" / "TEST-REPORT.md",
            ROOT / "docs" / "TEST-REPORT-PLAIN.md",
        ),
    ]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    for item in data:
        b, a = item["before"], item["after"]
        print(
            f"{item['name']}: chars {b['chars_no_space']} -> {a['chars_no_space']}; "
            f"avg sentence {b['avg_sentence_chars']} -> {a['avg_sentence_chars']}; "
            f"acronyms {b['unique_acronyms']} -> {a['unique_acronyms']}; "
            f"examples {b['example_markers']} -> {a['example_markers']}"
        )
    print("wrote", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
