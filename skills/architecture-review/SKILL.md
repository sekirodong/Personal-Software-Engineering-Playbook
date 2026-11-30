---
name: architecture-review
description: "Review a codebase or a proposed change for architecture quality: module boundaries, dependency direction, data flow, trust boundaries, failure modes and migration risk. Use when adding modules, changing interfaces, introducing dependencies, or when asked whether the internal architecture is reasonable."
license: MIT
compatibility: "DSH; read-only review plus a report file"
metadata:
  version: "1.0.0"
  rules: "SEC-007, SEC-015, DEP-002, QUA-005"
---

# Architecture Review

## 适用场景

- 新项目或新模块的架构评估。
- 接口、数据流、依赖方向发生变化。
- 引入第三方服务/框架/数据库。
- 怀疑“能跑但结构不合理”。

## 执行条件

- 可读取项目根、`AGENTS.md`、`docs/standards/rules.yaml`。
- 有明确的审查范围（全仓库或指定模块）。
- 不修改业务代码。

## 操作步骤

1. **建立结构图**：列出目录、入口、模块职责、依赖方向。
2. **追踪数据流**：请求 → 认证 → 授权 → 业务 → 数据访问 → 外部服务 → 响应。
3. **标出信任边界**：浏览器/服务端、服务/数据库、服务/第三方 API、Agent/仓库。
4. **检查分层**：路由是否含业务逻辑、数据访问是否越层、是否存在循环依赖。
5. **检查横切关注点**：认证、授权、日志、错误处理、配置、密钥是否集中管理。
6. **检查失败模式**：第三方超时、数据库不可用、部分失败、重试与幂等。
7. **检查演进风险**：迁移路径、兼容性、可测试性、可观测性。
8. **输出报告**：`artifacts/architecture-review.md`，每个发现带 `file:line`、严重度、建议。

## 检查项目

- [ ] 模块职责单一，边界清晰
- [ ] 依赖方向稳定，无循环依赖
- [ ] 认证与授权在服务端可信层
- [ ] 密钥不进入代码与前端
- [ ] 数据访问集中，查询参数化
- [ ] 第三方调用有超时、重试上限、熔断或降级
- [ ] 错误处理不泄露内部细节
- [ ] 配置按环境隔离
- [ ] 关键路径可测试
- [ ] 变更可回滚

## 需要读取的规范资料

- `docs/standards/rules.yaml`：SEC-007、SEC-015、DEP-002、QUA-005
- `AGENTS.md`：项目架构约束与高风险路径
- 相关代码与测试；必要时 `git log` 了解演进

## 工具调用要求

- 只读：`read`、`grep`、`glob`、`git log`、`git diff`。
- 可写：`artifacts/architecture-review.md`。
- 不得改代码、不得重构、不得安装依赖。

## 验收标准

- 覆盖结构与数据流，不是文件清单复述。
- 每个结论有证据（文件/行/调用关系）。
- 区分“事实”“风险”“建议”，不把偏好写成缺陷。
- 明确列出无法判断的部分。

## 失败处理

- 代码不足/入口不明：列出缺失信息，停止结论。
- 范围过大：先审关键路径（认证、数据、外部调用），标注未覆盖区域。
- 发现严重架构缺陷：给出最小可行修复与迁移步骤，不直接实施。
