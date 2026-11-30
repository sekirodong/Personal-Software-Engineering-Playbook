# 04 · Google Engineering Practices 独立研究报告

- **研究对象**：Google Engineering Practices Documentation（代码审查指南全集，共 14 篇 Markdown 文档）
- **权威输入源**：原始资料包 `Google-Engineering-Practices-Markdown/eng-practices-master/`（14 篇文件，总计 68,476 字节）
- **权威性与状态说明**：经第一阶段 GitHub API 核查，该官方仓库处于 **`archived=true`（已归档）** 状态，最后一次推送为 2024-09-19，许可协议为 **CC BY 3.0**。本仓库将其定位为**高价值的工程协作与代码审查参考实践**，而非强制安全合规标准（与 NIST/OWASP 明确区分）。
- **研究日期**：2026-11-30

---

## 一、一句话结论与定位

**Google Engineering Practices 解决的不是“查安全漏洞”，而是“怎样把每一次代码改动控制得小、清晰、可审查、不拖垮代码库健康度”**——在 **AI 编程时代**，它对遏制 AI 最常见的三大通病（**一次改动几十个文件夹带重构、提交说明含糊报喜不报忧、缺乏独立审查导致代码腐化**）具有极高实用价值。

---

## 二、全部 14 篇文档全量盘点与核心原则提炼

| # | 文档路径 | 面向角色 | 核心工程原则 | 对“个人 + AI 开发”的直接价值 |
|---|---|---|---|---|
| 1 | `README.md` | 通用 | 术语定义（CL = Change List，即 PR/提交）与文档定位 | 统一沟通词汇（CL 对应本仓库的“单次变更 / Commit / PR”） |
| 2 | `review/index.md` | 通用 | 代码审查总览：审查目标、如何挑选审查者、结对/当面审查 | 确立“每个改动都应有第二双眼睛”的基线（独立 Reviewer Agent 或人） |
| 3 | `review/reviewer/index.md` | 审查者 | 审查流程总入口 | 对应 `.dsh/skills/code-review/SKILL.md` 的总入口 |
| 4 | `review/reviewer/standard.md` | 审查者 | **代码审查黄金准则**：只要变更**明确提升了整体代码健康度**即可放行，**不追求完美主义**；事实/规范优于个人口味；不得因无关琐事无限卡住 | 防止 Reviewer Agent 吹毛求疵卡死小步迭代，也防止只看表面风格忽略实质缺陷（支撑 `REV-001`） |
| 5 | `review/reviewer/looking-for.md` | 审查者 | **审查 10 大关注点**：设计合理性、功能正确性、复杂度（防过度工程）、测试质量、命名、注释（解释“为什么”而非复述“做什么”）、风格、文档、每行必看、上下文与肯定好做法 | 直接指导 `code-review` 技能检查单：重点抓 AI 常见的**过度设计、假测试（只复述实现）、命名漂移、未看上下文直接加代码** |
| 6 | `review/reviewer/navigate.md` | 审查者 | **三步阅读大型 diff**：① 先读变更说明与整体目标；② 先审最核心架构/主逻辑文件；③ 再按合理顺序审其余细节与测试 | 防止审查者陷入琐碎文件而漏掉主逻辑风险；高风险路径优先审 |
| 7 | `review/reviewer/speed.md` | 审查者 | **审查速度原则**：审查应及时响应（通常 1 个工作日内），尽量不打断深度编码，大改动难以及时审则要求拆分 | 对应 AI 开发中“小步提交 + 快速自动化门禁 + 独立审查”的短反馈环 |
| 8 | `review/reviewer/comments.md` | 审查者 | **如何写审查意见**：礼貌就事论事、**解释“为什么”**、给出可执行修复方向、**显式标注严重度（如 `Nit:` 仅建议不阻断 vs 必须修复）** | 落地到 `artifacts/review.json` 严格区分 `blocking`（必须修）与 `non_blocking`（建议项，不阻断），每条必须含文件、行号、原因与修复建议 |
| 9 | `review/reviewer/pushback.md` | 审查者 | **如何处理作者反驳**：保持客观，若作者有理则接受；拒绝“先合进去以后再清理（Clean it up later）”的借口（技术债几乎不会主动还） | **防 AI 敷衍的关键条款**：禁止 Developer Agent 以“后续再修 / 先临时跳过测试”为由跳过 blocking 项 |
| 10 | `review/developer/index.md` | 开发者 | 作者视角的过审指南总入口 | 对应 `secure-coding` 与交付规范 |
| 11 | `review/developer/cl-descriptions.md` | 开发者 | **高质量变更说明**：首行简明说清“做了什么”；正文说清**为什么改、解决了什么问题、怎么验证、有何风险与背景**，避免“fix bug / update code”式废话 | 直接支撑 `QUA-006` 与 `AGENTS.md` 的交付说明模板 |
| 12 | `review/developer/small-cls.md` | 开发者 | **小步变更（Small CLs）**：一次只做一件事（约 100 行为佳，1000 行通常过大）；**功能改动与纯重构/格式化必须分开提交**；大功能拆成可独立验证的小步 | 直接支撑 `QUA-005`（单次变更受控阈值：20 文件 / 1200 行告警，严禁 AI 顺手全仓库格式化或重构无关模块） |
| 13 | `review/developer/handling-comments.md` | 开发者 | **如何处理审查意见**：对代码不对人；若审查者没看懂，**优先改进代码清晰度**而非只在评论区口头解释 | 要求 Developer Agent 收到 `request-changes` 后真正修代码、补测试并重新走审查，不得只回复“已理解/已修复” |
| 14 | `review/emergencies.md` | 通用 | **紧急变更（Emergencies）**：严格界定什么是真正的生产紧急事故（止血/回滚/严重安全漏洞），明确**“赶需求截止日期不是紧急情况”**；紧急变更允许缩小范围快速止血，但仍需事后补全审查与测试 | 防止借“时间紧”跳过门禁或 `--no-verify`；结合 `incident-response` 技能建立“紧急止血 → 事后补审复盘”机制 |

---

## 三、如何把 Google 团队实践适配到“单人 + AI Agent”场景？

Google 原文面向多人工程师团队，在“1 名个人开发者 + AI Coding Agent”场景下，必须做以下 **5 项结构化角色映射**（属于本项目工程决策，非 Google 原文规定）：

| Google 原文角色 / 机制 | 个人 + AI 开发中的映射 | 执行方式 |
|---|---|---|
| **CL Author（代码作者）** | Developer Agent（或人工） | 按 `plan.md` 小步修改，不得顺带重构，交付清晰变更说明（`QUA-005`、`QUA-006`） |
| **Code Reviewer（独立审查者）** | 独立上下文的 Reviewer Agent + 高风险最终人工复核 | `REV-001` 强制 `reviewer != author`，输出结构化 `artifacts/review.json`（`blocking` / `non_blocking`） |
| **Style Guide（风格争论）** | 自动化静态工具（`ruff`） | 机械风格全部交给 `ruff` 自动判，审查者不再在格式缩进上浪费精力（`QUA-001`） |
| **Nit vs Must-Fix 严重度标注** | `review.json` 的 `blocking` vs `non_blocking` 字段 | 有 `blocking` 必阻断；仅 `non_blocking` 可放行并留痕 |
| **Emergency 流程** | `incident-response` + 人工审批豁免留痕 | 禁止以“赶进度”为由跳过门禁；真紧急止血必须经人工批准且事后补齐测试与复盘 |

---

## 四、对本项目的关键差距发现

现有 30 条规则仅引用了 14 篇中的 3 篇（`standard.md`、`small-cls.md`、`cl-descriptions.md`），以下 **4 篇高价值实践**应在 M2/M3 补入规范正文与技能：

1. **`looking-for.md`（复杂度与假测试识别）**：明确禁止 AI 编写“不测真实行为只凑通过率”的空洞测试、禁止过度抽象与死代码。
2. **`comments.md` & `handling-comments.md`（审查闭环）**：明确 `request-changes` 必须触发真实代码修改 + 重跑门禁 + 二次复审，而不是口头确认。
3. **`pushback.md`（拒绝“以后再清理”）**：把“不留未登记的临时妥协、临时方案必须建追踪项与回滚方案”写入规范。
4. **`emergencies.md`（紧急变更与豁免边界）**：明确界定“什么才算紧急情况”以及“事后补审/补测时限”，堵死借口跳过门禁的漏洞。
