---
name: testing
description: "Derive and run tests from acceptance criteria: unit, integration, API and negative cases, including auth-denied and injection attempts. Use when adding behavior, fixing bugs, or when only manual frontend testing has been done."
license: MIT
compatibility: "DSH; pytest and gate"
metadata:
  version: "1.0.0"
  rules: "QUA-002, QUA-003, SEC-007, SEC-010"
---

# Testing

## 适用场景

- 新增功能或修复缺陷。
- 只有手工页面测试，缺少自动化验证。
- 高风险路径（认证、授权、数据库、第三方 API）需要回归保护。

## 执行条件

- 有可运行的测试框架（模板使用 pytest）。
- 有验收标准或明确的预期行为。
- 测试不依赖生产数据与真实付费第三方。

## 操作步骤

1. **从验收标准派生用例**：每条标准至少一个正向用例。
2. **补负向用例**：未认证、越权、非法输入、外部服务失败、超时。
3. **分层**：
   - 单元：纯函数、校验、编码。
   - 集成：数据库访问、迁移、事务。
   - API：状态码、鉴权、输入校验、错误格式。
   - 端到端：仅覆盖关键用户路径，避免脆弱。
4. **第三方 API**：用假实现/录制的响应，不打真实付费接口。
5. **先失败后通过**：修 bug 时先写能复现的失败测试。
6. **运行**：
   ```powershell
   python -m pytest -q
   python automation/gate.py --all
   ```
7. **报告**：用例数、通过/失败、覆盖的风险点、未覆盖项。

## 检查项目

- [ ] 断言行为与输出，不断言实现细节
- [ ] 覆盖拒绝路径（401/403/400）
- [ ] 覆盖注入尝试（`' OR 1=1`、`<script>`）
- [ ] 覆盖外部失败（超时、5xx、畸形响应）
- [ ] 测试相互独立，无顺序依赖
- [ ] 无真实密钥、无生产数据
- [ ] 无长期 sleep 与不稳定网络依赖

## 需要读取的规范资料

- `docs/standards/rules.yaml`：QUA-002、QUA-003 及相关 SEC 规则
- `AGENTS.md`：测试命令与高风险路径
- 现有测试与 fixtures

## 工具调用要求

- 可写：`tests/`、fixtures、测试配置。
- 必须真实运行 pytest；不得只生成测试文件。
- 不得为了让测试通过而删除断言或跳过用例（`skip` 需说明理由）。

## 验收标准

- pytest 退出码 0；门禁通过。
- 新增行为有对应测试；高风险路径有负向用例。
- 测试可在干净环境重复运行。
- 报告中列出未覆盖项与原因。

## 失败处理

- 测试环境缺失：说明缺什么，提供最小复现步骤；不静默跳过。
- 测试不稳定：定位竞态/时间/网络依赖，修复或标记并说明。
- 无法自动化（如真实支付）：明确列为人工验收项，不假装已覆盖。
