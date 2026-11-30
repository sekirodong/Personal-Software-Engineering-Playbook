# Personal Software Engineering Playbook

面向个人开发者、以 AI 辅助编程为主要工作方式的软件工程规范库。

> 第一次接触？从 [QUICK-START.md](QUICK-START.md) 开始（一页上手）；日常流程看 [USER-GUIDE.md](USER-GUIDE.md)；原理、配置、限制看 [TECHNICAL-REFERENCE.md](TECHNICAL-REFERENCE.md)。

本仓库把 NIST SSDF、OWASP ASVS、OWASP SAMM、Google Engineering Practices 转化为可执行规则、AI 编程规则与自动化质量门禁。

## 当前状态

| 阶段 | 内容 | 状态 |
|---|---|---|
| 第一阶段 | 资料审计与完整性检查 | ✅ 已完成（2026-11-25） |
| 第二阶段 | 四份资料独立研究 | ⏳ 未开始 |
| 第三阶段 | 标准交叉对照矩阵 | ⏳ 未开始 |
| 第四阶段 | 个人软件工程规范 | ⏳ 未开始 |
| 第五阶段 | 规范落地字段与规则库 | 🟡 种子规则（30 条）已建立，完整库待补 |
| 第六阶段 | 自动化质量门禁 | ✅ 最小可运行版已完成 |
| 第七阶段 | AI 编程工作流与 Agent 规则 | ✅ 8 个技能 + 全局/项目规则 + 模板已完成 |
| 独立审核 | 对照原始资料复核 | ⏳ 未开始 |

> 当前交付的是“可运行的工程设施骨架 + 种子规则”，不是完整 Playbook。完整规范条文仍由第二至第四阶段补全；设施不依赖这些文档才能运行。

## Agent 工程设施

| 目录 | 内容 |
|---|---|
| [QUICK-START.md](QUICK-START.md) | 一页上手：安装、建项目、开发、检查、提交 |
| [USER-GUIDE.md](USER-GUIDE.md) | 日常流程：每步何时做、为什么、怎么做 |
| [TECHNICAL-REFERENCE.md](TECHNICAL-REFERENCE.md) | 原理、工具配置、错误处理、限制 |
| [rules/rules.yaml](rules/rules.yaml) | 30 条种子规则，含标准来源、级别、自动/人工执行方式 |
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

## 第一阶段产物

- [资料审计与完整性检查](analysis/00-source-inventory.md)：逐文件来源、版本、权威性、完整性、可用性与缺口。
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
