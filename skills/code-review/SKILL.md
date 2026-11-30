---
name: code-review
description: "Independently review a change for correctness, security, tests, scope and architecture fit, then write a structured verdict. Use after implementation, before merge, by a reviewer that is not the author."
license: MIT
compatibility: "DSH; read-only review plus artifacts/review.json"
metadata:
  version: "1.0.0"
  rules: "REV-001, REV-003, QUA-003, QUA-005, QUA-006, SEC-007, SEC-010, SEC-011, SEC-013"
---

# Code Review

## 适用场景

- 实现完成、准备合并之前。
- 需要独立审查者（Reviewer Agent 或人）判断是否接受变更。
- 高风险变更需要第二双眼睛。

## 执行条件

- 你不是本次变更的作者；如是，必须拒绝并转交。
- 可读取 `plan.md`、变更 diff、测试、`docs/standards/rules.yaml`。
- 本技能不修改业务代码。

## 操作步骤

1. **确认范围**：`git diff --stat` 与 `git diff`；核对是否符合 `plan.md`。
2. **读意图**：先读变更说明与验收标准，再看代码，避免只挑风格。
3. **正确性**：边界条件、空值、并发、错误路径、幂等、资源释放。
4. **安全性**：按规则逐项核对（认证、授权、注入、密钥、日志、错误、TLS、依赖）。
5. **测试**：是否覆盖新增行为与拒绝路径；测试是否真的断言行为，而不是复述实现。
6. **范围与架构**：是否夹带无关重构、是否破坏分层与依赖方向。
7. **输出结论**：写 `artifacts/review.json`；阻塞项必须给出可操作修复建议。
8. **停止**：不直接改代码；由作者修复后重新审查。

## review.json 格式

```json
{
  "reviewer": "reviewer-agent",
  "author": "developer-agent",
  "commit": "<git rev-parse HEAD>",
  "verdict": "approve | request-changes",
  "blocking": [
    {"file": "app/db.py", "line": 42, "rule": "SEC-010", "issue": "...", "fix": "..."}
  ],
  "non_blocking": [],
  "tests_checked": ["tests/test_auth.py"],
  "unverified": ["未运行集成测试（缺少数据库）"]
}
```

## 检查项目

- [ ] 变更范围与方案一致，无夹带
- [ ] 错误路径与拒绝路径有处理
- [ ] 授权在服务端强制
- [ ] SQL/命令/HTML 无注入模式
- [ ] 无硬编码秘密；日志无敏感信息
- [ ] 外部调用有超时与失败处理
- [ ] 测试断言行为，覆盖负向用例
- [ ] 无擅自降低安全配置
- [ ] 回滚方式可行

## 需要读取的规范资料

- `docs/standards/rules.yaml`（按变更涉及的域选择规则）
- `AGENTS.md`（项目约束与高风险路径）
- `plan.md`、变更 diff、测试

## 工具调用要求

- 只读：`read`、`grep`、`git diff`、`git log`。
- 可写：`artifacts/review.json`。
- 可运行只读验证命令（测试、grep）；不得修改代码或配置。

## 验收标准

- `review.json` 的 `reviewer != author`。
- 每个阻塞项有文件、行、规则、问题、修复建议。
- verdict 与阻塞项一致：有阻塞项不得 approve。
- 明确列出未验证内容。

## 失败处理

- 无法确认作者身份：拒绝审查。
- 变更过大无法有效审查：要求拆分。
- 测试缺失或不可运行：request-changes，不靠推测放行。
- 发现严重安全问题：request-changes，并通知人工。
