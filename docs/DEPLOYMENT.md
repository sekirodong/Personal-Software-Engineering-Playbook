# 部署手册（DEPLOYMENT）

本手册说明如何把 Personal Software Engineering Playbook 部署到 DSH 与具体项目。

## 1. 前置条件

| 依赖 | 要求 | 检查命令 |
|---|---|---|
| DSH | NEXT 2.0.22-next 或兼容版本 | 查看 `~/.dsh/logs/desktop-next.log` 的 `run.start` |
| Python | 3.11+（本项目使用 DSH 自带 3.12） | `python --version` |
| Git | 2.30+ | `git --version` |
| 工具 | gitleaks 8.30.1、ruff 0.17.6、pytest 9.2.0、PyYAML 6.0.4 | 见第 2 节 |

## 2. 安装门禁工具（一次性，项目内）

```powershell
$py = "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe"
& $py tools\install_gate_tools.py
```

结果：

- `tools/bin/gitleaks.exe`（8.30.1）
- `tools/bin/ruff.exe`（0.17.6）
- `tools/_vendor/`：pytest 9.2.0、pluggy、iniconfig、packaging、pygments、PyYAML 6.0.4

工具只安装在本项目内，不修改系统 Python，不写 PATH。

验证：

```powershell
tools\bin\gitleaks.exe version
tools\bin\ruff.exe --version
```

## 3. 部署全局 Agent 指令

DSH 的用户级指令文件是 `$DSH_HOME/AGENTS.md`（默认 `C:\Users\<user>\.dsh\AGENTS.md`）。

```powershell
Copy-Item agent-rules\AGENTS.global.md "$env:USERPROFILE\.dsh\AGENTS.md"
```

本机已于 2026-11-25 安装到 `C:\Users\10794\.dsh\AGENTS.md`（3,079 字节），并已在后续会话中由 DSH 自动注入（系统提示层可见）。安装前如已存在，请先备份再合并。

注意：

- 这是用户级文件，会影响所有项目；本项目不自动覆盖已有内容。
- 全局文件应保持精简（默认预算 65,536 字节）。
- 可选：同时放到 `~/.agents/AGENTS.md`（DSH 也会读取），但不要重复同一份内容以免浪费预算。

## 4. 初始化新项目

```powershell
.\deploy\init_project.ps1 -Target D:\work\my-app -Name MyApp -Profile web
```

参数：

| 参数 | 说明 |
|---|---|
| `-Target` | 目标目录（不存在会创建） |
| `-Name` | 项目名，用于 AGENTS.md |
| `-Profile` | `web` / `ai-app` / `cli` / `lib`（决定规则子集与 AGENTS.md 模板） |
| `-Force` | 刷新部署文件（不覆盖已有应用代码） |
| `-NoGit` | 不执行 `git init` / hooks 配置 |

生成内容：

```
AGENTS.md                     项目约束（仅在缺失时写入）
docs/standards/rules.yaml     筛选后的规则（保留标准来源）
docs/standards/DEPLOYMENT.json 部署版本戳
.dsh/skills/                  8 个技能（主）
.agents/skills/               8 个技能（兼容镜像）
automation/                   gate.py / dep_scan.py / policy.py / risk_classifier.py / approval.py / approve.py / pre_tool_hook.py
.githooks/pre-commit          提交门禁
.githooks/pre-push            推送门禁（要求审查产物 + 加密审批核验）
.githooks/gate.env            本机工具路径（gitignore）
pyproject.toml / .gitignore / .gitleaks.toml / .env.example
tests/test_smoke.py           测试骨架（仅在缺失时创建）
```

初始化脚本不会删除或覆盖已有应用代码；`AGENTS.md` 默认只在缺失时生成。

## 5. 配置 Git Hook

`init_project.ps1` 已执行：

```powershell
git init
git config core.hooksPath .githooks
```

验证：

```powershell
git config --get core.hooksPath     # .githooks
```

Windows 注意：Git for Windows 用 `sh` 执行 hook。某些受限环境（如 DSH 的 workspace-write 沙箱）会阻止 `sh` 创建管道，导致 hook 无法执行；此时需要在正常终端或完整权限下提交。这不是 hook 逻辑错误。

## 5.5 启用执行前人工审批拦截（通用）

1. **初始化人工离线签名密钥（每台电脑一次，在个人终端执行）**：
   ```powershell
   python automation/approve.py init-key --approver "human:your-name" --project <project>
   ```
   将生成的 `docs/standards/approvers.allowed_signers` 提交到 Git（私钥保留在 `%USERPROFILE%\.playbook-auth\approver_ed25519`，不入库）。
2. **DSH 用户（原生弹窗拦截）**：将仓库内的 `dsh-approval-guard/` 链接到用户级 `~/.dsh/profiles/desktop/package.json`（不修改 DSH 安装目录）并在 `cordis.patch.yml` 插入 `playbook-approval-guard` 行。
3. **Claude Code / Codex / 其他支持 `PreToolUse` Hook 的 Agent**：在客户端 hook 配置中调用 `python automation/pre_tool_hook.py --on-missing-grant ask`（完整配置见 [APPROVAL-GUIDE.md](APPROVAL-GUIDE.md)）。

## 6. GitHub Actions

把 `automation/github-quality.yml` 复制为项目 `.github/workflows/quality.yml`。
CI 使用同一 `gate.py`，并安装固定版本 gitleaks。

未在本地验证 CI（无法访问 GitHub Runner）；本地已验证同一命令。

## 7. 升级部署

1. 更新 playbook 的 `rules/`、`skills/`、`automation/`。
2. 在目标项目重新运行：
   ```powershell
   .\deploy\init_project.ps1 -Target <project> -Profile web -Force
   ```
3. 检查 `docs/standards/DEPLOYMENT.json` 的版本戳。
4. 运行 `python automation\gate.py --all` 与 `python automation\validate_playbook.py`（在 playbook 仓库）。

## 8. 卸载 / 回滚

- 项目级：删除 `.dsh/`、`.agents/`、`automation/`、`.githooks/`、`docs/standards/`，并 `git config --unset core.hooksPath`。
- 全局：恢复备份的 `~/.dsh/AGENTS.md`。
- 不删除业务代码，不修改 Git 历史。

## 9. 部署检查单

- [ ] `gitleaks` / `ruff` 可执行
- [ ] `.githooks/gate.env` 指向正确工具路径
- [ ] `core.hooksPath` 已设置
- [ ] `python automation\gate.py --all` 通过（或仅剩已登记的人工项）
- [ ] `AGENTS.md` 含项目高风险路径
- [ ] `.dsh/skills` 含 8 个技能
- [ ] `.env.example` 只有占位值，`.env` 未跟踪
