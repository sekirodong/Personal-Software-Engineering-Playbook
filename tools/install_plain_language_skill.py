"""Install the global plain-language skill and append one language principle to ~/.dsh/AGENTS.md.

Idempotent: re-running replaces the skill file and does not duplicate the AGENTS section.
Backs up AGENTS.md before changing it. Does not touch other skills.
"""
from __future__ import annotations

import hashlib
import shutil
from datetime import datetime
from pathlib import Path

PLAYBOOK = Path(r"D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook")
SRC = PLAYBOOK / "global-skills" / "plain-language-explainer" / "SKILL.md"
HOME = Path.home()
SKILL_DST = HOME / ".dsh" / "skills" / "plain-language-explainer" / "SKILL.md"
AGENTS = HOME / ".dsh" / "AGENTS.md"

MARKER = "## 8. 表达方式（默认）"
SECTION = """
## 8. 表达方式（默认）

- 先用一句话说结论，再解释原因；不要一上来铺大量背景。
- 专业术语第一次出现时保留名称，并用一句通俗中文解释，尽量给生活或开发中的例子。
- 一个回合只讲一个主题：先核心问题，再必要细节，最后做法；用户要求深入时再展开。
- 明确区分：事实、官方要求、个人建议、未验证内容；不把建议说成标准。
- 汇报项目时先回答：做成了什么、解决什么问题、我什么时候用、我要做什么、还有什么没解决。
- 不为显得专业而堆砌术语或英文缩写。详细规则见全局 Skill：`plain-language-explainer`。
"""


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def main() -> int:
    if not SRC.exists():
        raise SystemExit(f"source skill not found: {SRC}")
    SKILL_DST.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(SRC, SKILL_DST)
    print(f"installed skill: {SKILL_DST} ({SKILL_DST.stat().st_size} bytes, sha256 {sha(SKILL_DST)})")

    if not AGENTS.exists():
        raise SystemExit(f"global AGENTS.md not found: {AGENTS}")
    text = AGENTS.read_text(encoding="utf-8")
    if MARKER in text:
        print("AGENTS.md: language section already present, unchanged")
    else:
        backup = AGENTS.with_name(f"AGENTS.md.bak-{datetime.now().strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(AGENTS, backup)
        new_text = text.rstrip() + "\n" + SECTION
        AGENTS.write_text(new_text, encoding="utf-8")
        print(f"AGENTS.md: appended language section (backup: {backup})")
    final = AGENTS.read_text(encoding="utf-8")
    print(f"AGENTS.md bytes: {len(final.encode('utf-8'))}; sections: {[l for l in final.splitlines() if l.startswith('## ')]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
