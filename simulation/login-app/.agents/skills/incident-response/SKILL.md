---
name: incident-response
description: "Handle a suspected security incident: contain, preserve evidence, assess scope, eradicate and recover, then write a timeline and follow-ups. Use for leaked secrets, unauthorized access, data exposure or compromised dependencies."
license: MIT
compatibility: "DSH; read-only investigation, human-approved containment"
metadata:
  version: "1.0.0"
  rules: "SEC-004, AIA-003, AIA-004"
---

# Incident Response

## 适用场景

- 怀疑密钥/令牌泄露、仓库被未授权访问。
- 发现异常登录、数据外泄、依赖被投毒。
- 门禁或监控报告严重安全事件。

## 执行条件

- 有人类负责人知情；严重事件不得由 Agent 独自处置。
- 先保全证据，再做清理。
- 不执行破坏性操作（删除日志、重写历史、强制推送）。

## 操作步骤

1. **确认与分级**：事件类型、影响系统、是否仍在持续。
2. **止血（需人工批准执行）**：
   - 撤销泄露的密钥/令牌，必要时禁用集成。
   - 阻断异常访问（禁用账号、撤销会话）。
   - 保留证据副本后再清理。
3. **保全证据**：日志、提交记录、访问记录、告警；记录时间线（UTC）。
4. **评估范围**：哪些凭据、数据、系统受影响；是否横向移动。
5. **根除**：修复入口（代码、配置、权限），轮换所有可能受影响的秘密。
6. **恢复**：验证修复、监控异常、逐步恢复服务。
7. **复盘**：时间线、根因、影响、处置、改进项与责任人。
8. **输出**：`artifacts/incident-<date>.md` + 后续任务清单。

## 检查项目

- [ ] 泄露的密钥是否已撤销（不是仅删除文件）
- [ ] 是否轮换所有同源凭据
- [ ] 是否检查提交历史与构建日志
- [ ] 是否确认攻击者访问范围
- [ ] 是否保留证据副本
- [ ] 是否通知受影响方（按适用要求）

## 需要读取的规范资料

- `docs/standards/rules.yaml`：SEC-004、AIA-003、AIA-004
- `AGENTS.md`：项目联系人、密钥清单位置、高风险操作
- 日志与审计记录、Git 历史

## 工具调用要求

- 只读调查：`grep`、`git log`、日志读取。
- 可准备命令与脚本，但撤销密钥、禁用账号、生产操作必须人工执行或明确批准。
- 不把密钥值写入报告；只写标识与轮换状态。

## 验收标准

- 时间线完整（发现、止血、根除、恢复）。
- 泄露凭据已撤销并轮换，有验证记录。
- 根因与改进项明确，不只写“已处理”。
- 未执行未经批准的生产操作。

## 失败处理

- 无法确认影响范围：按最坏情况处理，扩大轮换范围。
- 人类负责人不可达：停止破坏性操作，保全证据并升级。
- 事件仍在持续：优先止血，详细分析后置。
- 发现法律/合规影响：提示需要专业与合规介入，不自行判断。
