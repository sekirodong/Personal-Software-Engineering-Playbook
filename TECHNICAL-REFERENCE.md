# TECHNICAL REFERENCE（技术参考）

这份文档给需要“原理、配置、排错、限制”时看。日常操作看 [QUICK-START.md](QUICK-START.md) 或 [USER-GUIDE.md](USER-GUIDE.md)。

---

## 1. 系统位置与组成

项目根：`D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook`

| 路径 | 作用 |
|---|---|
| `rules/rules.yaml` | 规则库：30 条规则、web/cli 配置、高风险路径 |
| `agent-rules/` | 全局与项目 `AGENTS.md` 模板 |
| `skills/` | 8 个项目技能（`SKILL.md`） |
| `global-skills/` | 全局技能源文件（当前含 `plain-language-explainer`） |
| `automation/` | `gate.py`、`dep_scan.py`、`policy.py`、Git hooks 模板 |
| `deploy/` | `bootstrap.py`、`init_project.ps1` |
| `template/` | 新项目基础文件 |
| `simulation/` | 模拟登录项目、违规样本、证据 |
| `docs/` | 部署、使用、测试、限制等专业文档 |
| `README-FOR-BEGINNERS.md` | 三份入门文档的入口 |

DSH 版本：NEXT 2.0.22-next（运行时 dsh 0.2.2-rc.1）。
检查工具：gitleaks 8.30.1、ruff 0.17.6、pytest 9.2.0、PyYAML 6.0.4。

---

## 2. 规则模型

### 2.1 当前结构

```yaml
version: 1
status: seed
profiles:
  web: [rule ids...]
  cli: [rule ids...]
risk_paths:
  high: [glob patterns...]
rules:
  - id: SEC-001
    title: ...
    level: MUST | SHOULD | MAY
    statement: ...
    rationale: ...
    risk: ...
    source: [{standard, version, ref}]
    scope: all | web
    priority: 严重 | 高 | 中 | 低
    enforcement: gate | review | human
    check: secrets.gitleaks | policy.* | manual.* ...
    acceptance: ...
    on_fail: ...
```

当前统计：

- 30 条：24 MUST、5 SHOULD、1 MAY。
- 执行方式：gate 20、review 8、human 2。
- 适用范围：`all` 24、`web` 6。
- 项目配置：web 30、cli 27。
- 来源引用：ASVS 21 处、NIST 16 处、SAMM 11 处、Google 3 处。
- 7 条含 `project-decision`，属于本项目工程决策，不是标准原文。

### 2.2 与目标格式的差距

目标 14 个字段；当前 10 项完整、1 项部分、3 项缺失：

- 缺：通俗中文解释、适用项目类型、人工检查操作说明；
- 部分：自动化检查（`types.mypy` 未实现；`gate.artifacts` 只写不校验；10 条 `manual.*` 只有标签）。
- `scope` 只有 `all/web`，没有 web/ai-app/cli/lib 四类。

详见 [analysis/05-constraint-gap-analysis.md](analysis/05-constraint-gap-analysis.md)。

### 2.3 执行方式映射

| 类型 | 载体 | 是否强制 | 当前状态 |
|---|---|---|---|
| A. AI 指令 | AGENTS.md | 否 | 已生效，靠模型遵守 |
| B. Skills | SKILL.md | 否 | 8 个项目技能 + 1 个全局技能 |
| C. 自动化 | gate.py / hooks | 是（可绕过） | 已实现并实测 |
| D. 人工 | 审查/审批 | 流程性 | 文件检查，不能验证身份 |

不能把所有规则都写进 AGENTS.md：AGENTS.md 只保留跨项目、短、稳定的原则；操作步骤放技能；能自动的放门禁；不能自动的明确标人工。

---

## 3. 门禁（gate）内部行为

### 3.1 检查项

`automation/gate.py` 当前执行：

| 检查 ID | 实际工具/逻辑 | 对应规则 |
|---|---|---|
| `secrets.gitleaks` | gitleaks 扫描工作区或暂存区 | SEC-001 |
| `policy.*` | 正则策略（密钥赋值、SQL 拼接、eval、XSS sink、日志、debug、Cookie、TLS、弱哈希） | SEC-001/002/005/008/009/010/011/012/013/014 |
| `lint.ruff` | ruff check | QUA-001 |
| `tests.pytest` | pytest | QUA-002 |
| `deps.osv` | OSV 在线查询 | DEP-001 |
| `diff.scope` | 变更文件/行数 | QUA-005 |
| `plan.artifact` | 高风险时检查 plan.md | REV-002 |
| `approval.artifact` | 检查 approval.json 字段 | AIA-003 |
| `review.artifact` | 检查 review.json 字段 | REV-001 |

未实现但被规则声明：

- `types.mypy`（QUA-004）：门禁没有 mypy 检查。
- `gate.artifacts`（REV-003、AIA-004）：门禁写产物，但不校验“本次提交是否有完整产物”。

### 3.2 退出码与 verdict

- 每个检查记录 `status` 和 `blocking`。
- `blocking = True` 且 `status` 为 `fail` 或 `degraded` → 总结果 `fail`，退出码 1。
- `warn` 永不阻断。
- 否则 `pass`，退出码 0。
- 所有结果写入 `artifacts/gate-<timestamp>.json` 和 `artifacts/last-gate.json`。

### 3.3 五种状态

| 状态 | 产生条件 | 是否阻断 |
|---|---|---|
| `pass` | 检查通过 | 否 |
| `warn` | 非阻断建议（当前只有 `diff.scope` 超阈值） | 否 |
| `fail` | 检查发现阻断问题 | 是 |
| `skip` | 不适用（无文件/无依赖） | 否 |
| `degraded` | 检查未真正执行（工具缺失、断网、执行错误） | 视检查而定；`--strict` 下部分降级阻断 |

**重要**：`SKIP` 不是通过；`DEGRADED` 不能当通过。

### 3.4 常用参数

```powershell
python automation\gate.py --all                    # 全量工作区
python automation\gate.py --staged                 # 暂存区（Hook 用）
python automation\gate.py --all --require-review   # 要求有效 review.json
python automation\gate.py --all --strict           # 部分降级也阻断
python automation\gate.py --self-test              # 检查工具/tests 是否存在
```

### 3.5 2026-11-26 状态变更

- `diff.scope` 超阈值从 `FAIL` 改为 `WARN`，避免把“建议拆分”误读成“阻断失败”。
- 退出码逻辑未变；`WARN` 不阻断。
- 审批/审查摘要从“已批准/审查通过”改为“检测到文件（未验证身份）”，避免过度承诺。
- 这是展示与状态语义调整，不改变检查内容。

---

## 4. 审批与审查的真实性（威胁模型）

### 4.1 当前机制

- `approval.json` 由门禁在“高风险文件变更”时检查。
- 只校验 `approved_by` 和 `timestamp` 两个字段非空。
- `review.json` 校验 `reviewer != author`、`verdict == approve`、`blocking` 为空。
- 两者都是仓库内普通文件。

### 4.2 Agent 能不能自己创建/修改？

**能。** 只要 Agent 有写权限：

- 可以创建 `approval.json`，填任意 `approved_by`；
- 可以创建或修改 `review.json`，填任意 reviewer；
- 没有签名、没有身份绑定、没有 OS 级写保护；
- Git 作者身份也可以被本地配置修改。

### 4.3 因此不能声称

- 不能声称“文件存在 = 真人批准”；
- 不能声称“review approve = 独立审查已完成”；
- 不能声称“AI 会在改代码前自动暂停”。

### 4.4 可降低风险的做法（当前未实现自动化）

1. 由人在提交前创建/确认 `approval.json`，并限制 Agent 写 `artifacts/`；
2. 把批准同时留在聊天记录、任务系统或邮件；
3. 审查者使用独立会话/独立身份，重要变更由人复核 diff；
4. 未来可考虑：签名审批、外部审批系统、OS 权限隔离、CI 端人工确认。

### 4.5 审批不会自动暂停

门禁在提交或手动运行时检查。AI 准备修改文件时，系统不会自动冻结。必须由人要求“先方案、后实现”，并确认它真的停。

---

## 5. 工具、路径与环境变量

### 5.1 工具位置

- `tools/bin/gitleaks.exe`、`tools/bin/ruff.exe`
- `tools/_vendor/`：pytest、pluggy、iniconfig、packaging、pygments、PyYAML
- 安装脚本：`tools/install_gate_tools.py`

### 5.2 环境变量

| 变量 | 作用 |
|---|---|
| `PLAYBOOK_TOOLS` | 指向 `tools/bin`，门禁找 gitleaks/ruff |
| `PLAYBOOK_VENDOR` | 指向 `tools/_vendor`，门禁导入 PyYAML、pytest |
| `DSH_PYTHON` | Hook 使用的 Python（由 bootstrap 写入 `.githooks/gate.env`） |

工具解析顺序：

1. `<project>/automation/bin/<tool>`
2. `PLAYBOOK_TOOLS/<tool>`
3. `~/.dsh/playbook-tools/<tool>`
4. PATH

### 5.3 Hook

- 模板：`automation/hooks/pre-commit`、`pre-push`
- 部署到项目：`.githooks/`
- 配置：`git config core.hooksPath .githooks`
- 环境：`.githooks/gate.env`（bootstrap 生成，通常不提交）

**沙箱问题**：DSH workspace-write 沙箱会阻止 Git for Windows 的 `sh` 创建管道，报 `couldn't create signal pipe, Win32 error 5`。这是环境限制，不是 Hook 逻辑错误；提交需在普通 PowerShell 中执行。

### 5.4 CI

`automation/github-quality.yml` 提供 GitHub Actions 配置，但**未在真实 Runner 验证**。CI 使用同一 `gate.py`，理论上一致，但未跑过就不能声称已通过。

---

## 6. 错误处理与真实样例

| 错误 | 含义 | 定位 | 修复 |
|---|---|---|---|
| `SEC-001 app/settings.py:8` | 硬编码令牌 | 打开文件行 | 改环境变量，撤销并轮换 |
| `SEC-005 app/auth.py:13` | md5 存密码 | 文件行 | 改 scrypt/bcrypt/Argon2 |
| `SEC-010 app/db.py:39` | SQL f-string | 文件行 | 参数化查询 |
| `tests.pytest: 测试失败` | 断言/收集失败 | 单独跑测试文件 | 修代码或测试 |
| `DEP-001 pyyaml==5.3 ...` | 已知漏洞 | 依赖清单 | 升级或记录风险接受 |
| `review.artifact: 缺少...` | 无审查记录 | `artifacts/` | 独立审查后写 review.json |
| `DEGRADED` | 工具/网络/执行问题 | 看 detail 字段 | 修环境，重跑 |

所有失败记录都在 `artifacts/gate-*.json`，含 `id/status/blocking/summary/findings/detail`。

---

## 7. 已知限制（技术视角）

1. **规则是启发式**：正则模式会漏报/误报；没有数据流分析。
2. **不扫 Git 历史**：`secrets.gitleaks` 只扫工作区/暂存区；旧提交里的密钥不会自动发现。
3. **无权限/输入/API/迁移检查**：授权、输入验证、接口测试、迁移安全、生产操作没有自动检查。
4. **依赖扫描依赖网络**：断网降级；OSV 严重度部分 UNKNOWN。
5. **审查/审批是自述文件**：无身份验证。
6. **Hook 可绕过**：`--no-verify`；沙箱可能跑不起来。
7. **CI 未验证**。
8. **规则只有 30 条**：完整规范库未完成。
9. **mypy/Semgrep/Trivy/pre-commit 未安装**。
10. **模拟项目有已知缺陷**：无登录限速、会话令牌明文、无主动撤销等。

完整清单：[docs/KNOWN-LIMITATIONS.md](docs/KNOWN-LIMITATIONS.md)。

---

## 8. 尚未在真实环境验证

- GitHub Actions 远程流水线；
- 真实第三方 API（当前 mock）；
- 真实部署、备份恢复、迁移回滚；
- mypy / Semgrep / Trivy / pre-commit；
- 测试覆盖率；
- 多 Agent 运行时权限隔离；
- 审批文件的人工身份验证；
- 在第二台机器上的完整部署。

这些项在报告和文档中都必须标“未验证”，不能写成已完成。

---

## 9. 文件地图

```
rules/rules.yaml                 规则库
agent-rules/AGENTS.global.md     全局原则
agent-rules/AGENTS.project-template.md 项目模板
skills/<name>/SKILL.md           项目技能
global-skills/plain-language-explainer/SKILL.md 全局表达技能
automation/gate.py               门禁
automation/policy.py             模式检查
automation/dep_scan.py           OSV 依赖扫描
automation/hooks/                Git Hook 模板
deploy/bootstrap.py              初始化
template/                        新项目基础文件
simulation/login-app/            模拟项目
docs/                            专业文档
analysis/05-constraint-gap-analysis.md 差距分析
```

---

## 10. 安全声明边界

这套设施的目标是：

- 降低常见错误概率；
- 让检查可重复、可追溯；
- 迫使审查与审批发生。

它**不能**：

- 发现所有安全问题；
- 证明代码安全；
- 替代专业安全审计、渗透测试、合规评估；
- 保证 AI 一定遵守指令；
- 保证审批一定来自真人。

任何“已通过”的结论，都应同时说明：跑了哪些检查、哪些没跑、哪些只能人工判断。
