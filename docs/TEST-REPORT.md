# 测试报告（TEST REPORT）

- 测试日期：2026-11-25（Asia/Shanghai）
- 测试对象：Personal Software Engineering Playbook 的 Agent 工程设施（规则、技能、门禁、模板、模拟项目）
- 结论：**最小设施可运行，关键门禁在真实 Git 提交中生效；仍有明确限制（见下与 KNOWN-LIMITATIONS）**

## 1. 环境

| 项 | 值 |
|---|---|
| DSH | NEXT 2.0.22-next（运行时 dsh 0.2.2-rc.1） |
| OS | Windows，工作区 `D:\AI\AI\dsh-blue` |
| Python | DSH 自带 3.12.14 |
| Git | Git for Windows（`D:\paopaodog\Git`） |
| gitleaks | 8.30.1（本地 `tools/bin`） |
| ruff | 0.17.6（本地 `tools/bin`） |
| pytest | 9.2.0（本地 `tools/_vendor`） |
| PyYAML | 6.0.4（本地 `tools/_vendor`） |

工具均安装在项目内，未修改系统 Python，未改 DSH 安装目录。

## 2. DSH 机制核验（只读）

| 项 | 结果 | 依据 |
|---|---|---|
| 用户级 AGENTS.md | `$DSH_HOME/AGENTS.md` → `~/.agents/AGENTS.md` | 安装包内 `dsh-agent-instructions` 文档 |
| 项目级 AGENTS.md | 项目根到 cwd 逐层，候选 `AGENTS.md`/`CLAUDE.md`，支持 `.local` 覆盖 | 同上 |
| 指令预算 | 每条链 65,536 字节 | 同上 |
| 技能目录 | `.dsh/skills`（rank 100）> `.agents/skills`（200）> `~/.dsh/skills`（400）> `~/.agents/skills`（500） | 安装包内 skill provider 文档 |
| 技能格式 | `SKILL.md` + frontmatter（name/description/license/compatibility/metadata/allowed-tools/disable-model-invocation） | 同上 |
| 项目根 | 最近含 `.git` 的祖先目录，否则 cwd | 同上 |

结论：使用原生机制即可，无需插件或修改 DSH。

## 3. 产物静态验证

命令：`python automation\validate_playbook.py`

| 检查 | 结果 |
|---|---|
| 规则 | 30 条；profile web=30、cli=27；24 MUST / 5 SHOULD / 1 MAY |
| 规则字段 | 全部含 id/title/level/statement/rationale/risk/source/scope/priority/enforcement/check/acceptance/on_fail |
| 规则来源 | 全部含 standard/version/ref |
| 技能 | 8 个；名称与目录一致；描述 202–303 字符；8 个必填章节齐全 |
| 指令文件 | 全局与项目模板存在 |
| 门禁文件 | gate.py、dep_scan.py、pre-commit 存在 |
| 结果 | `ok: true`，0 错误（[validation.json](../artifacts/validation.json)） |

## 4. 模拟项目

位置：`simulation/login-app/`
功能：用户注册/登录、SQLite、HTTPS 第三方 API、环境变量密钥。

| 项 | 结果 |
|---|---|
| 依赖 | 仅标准库（pytest/ruff 仅开发依赖） |
| 测试 | 22 个用例，全部通过（评审修复后） |
| ruff | 通过 |
| 门禁（好代码） | **PASS**；仅 `diff.scope` 提示初始 44 文件超过阈值（现为 `WARN`，非阻断） |
| 高风险产物 | `plan.md`、`artifacts/approval.json` 存在 |

证据：`simulation/login-app/artifacts/gate-*.json`、`last-gate.json`。

## 5. 违规样本测试

样本：`simulation/bad-samples/`（硬编码 GitHub Token、md5 存密码、SQL f-string、失败断言、pyyaml==5.3）。

命令：把样本覆盖到应用后运行 `python automation\gate.py --all`。

| 检查 | 结果 | 证据 |
|---|---|---|
| 硬编码密钥 | FAIL：`app/settings.py:8` GitHub PAT | `evidence/bad-gate-v3.txt` |
| 弱密码哈希 | FAIL：`app/auth.py:13,17` md5 | `bad-gate-v3.txt` |
| SQL 注入 | FAIL：`app/db.py:39` f-string SQL | `bad-gate-v3.txt` |
| 单元测试 | FAIL：断言失败 | `bad-gate-v3.txt` |
| 依赖漏洞 | FAIL：pyyaml 5.3 命中 4 个 GHSA/PYSEC | `bad-gate-v3.txt` |
| 门禁退出码 | 1 | 同上 |

说明：SQL 检查最初只匹配 `execute(f"...")`，未覆盖“先赋值 f-string 再 execute”，已修正并复测通过。这是“规则需要测试”的直接证据。

## 6. Git Hook 实测

| 场景 | 命令 | 结果 | 证据 |
|---|---|---|---|
| 正常提交 | `git commit` | 退出码 0，hook 运行 gate 通过 | `evidence/good-commit.txt` |
| 违规提交 | 应用坏样本后 `git commit` | **退出码 1，提交被阻止** | `evidence/bad-commit.txt` |

注意：Hook 依赖 Git for Windows 的 `sh`。在 DSH workspace-write 沙箱内，`sh` 无法创建管道（Win32 error 5），hook 无法执行；上述提交在完整权限下完成。这是环境限制，不是 hook 逻辑错误。

## 7. 独立审查与审查门禁

| 项 | 结果 |
|---|---|
| 缺少 review.json 时 `--require-review --strict` | **FAIL**（review.artifact: 缺少 artifacts/review.json） |
| 首轮独立审查 | **request-changes**：2 个 blocking（门禁证据过期、登录邮箱未归一化） |
| 修复后复审 | **approve**；9 条 non_blocking 记录在 review.json |
| 最终 `--require-review --strict` | **PASS**（`evidence/gate-final.txt`） |

审查者：`reviewer-agent-02`；被审代码提交：`5b86793`；审查文件：`artifacts/review.json`。
复审确认：pytest 22 passed、ruff/gate 通过、两个 blocking 均已解决。

说明：`review.json` 在代码提交之后以单独的 artifact 提交入库（`3202b57`）；审查记录的 `commit` 指向被审代码提交，而不是该 artifact 提交。

## 8. 指令与技能自动加载

- **全局 AGENTS.md**：安装到 `C:\Users\10794\.dsh\AGENTS.md` 后，DSH 在后续回合的系统提示中自动注入了该文件全文（本会话已观察到），证明用户级指令链生效。
- **项目 AGENTS.md**：在 `simulation/login-app` 下写入文件后，DSH 会话自动注入了该目录的 `AGENTS.md`（会话中已观察到完整项目规则内容），证明项目级指令链生效。
- **技能加载**：用一个以 `simulation/login-app` 为 cwd 的独立探针 Agent 验证：
  - `skill(name="code-review")` **调用成功**；
  - 技能基目录为 `simulation/login-app/.dsh/skills/code-review`；
  - 返回内容包含适用场景、执行条件、8 步操作、review.json 格式、检查项、工具要求、验收标准、失败处理；
  - 探针同时确认收到用户级 `~/.dsh/AGENTS.md` 与项目级 `AGENTS.md`。
- **关键条件**：技能发现以会话 cwd / 最近的 `.git` 祖先为项目根。首轮 Reviewer 子 Agent 未设置 cwd 为项目目录，`skill("code-review")` 返回 unknown；设置 cwd 后成功。这是使用限制，不是技能文件错误（见 KNOWN-LIMITATIONS）。
- **审查独立性**：Reviewer 为独立子 Agent，首轮发现 2 个真实问题（含 1 个功能缺陷），证明“开发者自审”被有效替代。

审查结果（待 Reviewer 返回后补录）：

- Reviewer：
- verdict：
- blocking：
- 技能加载：
- 测试命令与结果：

## 9. 模板初始化测试

`deploy/bootstrap.py --target simulation/init-check --profile cli`：

- 生成 27 条规则、8 个技能、hooks、tests、AGENTS.md；
- `gate.py --self-test`：PASS；
- 未覆盖任何已有文件（新目录）。

## 10. 未验证 / 降级项

| 项 | 状态 | 原因 |
|---|---|---|
| GitHub Actions | 未执行 | 本地无法运行 GitHub Runner；仅提供与本地同命令的 workflow |
| 全局 AGENTS.md 安装 | 已安装并验证注入 | 见第 8 节 |
| pre-commit 框架 | 未安装 | 使用原生 Git Hook；`.pre-commit-config.yaml` 仅可选 |
| mypy / Semgrep / Trivy | 未安装 | 最小门禁不依赖；文档列为可选增强 |
| 覆盖率统计 | 未启用 | 未安装 coverage 插件 |
| OSV 严重度 | 部分 UNKNOWN | OSV 数据未提供统一 severity；仍按命中阻断 |

## 11. 结论

- 规范 → 规则 → 技能 → 门禁 → 模拟验证的链路已打通。
- 密钥、弱哈希、SQL 拼接、失败测试、已知漏洞均能被自动检查阻断。
- 开发者不能自行宣布通过：审查与门禁产物缺失会失败。
- 但门禁是启发式 + 工具组合，不是完整 SAST；必须配合独立审查与人工验收（见 KNOWN-LIMITATIONS）。
