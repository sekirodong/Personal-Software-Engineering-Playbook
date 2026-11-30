# 03 · OWASP SAMM 2.2.0 与 AI 辅助开发指南独立研究报告

- **研究对象**：
  1. OWASP Software Assurance Maturity Model（SAMM）v2.2.0（官方 YAML 模型：5 个业务功能、15 个安全实践、30 个流 Stream、45 个实践等级、90 个活动、90 个评估问题）
  2. OWASP SAMM Companion Guide — *AI-Assisted Development*（覆盖全部 30 个流的 AI 辅助开发专项安全指南，其中 29 个流给出具体指引，`G-SM-B` 标注暂无专项指引）
- **权威输入源**：原始资料包 `OWASP-SAMM-core-YAML-source/core-develop/model/`（302 个 YAML 文件）与 `OWASP-SAMM-AI-Assisted-Development.md`（67,052 字节）
- **研究日期**：2026-11-30
- **本报告定位**：第二阶段独立标准研究。区分 SAMM 作为“成熟度演进模型”的定位与个人项目的务实目标等级（以 **Level 1–2 为主，避免照搬企业级 Level 3 官僚治理**），并完整提炼 AI 辅助开发风险。

---

## 一、一句话结论与定位

**SAMM 不是“一条一条照抄的代码检查表”，而是“安全工程成熟度路线图（Level 1 起步 → Level 2 标准化自动化 → Level 3 持续度量优化）”**；更重要的是，它的官方 **AI-Assisted Development 指南**是目前四套资料里**唯一系统覆盖“AI 写代码、AI Agent、MCP 工具、幻觉依赖投毒（Slopsquatting）、架构漂移、数据外泄与人工审批边界”**的权威指南。

- **个人项目的合理目标等级**：
  - **核心高危流目标 Level 2**（自动化 + 可重复）：`G-PC-A`（策略与审批）、`D-SA-A`（架构边界）、`I-SB-B`（依赖漏洞与防幻觉包）、`I-SD-B`（密钥管理）、`I-DM-A`（缺陷/审计留痕）、`V-RT-A/B`（正向与滥用测试）、`V-ST-A`（自动化基线扫描）、`O-IM-B`（事件止血响应）。
  - **轻量支撑流目标 Level 1**（最小可执行）：`D-TA-A/B`（轻量风险分级与威胁分析）、`D-SR-A`（安全验收标准）、`I-SB-A`/`I-SD-A`（可复现构建与发布检查）、`O-EM-A/B`（默认配置加固与补丁更新）、`O-OM-A`（敏感数据保护）。
  - **组织/合规流显式裁剪（单人降级）**：`G-SM-B`、`G-PC-B`、`G-EG-B`、`D-SR-B`、`I-DM-B`、`O-OM-B` 在个人开发场景下不强建企业委员会与 KPI 体系。

---

## 二、5 大业务功能 × 15 个实践 × 30 个流全量解析

### 2.1 Governance（治理）

| 流编号 | 实践 / 流名称 | SAMM 核心目标（L1→L2） | AI 辅助开发专项要点（来自官方 AI 指南） | 个人项目目标 |
|---|---|---|---|---|
| `G-SM-A` | Strategy & Metrics / Create and Promote | 建立清晰的安全目标与优先级 | AI 同时改变风险面与防御效率，安全策略需纳入 AI 编码工具与 Agent | L1（精简原则） |
| `G-SM-B` | Strategy & Metrics / Measure and Improve | 度量并持续改进安全计划 | 官方原文标注：**暂无 AI 专项指引**（不虚构） | 单人裁剪 |
| `G-PC-A` | Policy & Compliance / Policy and Standards | 制定可执行规范并落地到工具与门禁 | 明确规定**允许哪些 AI 工具、AI 自治边界与必须人工审批的高风险清单**（直接支撑 `AGENTS.md` + `AIA-001`/`AIA-003`） | **L2（核心）** |
| `G-PC-B` | Policy & Compliance / Compliance Management | 外部法规与合规义务追踪 | AI 法规与第三方模型服务条款（数据留存、训练免责、开源许可） | 按需（L1） |
| `G-EG-A` | Education & Guidance / Training and Awareness | 提升安全意识与实践指引 | AI 时代人的核心职责从“手写每行代码”转向**“写清需求、审查代码、审批高风险”**；需识别 Prompt Injection（支撑 `AIA-002`） | **L1–L2** |
| `G-EG-B` | Education & Guidance / Organization and Culture | 安全冠军与跨团队知识共享 | 社区/团队沉淀可复用的 AI 规则与技能库 | 单人裁剪（沉淀为 Skills） |

### 2.2 Design（设计）

| 流编号 | 实践 / 流名称 | SAMM 核心目标（L1→L2） | AI 辅助开发专项要点（来自官方 AI 指南） | 个人项目目标 |
|---|---|---|---|---|
| `D-TA-A` | Threat Assessment / Application Risk Profile | 按业务影响对应用与模块做风险分级 | 含 LLM、Agent、MCP Server 的应用引入传统 Web 之外的新攻击面，需提升风险等级 | **L1–L2** |
| `D-TA-B` | Threat Assessment / Threat Modeling | 识别架构级威胁与信任边界 | 对高风险改动做轻量威胁分析（识别不可信输入、工具越权、数据外泄路径，落地到 `plan.md`） | **L1–L2** |
| `D-SR-A` | Security Requirements / Software Requirements | 将安全需求写入可验证的验收标准 | 需求定义仍是**人类职责**，AI 可辅助细化但不能自行降低安全标准 | **L1–L2** |
| `D-SR-B` | Security Requirements / Supplier Security | 约束第三方供应商安全 | 上游供应商可能隐性使用 AI 编码；个人场景降级为评估关键第三方服务/SDK 隐私与安全条款 | 单人裁剪 |
| `D-SA-A` | Secure Architecture / Architecture Design | 坚持最小权限、分层边界与安全默认 | **官方直指痛点**：AI 编码工具极易导致**架构漂移（Architectural Drift）**（忽略分层、跨层直连 DB、复制粘粘贴逻辑），必须用项目 `AGENTS.md` + 架构审查约束 | **L2（核心）** |
| `D-SA-B` | Secure Architecture / Technology Management | 管控允许使用的技术栈与框架 | 同步纳入 AI 工具链、模型提供方、IDE 插件与 MCP Server 的准入管理 | **L1–L2** |

### 2.3 Implementation（实现）

| 流编号 | 实践 / 流名称 | SAMM 核心目标（L1→L2） | AI 辅助开发专项要点（来自官方 AI 指南） | 个人项目目标 |
|---|---|---|---|---|
| `I-SB-A` | Secure Build / Build Process | 自动化、可复现、防篡改的构建流程 | AI 可协助编写 CI/构建脚本，但**不得绕过构建检查或擅自修改门禁流水线** | **L1–L2** |
| `I-SB-B` | Secure Build / Software Dependencies | 维护组件清单并自动扫描已知漏洞 | **关键 AI 风险（Slopsquatting / 幻觉包投毒）**：AI 可能编造不存在的包名，攻击者抢注同名恶意包；必须人工核验新增依赖来源、锁版本并运行漏洞扫描（`DEP-001`/`DEP-002`） | **L2（核心）** |
| `I-SD-A` | Secure Deployment / Deployment Process | 自动化受控部署与审批门禁 | AI 可辅助准备部署配置，但**生产部署与变更必须经过受控审批，禁止 AI 无人值守直推生产** | **L1–L2** |
| `I-SD-B` | Secure Deployment / Secret Management | 密钥与源码分离、严禁明文入库 | **AI 极大放大密钥泄露风险**（AI 上下文会读取配置文件、日志与 `.env`）；必须用环境变量/密钥服务 + `gitleaks` 阻断 + 执行前拦截 | **L2（核心）** |
| `I-DM-A` | Defect Management / Defect Tracking | 集中记录并跟踪安全缺陷与处置证据 | 记录缺陷与门禁/审批/审查产物，便于复盘是需求、人为还是 AI 生成导致的缺陷（支撑 `AIA-004`） | **L2（核心）** |
| `I-DM-B` | Defect Management / Metrics and Feedback | 缺陷根因统计与反馈改进 | 把重复出现的 AI 编码错误（如 SQL 拼接、忘加权限）回灌进静态规则与 `AGENTS.md` | L1（轻量复盘） |

### 2.4 Verification（验证）

| 流编号 | 实践 / 流名称 | SAMM 核心目标（L1→L2） | AI 辅助开发专项要点（来自官方 AI 指南） | 个人项目目标 |
|---|---|---|---|---|
| `V-AA-A` | Architecture Assessment / Architecture Validation | 核验实现是否符合架构与安全基线 | AI 可辅助只读扫描核对代码是否偏离设计，但不能取代独立审查 | L1 |
| `V-AA-B` | Architecture Assessment / Architecture Mitigation | 验证架构层威胁是否真正被缓解 | 检查高风险边界（认证、授权、沙箱、隔离）是否真实落地 | L1 |
| `V-RT-A` | Requirements-driven Testing / Control Verification | 自动化验证安全控制是否生效 | AI 极大降低了编写安全回归测试的成本，应要求每次变更附带自动化控制验证测试（`QUA-002`） | **L2（核心）** |
| `V-RT-B` | Requirements-driven Testing / Misuse/Abuse Testing | 负向、越权、滥用场景测试 | 针对认证绕过、IDOR 越权、SQL 注入、审批伪造等编写显式拒绝路径测试（`QUA-003`） | **L2（核心）** |
| `V-ST-A` | Security Testing / Scalable Baseline | 自动化静态/密钥/依赖基线扫描 | 在提交与 CI 中运行确定性工具（gitleaks/ruff/policy/OSV），AI 可辅助解释告警但**不可用 AI 声称替代扫描产物** | **L2（核心）** |
| `V-ST-B` | Security Testing / Deep Understanding | 针对复杂逻辑的深度人工/专家测试 | 支付、权限、加密与高风险核心模块仍需人工深度审查或专项审计 | 按需（L1） |

### 2.5 Operations（运维）

| 流编号 | 实践 / 流名称 | SAMM 核心目标（L1→L2） | AI 辅助开发专项要点（来自官方 AI 指南） | 个人项目目标 |
|---|---|---|---|---|
| `O-IM-A` | Incident Management / Incident Detection | 监控日志与异常告警，及时发现入侵或泄露 | 开发期就需设计可审计日志与关键安全事件埋点（`V16.3`），而非上线后再补 | L1 |
| `O-IM-B` | Incident Management / Incident Response | 制定响应流程、快速止血与复盘 | **明确红线**：AI 可辅助整理时间线和根因分析，但**禁止 AI 自治执行高风险应急变更（no autonomous response actions）**（直接支撑 `SEC-004` 与 `AIA-003`） | **L2（核心）** |
| `O-EM-A` | Environment Management / Configuration Hardening | 定义并验证安全配置基线 | AI 可辅助生成加固基线检查脚本，落地到确定性检查（`debug=False`、最小权限、TLS） | **L1–L2** |
| `O-EM-B` | Environment Management / Patching and Updating | 及时修补运行时与依赖安全更新 | 维护组件清单与依赖漏洞告警，定期升级受影响版本 | L1 |
| `O-OM-A` | Operational Management / Data Protection | 分类保护敏感数据、备份与留存期 | **关键 AI 风险**：每个 AI 工具/模型接口都是潜在数据外流通道；禁止把真实生产用户数据、密钥、凭据直接贴给外部模型 | **L1–L2** |
| `O-OM-B` | Operational Management / System Decommissioning | 下线废弃服务、清理遗留凭据与数据 | 个人项目下线/停用实验项目时及时撤销 API Key 与 OAuth 凭证 | 按需（L1） |

---

## 三、对本项目的关键差距发现

现有 30 条规则仅覆盖了 SAMM 15 个实践中的 7 个（且多集中在安全编码与依赖），从 SAMM + AI 指南推导出的 **5 项高价值缺口** 需在 M2/M3 补全：

1. **防止 AI 架构漂移（`D-SA-A`）与需求验收（`D-SR-A`）**：需要明确模块依赖方向、禁止跨层访问与接口契约规则。
2. **防范 AI 幻觉包投毒（`I-SB-B` Slopsquatting）**：在 `DEP-002` 中升级为显式核验包在官方源（PyPI/npm）的存在性、维护者与下载量，禁止盲装 AI 推荐的冷门包。
3. **AI 数据防外泄（`O-OM-A`）**：补充专门针对 AI 应用与日常使用 AI 工具的敏感数据脱敏、禁止向外部模型发送生产 PII/密钥的规则。
4. **部署与环境加固（`I-SD-A`、`O-EM-A`、`O-EM-B`）**：补齐环境隔离、安全默认配置、数据库迁移回滚与备份验证。
5. **AI 应用自身风险建模（`D-TA-A`、`D-TA-B`）**：针对 `ai-app` 项目类型，建立 LLM 输入输出消毒、RAG 权限隔离、工具调用白名单与预算/超时限流规则。
