# Plain Language Skill 使用说明

## 一句话

这是一个**全局技能**：让 AI 在解释技术、汇报进度、总结报告、讲代码和错误时，先用通俗中文说结论，再解释术语和细节。

它不降低技术准确性，只降低理解门槛。

## 安装位置

| 内容 | 路径 |
|---|---|
| 技能文件 | `C:\Users\10794\.dsh\skills\plain-language-explainer\SKILL.md` |
| 项目内源文件（便于维护） | `global-skills\plain-language-explainer\SKILL.md` |
| 安装脚本 | `tools\install_plain_language_skill.py` |
| 全局规则中的语言原则 | `C:\Users\10794\.dsh\AGENTS.md` 第 8 节 |

安装时已备份原全局规则：`C:\Users\10794\.dsh\AGENTS.md.bak-20261126-211245`。

## 什么时候用

自动或手动用于：

- 解释技术概念、框架、协议、工具。
- 汇报项目进度、完成结果、测试结果。
- 总结专业文档、研究报告、标准条文。
- 解释代码、系统架构、数据流。
- 写教程、操作步骤、排错指南。
- 解释错误日志、测试失败。
- 你说“看不懂”“说人话”“简单解释”时。

不适用：

- 需要逐字引用标准、合同、论文原文。
- 纯格式转换。
- 你明确要求保留专业措辞。

## 怎么触发

三种方式，任选：

1. **直接说人话要求**（最稳）：
   > 用 plain-language-explainer 技能，向一个刚学编程的人解释什么是 Git Hook。

2. **在技能菜单里选**：
   在输入框输入 `/`，从列表里选择 `plain-language-explainer`。不同 DSH 版本的菜单入口可能不同；找不到就用第 1 种。

3. **依赖自动匹配**：
   任务本身是“解释/汇报/总结”时，DSH 可能自动加载。是否自动加载取决于模型判断，不能保证，所以重要场合建议明确点名。

## 它和全局 AGENTS.md 的关系

- 全局 `AGENTS.md` 第 8 节是一条**简短默认原则**：先结论、术语解释、控制密度、区分事实与建议。
- `plain-language-explainer` 是**详细操作手册**：给出结构、模板、自检清单、失败处理。
- 两者不冲突：原则让自然表达成为默认，技能在具体任务里展开。

## 已验证的行为

- 安装后，DSH 的技能目录立即刷新，`plain-language-explainer` 出现在可用技能列表中。
- 调用 `skill` 工具加载成功，返回的技能基目录是：
  `C:\Users\10794\.dsh\skills\plain-language-explainer`
- 在另一个工作目录（`D:\AI\AI\dsh-blue`）启动的子 Agent 也能调用成功，说明它对所有项目生效，而不是只对某个项目生效。
- 全局 `AGENTS.md` 增加了第 8 节，原有 1–7 节内容未变。
- 其他 12 个全局技能没有被修改或删除。

## 如何更新

1. 修改项目内源文件：
   `global-skills\plain-language-explainer\SKILL.md`
2. 重新运行安装脚本：
   ```powershell
   $py = "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe"
   & $py "D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook\tools\install_plain_language_skill.py"
   ```
3. 脚本会覆盖技能文件；全局 `AGENTS.md` 已有第 8 节时不会重复追加。

## 使用示例

**普通问法**：

> 解释一下什么是质量门禁。

**推荐问法**：

> 用 plain-language-explainer 技能解释质量门禁：先说结论，再给一个生活例子，最后告诉我下一步做什么。

**效果（节选）**：

> **质量门禁（Quality Gate）**：一组自动检查，全部通过才允许代码进入下一步。比如机场安检，不是“建议你别带打火机”，而是真的会拦。

## 边界与限制

1. 技能是**行为指导**，不是强制拦截；AI 仍可能不遵守或忘记加载。
2. 自动匹配不保证，重要场合请明确点名技能。
3. 通俗解释不能替代原文；需要精确条款时，仍应引用来源。
4. 全局技能对所有项目生效；如果某个项目需要完全不同的语气，可在项目 `AGENTS.md` 中覆盖。
5. 已执行的验证只覆盖“发现、加载、三个场景的对照”，没有做大规模用户可读性实验。

## 相关文件

- 技能源文件：[global-skills/plain-language-explainer/SKILL.md](../global-skills/plain-language-explainer/SKILL.md)
- 安装脚本：[tools/install_plain_language_skill.py](../tools/install_plain_language_skill.py)
- 测试报告：[docs/PLAIN-LANGUAGE-SKILL-TEST-REPORT.md](PLAIN-LANGUAGE-SKILL-TEST-REPORT.md)
- 通俗版测试报告：[docs/TEST-REPORT-PLAIN.md](TEST-REPORT-PLAIN.md)
