# Personal Software Engineering Playbook · 规范总纲（第四阶段）

- **版本**：V1.0-draft（第四阶段正文）
- **更新日期**：2026-11-30
- **适用对象**：个人开发者 + 任意 AI 编程助手（DSH、Claude Code、Codex、Cursor、Antigravity 等）
- **上游来源**：严格推导自 [四标准交叉对照矩阵](../crosswalk/standards-crosswalk.md) 与四份独立研究报告（[NIST SSDF](../analysis/01-NIST-SSDF.md)、[OWASP ASVS](../analysis/02-OWASP-ASVS.md)、[OWASP SAMM + AI](../analysis/03-OWASP-SAMM.md)、[Google Engineering Practices](../analysis/04-Google-Engineering-Practices.md)）。

---

## 一、一句话定位

**本规范不是给大企业合规审计看的长篇官样文章，而是让“1 个个人开发者 + AI Agent”在低摩擦下持续写出安全、可维护、可回滚、不越权软件的可执行操作手册。**

阅读与执行的三条铁律：
1. **条文可追溯**：每项约束都标明具体标准来源（NIST / ASVS / SAMM / Google）；凡是标准原文未指定具体数值或机制的，一律显式标注 **`project-decision`**，绝不把个人经验冒充官方标准。
2. **指令不是安全保证**：写进文档和 `AGENTS.md` 只能提高 AI 的默认行为质量；真正兜底的是**自动化门禁（`automation/gate.py`）、执行前拦截与密码学审批（`automation/approval.py`）和独立审查**。
3. **按项目类型裁剪**：不同项目不搞一刀切，按 `web` / `ai-app` / `cli` / `lib` 加载适用规范；不适用项显式标明 `NA`。

---

## 二、规范级别与冲突消解

| 级别 | 含义 | 违反后的处理 |
|---|---|---|
| **MUST（必须）** | 安全与质量底线，不可随意省略 | 自动化门禁阻断或独立审查 `blocking` 拒绝；特殊例外必须经人工书面批准并记录到期日 |
| **SHOULD（应当）** | 强推荐工程实践，无充分理由必须遵守 | 审查中指出或门禁告警；偏离需在 `plan.md` / 变更说明中写明理由 |
| **MAY（可选）** | 按项目复杂度或技术栈选配 | 启用后按对应门禁执行，未启用在项目文档说明 |

**冲突裁决顺序**：`官方标准底线 > 项目级 AGENTS.md / docs/standards/rules.yaml > 全局 AGENTS.global.md > 个人偏好`（但“密钥保护、不可逆与高风险操作人工审批”条款不可被项目级放宽）。

---

## 三、12 大工程领域章节导航

| 章节文件 | 覆盖工程领域 | 核心关注点 | 适用项目 |
|---|---|---|---|
| [01-requirements-and-architecture.md](01-requirements-and-architecture.md) | 1. 需求分析与管理<br>2. 软件架构与系统设计 | `plan.md` 验收标准、非目标、分层边界、防 AI 架构漂移、轻量威胁建模与 ADR | `all` |
| [02-code-quality-and-review.md](02-code-quality-and-review.md) | 3. 代码质量与可维护性<br>9. 自动化测试与质量保证 | 静态门禁、安全编码与反序列化、小步变更、独立审查闭环、正向/负向测试、防假测试 | `all` |
| [03-auth-secrets-and-data.md](03-auth-secrets-and-data.md) | 4. 身份认证与权限<br>5. 密钥与敏感数据<br>6. 数据库与数据安全 | 慢哈希、限速防枚举、会话销毁、服务端授权防 IDOR、JWT、环境变量密钥与轮换、参数化 SQL、迁移回滚与备份 | `web` / `ai-app`（密钥与数据 `all`） |
| [04-api-errors-and-dependencies.md](04-api-errors-and-dependencies.md) | 7. API 与第三方服务<br>8. 错误处理与日志<br>10. 第三方依赖与许可证 | 输入校验、XSS 消毒、CORS/CSRF/Cookie、TLS、防 SSRF、文件防穿越、日志脱敏与审计、防 AI 幻觉包投毒（Slopsquatting）与许可审查 | `web` / `ai-app`（日志与依赖 `all`） |
| [05-deployment-ops-and-incidents.md](05-deployment-ops-and-incidents.md) | 11. 部署、配置与运维 | 安全默认配置、发布检查与回滚、发包完整性归档、紧急变更与事后补审、根因复盘回灌门禁 | `all` |
| [06-ai-assisted-development.md](06-ai-assisted-development.md) | 12. AI 辅助开发安全 | **开发期**：最小权限、防注入、执行前人工审批、防模型泄密、审计留痕；<br>**运行时（`ai-app`）**：LLM 输出消毒、RAG 鉴权、工具白名单与预算熔断 | 开发期 `all`；运行时 `ai-app` |

---

## 四、四层落地分工（不重复堆砌）

| 层级 | 载体 | 职责 |
|---|---|---|
| **A. 原则层** | `AGENTS.global.md` + 项目 `AGENTS.md` | 短而稳的红线与默认工作流（供任意 Agent 每次会话读取） |
| **B. 流程层** | `.dsh/skills/` / `.agents/skills/`（8 个技能） | 按任务阶段加载的具体操作步骤与检查单 |
| **C. 强制层** | `automation/gate.py`、`approval.py`、`risk_classifier.py`、Git hooks、CI、DSH/PreToolUse 拦截 | 确定性检查、执行前拦截与不可绕过的阻断 |
| **D. 决策层** | 人类开发者 + 独立 Reviewer | 需求裁决、高风险签发审批（`approve.py` / 原生弹窗）、架构与业务验收 |
