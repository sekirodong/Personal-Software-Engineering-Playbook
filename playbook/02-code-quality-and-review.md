# 02 · 代码质量、独立审查与自动化测试规范

> 覆盖工程领域：**域 3（代码质量与可维护性）**、**域 9（自动化测试与质量保证）**
> 适用项目：`all`（`web` / `ai-app` / `cli` / `lib`）

---

## 一、核心原则（通俗版）

AI 写出的代码往往“第一眼看起来很整齐、跑主路径也能通”，但经常藏着三类问题：**① 顺手改了一堆无关文件让 diff 没法看；② 写只测成功路径甚至复述实现的“假测试”；③ 隐藏命令注入或不安全反序列化**。本章用确定性工具、小步变更、独立审查与负向测试把这三类问题卡在合并前。

---

## 二、域 3：代码质量与可维护性

### 2.1 静态分析与格式化必须由自动化工具强制通过（MUST）
- **要求**：机械的语法错误、未用导入、明显 bug 模式由 `ruff`（Python）或项目等价 linter 自动检查，零 error 才允许提交/合并；人工和 Reviewer 不在缩进空格上争论。
- **类型检查（MAY / `lib` 项目 SHOULD）**：启用 `mypy`（或 TypeScript strict）的项目，类型检查必须通过并在 `pyproject.toml` 固定配置；未启用需在项目文档说明。
- **标准来源**：NIST SSDF `PW.6.1`、`PW.6.2`；OWASP SAMM `V-ST-A`；`project-decision`（采用 `ruff` 作为 Python 最低静态门禁）。
- **落地方式**：`automation/gate.py`（`lint.ruff`、`QUA-001`、`QUA-004`）。

### 2.2 禁止不安全的动态求值、命令拼接与不安全反序列化（MUST）
- **要求**：
  - 禁止对外部或不可信数据调用 `eval()`、`exec()` 或 `subprocess(..., shell=True)` 拼接字符串；必要命令调用必须使用参数列表 `["cmd", arg1, arg2]`。
  - 禁止对不可信输入使用不安全反序列化（如 Python `pickle.loads`、无 `SafeLoader` 的 `yaml.load`）；统一使用 `json.loads` 或 `yaml.safe_load`。
  - 禁止未经字段白名单直接把请求体批量绑定到数据库模型（防 Mass Assignment）。
- **标准来源**：OWASP ASVS `V1.2.5`、`V1.5.1`、`V15.3.1`；NIST SSDF `PW.5.1`。
- **落地方式**：`automation/policy.py`（`SEC-012`）+ `secure-coding` 技能 + 审查。

### 2.3 小步变更：一次只做一件事（SHOULD）
- **要求**：单次提交/PR 只聚焦一个独立目标；功能改动与纯重构、格式化、依赖升级分开提交。超过阈值（`project-decision`：单次变更 > 20 个文件或 > 1200 行）时门禁发出告警，应拆分为可独立测试的小步变更。
- **标准来源**：Google Engineering Practices `review/developer/small-cls.md`；`project-decision`（20 文件 / 1200 行告警阈值）。
- **落地方式**：`automation/gate.py`（`diff.scope`，`QUA-005`）+ `code-review`。

### 2.4 独立代码审查与 `blocking` 闭环（MUST）
- **要求**：
  - **作者不得自审**：`artifacts/review.json` 中 `reviewer != author`；高风险变更除独立 Reviewer Agent 外须经人类最终复核。
  - **审查标准**：以“是否明确提升整体代码健康度且无安全/正确性阻塞项”为准则，不追求吹毛求疵的完美主义；审查意见必须标明严重度（`blocking` 阻断 vs `non_blocking` 建议）、文件、行号、原因与可执行修复建议。
  - **禁止口头敷衍**：遇到 `request-changes` 时，作者必须真正修改代码、补充测试、重跑门禁并接受复审；严禁以“先合并，以后再清理”为由放行 `blocking` 项。
- **标准来源**：Google Engineering Practices `review/reviewer/standard.md`、`review/reviewer/looking-for.md`、`review/reviewer/navigate.md`、`review/reviewer/comments.md`、`review/reviewer/pushback.md`、`review/developer/handling-comments.md`；NIST SSDF `PW.7.1`、`PW.7.2`。
- **落地方式**：`code-review` 技能 + `automation/gate.py`（`review.artifact`，`REV-001`）。

---

## 三、域 9：自动化测试与质量保证

### 3.1 自动化测试套件必须全绿通过，不得只靠“手点一下能跑”（MUST）
- **要求**：合并与发布前必须运行完整自动化测试套件（如 `pytest -q`），退出码必须为 0；测试收集失败、跳过关键测试或无故删除失败断言均视为不通过。
- **标准来源**：NIST SSDF `PW.8.1`、`PW.8.2`；OWASP SAMM `V-RT-A`。
- **落地方式**：`automation/gate.py`（`tests.pytest`，`QUA-002`）+ Git hooks + CI。

### 3.2 高风险路径必须同时具备正向测试与负向/拒绝路径测试（MUST）
- **要求**：凡修改认证、授权、输入解析、支付/资金、数据库访问、文件处理、审批机制或外部 API 调用，必须同时编写：
  - **正向测试**：合法输入按预期工作；
  - **负向/滥用测试**：未登录被拒、越权访问他人数据被拒（IDOR）、非法/恶意输入被拒、伪造令牌或签名被拒、上游超时或异常时安全失败（fail-closed）。
- **标准来源**：NIST SSDF `PW.7.2`、`PW.8.2`；OWASP SAMM `V-RT-A`、`V-RT-B`；OWASP ASVS `V2.2.1`、`V8.3.1`。
- **落地方式**：`testing` 技能 + `code-review` 逐项核对（`QUA-003`）。

### 3.3 严禁“假测试”与空洞断言（MUST）
- **要求**：测试必须验证可观测的业务行为与安全边界，禁止出现以下 AI 常见反模式：
  - 把被测函数的实现代码复制一遍当预期值；
  - Mock 掉核心被测逻辑本身，只断言 `mock.assert_called()`；
  - 捕获所有异常然后 `pass`，导致无论出什么错测试都绿。
- **标准来源**：Google Engineering Practices `review/reviewer/looking-for.md`（Tests）；OWASP SAMM `V-RT-A`。
- **落地方式**：`testing` 与 `code-review` 技能检查单。

### 3.4 修复缺陷必须先复现并附带回归测试（SHOULD）
- **要求**：每修复一个 Bug 或安全漏洞，应新增至少一条在修复前会失败、修复后会通过的回归测试，并按 `RV.3.3` 检查仓库内是否存在同模式隐患。
- **标准来源**：NIST SSDF `RV.3.3`；OWASP SAMM `I-DM-A`。
- **落地方式**：`testing` 技能 + 审查核验。
