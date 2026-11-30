# 项目 Agent 规则：{{PROJECT_NAME}}

> 本文件由 Personal Software Engineering Playbook 模板生成。项目级规则优先于全局规则；密钥与不可逆操作条款不可放宽。
> 规则来源：`docs/standards/rules.yaml`（筛选后的规则子集，保留标准出处）。

## 1. 项目概览

- 目标：{{PROJECT_PURPOSE}}
- 技术栈：{{STACK}}
- 运行方式：{{RUN_COMMAND}}
- 测试命令：{{TEST_COMMAND}}
- 门禁命令：`python automation/gate.py --all`

## 2. 架构与目录

```
{{TREE}}
```

约束：

- 依赖方向：{{DEPENDENCY_RULE}}
- 入口文件：{{ENTRYPOINTS}}
- 禁止：跨层直接访问数据库、在路由层写业务逻辑、循环依赖。

## 3. 安全要求（项目特定）

- 认证方式：{{AUTH_MECHANISM}}
- 授权模型：{{AUTHZ_MODEL}}
- 密钥来源：环境变量 / 密钥管理服务；仓库只允许 `.env.example`
- 数据库：{{DB}}；所有查询必须参数化
- 第三方 API：{{THIRD_PARTY}}；超时、重试、错误处理必须有界
- 日志：不得记录密码、令牌、完整密钥、Cookie、个人信息

## 4. 高风险分类与执行前审批（通用硬约束）

- 项目重点路径：`{{HIGH_RISK_PATHS}}`
- 统一 7 大高风险类别（由 `automation/risk_classifier.py` 与 `docs/standards/rules.yaml` 强制判定）：
  1. API Key、数据库密码与其他密钥（`.env`、`.pem`/`.key` 等）
  2. 用户身份认证与权限控制（`auth`、`login`、`session`、`rbac`/`acl`/`permission`）
  3. 支付与资金相关逻辑（`payment`、`billing`、`wallet`、`refund`、`checkout`）
  4. 数据库删除、迁移与结构修改（`migrations`、`db.py`、`models.py`、`*.sql`、`DROP/ALTER`）
  5. 用户数据批量修改或删除（`purge`、`backfill`、`DELETE FROM`、`rm -rf`）
  6. 生产环境部署与配置变更（`Dockerfile`、`docker-compose`、`.github/workflows`、`settings.py`、`deploy`）
  7. 系统权限、安全配置与门禁防篡改（`.githooks`、`automation/`、`rules.yaml`、`approvers.allowed_signers`）

## 5. 工作流（适用于任意 AI Agent）

1. **需求与方案**：只读调查后写 `plan.md`（目标、非目标、验收、风险、精确涉及文件清单、回滚方式）。
2. **风险识别与执行前人工审批**（仅高风险）：
   - AI 列出涉及的高风险分类与具体文件，**立刻停下等待人工授权**。
   - **禁止 AI 自行创建或修改 `artifacts/approval.json`**；真实授权只能由人工在独立终端运行 `python automation/approve.py grant`（Ed25519 口令签名），或通过宿主原生审批弹窗（单次放行）完成。
   - 如任务超出已批准文件/操作范围、`plan.md` 内容变动或授权过期，必须停下重新申请授权。
3. **实现**：小步修改（严格在批准范围内），附正向与负向测试。
4. **验证**：`python automation/gate.py --all` 必须通过。
5. **审查**：独立 Reviewer 生成 `artifacts/review.json`；作者不得自审。
6. **验收**：人确认后合并。

## 6. 修改边界

- 只改与任务相关的文件；不重构无关代码；不升级依赖除非任务要求。
- **严禁 AI 修改** `artifacts/approval.json`、`artifacts/approval-audit.jsonl`、`docs/standards/approvers.allowed_signers`、`automation/`、`.githooks/`、`.github/workflows/` 来绕过门禁或伪造审批。
- 不提交 `.env`、密钥、数据库文件、构建产物。
- 不执行 `git commit --no-verify`、`git push --force`、不改写历史，除非人工批准。

## 7. 技能

项目技能位于 `.dsh/skills/`（兼容镜像 `.agents/skills/`）。按任务加载：

| 任务 | 技能 |
|---|---|
| 需求与方案 | `feature-planning` |
| 架构评估 | `architecture-review` |
| 写代码 | `secure-coding` |
| 代码审查 | `code-review` |
| 安全审计 | `security-audit` |
| 测试 | `testing` |
| 发布前检查 | `release-check` |
| 安全事件 | `incident-response` |

## 8. 完成定义（DoD）

- [ ] 验收标准逐条满足
- [ ] 门禁通过，产物在 `artifacts/`
- [ ] 独立审查通过，reviewer ≠ author
- [ ] 高风险变更有人工批准
- [ ] 交付说明包含验证命令、结果、遗留风险
