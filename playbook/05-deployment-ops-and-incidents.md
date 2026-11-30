# 05 · 部署、配置、发布与安全事件响应规范

> 覆盖工程领域：**域 11（部署、配置与运维）**
> 适用项目：`all`（对外发包与生产运维条款按项目形态启用）

---

## 一、核心原则（通俗版）

“本地跑通了”和“可以安全上线”之间隔着四道门槛：**默认配置是否安全、出事能不能秒级回滚、构建门禁有没有被绕过、以及踩过坑以后有没有把教训固化回门禁**。本章把“上线靠运气”变成可重复检查的确定性流程。

---

## 二、安全默认配置与环境隔离

### 5.1 软件必须采用安全默认配置（Secure by Default）（MUST）
- **要求**：
  - 生产配置默认关闭调试（`debug=False`）、默认开启 HTTPS/TLS 证书校验、默认拒绝未授权访问、默认最小权限运行容器/进程（非 root）；
  - 缺失关键安全配置或环境变量时**启动即失败（fail-closed）**，不回退到不安全默认值；
  - 所有必需配置项与安全说明记录在 `.env.example` 与 `docs/DEPLOYMENT.md`。
- **标准来源**：NIST SSDF `PW.9.1`、`PW.9.2`、`PO.5.1`；OWASP ASVS `V13.3.1`、`V13.4.1`；OWASP SAMM `O-EM-A`。
- **落地方式**：`secure-coding` + `release-check` 技能 + `automation/policy.py`。

### 5.2 开发、测试与生产环境严格隔离（MUST）
- **要求**：开发与测试不得共用生产密钥、生产数据库或生产第三方账号；任何模拟攻击与门禁自测必须在隔离临时目录或独立测试库执行，禁止在真实生产项目做破坏性试验。
- **标准来源**：NIST SSDF `PO.5.1`、`PO.5.2`；OWASP SAMM `O-EM-A`。
- **落地方式**：环境变量隔离 + `.gitignore` 禁入 `.env` + 人工审批生产配置变更。

---

## 三、受控构建、发布门禁与可回滚交付

### 5.3 门禁产物是“可发布”的唯一证据，严禁绕过构建与部署控制（MUST）
- **要求**：
  - 发布/合并前必须具备完整的自动化门禁产物（`artifacts/gate-*.json` 全绿且无未处置 `DEGRADED`）、独立审查记录（`artifacts/review.json`）及必要的高风险加密审批记录（`artifacts/approval.json`）；
  - AI 可协助起草 Dockerfile、CI 工作流或部署脚本，但**不得自行修改门禁/Hook/CI 降低标准，不得无人值守执行生产部署或强推历史（`git push --force`）**；
  - 远程 GitHub 仓库主分支应当开启 Branch Protection 并强制要求 `quality-gate` CI 通过，作为防本地 `--no-verify` 绕过的终极防线。
- **标准来源**：NIST SSDF `PO.4.1`、`PO.4.2`；OWASP SAMM `I-SB-A`、`I-SD-A`；`project-decision`（产物即唯一证据 `REV-003`）。
- **落地方式**：`automation/gate.py`、`automation/github-quality.yml`、`release-check` 技能。

### 5.4 每次发布必须具备可执行回滚方案（MUST）
- **要求**：代码发布必须可通过 `git revert` 或切回上一不可变镜像/版本标签快速回滚；涉及数据库结构变更的发布必须先完成可验证备份并写明回滚或止损步骤；无回滚方案禁止发布。
- **标准来源**：OWASP SAMM `I-SD-A`；NIST SSDF `PO.4.1`；`project-decision`（发布阻断条件）。
- **落地方式**：`plan.md` 必填回滚节 + `release-check` 技能核验。

### 5.5 对外发布包与版本归档（`cli` / `lib` 及公开项目 SHOULD）
- **要求**：对外发布版本应打不可变 Git Tag、保留发布说明（变更、破坏性改动、已知限制）、锁定依赖清单；对二进制或库发行产物提供 SHA-256 校验和与构建归档；下线废弃实验项目时及时吊销遗留 API Key 与 Webhook。
- **标准来源**：NIST SSDF `PS.2.1`、`PS.3.1`、`PS.3.2`；OWASP SAMM `O-EM-B`、`O-OM-B`。
- **落地方式**：`release-check` 技能 + GitHub Release 流程。

---

## 四、紧急变更、事件响应与根因回灌闭环

### 5.6 严格界定“紧急变更”，禁止借赶进度跳过门禁（MUST）
- **要求**：只有真实的生产事故止血、严重安全漏洞修复或紧急回滚才构成紧急情况；**“需求截止日期快到了 / 想快点演示”绝不是紧急情况**。真实紧急止血经人工明确批准后可先缩小改动范围快速上线，但必须在 **24–48 小时内**补齐完整测试、独立审查与门禁记录。
- **标准来源**：Google Engineering Practices `review/emergencies.md`；OWASP SAMM `O-IM-B`；`project-decision`（事后补审时限）。
- **落地方式**：`incident-response` 技能 + 审计留痕。

### 5.7 安全事件响应：先止血、保证据、人拍板（MUST）
- **要求**：发生密钥泄露、越权入侵或数据异常时，按 `incident-response` 技能执行：**先止血（吊销凭据/停用受损入口）→ 保全日志与证据 → 评估影响面 → 修复验证 → 根因复盘**。AI 可协助分析日志和梳理时间线，但**禁止 AI 自治执行生产应急变更**；公开开源项目可提供 `SECURITY.md` 说明漏洞报告途径。
- **标准来源**：NIST SSDF `RV.1.3`、`RV.2.1`、`RV.2.2`；OWASP SAMM `O-IM-B`。
- **落地方式**：`incident-response` 技能 + 人工执行。

### 5.8 根因复盘必须回灌到门禁与规则，消灭同类缺陷（MUST）
- **要求**：每次真实事故、门禁漏报或高危缺陷修复后，必须分析根本原因（`RV.3.1`），全仓库排查同模式代码（`RV.3.3`），并将防复发措施固化回 `automation/policy.py`、`risk_classifier.py`、`rules/rules.yaml` 或回归测试（`RV.3.4`），而非只靠口头“下次注意”。
- **典型正例（本仓库真实实践）**：发现 `policy.py` 漏报 f-string 赋值 SQL、发现 `gate.py` 的 `fnmatch` 漏报 `app/auth.py` 及 `.strip()` 截断路径后，均直接升级检测代码并补充自动化回归测试。
- **标准来源**：NIST SSDF `RV.3.1`、`RV.3.2`、`RV.3.3`、`RV.3.4`；OWASP SAMM `I-DM-B`。
- **落地方式**：缺陷回归测试 + 门禁规则迭代。
