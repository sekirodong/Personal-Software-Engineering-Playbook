# `dsh-approval-guard`

DSH（DeepSeek Harness）原生执行前高风险审批拦截插件。

## 工作原理

- 通过 `@deepseek-ai/dsh-tools` 原生扩展点（`ctx.tools.guard` + `ctx.on('tools/pre-execute')` + `ctx.on('tools/result')`）在工具真正修改磁盘或执行命令**之前**完成策略判断。
- **不修改 DSH 安装目录**，仅挂载在用户级配置 `~/.dsh/profiles/desktop/cordis.patch.yml`。
- 实际风险分类与 Ed25519 验签直接复用项目的 `automation/approval.py` 与 `automation/risk_classifier.py`，保证“执行前拦截”与“提交/CI 门禁”永远一致。

## 行为规则

| 场景 | 动作 |
|---|---|
| 普通低风险文件（`app/utils.py`、`tests/**`、`plan.md`、`README.md`）或只读命令 | 直接放行（`allow`），零打扰 |
| AI 试图写/删 `artifacts/approval.json`、`approvers.allowed_signers`、`~/.playbook-auth` 或运行 `--no-verify` / `approve.py grant` | **硬拒绝（`deny`）** |
| 命中 7 类高风险文件，但缺少 `plan.md` 或 `approval.json` 签名伪造/被篡改 | **硬拒绝（`deny`）** |
| 命中 7 类高风险文件，且存在有效的人工 Ed25519 签名授权（未过期、方案哈希一致、精确覆盖范围、未跨提交复用） | 放行并记录审计流水 `artifacts/approval-audit.jsonl` |
| 命中 7 类高风险文件/命令，已有 `plan.md` 但无对应范围授权（或超范围/已过期） | 默认弹出 **DSH 原生单次人工确认卡片（`ask`）**；人工点“允许”仅放行这一次，点“拒绝”或处于 `never`/无 UI 环境则 fail-closed 拒绝 |

## 自测

```powershell
node test/guard.test.mjs
```
