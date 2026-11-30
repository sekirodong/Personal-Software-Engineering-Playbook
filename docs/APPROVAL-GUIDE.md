# 高风险操作人工审批使用手册（通俗中文版 · 任意 Agent 通用）

**一句话说明**：改普通代码照常丝滑推进；一旦 AI 想碰**密钥、登录权限、支付资金、删改数据库、批量删数据、生产部署、安全门禁**这 7 类高风险操作，系统会**先拦住再问你**，而且**AI 自己绝对造不出假批准文件**。

---

## 一、这套机制解决什么问题？

以前的风险：
1. AI 看到需求可能直接改 `app/auth.py`、`migrations/` 甚至 `.env`，等你提交 Git 时才发现已经改坏或执行了危险命令。
2. 以前的 `artifacts/approval.json` 只是普通文本，AI 自己写一份就能蒙混过关。
3. 旧审批留着不删，以后换个新需求、改别的文件还能一直反复用。

现在的三层防线（**不绑定某一家 AI 工具，任何 Agent 都能用**）：

| 防线 | 什么时候拦 | 做什么 | 适用 Agent |
|---|---|---|---|
| **第 1 层：执行前拦截** | AI **改文件/跑命令之前** | 命中 7 类高风险就拦截；试图改 `approval.json` 或 `--no-verify` 直接硬拒绝 | **DSH**（原生弹窗）、**Claude Code / Codex / Cursor**（`PreToolUse` Hook） |
| **第 2 层：离线口令签名** | 人工在自己终端签发 | 用你电脑里**带口令的 Ed25519 私钥**（Windows/macOS/Linux 自带 `ssh-keygen`，不用装额外软件）盖章；AI 看得到项目公钥但**绝对伪造不出章** | **所有 Agent 通用** |
| **第 3 层：门禁与 CI 终审** | `git commit` / `git push` / GitHub CI | 验签名、查过期、核对 `plan.md` 哈希、查文件范围、查是否跨提交复用，并写审计日志 | **所有 Agent 通用** |

> 通俗比喻（**非对称签名**）：项目里的 `docs/standards/approvers.allowed_signers` 相当于**验章模板（公钥）**，每个人都能看；你个人目录下的 `~/.playbook-auth/approver_ed25519` 相当于**上了密码锁的私人印章（私钥）**。AI 没有你的密码，永远盖不出能通过验章模板的真章。

---

## 二、哪些操作会触发审批？哪些不会？

### 会触发审批的 7 类高风险操作

1. **密钥与凭据**：`.env`、`.env.production`、`.pem`/`.key`、含 `secret`/`credential` 的文件。
2. **身份认证与权限**：`auth`、`login`、`session`、`oauth`、`jwt`、`rbac`/`acl`/`permission`、`security/`。
3. **支付与资金**：`payment`、`billing`、`wallet`、`ledger`、`refund`、`checkout`、`stripe` 等。
4. **数据库删除与迁移**：`migrations/`、`alembic/`、`prisma/`、`db.py`、`models.py`、`*.sql`，以及 `DROP TABLE`/`ALTER TABLE`/`TRUNCATE` 命令。
5. **批量数据修改或删除**：`purge`/`backfill`/`batch_delete` 脚本、`DELETE FROM`/`UPDATE ... SET`、`rm -rf` 等。
6. **生产部署与核心配置**：`Dockerfile`、`docker-compose*.yml`、`.github/workflows/`、`deploy/`、`k8s/`、`terraform/`、`settings.py`、`config.py`，以及 `git push --force`、`kubectl`/`terraform apply`。
7. **系统权限与门禁自身**：`.githooks/`、`automation/`、`docs/standards/rules.yaml`、`approvers.allowed_signers`、`chmod`/`icacls`。

### 不会打扰你的日常低风险操作（直接放行）

- 改普通业务工具模块（如 `app/utils.py`）
- 写或改测试文件（`tests/**`、`test_*.py`）
- 写方案 `plan.md`、改 `README.md`、普通 `docs/*.md`、`.env.example`
- 所有只读操作（读代码、搜索、`git status/diff/log`、`pytest`、`ruff check`）

---

## 三、5 分钟上手（只需初始化一次）

### 第 1 步：生成你的“私人审批印章”（每台电脑只做一次）

在你**自己的终端**（不要让 AI 替你跑）进入项目目录，运行：

```powershell
python automation/approve.py init-key --approver "human:你的名字" --project .
```

- 系统会让你输入一个**至少 6 位的私钥口令**（千万不要设空密码！）。
- 私钥存在项目外：`C:\Users\<你>\.playbook-auth\approver_ed25519`（不会进 Git）。
- 公钥会自动写入项目的 `docs/standards/approvers.allowed_signers`（**把这个公钥文件提交进 Git**）。

### 第 2 步：日常高风险任务的正确流程

```
提需求 → AI 写 plan.md 并列出拟改文件 → AI 停下等你审批
→ 你在自己终端运行 approve.py grant 盖章 → AI 在批准范围内改代码
→ 跑测试 + 独立审查 + gate 门禁 → 提交（提交后旧章自动核销，下次需重批）
```

具体操作：

1. **AI 先写方案**：让 AI 调查并写出 `plan.md`，列出精确要改的文件清单。
2. **你看完方案后，在自己终端盖章签发授权**：
   ```powershell
   python automation/approve.py grant --plan plan.md --files app/auth.py app/db.py --ops modify_code --ttl-hours 4 --notes "修复会话过期"
   ```
   - 终端会打印一份清晰确认单（风险类别、精确文件、有效期、当前 Git 提交）。
   - 输入 `YES` 并输入你的私钥口令，即可生成加密签名的 `artifacts/approval.json`。
3. **AI 在批准范围内修改代码**：
   - 改 `app/auth.py` → 放行。
   - AI 如果顺手想改没批过的 `app/payment.py` → **立刻拦截，要求重新审批**。
   - 如果后来改了 `plan.md`、或超过 4 小时、或已经完成一次 `git commit` → **旧授权自动失效，不能复用**。
4. **随时查看或撤销当前授权**：
   ```powershell
   python automation/approve.py status --project .
   python automation/approve.py revoke --project . --id <approval_id> --reason "需求变更"
   ```

---

## 四、不同 AI Agent 如何接入执行前拦截？

这套协议的核心引擎（`automation/approval.py`）完全独立于具体工具，任何 Agent 都只需 1 步接入：

### 1. DSH（DeepSeek Harness Desktop / Web）— 原生弹窗拦截
- 使用仓库内置轻量插件 `dsh-approval-guard/`（通过用户配置 `~/.dsh/profiles/desktop/cordis.patch.yml` 挂载，**不修改 DSH 安装目录**）。
- 效果：
  - AI 试图修改 `approval.json` / `approvers.allowed_signers` / `--no-verify` → **硬拒绝**。
  - AI 没写 `plan.md` 就直接改高风险代码 → **硬拒绝**。
  - 已有 `plan.md` 但未签发 `approval.json` → **自动弹出 DSH 原生“允许一次 / 拒绝”确认卡片**，点允许仅放行这一次。
  - 已用 `approve.py grant` 签发加密范围授权 → 批准范围内丝滑放行，超范围立刻拦截。

### 2. Claude Code / Codex CLI / 支持 `PreToolUse` 的 Agent
在项目的 `.claude/settings.json`（或 Codex `hooks.json`）加入 1 条 `PreToolUse` 命令钩子，指向通用适配器 `automation/pre_tool_hook.py`：

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Write|Edit|MultiEdit|Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python automation/pre_tool_hook.py --on-missing-grant ask"
          }
        ]
      }
    ]
  }
}
```

- 命中篡改、伪造签名或缺少 `plan.md` 时，适配器以退出码 `2` 硬阻断；
- 命中未授权但有 `plan.md` 的高风险操作时，返回 `permissionDecision: "ask"` 触发客户端原生确认。

### 3. 其他无原生 Hook 的 Agent（Cursor / Antigravity / 命令行脚本等）
- 项目根目录 `AGENTS.md` + `.agents/skills/` 通用指令会引导任何 Agent 先写 `plan.md` 并停下请求人工签发 `approve.py grant`；
- 无论 Agent 是否支持 Hook，**第 2 层 Ed25519 验签 + 第 3 层 Git Hook（`pre-commit` / `pre-push`）+ GitHub Actions CI** 始终强制生效，AI 永远无法靠自写 `approval.json` 蒙混过关。

---

## 五、审计记录在哪里看？

每次人工签发、撤销、执行前拦截、原生弹窗结果、门禁最终结果，都会按时间追加到：

- `artifacts/approval-audit.jsonl`（全流程结构化审计流水：谁批的、公钥指纹、批了什么、何时批、对应 `plan_sha256`、实际动了哪些文件/命令、最终门禁结论）
- `artifacts/approvals/<approval_id>.json`（历史每次已签发授权的不可变归档）
- `artifacts/last-gate.json` / `artifacts/gate-*.json`（每次门禁报告，含 `approval_verification` 详情）

---

## 六、如实说明：这套机制还不能 100% 防住什么？

1. **未挂载 Hook/插件的客户端**：如果不接入 DSH 插件或 `PreToolUse` Hook，就无法在“写盘前瞬间”拦住，只能靠 Git Hook 与 CI 在提交/合并前拦住。
2. **高度混淆的 Shell 脚本**：对 `write`/`edit` 修改文件路径是精确拦截；对 `pwsh`/`bash` 中故意编码混淆、动态拼路径的恶意命令只能启发式拦截（已对 `-EncodedCommand` / `base64` 升级拦截），但即便绕过写盘也**无法伪造 Ed25519 签名**，门禁仍会挡住。
3. **空口令私钥风险**：DSH 的 `workspace-write` 沙箱只禁止写工作区外，不禁止读工作区外；如果人工把私钥口令设成空，AI 理论上可读私钥自签。所以**务必设置非空口令**。
4. **本地 `--no-verify`**：终端里人工或高权限进程仍可用 `git commit --no-verify` 跳过本地 Hook，终极防线是远程 GitHub 仓库开启分支保护并强制要求 `quality-gate` CI 通过。
5. **代码逻辑审查不可替代**：审批保证“人批了、没超文件范围、没改方案、没过期、没复用”，但批准范围内代码本身是否有逻辑漏洞，仍需单元测试、独立代码审查和人工验收。
