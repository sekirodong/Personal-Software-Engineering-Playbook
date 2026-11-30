# 项目 Agent 规则：Login Demo

> 本文件由 Personal Software Engineering Playbook 模板生成。项目级规则优先于全局规则；密钥与不可逆操作条款不可放宽。
> 规则来源：`docs/standards/rules.yaml`（筛选后的规则子集，保留标准出处）。

## 1. 项目概览

- 目标：由 playbook 模板创建；请补充业务目标。
- 技术栈：Python 3.11+ / pytest / ruff
- 运行方式：python -m app
- 测试命令：python -m pytest -q
- 门禁命令：`python automation/gate.py --all`

## 2. 架构与目录

```
app/
  auth.py
  db.py
  api_client.py
  service.py
tests/
automation/
docs/standards/
```

约束：

- 依赖方向：app 只能依赖同层或更底层模块；入口不得直接访问数据库。
- 入口文件：app/service.py
- 禁止：跨层直接访问数据库、在路由层写业务逻辑、循环依赖。

## 3. 安全要求（项目特定）

- 认证方式：邮箱 + 密码（scrypt），会话令牌
- 授权模型：服务端按会话用户校验资源归属
- 密钥来源：环境变量 / 密钥管理服务；仓库只允许 `.env.example`
- 数据库：SQLite（参数化查询）；所有查询必须参数化
- 第三方 API：HTTPS JSON API，超时 5s，失败转 ApiError；超时、重试、错误处理必须有界
- 日志：不得记录密码、令牌、完整密钥、Cookie、个人信息

## 4. 高风险路径（修改前必须方案 + 人工批准）

- `app/auth.py, app/db.py, app/settings.py, app/api_client.py`

高风险操作包括：认证/授权逻辑、密钥与配置、数据库迁移、数据删除、支付、生产部署。

## 5. 工作流

1. 方案：写 `plan.md`（目标、非目标、验收、风险、文件、回滚）。
2. 批准：高风险变更需要 `artifacts/approval.json`。
3. 实现：小步提交，附测试。
4. 验证：`python automation/gate.py --all` 必须通过。
5. 审查：独立 Reviewer 生成 `artifacts/review.json`；作者不得自审。
6. 验收：人确认后合并。

## 6. 修改边界

- 只改与任务相关的文件；不重构无关代码；不升级依赖除非任务要求。
- 不修改 `automation/`、`.githooks/`、`.github/workflows/` 来绕过门禁。
- 不提交 `.env`、密钥、数据库文件、构建产物。
- 不执行 `git push --force`、不改写历史，除非人工批准。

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
