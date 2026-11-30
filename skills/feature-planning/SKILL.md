---
name: feature-planning
description: "Plan a feature or fix before changing code: scope, non-goals, acceptance criteria, risks, touched files, interfaces, rollback and approval needs. Use when a task adds or changes behavior, touches auth, authorization, secrets, database, migrations, payments, or production config."
license: MIT
compatibility: "DSH; read-only investigation plus writing plan.md"
metadata:
  version: "1.0.0"
  rules: "REV-002, QUA-005, QUA-006, AIA-003"
---

# Feature Planning

## 适用场景

- 新功能、行为变更、缺陷修复需要改代码之前。
- 涉及认证、授权、密钥、数据库、迁移、支付、第三方 API、生产配置。
- 需求含糊、范围可能扩大、或需要人工批准时。

## 执行条件

- 已阅读项目 `AGENTS.md` 与 `docs/standards/rules.yaml`。
- 已确认当前分支与工作区状态（`git status`），不在他人未提交改动上规划。
- 高风险任务：先规划，未获批准不得进入实现。

## 操作步骤

1. **只读调查**：读入口文件、相关模块、测试、配置；用 `grep` 找相似实现与调用点。
2. **明确需求**：把用户目标改写成可验证的验收标准（Given/When/Then 或清单）。
3. **划定范围**：列出非目标（本次不做的事），避免范围蔓延。
4. **列涉及面**：文件、接口、数据库字段、配置项、依赖变更。
5. **风险分析**：认证/授权/密钥/数据删除/迁移/兼容性/回滚。
6. **识别高风险分类**：对照 `docs/standards/rules.yaml` 的 7 大高风险类别（`risk_paths.categories`）与 `automation/risk_classifier.py`。
7. **写方案**：在项目根生成 `plan.md`，包含下方模板全部字段，且**精确列出每个拟修改的文件路径**（禁用通配符）。
8. **请求真实人工批准（严禁 AI 自批）**：若涉及高风险，向人工展示风险摘要与精确文件清单，并给出人工终端命令提示：
   `python automation/approve.py grant --plan plan.md --files <file1> <file2> --ops modify_code`
   **AI 严禁创建、修改或伪造 `artifacts/approval.json`**。
9. **停止**：本技能不修改业务代码；高风险任务在获得真实人工签名授权或宿主原生单次确认前，必须停下等待。

## 方案模板（plan.md）

```markdown
# Plan: <title>
## 目标
## 非目标
## 验收标准
- [ ] ...
## 涉及文件与接口
## 数据与迁移
## 安全与权限影响
## 风险与缓解
## 回滚方式
## 验证计划（命令）
## 需要人工批准的事项
```

## 需要读取的规范资料

- `AGENTS.md`（项目约束与高风险路径）
- `docs/standards/rules.yaml`（REV-002、QUA-005、QUA-006、AIA-003 及项目适用规则）
- `docs/standards/DEPLOYMENT.json`（部署版本与规则集）
- 相关历史变更：`git log --oneline -20 -- <path>`

## 检查项目

- [ ] 验收标准可测试，不是“能运行”
- [ ] 非目标明确
- [ ] 高风险路径已识别
- [ ] 回滚方式可执行
- [ ] 未把“重构整个模块”混入本次范围
- [ ] 需要人工批准的事项已列出

## 工具调用要求

- 只读工具：`read`、`grep`、`glob`；可运行 `git status`、`git log`、`git diff`、`python automation/approve.py status`。
- 写文件**仅限 `plan.md`**；**严禁写入或修改 `artifacts/approval.json`、`docs/standards/approvers.allowed_signers` 或调用 `approve.py grant`**。
- 不得编辑业务代码、不得安装依赖、不得执行迁移。

## 验收标准

- `plan.md` 九个部分齐全，验收标准可执行。
- 高风险任务存在人工批准记录；否则明确标记“未批准，不得实现”。
- 涉及文件列表与实际代码结构一致（抽查入口与调用点）。

## 失败处理

- 需求不清：列出具体问题，停止并询问，不猜测实现。
- 范围过大：拆成多个方案，先做最小可交付。
- 发现既有严重漏洞：记录在风险区，单独报告，不顺手扩大修复范围。
- 无法获得批准：保持只读，输出方案与待批准项。
