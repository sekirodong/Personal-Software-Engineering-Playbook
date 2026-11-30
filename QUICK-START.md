# QUICK START（一页上手）

目标：在新项目里用起来。细节看 [USER-GUIDE.md](USER-GUIDE.md)；原理和限制看 [TECHNICAL-REFERENCE.md](TECHNICAL-REFERENCE.md)。

## 0. 前提与变量

需要：Windows + PowerShell、Git、Python 3.11+。
下面的路径按本机写，换机器时替换。

```powershell
$playbook = "D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook"
$py = "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe"
```

## 1. 一次性安装

```powershell
# 把检查工具装到项目内，不改系统 Python
& $py "$playbook\tools\install_gate_tools.py"

# 设置用户环境变量，让手动运行门禁也能找到工具
[Environment]::SetEnvironmentVariable("PLAYBOOK_TOOLS", "$playbook\tools\bin", "User")
[Environment]::SetEnvironmentVariable("PLAYBOOK_VENDOR", "$playbook\tools\_vendor", "User")
```

**关掉 PowerShell，重新打开**，重新设置上面的 `$playbook`、`$py`，再检查：

```powershell
echo $env:PLAYBOOK_TOOLS
# 应输出 ...\tools\bin
```

全局手册（已装过可跳过）：

```powershell
Test-Path "$env:USERPROFILE\.dsh\AGENTS.md"
# True 就行；False 时执行：
# Copy-Item "$playbook\agent-rules\AGENTS.global.md" "$env:USERPROFILE\.dsh\AGENTS.md"
```

## 2. 新建项目

```powershell
& $py "$playbook\deploy\bootstrap.py" --target "D:\work\my-app" --name "My App" --profile web
cd D:\work\my-app
```

预期输出包含：`"rules": 30`、`"skills": 8`、`"git_hooks": true`。

首次用 Git 的话，设置本项目身份：

```powershell
git config user.name "你的名字"
git config user.email "you@example.com"
```

## 3. 在 DSH 中打开项目

把 DSH 工作目录切到 `D:\work\my-app`。这样它会读项目 `AGENTS.md`，也能找到 `.dsh/skills`。

## 4. 开发前（高风险必须做）

涉及认证、权限、密钥、支付、数据库迁移、数据删除、生产配置时，先对 DSH 说：

> 先不要改代码。用 feature-planning 技能写 plan.md：目标、非目标、验收标准、风险、涉及文件、回滚方式。

你亲自看完方案，再写批准记录 `artifacts/approval.json`：

```json
{
  "approved_by": "human:你的名字",
  "timestamp": "2026-11-26T23:30:00+08:00",
  "scope": ["login feature"],
  "decision": "approved"
}
```

> ⚠️ Agent 也能创建/修改这个文件；门禁只检查字段，**文件存在不等于你批准过**。
> ⚠️ 系统**不会**在 AI 改代码前自动暂停；门禁到提交时才检查。必须由你要求它先停。

## 5. 开发后：跑门禁

```powershell
python automation\gate.py --all
```

如果 `python` 找不到：`& $py automation\gate.py --all`。

新项目预期：

```
gate: PASS
  [PASS] secrets.gitleaks: 未发现密钥
  [PASS] policy: 策略模式扫描无命中
  [PASS] lint.ruff: ruff 通过
  [PASS] tests.pytest: 测试通过
  [SKIP] deps.osv: 没有 requirements.txt，跳过依赖扫描
  [WARN] diff.scope: ... 建议拆分（不阻断）
```

| 状态 | 含义 | 是否拦 |
|---|---|---|
| PASS | 通过 | 否 |
| WARN | 建议，不阻断 | 否 |
| FAIL | 阻断问题 | 是 |
| SKIP | 不适用 | 否 |
| DEGRADED | 检查没真正执行 | 不能算通过 |

## 6. 合并前：独立审查

新开一个 DSH 会话（**工作目录设为项目**），说：

> 你不是作者。用 code-review 技能审查当前 git HEAD，写 artifacts/review.json；有问题就 request-changes。

最小 `artifacts/review.json`：

```json
{
  "reviewer": "reviewer-01",
  "author": "developer-01",
  "commit": "<git rev-parse HEAD>",
  "verdict": "approve",
  "blocking": [],
  "non_blocking": [],
  "tests_checked": ["tests/test_auth.py"],
  "unverified": []
}
```

> `reviewer` 不能等于 `author`；有 `blocking` 不能写 `approve`。这个文件也是自述，不能证明审查者认真。

## 7. 提交 / 推送

```powershell
git add -A
git commit -m "feat: add email login"
```

Hook 会自动跑门禁；失败则提交不产生。
如果看到 `sh.exe ... couldn't create signal pipe`，说明在 DSH 受限沙箱里，换**普通 PowerShell** 提交。

有远程仓库时：

```powershell
git push
```

`pre-push` 会跑全量门禁，并要求 `review.json` 有效。

## 8. 三句硬提醒

1. **AGENTS.md / Skills 是提醒；Git Hook 和 gate 才是执行。**
2. **审批文件不等于真人批准；审批也不会自动让 AI 停下。**
3. **扫描不等于安全审计。** 它只覆盖已知模式，不能发现所有安全问题。

尚未在真实环境验证：GitHub Actions、真实第三方 API、部署与迁移回滚、mypy/Semgrep/Trivy、覆盖率、多 Agent 隔离、审批身份验证。

## 9. 卡住时

| 现象 | 先做什么 |
|---|---|
| `[FAIL] secrets.gitleaks` | 改环境变量；撤销并轮换密钥 |
| `[FAIL] tests.pytest` | 单独跑失败文件：`python -m pytest tests\test_xxx.py -q` |
| `[DEGRADED]` | 检查工具、环境变量、网络；不要当通过 |
| 提交没触发 Hook | `git config --get core.hooksPath` 应为 `.githooks`；或换普通 PowerShell |
| 找不到技能 | 确认 DSH 工作目录是项目根；子 Agent 要设 `cwd` |

更多处理：[USER-GUIDE.md](USER-GUIDE.md)、[TECHNICAL-REFERENCE.md](TECHNICAL-REFERENCE.md)、[docs/KNOWN-LIMITATIONS.md](docs/KNOWN-LIMITATIONS.md)。
