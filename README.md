# Personal Software Engineering Playbook

面向个人开发者、以 AI 辅助编程为主要工作方式的软件工程规范库。

> 第一次接触？从 [QUICK-START.md](QUICK-START.md) 开始（一页上手）；日常流程看 [USER-GUIDE.md](USER-GUIDE.md)；原理、配置、限制看 [TECHNICAL-REFERENCE.md](TECHNICAL-REFERENCE.md)。

本仓库把 NIST SSDF、OWASP ASVS、OWASP SAMM、Google Engineering Practices 转化为可执行规则、AI 编程规则与自动化质量门禁。

## 当前状态（V1.0 全阶段已完成）

| 阶段 | 内容 | 状态 |
|---|---|---|
| 第一阶段 | 资料审计与完整性检查 | ✅ 已完成（2026-11-25） |
| 第二阶段 | 四份资料独立研究 | ✅ 已完成（2026-11-30，`analysis/01..04*.md`，零伪造条款） |
| 第三阶段 | 标准交叉对照矩阵 | ✅ 已完成（2026-11-30，`crosswalk/standards-crosswalk.md`） |
| 第四阶段 | 个人软件工程规范正文 | ✅ 已完成（2026-11-30，`playbook/00-INDEX.md` + 6 章覆盖全部 12 领域） |
| 第五阶段 | 规范落地字段与完整规则库 v2 | ✅ 已完成（2026-11-30，44 条规则 / 12 领域 / `web`·`ai-app`·`cli`·`lib` 4 套模板） |
| 第六阶段 | 自动化质量门禁与执行前审批 | ✅ 已完成（门禁全检查真实实现 + P0 OpenSSH Ed25519 审批与执行前拦截） |
| 第七阶段 | AI 编程工作流与通用 Agent 规则 | ✅ 已完成（8 个技能 + 任意 Agent 通用规则 + DSH 插件 + `PreToolUse` Hook） |
| 独立审核 | 对照原始资料复核与全量测试 | ✅ 已完成（2026-11-30，见 [独立复核报告](audit/independent-verification-report.md)） |

> V1.0 全流程闭环已完成并通过条款反查（0 errors）、全仓库链接校验（0 断链）、44 条规则校验与 39 项自动化测试；已知技术边界详见 [docs/KNOWN-LIMITATIONS.md](docs/KNOWN-LIMITATIONS.md)。

## Agent 工程设施

| 目录 | 内容 |
|---|---|
| [QUICK-START.md](QUICK-START.md) | 一页上手：安装、建项目、开发、检查、提交 |
| [USER-GUIDE.md](USER-GUIDE.md) | 日常流程：每步何时做、为什么、怎么做 |
| [TECHNICAL-REFERENCE.md](TECHNICAL-REFERENCE.md) | 原理、工具配置、错误处理、限制 |
| [playbook/00-INDEX.md](playbook/00-INDEX.md) | 个人软件工程规范正文（6 章覆盖全部 12 工程领域，条文逐条可追溯） |
| [rules/rules.yaml](rules/rules.yaml) | V1.0 完整可执行规则库（44 条 / 12 领域 / `web`·`ai-app`·`cli`·`lib` 4 套模板，含通俗解释与人工检查步骤） |
| [audit/independent-verification-report.md](audit/independent-verification-report.md) | V1.0 独立复核与全量验收报告（条款验真、门禁与测试结果、诚实边界声明） |
| [global-skills/plain-language-explainer/](global-skills/plain-language-explainer/) | 全局沟通技能：先结论、解释术语、举例、区分事实与建议 |
| [agent-rules/AGENTS.global.md](agent-rules/AGENTS.global.md) | DSH 用户级全局规则（精简） |
| [agent-rules/AGENTS.project-template.md](agent-rules/AGENTS.project-template.md) | 项目级 AGENTS.md 模板 |
| [skills/](skills/) | 8 个 DSH 技能：需求、架构、编码、审查、安全、测试、发布、事件 |
| [automation/](automation/) | `gate.py`、`risk_classifier.py`、`approval.py`、`approve.py`、`pre_tool_hook.py`、`dep_scan.py`、`policy.py`、Git hooks、CI 配置 |
| [dsh-approval-guard/](dsh-approval-guard/) | DSH 原生执行前高风险审批拦截插件（不改 DSH 安装目录） |
| [tests/test_approval_mechanism.py](tests/test_approval_mechanism.py) | P0 人工审批与攻防拦截 6 项验收自动化测试 |
| [deploy/](deploy/) | 项目初始化脚本与 bootstrap |
| [simulation/login-app/](simulation/login-app/) | 模拟项目（登录/数据库/第三方 API/密钥） |
| [docs/APPROVAL-GUIDE.md](docs/APPROVAL-GUIDE.md) | 高风险操作人工审批通俗中文手册（任意 Agent 通用） |
| [docs/APPROVAL-TEST-REPORT.md](docs/APPROVAL-TEST-REPORT.md) | P0 审批与攻防拦截验收测试报告 |
| [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | 部署手册 |
| [docs/USAGE.md](docs/USAGE.md) | 使用手册 |
| [docs/WORKFLOW.md](docs/WORKFLOW.md) | 工程开发工作流与责任分离 |
| [docs/PLAIN-LANGUAGE-SKILL-USAGE.md](docs/PLAIN-LANGUAGE-SKILL-USAGE.md) | 全局“说人话”技能的使用说明 |
| [docs/PLAIN-LANGUAGE-SKILL-TEST-REPORT.md](docs/PLAIN-LANGUAGE-SKILL-TEST-REPORT.md) | 该技能的三场景对照测试报告 |
| [docs/TEST-REPORT-PLAIN.md](docs/TEST-REPORT-PLAIN.md) | 专业测试报告的通俗版 |
| [docs/TEST-REPORT.md](docs/TEST-REPORT.md) | 测试报告（真实运行结果） |
| [docs/KNOWN-LIMITATIONS.md](docs/KNOWN-LIMITATIONS.md) | 已知限制 |

## 第一至三阶段研究与交叉对照产物

- [资料审计与完整性检查](analysis/00-source-inventory.md)：逐文件来源、版本、权威性、完整性、可用性与缺口。
- [01 · NIST SP 800-218 (SSDF v1.1) 独立研究](analysis/01-NIST-SSDF.md)：4 组 19 实践 42 任务全量解析与个人+AI 裁剪。
- [02 · OWASP ASVS 5.0.0 独立研究](analysis/02-OWASP-ASVS.md)：17 章 80 节 345 要求分级拆解与高危域精选基线。
- [03 · OWASP SAMM 2.2.0 与 AI 辅助开发指南独立研究](analysis/03-OWASP-SAMM.md)：5 功能 15 实践 30 流 + AI 专项风险（架构漂移、幻觉包、数据外泄、审批边界）。
- [04 · Google Engineering Practices 独立研究](analysis/04-Google-Engineering-Practices.md)：14 篇代码审查实践全量梳理与单人+AI 角色映射。
- [四标准交叉对照矩阵](crosswalk/standards-crosswalk.md)：12 大工程领域 × 四套标准双向映射、4 类项目类型裁剪与显式 NA 登记。
- [条款引用自动反查结果](audit/citation-verification.json)：由 [tools/verify_citations.py](tools/verify_citations.py) 逐条核验全部标准编号真实存在。
- [资料来源清单](sources/SOURCE-INVENTORY.md)：可人工核对的来源与哈希清单。
- [source-manifest.csv](sources/source-manifest.csv)：336 个资料文件的路径、大小、SHA-256。
- [工程约束差距分析](analysis/05-constraint-gap-analysis.md)：现有 30 条规则的覆盖、缺口与实施顺序。
- [source-audit.json](audit/source-audit.json)：ASVS / SAMM / NIST / Google 的解析与一致性检查结果。
- [official-provenance.json](sources/official-provenance.json)：本轮补充的官方文件来源、许可与哈希。
- [ref-comparison.json](audit/ref-comparison.json)：本地快照与官方发布标签（ASVS `v5.0.0_release`、SAMM `v2.2.0`）的对比。

## 原始资料

原始资料位于工作区的 `开发协议/engineering_standards_download_helper/engineering_source_helper/engineering-standards-sources/`，本轮审计只读取、不修改。

补齐的官方文件保存在 `sources/official/`；从 PDF 提取的纯文本属于派生物，保存在 `sources/derived/`，不作为规范原文使用。

## 复现审计

```powershell
$py = "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe"
& $py tools\audit_source_pack.py --with-yaml
& $py tools\compare_release_refs.py
```

脚本依赖 `tools/_vendor/` 中的 PyYAML 与 pypdf（直接解包 wheel，不修改系统 Python 环境）。

## 设计原则

1. 规范条文必须可追溯到原始标准的具体任务、要求编号或文件路径。
2. 区分标准原文要求（MUST/SHOULD）与本项目自行制定的工程决策。
3. 不把企业级全部实践强制套用到个人项目；按风险与成本筛选。
4. 能自动检查的交给工具，不能自动检查的明确列出人工判断点。
5. 不伪造条款、版本、页码或来源。
