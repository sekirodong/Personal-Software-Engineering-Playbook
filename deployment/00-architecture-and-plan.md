# 部署架构与执行计划（Phase D0）

- 项目：Personal Software Engineering Playbook
- 目标：把规范库部署为 Agent 可执行的工程设施（规则 + 技能 + 门禁 + 流程 + 模板）
- 状态：设计已定稿；实现按 P0–P6 分阶段进行，每阶段验证后才进入下一阶段
- 适用运行时：DSH NEXT 2.0.22-next（`dsh` 运行时 0.2.2-rc.1，见 `~/.dsh/logs/desktop-next.log` 的 `run.start`）

---

## 1. DSH 能力审计（原生机制优先）

审计方式：只读检查 DSH 安装包内文档字符串、`~/.dsh` 配置、profile 配置与日志，未修改 DSH 安装目录。

### 1.1 指令文件（AGENTS.md）

DSH 的 `dsh-agent-instructions` 插件加载顺序（来自安装包内文档）：

1. 用户全局链：`$DSH_HOME/AGENTS.md` → `~/.agents/AGENTS.md`
2. 项目链：从项目根（最近的含 `.git` 的祖先目录）到会话工作目录，逐层加载 `AGENTS.md` / `CLAUDE.md`
3. 本地覆盖：`AGENTS.local.md` / `CLAUDE.local.md`（默认）
4. 每条链默认预算 65,536 字节（`dsh-base` 配置）；超预算时优先保留更具体的文件

结论：

- 全局文件应写到 `C:\Users\10794\.dsh\AGENTS.md`（可通过 `DSH_HOME` 改）。
- 项目级文件放在项目根 `AGENTS.md`；嵌套目录可放更具体的 `AGENTS.md`。
- 不需要自研注入机制。

### 1.2 Skills

DSH 的 skill provider 默认根与优先级（rank 越小越优先）：

| Rank | 来源 | 路径 |
|---|---|---|
| 100 | project-dsh | `<projectRoot>/.dsh/skills` |
| 200 | project-agents | `<projectRoot>/.agents/skills` |
| 300 | custom | `Config.customSkillDirs` |
| 400 | user-dsh | `<dshHome>/skills`（跳过 `.system`） |
| 500 | user-agents | `<agentsHome>/skills` |
| 600 | bundled | 随包技能目录 |

- 项目根：最近的含 `.git` 的祖先目录；没有 `.git` 时用当前工作目录。
- 目录中含 `SKILL.md` 即被发现，递归扫描；每次加载重新读取正文。
- 支持的 frontmatter 字段：`name`、`description`、`license`、`compatibility`、`metadata`、`allowed-tools`、`disable-model-invocation`。
- `name`：小写字母/数字/连字符，≤64 字符，不能以连字符开头/结尾或连续；`description` ≤1024 字符，且是模型路由的依据。
- 结论：技能源文件放本项目 `skills/`，部署到目标项目 `.dsh/skills/`（主）与 `.agents/skills/`（兼容镜像）。

### 1.3 插件加载

- Profile：`~/.dsh/profiles/desktop`，`package.json` 声明 bundles，`cordis.patch.yml` 是用户补丁层。
- 本次不新增插件、不修改 DSH 源码；只用原生 AGENTS.md + Skills + Git Hook + CI。
- 结论：部署设施不依赖任何私有插件，换机器只需复制文件与安装工具。

---

## 2. 总体架构

```
                    ┌──────────────────────────────────────────┐
                    │  唯一事实来源（本仓库）                    │
                    │  rules/rules.yaml                         │
                    │  playbook/*.md（规范正文，后续阶段补全）    │
                    │  skills/<name>/SKILL.md                   │
                    │  agent-rules/AGENTS.*.md                  │
                    │  automation/*（门禁与扫描器）              │
                    └───────────────┬──────────────────────────┘
                                    │ deploy/init_project.ps1（筛选）
                                    ▼
   ┌──────────────────────────────────────────────────────────────┐
   │ 目标项目                                                       │
   │ AGENTS.md（项目约束）                                          │
   │ .dsh/skills/（按项目选中的技能）                                │
   │ docs/standards/rules.yaml（选中的规则子集，保留 source 字段）    │
   │ .githooks/pre-commit → automation/gate.py                     │
   │ pyproject.toml / tests/ / .env.example                        │
   │ .github/workflows/quality.yml                                 │
   └──────────────────────────────────────────────────────────────┘
```

三层职责，互不替代：

| 层 | 载体 | 负责 | 不负责 |
|---|---|---|---|
| 指令层 | AGENTS.md | 原则、边界、必须调用的流程 | 不承载完整标准条文 |
| 技能层 | SKILL.md | 按需加载的操作步骤与检查单 | 不负责强制执行 |
| 门禁层 | gate.py / hooks / CI | 确定性检查、阻断、留痕 | 不判断架构合理性与业务正确性 |

**关键原则**：AI 指令不是安全保证。AGENTS.md 与 SKILL.md 只提高默认行为质量；真正的阻断来自门禁与人工审批。

---

## 3. 规则模型

规则统一存放在 `rules/rules.yaml`，字段：

| 字段 | 说明 |
|---|---|
| `id` | `SEC-001` / `QUA-002` / `REV-001` / `AIA-001` |
| `title` | 规范名称 |
| `level` | `MUST` / `SHOULD` / `MAY` |
| `statement` | 具体要求（可执行表述） |
| `rationale` | 设计理由 |
| `risk` | 不执行的后果 |
| `source` | 标准 + 条款/任务编号（ASVS 5.0.0 V6.2.1 等） |
| `scope` | 适用范围（所有项目 / 含认证 / 含数据库 / 生产） |
| `priority` | 严重 / 高 / 中 / 低 |
| `enforcement` | `gate` / `review` / `human` / `docs` |
| `check` | 自动检查的实现位置（脚本函数或工具） |
| `acceptance` | 验收标准 |
| `on_fail` | 违规处理 |

第一阶段只建立**种子规则集**（覆盖密钥、认证、SQL、XSS、依赖、测试、审查、AI 权限），并在报告中明确“完整规则库由后续 Playbook 阶段补全”，避免把种子集冒充完整规范。

---

## 4. 执行流程与责任分离

```
需求 → 方案 → 人工批准 → 实现 → 自动测试 → 独立审查 → 安全检查 → 人工验收
```

| 阶段 | 执行者 | 产出 | 硬性要求 |
|---|---|---|---|
| 需求 | Planner Agent | `plan.md`：范围、验收、风险、涉及文件 | 高风险变更必须先有 plan |
| 设计 | Planner Agent | 架构影响、接口变更、数据流 | 未批准不得大规模重构 |
| 批准 | 人 | 批准记录 | 认证/权限/支付/迁移/删除/生产操作必须人工批准 |
| 实现 | Developer Agent | 代码 + 测试 + 变更说明 | 一次一个独立功能；限制无关修改 |
| 测试 | 自动化 | pytest / gate 输出 | 不允许只靠页面手测 |
| 审查 | Reviewer Agent（独立） | `review.json` + 结论 | 开发者不得自审；不得自己宣布通过 |
| 安全 | 自动化 + Reviewer | 扫描结果、安全审查 | 密钥、依赖、注入重点 |
| 验收 | 人 | 接受/拒绝 | 最终决定权在人 |

门禁产物是唯一“通过”证据：`artifacts/gate-*.json`、`artifacts/review.json`、`artifacts/approval.json`。缺少产物时视为未通过。

---

## 5. 自动化门禁设计（最小可运行）

| 检查 | 工具 | 阻断条件 | 失败输出 |
|---|---|---|---|
| 密钥 | gitleaks（真实二进制） | 发现任何 secret | 文件、行、规则、commit |
| 静态检查 | ruff | 任何 error 级问题 | 规则码、位置、说明 |
| 单元测试 | pytest | 任一测试失败/收集失败 | 测试名、断言、traceback |
| 依赖漏洞 | OSV API（`dep_scan.py`） | HIGH/CRITICAL | 包、版本、漏洞 ID、修复版本 |
| 工程策略 | `gate.py` 内置规则 | 硬编码密钥模式、SQL 拼接、`eval`、`debug=True`、高风险变更缺 plan/review | 规则 ID、来源、位置 |
| 审查证据 | `gate.py` | 高风险变更无独立 review.json 或 reviewer==author | 缺失文件/角色冲突 |

说明：

- Semgrep / Trivy / mypy / pre-commit 作为**可选增强**提供配置与文档，但最小门禁不依赖它们，避免“装了但跑不起来”。
- 所有工具缺失时 gate 必须显式失败或标记 `degraded`，不得静默跳过。
- GitHub Actions 复用同一 `gate.py`，避免本地/CI 两套标准。

---

## 6. 部署机制

`deploy/init_project.ps1`：

1. 校验目标目录为空或显式 `-Force`。
2. 复制 `template/` 基座（AGENTS.md、tests、pyproject、.env.example、.gitignore、.githooks）。
3. 按 `-Profile web|cli|lib` 选择规则子集，生成 `docs/standards/rules.yaml`。
4. 复制选中的 skills 到 `.dsh/skills/`，并镜像到 `.agents/skills/`。
5. 复制 `automation/` 并写入版本戳 `docs/standards/DEPLOYMENT.json`。
6. `git init`（可选）+ `git config core.hooksPath .githooks`。
7. 运行 `python automation/gate.py --self-test`，失败则回滚。

部署只复制“筛选后的规则 + 技能 + 门禁”，不复制 `analysis/` 研究资料。

---

## 7. 分阶段执行计划与验收

| 阶段 | 内容 | 验证 | 失败处理 |
|---|---|---|---|
| P0 | 目录骨架、规则种子、AGENTS.md 全局/模板 | YAML/JSON 解析、frontmatter 校验、路径检查 | 修正后重跑 |
| P1 | 工具落地：gitleaks、ruff、pytest 可执行 | `--version` 与真实扫描 | 下载/解包失败则降级并记录 |
| P2 | gate.py + 原生 Git Hook | 好代码通过；坏代码被阻断 | 修复规则或工具调用 |
| P3 | 8 个 Skills | frontmatter/字段完整性检查；子 Agent 能加载 | 修正名称/描述/正文 |
| P4 | 模拟项目（登录、SQLite、第三方 API、密钥） | 违规样本被 gate 捕获；正常样本通过 | 补规则/补测试 |
| P5 | 独立审查 + 审批产物 | 子 Agent 审查，review.json 校验 | 重新审查 |
| P6 | 部署脚本 + 文档 + 测试报告 | 新目录初始化后自检通过 | 回滚并修正 |

## 8. 已知风险

1. DSH 的 skill 目录发现以“最近 `.git` 祖先”为项目根；没有 `.git` 的项目以 cwd 为根，部署脚本必须提示 `git init`。
2. AGENTS.md 有 65,536 字节预算；全局文件必须精简，项目文件按目录拆分。
3. gitleaks/ruff/pytest 版本随下载时间变化；部署记录版本号，升级需重跑验收。
4. 正则型策略检查存在误报/漏报，必须配合独立审查；不得宣称“已覆盖全部注入风险”。
5. OSV 扫描依赖网络；离线时 gate 标记 `degraded` 并按策略决定是否阻断。
6. 人工审批无法自动化，只能通过产物存在性与角色分离做“程序性校验”。

---

## 9. 交付物清单

- `rules/rules.yaml`：种子规则（含来源）
- `agent-rules/AGENTS.global.md`、`agent-rules/AGENTS.project-template.md`
- `skills/<8 skills>/SKILL.md`
- `automation/gate.py`、`automation/dep_scan.py`、`automation/hooks/*`、`.pre-commit-config.yaml`、`.github/workflows/quality.yml`
- `deploy/init_project.ps1`
- `simulation/login-app/` + 违规样本 + 测试证据
- `docs/DEPLOYMENT.md`、`docs/USAGE.md`、`docs/TEST-REPORT.md`、`docs/KNOWN-LIMITATIONS.md`

## 10. 实施结果（2026-11-25）

| 阶段 | 结果 | 证据 |
|---|---|---|
| P0 规则/指令 | 30 条规则、全局与项目 AGENTS.md 完成 | `automation/validate_playbook.py` ok |
| P1 工具 | gitleaks 8.30.1、ruff 0.17.6、pytest 9.2.0 本地可执行 | `tools/bin`、`tools/_vendor` |
| P2 门禁 | gate 在好代码 PASS、坏代码 FAIL；pre-commit 阻止违规提交 | `simulation/evidence/` |
| P3 技能 | 8 个技能；探针 Agent 成功加载 `code-review` | 测试报告第 8 节 |
| P4 模拟项目 | 登录/DB/第三方 API/密钥；22 测试通过 | `simulation/login-app/` |
| P5 独立审查 | Reviewer 首轮 request-changes（2 blocking），修复后复评 | `artifacts/review.json` |
| P6 部署/文档 | 新项目初始化自检通过；四份文档完成 | `docs/`、`simulation/init-check/` |

已知偏差：

- 全局 AGENTS.md 已安装并验证注入；其他机器需按部署手册复制。
- GitHub Actions 未在真实 Runner 运行。
- SQL 检测规则首版漏报，已补 f-string 赋值模式并复测。
- 技能发现依赖会话 cwd / `.git` 项目根；子 Agent 必须设置 `cwd`。
