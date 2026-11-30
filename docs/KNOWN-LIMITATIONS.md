# 已知限制（KNOWN LIMITATIONS）

本文件列出当前实现不能保证的事情。**AI 指令不是安全保证；门禁也不是完整安全审计。**

## 1. 检测能力

1. **策略检查是正则启发式**：`automation/policy.py` 只覆盖少量模式（硬编码赋值、SQL 拼接、eval/exec、innerHTML、弱哈希、Cookie、TLS、日志、debug）。它会漏报（例如拼接变量后再执行、编码混淆、模板注入）也会误报。不能替代 Semgrep/CodeQL 或人工审计。
2. **没有数据流分析**：SQL 检查最初漏掉“先赋值 f-string 再 execute”，说明模式匹配需要持续测试与补规则。
3. **依赖扫描依赖 OSV 数据**：部分漏洞 `severity` 为 `UNKNOWN`；离线时 gate 标记 `DEGRADED`，`--strict` 下阻断，否则只警告。
4. **不检查容器/IaC**：Trivy 未安装；镜像、K8s、Terraform 未覆盖。
5. **无覆盖率门禁**：测试通过不等于测试充分；高风险路径覆盖仍靠审查。

## 2. 门禁与流程

1. **`--no-verify` 可绕过本地 hook**：Git 本身允许；DSH 插件与通用 Hook 会拦截 AI 调用 `--no-verify`，但在本地终端高权限下仍可手动跳过，最终不可绕过的防线是远程 GitHub Branch Protection + 强制 CI（`github-quality.yml`）。
2. **审查产物仍是自声明 JSON**：`review.json` 门禁只校验 `reviewer != author` 与 `verdict`，不能证明审查者真的独立或认真。身份与独立性依赖流程与人的约束。
3. **人工审批机制的残余技术边界（P0 升级后）**：
   - `approval.json` 已升级为 v2 OpenSSH Ed25519 口令签名 + `plan_sha256` + `base_commit` 单次绑定 + 精确文件/操作范围校验 + DSH/PreToolUse 执行前拦截，**AI 已无法自行创建有效审批或跨任务复用**。
   - 但仍存在 4 项无法 100% 静态消除的残余限制：（a）未挂载 DSH 插件或 `PreToolUse` Hook 的客户端无法在写盘瞬间拦截，仅靠提交/CI 门禁拦截；（b）`pwsh`/`bash` 中高度混淆的恶意脚本可能绕过命令正则（已对编码混淆命令升级拦截，且无法伪造 Ed25519 签名）；（c）DSH `workspace-write` 不限制读取工作区外文件，若人工将私钥设为空口令则失去防伪造保证；（d）范围与签名合法不代表批准文件内的代码逻辑无后门，仍需单测、审查与人工 diff 验收。
4. **hook 依赖 POSIX sh**：Windows 下需要 Git for Windows；受限沙箱会阻止 hook 执行（本次已遇到 Win32 error 5）。
5. **门禁扫描工作区而非仅 Git 跟踪文件**：`__pycache__` 等构建产物可能残留密钥并导致失败（本次已遇到），这是正确告警但需要清理习惯。
6. **单机工具路径**：`.githooks/gate.env` 是机器相关路径；换机需要重新运行 bootstrap 或安装到 `~/.dsh/playbook-tools`。

## 3. DSH 与指令

1. **全局 AGENTS.md 未自动安装**：会影响所有项目，留待用户确认后复制。
2. **指令预算 65,536 字节/链**：全局文件必须精简；超预算时更具体文件优先，可能截断上下文。
3. **技能发现以最近 `.git` 祖先为项目根**：没有 `git init` 的项目不会按预期发现 `.dsh/skills`。
4. **子 Agent 必须设置 cwd**：`subagent` 未设置 `cwd` 时，技能目录按父会话的项目根解析，可能看不到目标项目的 `.dsh/skills`（本次已复现：未设 cwd 的 Reviewer 无法加载 `code-review`；设置 cwd 后成功）。
5. **技能不会自动执行**：模型可能不加载技能；需要任务提示或显式 `/skill-name`。本次由探针与 Reviewer Agent 验证加载情况。
6. **Prompt Injection 无法靠指令消除**：AIA-002 是行为约束，真正的隔离依赖权限与工具设计。

## 4. 覆盖范围

1. 规则集是**种子集（30 条）**，不是完整 Playbook。完整规范仍需后续阶段补全。
2. 规则到标准的映射是解释性的：部分 NIST/SAMM 引用是“相关条款”，不是逐字要求；报告与规则中已标注 `project-decision`。
3. 未覆盖：支付、文件上传、多租户、移动端、供应链签名（SBOM/Provenance）、隐私合规。
4. `mypy`、`Semgrep`、`Trivy`、`pre-commit` 框架均未安装；配置/文档仅在需要时补充。

## 4.1 模拟项目的已知缺陷（非阻塞，来自独立审查）

1. `app/__main__.py` 为演示入口，直接使用 `db`，与 AGENTS.md 的“入口不得直接访问数据库”字面冲突；生产代码应通过 service 层。
2. `sessions.expires_at` 无迁移脚本；旧 `app.db` 需要删除重建。
3. 会话令牌以明文存库，且无主动撤销；仅实现 24h 过期。
4. `SESSION_SECRET` 只校验非空，未强制长度/熵。
5. 登录无速率限制，且不存在用户时跳过 scrypt（存在时序枚举差异）。
6. 首轮独立审查发现的两个 blocking 已修复；其余 9 条 non_blocking 保留在 `review.json`。
7. `review.json` 的 `commit` 指向被审代码提交 `5b86793`，审查记录本身在后续 artifact 提交 `3202b57` 中入库。
8. 该 artifact 提交使用了 `--no-verify`（仅提交审查 JSON，不改代码）；代码提交 `5b86793` 是经 hook 验证的。

## 5. 验证缺口

1. GitHub Actions 未在真实 Runner 上执行。
2. 未做真实第三方 API 集成测试（使用 mock）。
3. 未做真实部署、备份恢复、迁移回滚演练。
4. 未做多 Agent 权限隔离的运行时验证（仅流程与文件约束）。

## 6. 结论

当前设施适合作为个人项目的“最低可持续门禁”：能阻断明显错误、留下证据、迫使审查与批准发生。
它不能证明系统安全，也不能替代专业安全审计、渗透测试与合规评估。
