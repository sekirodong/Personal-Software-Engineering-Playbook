# 工程开发工作流（WORKFLOW）

本文件定义从需求到验收的阶段、责任与门禁。规则来源见 `docs/standards/rules.yaml`，技能见 `.dsh/skills/`。

## 1. 流程图

```
需求分析 → 方案与风险识别 → 执行前人工审批 → 代码实现 → 自动化测试 → 独立代码审查 → 安全检查 → 人工验收
   │             │                │             │           │             │             │           │
 plan.md   7类风险分类      签名/原生确认    限范围diff    gate          review.json   audit      accept
```

## 2. 阶段与责任

| 阶段 | 执行者 | 输入 | 产出 | 通过条件 |
|---|---|---|---|---|
| 需求分析 | Planner Agent | 用户目标、现状 | `plan.md` | 范围/非目标/验收标准/精确文件清单/风险齐全 |
| 风险识别 | 统一分类器 + Agent | `plan.md`、7 类高风险清单 | 高风险待批清单 | 覆盖密钥、认证权限、支付、迁移、批量数据、部署、系统安全 |
| 执行前人工审批 | **仅限人类** | 方案、风险、精确文件范围 | 加密签名 `artifacts/approval.json` 或宿主原生单次确认 | Ed25519 验签通过、未过期、绑定 `plan_sha256` 与 `base_commit`；AI 严禁写入 |
| 代码实现 | Developer Agent | 批准的方案与范围 | 代码 + 测试 | 严格在批准文件与操作范围内；超范围立即停下重批 |
| 自动化测试 | 自动化 | 代码 | pytest 输出 | 全部通过；失败有原因 |
| 独立审查 | Reviewer Agent / 人 | diff、测试、规则 | `artifacts/review.json` | reviewer ≠ author；无 blocking |
| 安全检查 | 自动化 + Reviewer | 代码、依赖、配置 | gate 安全项 + 审计记录 | 密钥/注入/授权/依赖/审批验签无阻塞 |
| 人工验收 | 人 | 全部产物 | 接受/拒绝 | 人确认风险、审计记录（`approval-audit.jsonl`）与遗留项 |

## 3. 硬性规则

1. **开发者不得自审**：`reviewer == author` 时 review 无效。
2. **不得自行宣布通过**：只有 `gate` 产物 + `review.json` + 通过密码学验签的 `approval.json` 存在时才算通过。
3. **高风险必须执行前审批**：7 大高风险类别在获得真实人工授权前不得改代码或执行破坏性命令；AI 严禁创建、修改或伪造 `artifacts/approval.json`（详细用法见 [APPROVAL-GUIDE.md](APPROVAL-GUIDE.md)）。
4. **严格范围与一次性约束**：修改文件或操作超出已批准清单、`plan.md` 内容变动、授权过期或提交后 `HEAD` 前移，旧授权立即作废，必须重新审批。
5. **一次一个功能**：禁止夹带无关重构、全仓库格式化、依赖升级。
6. **失败必须处理**：`FAIL` 修复或记录豁免；`DEGRADED` 不得当作通过。
7. **不得绕过门禁**：`--no-verify`、改 hook、改 CI、改 `approvers.allowed_signers` 以绕过检查均视为违规并被硬拒绝。

## 4. 何时必须停下问人

- 需求含糊或验收标准无法验证。
- 变更触及高风险路径且没有批准。
- 发现既有漏洞但超出当前任务范围。
- 依赖升级/新增无法评估风险。
- 安全扫描出现 HIGH/CRITICAL 且无法修复。
- 需要生产操作、删除数据、改权限、支付相关修改。

## 5. 产物与证据

| 产物 | 产生者 | 用途 |
|---|---|---|
| `plan.md` | Planner | 范围、验收、风险、回滚 |
| `artifacts/approval.json` | 人 | 高风险批准 |
| `artifacts/gate-*.json` | 自动化 | 每次门禁的完整结果 |
| `artifacts/review.json` | Reviewer | 独立审查结论 |
| `artifacts/security-audit.md` | 安全审计技能 | 安全发现 |
| `artifacts/release-check.md` | 发布检查技能 | 发布阻断清单 |

## 6. 失败处理

- 门禁失败：按规则 ID 与文件:行修复；不通过不得提交/合并。
- 审查 request-changes：修复后重新审查，不能只回复“已修复”。
- 审批缺失：停止实现，补齐方案与批准。
- 工具缺失/断网：标记 degraded；发布前必须补齐（`--strict`）。
- 事件：走 `incident-response`，先止血、保全证据，再清理。

## 7. 与 DSH 的配合

- 全局 `~/.dsh/AGENTS.md`：跨项目原则与边界。
- 项目 `AGENTS.md`：技术栈、目录、接口、高风险路径。
- `.dsh/skills/`：按任务加载的操作流程（需会话 cwd 指向项目）。
- `automation/gate.py`：确定性检查与阻断。
- Git hooks / CI：在提交与合并处执行同一门禁。

四者职责不同，不能互相替代：指令提高默认行为，技能提供流程，门禁提供阻断，人承担最终决定。
