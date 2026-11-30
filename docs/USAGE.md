# 使用手册（USAGE）

> 入门请看 [QUICK-START.md](../QUICK-START.md)；完整日常流程看 [USER-GUIDE.md](../USER-GUIDE.md)；原理与限制看 [TECHNICAL-REFERENCE.md](../TECHNICAL-REFERENCE.md)。

本手册说明日常开发中如何与这套设施协作。核心原则：**Agent 负责实现与报告，门禁负责阻断，人负责高风险决定。**

## 1. 每次任务的默认流程

```
读 AGENTS.md → 判断是否高风险 → 写 plan.md →（高风险）人工批准
→ 实现 + 测试 → gate → 独立 review → 人工验收 → 提交/合并
```

### 1.1 开始前

- 确认当前项目根有 `AGENTS.md`；DSH 会自动加载用户级 + 项目级指令。
- 高风险任务（认证/授权/密钥/支付/迁移/删除/生产）先写 `plan.md`。
- 需要批准时，把批准写入 `artifacts/approval.json`：

```json
{
  "approved_by": "human:your-name",
  "timestamp": "2026-11-25T21:30:00+08:00",
  "scope": ["auth refactor"],
  "decision": "approved"
}
```

> ⚠️ 这个文件 Agent 也能创建或修改；门禁只检查 `approved_by` 和 `timestamp`，不验证身份。文件存在不等于真人批准，也不会让 AI 在改代码前自动暂停。真实批准要发生在你读完方案、明确同意的那一刻。

### 1.2 开发中

- 一次一个独立功能；只改相关文件。
- 新增行为必须带测试；安全相关要带拒绝路径。
- 密钥只从环境变量读取；本地用 `.env`（不提交），仓库只留 `.env.example`。

### 1.3 验证

```powershell
python automation\gate.py --all
```

输出：

- `PASS/WARN/FAIL/SKIP/DEGRADED` 逐项
- 失败项含规则 ID、文件:行、原因
- 记录写入 `artifacts/gate-<timestamp>.json` 与 `artifacts/last-gate.json`

必读：

- `WARN` 是建议，不阻断；不要把它当成 `PASS`，也不要当成 `FAIL`。
- `FAIL` 必须修复或记录豁免理由。
- `SKIP` 表示不适用，不是通过。
- `DEGRADED` 表示检查未真正执行（如工具缺失、断网），不能当作通过。
- 缺少 `review.json` 时，`--require-review` 会失败。
- 在 DSH 受限沙箱里 Git Hook 可能起不来；提交需在普通 PowerShell 中执行。

### 1.4 独立审查

由**非作者**的 Reviewer Agent 或人执行 `code-review` 技能，并写 `artifacts/review.json`：

```json
{
  "reviewer": "reviewer-agent-01",
  "author": "developer-agent-01",
  "commit": "<git rev-parse HEAD>",
  "verdict": "approve",
  "blocking": [],
  "non_blocking": [],
  "tests_checked": ["tests/test_auth.py"],
  "unverified": []
}
```

规则：`reviewer == author`、`verdict != approve`、存在 `blocking` 时，门禁不通过。

### 1.5 提交与合并

- 提交：pre-commit 运行 `gate.py --staged`。
- 推送：pre-push 运行 `gate.py --all --require-review --strict`。
- 绕过 hook（`--no-verify`）只能在明确记录理由时使用；不得用它掩盖失败。

## 2. 技能使用

按任务加载，不要一次性全读：

| 任务 | 技能 | 典型触发 |
|---|---|---|
| 需求/方案 | `feature-planning` | 新功能、高风险改动 |
| 架构评估 | `architecture-review` | 新模块、接口变更 |
| 写代码 | `secure-coding` | 任何应用代码修改 |
| 代码审查 | `code-review` | 实现完成、合并前 |
| 安全审计 | `security-audit` | 发布前、安全相关变更 |
| 测试 | `testing` | 新行为、缺陷修复 |
| 发布检查 | `release-check` | 部署、打 tag |
| 安全事件 | `incident-response` | 密钥泄露、异常访问 |

技能位置：项目 `.dsh/skills/<name>/SKILL.md`，兼容镜像 `.agents/skills/`。DSH 会自动发现；也可手动 `/code-review` 调用。

## 3. 常见的门禁失败与处理

| 检查 | 失败原因 | 处理 |
|---|---|---|
| `secrets.gitleaks` | 代码/配置/编译产物含密钥 | 删除、改用环境变量、按 SEC-004 轮换；清理 `__pycache__` |
| `policy.SEC-010` | SQL 拼接 | 改参数化查询 |
| `policy.SEC-005` | md5/sha1 存密码 | 改 scrypt/Argon2/bcrypt |
| `tests.pytest` | 测试失败/收集失败 | 先修测试或实现，不得跳过 |
| `deps.osv` | 已知漏洞 | 升级；无法升级时记录风险接受 |
| `lint.ruff` | 静态问题 | 修复；不要整仓库格式化混入 |
| `plan.artifact` / `approval.artifact` | 高风险变更缺方案/批准 | 补 `plan.md` / `approval.json` |
| `review.artifact` | 缺审查或作者自审 | 由独立 Reviewer 重审 |
| `diff.scope` | 变更范围过大 | `WARN`，建议拆分（不阻断） |

## 4. 密钥泄露时的最短路径

1. 立即撤销/轮换（SEC-004），不要等代码清理。
2. 清理工作区、`__pycache__`、构建产物、Git 历史中的秘密。
3. 运行 `gitleaks detect --no-git --source .` 确认无残留。
4. 使用 `incident-response` 技能记录时间线与后续动作。

## 5. 人工必须判断的事项

自动化不能替代：

- 架构是否合理、抽象是否过度
- 授权模型是否覆盖真实业务对象
- 第三方依赖是否值得引入
- 风险接受与发布决定
- 事件的影响范围与对外沟通

## 6. 产物与审计

| 产物 | 位置 | 说明 |
|---|---|---|
| 门禁结果 | `artifacts/gate-*.json` | 每次运行的完整记录 |
| 最新门禁 | `artifacts/last-gate.json` | 便于快速查看 |
| 审查结论 | `artifacts/review.json` | 独立审查 |
| 批准 | `artifacts/approval.json` | 人工批准 |
| 安全审计 | `artifacts/security-audit.md` | `security-audit` 技能输出 |
| 发布检查 | `artifacts/release-check.md` | `release-check` 技能输出 |

这些产物是“通过”的证据；文字声明不算。
