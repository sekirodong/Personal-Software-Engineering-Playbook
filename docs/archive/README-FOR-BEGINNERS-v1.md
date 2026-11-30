> **已归档（2026-11-26）**：本文件是拆分前的 885 行版本，仅作历史参考。
> 现行文档请从 [README-FOR-BEGINNERS.md](../../README-FOR-BEGINNERS.md) 进入。
> 归档版本里的 `FAIL` 状态描述早于 WARN 调整，部分相对链接可能已失效。

# 写给第一次使用者的说明（README-FOR-BEGINNERS）

> 这份文档不讲“标准条文”，只讲**这套东西是什么、什么时候帮你、你怎么用**。
> 它基于本项目已经真实跑过的代码和测试写成；没有实现的功能不会写成“有”，没有跑过的测试不会写成“通过”。
> 原来的专业报告都保留着，没有覆盖或删除。

---

## 一、这个项目究竟是什么？

### 1.1 一句话版本

这是一套**给“AI 帮你写代码”这件事加装的检查与流程系统**。

你可以把它想成装修房子：

- AI（这里叫 **Agent**，就是能自己调用工具、读写文件的 AI 助手）是施工队，干活很快；
- 这套系统是**施工图纸 + 工地守则 + 质检员 + 出门安检**；
- 它不能保证房子绝对没问题，但能让“忘记关煤气、用错电线、偷偷改承重墙”这类事在交付前被拦下来。

### 1.2 它解决什么问题

你现在的开发方式，大概是这样：

1. 对 DSH（或 Cursor、Kiro 等）说“帮我加一个登录功能”；
2. AI 一次性改了很多文件；
3. 页面能跑，但你不确定：
   - 它改了哪些文件？
   - 有没有把密钥写死在代码里？
   - 数据库查询能不能被注入？
   - 有没有破坏原来的功能？
   - 架构是不是越改越乱？

这套系统把“靠记忆和感觉”变成“有清单、有检查、有记录”：

- 写代码前：先出方案，高风险改动要你点头；
- 写代码时：有操作手册提醒 AI 安全写法；
- 写完后：自动检查密钥、代码质量、测试、依赖漏洞；
- 提交时：不通过就拦住；
- 合并前：让另一个“审查员”独立看一遍；
- 全程：留下记录，出了问题能回查。

### 1.3 它不是什么

- 它**不是**“AI 自动写出完美代码”的魔法。
- 它**不是**完整的安全认证，不能替代专业渗透测试。
- 它目前是**第一版**：规则只有 30 条“种子规则”，完整的规范库还没写完。
- 它**不会**自动帮你判断“这个功能是否符合用户需求”，这仍然要你决定。

---

## 二、它目前有哪些功能？

先认识五个词，后面会反复出现：

| 词 | 通俗解释 |
|---|---|
| 仓库（repository） | 存放项目代码的文件夹；Git（记录代码修改历史的工具）会记录每一次修改 |
| 提交（commit） | 给当前代码拍一张“快照”，并写一句说明 |
| 钩子（hook） | 在“提交”这个动作前后自动运行的小程序，像出门时的安检门 |
| 门禁（gate） | 一组检查的集合；全部通过才放行 |
| 检查（check） | 一条具体的自动验证，比如“有没有把密钥写进代码” |

### 2.1 AGENTS.md：给 AI 的“员工手册”

**它是什么**：一个 Markdown 文本文件（就是带 `#` 标题的普通文本），里面写着“在这个项目里，AI 必须遵守什么”。

**分两层**：

- **全局手册**：放在 `C:\Users\<你的用户名>\.dsh\AGENTS.md`，对所有项目生效。内容很短，只讲通用底线，比如“不许把密钥写进代码”“高风险操作先问人”。
- **项目手册**：放在每个项目根目录的 `AGENTS.md`，讲这个项目的技术栈、目录结构、哪些文件是高风险、测试命令是什么。

**它怎么起作用**：DSH 启动或进入某个目录时，会自动把这些文件的内容读进对话。你不需要每次手动粘贴。

**生活类比**：全局手册是“公司员工守则”，项目手册是“这个工地的施工说明”。AI 上班前会先看这两份。

**重要提醒**：手册是“提醒”，不是“强制”。AI 可能忘记、误解，甚至被坏内容带偏。真正的强制在后面的“门禁”。

### 2.2 Skills：按任务翻开的“操作手册”

**它是什么**：一个文件夹，里面放 `SKILL.md`。每个技能讲清楚：

- 什么时候用；
- 用之前要确认什么；
- 一步一步怎么做；
- 要读哪些规范；
- 检查哪些点；
- 做完的标准；
- 出问题怎么办。

**目前有 8 个**：

| 技能 | 什么时候用 | 生活类比 |
|---|---|---|
| `feature-planning` | 要加功能/改行为之前 | 装修前先画图纸 |
| `architecture-review` | 新增模块、改接口、怀疑结构乱 | 请结构工程师看承重 |
| `secure-coding` | 写业务代码时 | 电工接线规范 |
| `code-review` | 写完后、合并前 | 独立质检员验收 |
| `security-audit` | 发布前、安全相关改动 | 消防检查 |
| `testing` | 新功能、修 bug | 做完防水要做闭水试验 |
| `release-check` | 部署/打版本前 | 出门前检查水电门窗 |
| `incident-response` | 密钥泄露、异常访问 | 起火后的应急流程 |

**它怎么起作用**：AI 判断任务匹配某个技能时，会加载这个技能的说明，再照着做。你也可以直接说“用 code-review 技能审查”。

**注意**：它不是每次都会自动加载。最稳的做法是明确说“请用 `secure-coding` 技能”或“用 `code-review` 技能审查”。

**关键细节**：技能是按“当前工作目录”发现的。如果让另一个子 AI 去审查，必须让它从项目目录启动（设置 `cwd`），否则它可能找不到技能——这是真实踩过的坑。

### 2.3 自动化检查：不依赖 AI 记忆的“质检流水线”

**它是什么**：一组真正会运行的程序。不是让 AI“想想有没有问题”，而是实际执行命令、看结果。

目前实现并真实运行过的检查：

| 检查 | 通俗解释 | 用的工具 |
|---|---|---|
| 密钥扫描 | 找代码里有没有像密码、令牌、私钥的字符串 | gitleaks |
| 规则扫描 | 找危险的写法，比如拼 SQL、用 md5 存密码、关闭证书校验 | 项目自带的 `policy.py` |
| 代码静态检查 | 找语法/风格/明显错误，不运行代码 | ruff |
| 单元测试 | 运行针对小功能的自动测试，看有没有被改坏 | pytest |
| 依赖漏洞 | 查项目用到的第三方包（依赖＝别人写好的包）有没有已知漏洞 | OSV 漏洞库（一个公开的漏洞数据库，需要联网） |

**生活类比**：机场安检。不是问“你觉得包里有没有危险品”，而是真的过 X 光机。

### 2.4 Git Hook：提交时的“出门安检门”

**它是什么**：Git 提供的一个机制：在你执行 `git commit` 时，自动先运行一个脚本。脚本不通过，提交就被拒绝。

**目前有两道**：

- `pre-commit`：提交前跑一遍门禁（密钥、规则、代码检查、测试、依赖）。
- `pre-push`：推送前跑全量门禁，并要求已经有独立审查记录。

**生活类比**：不是“建议你别带打火机”，而是安检门真的会响，门真的不开。

**重要提醒**：在 DSH 的受限沙箱里（沙箱＝限制程序能做什么的运行环境），Git 的 hook 可能因为系统权限限制跑不起来（会看到 `sh.exe ... couldn't create signal pipe`）。这不是你的代码错，换到普通 PowerShell 窗口提交即可。

### 2.5 质量门禁：把上面这些东西串起来的总开关

**它是什么**：`automation/gate.py` 这个脚本。它按顺序调用上面的检查，汇总结果，写一份 JSON 记录，最后给出：

- `PASS`：都过了；
- `FAIL`：有阻断问题；
- `SKIP`：这项不适用（比如没有依赖文件）；
- `DEGRADED`：检查没真正执行（比如工具没装、断网）——**不能当成通过**。

**生活类比**：登机前的总检口。不是每个检查员各说各话，而是统一告诉你“能登机/不能登机”，并给你一张记录单。

> 这里的 JSON 是一种“用大括号和键值对存数据”的文本文件；YAML 是用缩进表示层级的文本文件。它们都是给人和程序读的配置/记录，不是代码，改的时候注意缩进和括号即可。

---

## 三、每个功能在什么时候发挥作用？

用一个真实场景串起来：**你让 DSH 给项目加“用户登录”**。

### 3.1 你提出需求

你说：“给这个项目加邮箱密码登录，数据库存用户，第三方 API 拉头像。”

> API 就是“程序之间约定好的接口”，像餐厅菜单：你按菜单点菜，厨房按约定出菜，不用知道厨房怎么运作。

DSH 进入项目目录后，会自动做两件事：

1. 读取全局 `AGENTS.md`（通用底线）；
2. 读取项目 `AGENTS.md`（这个项目的技术栈、哪些文件高风险、测试怎么跑）。

**你不需要手动粘贴规则**。这是已经验证过的行为。

### 3.2 AI 先出方案，不直接改代码

因为登录涉及认证，属于“高风险”，流程要求先写 `plan.md`：

- 目标、不做什么；
- 验收标准；
- 涉及哪些文件、接口；
- 风险与回滚；
- 需要你批准的事项。

然后它应该停下来，等你在 `artifacts/approval.json` 里留下批准记录。

**注意**：这不是系统自动暂停。门禁要到“提交”时才检查方案和批准；在写代码之前，需要你主动要求“先写方案、等我批准”，或者确认 AI 真的停下来了。

**生活类比**：动承重墙之前，先出图纸、你签字，才能开工。

### 3.3 AI 按技能写代码

它可能加载 `secure-coding` 技能，按里面的清单写：

- 密码用 scrypt/bcrypt，不用 md5（md5 是“快速指纹”，适合校验文件，不适合存密码；scrypt 是故意很慢的算法，专门用来抵抗暴力猜测）；
- SQL 用参数化查询，不拼字符串（SQL 是跟数据库说话的语言；参数化就是把“命令”和“数据”分开，数据里的引号不会被当成命令）；
- 密钥从环境变量读，不写死在代码里（环境变量是操作系统里的一组配置，程序运行时才读，不进入代码仓库）；
- 第三方 API 只走 HTTPS，设置超时（HTTPS 是加密的网络传输，像给快递箱上锁）；
- 服务端检查“这个用户能不能看这个资料”。

### 3.4 写完先自检

它运行：

```powershell
python automation\gate.py --all
```

预期看到类似：

```
gate: PASS
  [PASS] secrets.gitleaks: 未发现密钥
  [PASS] policy: 策略模式扫描无命中
  [PASS] lint.ruff: ruff 通过
  [PASS] tests.pytest: 测试通过
  [PASS] deps.osv: 依赖扫描通过
```

如果失败，会指出文件、行号、规则编号。

### 3.5 独立审查

由**另一个** AI（或你）用 `code-review` 技能审查，写 `artifacts/review.json`。规则是：

- 审查者不能是作者；
- 有阻塞问题就不能写“通过”。

**生活类比**：做饭的人不能自己给自己发“卫生合格证”。

### 3.6 提交时被门禁拦住或放行

你执行 `git commit`。pre-commit 自动运行门禁：

- 通过 → 提交成功；
- 不通过 → 提交失败，并打印原因。

### 3.7 你最终验收

门禁和审查都过了，仍然由你决定：

- 这个功能是不是你想要的？
- 风险能不能接受？
- 要不要发布？

**自动化只回答“有没有踩已知的坑”，不回答“这个产品决策对不对”。**

---

## 四、我该如何在一个新项目中使用它？

以下命令按 Windows + PowerShell 写。路径以本机为例，你可以替换成自己的。

### 4.1 先确认三样东西

```powershell
# 1) Git
git --version
# 预期：git version 2.x...

# 2) Python（3.11 或以上）
python --version
# 预期：Python 3.11.x 或 3.12.x

# 3) 本项目位置
Test-Path "D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook"
# 预期：True
```

如果 `python` 找不到，可以用 DSH 自带的 Python：

```powershell
$py = "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe"
& $py --version
```

### 4.2 一次性安装检查工具

在任意 PowerShell 窗口执行：

```powershell
$playbook = "D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook"
$py = "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe"

& $py "$playbook\tools\install_gate_tools.py"
```

预期最后几行：

```
ruff.exe: ... bytes
gitleaks.exe: ... bytes
pytest: 9.2.0
```

这些工具只装在项目里的 `tools\bin` 和 `tools\_vendor`，不会改你的系统 Python。

### 4.3 一次性设置环境变量（让手动运行门禁也能找到工具）

以下命令沿用上面设置的 `$playbook`：

```powershell
[Environment]::SetEnvironmentVariable("PLAYBOOK_TOOLS", "$playbook\tools\bin", "User")
[Environment]::SetEnvironmentVariable("PLAYBOOK_VENDOR", "$playbook\tools\_vendor", "User")
```

**关掉当前 PowerShell，重新打开一个**，然后检查：

```powershell
echo $env:PLAYBOOK_TOOLS
# 预期：D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook\tools\bin
```

> 为什么要这一步：Git Hook 会自动读项目里的 `.githooks/gate.env`，但你在终端手动运行门禁时，需要知道工具在哪。

### 4.4 检查全局手册是否已安装

```powershell
Test-Path "$env:USERPROFILE\.dsh\AGENTS.md"
# 预期：True
```

本机已经安装过。换电脑时执行：

```powershell
Copy-Item "$playbook\agent-rules\AGENTS.global.md" "$env:USERPROFILE\.dsh\AGENTS.md"
```

如果目标文件已存在，先备份再合并，不要直接覆盖别人的自定义规则。

### 4.5 新建一个项目

```powershell
$new = "D:\work\hello-app"
& $py "$playbook\deploy\bootstrap.py" --target $new --name "Hello App" --profile web
```

也可以直接用 PowerShell 包装脚本：

```powershell
& "$playbook\deploy\init_project.ps1" -Target "D:\work\hello-app" -Name "Hello App"
```

预期输出（节选）：

```json
{
  "target": "D:\\work\\hello-app",
  "profile": "web",
  "rules": 30,
  "skills": 8,
  "agents_md": "written",
  "git_hooks": true
}
```

生成的东西：

```
hello-app\
  AGENTS.md                 项目手册
  docs\standards\rules.yaml 这个项目适用的规则（带来源）
  .dsh\skills\              8 个技能
  .agents\skills\           同一套技能的兼容副本
  automation\               gate.py 等检查程序
  .githooks\pre-commit      提交安检
  .githooks\pre-push        推送安检
  .githooks\gate.env        工具路径（不提交）
  tests\test_smoke.py       测试骨架
  pyproject.toml            代码检查与测试配置
  .gitleaks.toml            密钥扫描白名单配置
  .env.example              环境变量样例（占位值）
  .gitignore
```

`plan.md` 不会自动创建；需要方案时由你或 AI 写在项目根目录。

**注意**：

- 它不会覆盖你已有的代码文件。
- `-Profile cli` 会选 27 条规则（只排除前端密钥、Cookie、XSS 这三条 Web 专属规则），`web` 是 30 条。

### 4.6 验证新项目

```powershell
cd D:\work\hello-app
git config --get core.hooksPath
# 预期：.githooks

python automation\gate.py --all
```

预期：

```
gate: PASS
  [PASS] secrets.gitleaks: 未发现密钥
  [PASS] policy: 策略模式扫描无命中
  [PASS] lint.ruff: ruff 通过
  [PASS] tests.pytest: 测试通过
  [SKIP] deps.osv: 没有 requirements.txt，跳过依赖扫描
  [FAIL] diff.scope: 变更 N 个文件 / 超过阈值（例如 44 个文件 / 约 3290 行）
```

注意：

- `deps.osv` 是 `SKIP`，因为新项目还没有 `requirements.txt`。
- `diff.scope` 可能显示 `FAIL`，因为初始化一次生成了很多文件；它是“建议拆分”的提醒，**不会阻止通过**，所以总结果仍是 `gate: PASS`。

### 4.7 第一次提交

如果之前没用过 Git，先设置身份（一次即可）：

```powershell
git config --global user.name "你的名字"
git config --global user.email "you@example.com"
```

然后：

```powershell
git add -A
git commit -m "chore: initial scaffold"
```

预期：hook 打印 `gate: PASS`，然后提交成功。

注意：

- 初始脚手架文件多，`diff.scope` 可能提示 `FAIL`，但它不阻断，提交仍会成功。
- 如果看到 `sh.exe ... couldn't create signal pipe`，说明你在 DSH 的受限沙箱里；换普通 PowerShell 做提交即可（代码没问题）。

---

## 五、我以后正常使用 DSH 时需要做什么？

### 5.1 自动完成的事

| 事情 | 谁做 | 说明 |
|---|---|---|
| 读全局和项目手册 | DSH | 进入项目后自动加载 `AGENTS.md` |
| 发现技能 | DSH | 从 `.dsh/skills` 或 `.agents/skills` 找 `SKILL.md` |
| 提交前跑门禁 | Git Hook | `pre-commit` 自动执行 |
| 推送前跑全量门禁 | Git Hook | `pre-push` 要求审查记录 |
| 记录每次检查结果 | 门禁 | 写 `artifacts/gate-*.json` |
| 检查密钥/代码/测试/依赖 | 门禁 | 真实运行工具，不是“AI 觉得没问题” |

补充：技能发现依赖“当前工作目录”。你自己用 DSH 时，把工作目录设在项目根；让子 AI 审查时，也要把它的 `cwd` 设为项目根，否则可能加载不到技能。

### 5.2 仍然需要你主动做的事

| 事情 | 为什么必须是你 |
|---|---|
| 高风险改动批准 | 钥匙、权限、钱、数据删除，后果由你承担 |
| 最终验收 | 只有你知道功能是否符合需求 |
| 让独立审查发生 | 系统能检查 `review.json`，但不能强迫另一个人认真看 |
| 处理泄露的密钥 | 撤销、轮换、检查影响，通常需要登录第三方后台 |
| 决定风险是否接受 | 比如某个依赖漏洞暂时无法升级 |
| 发布/部署 | 门禁只检查，不替你上线 |
| 维护规则 | 新项目、新技术栈需要补充规则 |

### 5.3 最简单的日常习惯

1. 新项目：先 `bootstrap`，不要手写目录。
2. 每次任务：先让 AI 写方案（高风险必须）。
3. 写完：让 AI 跑 `gate.py --all`。
4. 合并前：让另一个 AI 审查，确认 `review.json` 是 `approve`。
5. 提交：让 hook 跑，不要加 `--no-verify`。
6. 每周：看一眼 `artifacts/` 里有没有一直 `DEGRADED` 的检查。

---

## 六、测试结果究竟说明了什么？

### 6.1 已经真实验证过的

> 下表的“证据位置”都相对于本项目根目录；`evidence/...` 指 `simulation/evidence/...`。

| 验证 | 结果 | 证据位置 |
|---|---|---|
| 30 条规则、8 个技能的格式与必填字段 | 通过 | `artifacts/validation.json` |
| 模拟项目 22 个测试 | 全部通过 | `simulation/login-app/` |
| 正常代码跑门禁 | `PASS` | `simulation/evidence/gate-final.txt` |
| 硬编码密钥 | 被 gitleaks 抓到（`settings.py:8`） | `evidence/bad-gate-v3.txt` |
| md5 存密码 | 被规则 SEC-005 抓到 | 同上 |
| SQL 字符串拼接 | 被规则 SEC-010 抓到（`db.py:39`） | 同上 |
| 测试断言失败 | 被 pytest 抓到 | 同上 |
| 依赖漏洞 | 被 OSV 抓到（pyyaml 5.3，4 个漏洞） | 同上 |
| 正常提交 | hook 放行，退出码 0 | `evidence/good-commit.txt` |
| 违规提交 | hook 拦住，退出码 1 | `evidence/bad-commit.txt` |
| 独立审查 | 第一轮打回 2 个问题，修复后通过 | `artifacts/review.json` |
| 全局/项目手册自动注入 | 观察到 | 本会话系统提示 |
| 技能加载 | 以项目为工作目录的 AI 成功加载 `code-review` | 测试报告 |

### 6.2 没有验证过的

- **GitHub 上的自动流水线（CI）**：配置文件写了，但没有在真实 GitHub 服务器跑过。
- **真实第三方 API**：测试里用的是假响应，没有连真实付费接口。
- **真实部署、备份恢复、数据库迁移回滚**：没有演练。
- **mypy、Semgrep、Trivy、pre-commit 框架**：没有安装，只是文档里列为可选。
- **测试覆盖率**：没有统计“测了多少代码”（覆盖率＝测试执行到的代码比例）。
- **多 Agent 权限隔离**：只有流程和文件约束，没有做运行时隔离验证。

### 6.3 仍然存在的风险

1. **规则是启发式**：能抓常见错误，但会漏报、误报（误报＝没问题却报警；漏报＝有问题却没报）。它不是完整的安全扫描器。
2. **AI 指令不是强制**：`AGENTS.md` 和技能靠 AI 自觉；只有门禁是真拦截。
3. **审查记录可以造假**：系统只检查字段，不能证明审查者真的认真。
4. **可以绕过**：`git commit --no-verify` 能跳过 hook；CI 和人工审查是补位。
5. **规则只有 30 条**：完整规范库还没写完，覆盖面有限。
6. **Windows/沙箱差异**：hook 在受限环境可能跑不起来。
7. **演示项目有已知缺陷**：没有登录限速、会话令牌明文存库、没有主动撤销等，已记录在 `docs/KNOWN-LIMITATIONS.md`。

**一句话**：测试通过说明“这些已知检查在这台机器上确实能拦住这些已知错误”，不说明“系统已经安全”。

---

## 七、如果检查失败怎么办？

下面用本项目真实出现过的失败做例子。

### 7.1 情况一：代码里写死了密钥

你会看到：

```
[FAIL] secrets.gitleaks: 1 个疑似密钥
    SEC-001 app/settings.py:8 Uncovered a GitHub Personal Access Token...
```

**怎么定位**：打开 `app/settings.py` 第 8 行。那一行里有一个像 `ghp_...` 的字符串，是 GitHub 的“个人访问令牌”（令牌＝一段代表你身份的密码串，拿到它就能操作你的账号）。

**怎么修**：

```python
# 错
API_KEY = "ghp_xxxxxxxx"

# 对
import os
API_KEY = os.environ["THIRD_PARTY_API_KEY"]
```

同时：

1. 去对应平台**撤销**这个密钥（不是只删代码）；
2. 生成新密钥，放进环境变量或密钥管理服务；
3. 检查 Git 历史、日志、构建产物里有没有残留。

**重新验证**：

```powershell
python automation\gate.py --all
```

### 7.2 情况二：密码用了 md5

```
[FAIL] policy.SEC-005: 2 处命中 SEC-005
    SEC-005 app/auth.py:13 密码使用弱哈希（md5/sha1）
```

**怎么修**：改用 scrypt、bcrypt 或 Argon2。哈希（hash）是一种“单向指纹”，只能从原文算出指纹，不能从指纹反推原文；md5 算得太快，攻击者可以每秒猜很多次，所以不能用来存密码。本项目模拟代码用的是：

```python
import hashlib, os
salt = os.urandom(16)
digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1, dklen=32)
```

### 7.3 情况三：SQL 拼接

```
[FAIL] policy.SEC-010: 1 处命中 SEC-010
    SEC-010 app/db.py:39 SQL 语句使用 f-string 插值
```

**错**：

```python
query = f"SELECT * FROM users WHERE email = '{email}'"
conn.execute(query)
```

**对**：

```python
conn.execute("SELECT * FROM users WHERE email = ?", (email,))
```

### 7.4 情况四：测试失败

```
[FAIL] tests.pytest: 测试失败
```

**怎么定位**：先单独跑失败的文件：

```powershell
python -m pytest tests\test_auth.py -q
```

如果报 `No module named pytest`，设置：

```powershell
$env:PYTHONPATH = "$env:PLAYBOOK_VENDOR"
python -m pytest -q
```

看具体断言和行号，决定是改代码还是改测试（**不要为了让测试通过而删断言**）。

### 7.5 情况五：依赖有已知漏洞

```
[FAIL] deps.osv: 4 个已知漏洞
    DEP-001 pyyaml==5.3 GHSA-...
```

**怎么修**：升级到安全版本，例如：

```
pyyaml==6.0.2
```

（`GHSA-...`、`PYSEC-...` 是漏洞数据库给每个漏洞的编号，方便你搜索详情。）

如果暂时不能升级，需要记录“为什么接受这个风险”，并由你确认。

### 7.6 情况六：缺少独立审查

```
[FAIL] review.artifact: 缺少 artifacts/review.json
```

**怎么修**：让另一个 AI（或你自己）用 `code-review` 技能审查，写 `artifacts/review.json`，至少包含：

```json
{
  "reviewer": "reviewer-01",
  "author": "developer-01",
  "commit": "<当前提交号>",
  "verdict": "approve",
  "blocking": [],
  "non_blocking": [],
  "tests_checked": ["tests/test_auth.py"],
  "unverified": []
}
```

注意：`reviewer` 不能等于 `author`；有 `blocking` 时不能写 `approve`。

### 7.7 通用排查顺序

1. 看 `gate` 输出里的**规则编号 + 文件:行**；
2. 打开对应文件确认；
3. 查 `rules/rules.yaml` 或 `docs/standards/rules.yaml` 里这条规则的来源和验收标准；
4. 修复；
5. 重跑 `python automation\gate.py --all`；
6. 看新生成的 `artifacts\gate-*.json` 确认状态；
7. 如果是 `DEGRADED`，先解决工具/网络问题，不要当成通过。

---

## 八、我应该掌握哪些基本知识？

不需要先成为软件工程专家，但下面这些**真正会影响你使用这套系统**。

### 第一优先级（先会这些就够用）

| 知识 | 为什么要 | 学到什么程度 |
|---|---|---|
| Git 的提交与分支 | 门禁和审查都围绕提交；分支＝从主线分出来的“副本工作线” | 会 `git status`、`git add`、`git commit`、看 diff（diff＝改动对比） |
| 环境变量 | 密钥不能写进代码 | 知道“配置放系统里，不放进仓库” |
| 测试通过/失败 | 门禁的核心信号 | 会跑 pytest，看懂失败行号 |
| 命令退出码 | 0 成功、非 0 失败 | 知道“没报错”不等于“成功”，要看退出码 |
| JSON/YAML 基本结构 | 规则、审查、批准都是这种文件 | 会改字段值，不破坏括号和缩进 |
| 推送（push） | 把本地提交上传到远程仓库 | 知道 `git push` 会触发推送前检查 |

### 第二优先级（遇到再学）

| 知识 | 为什么要 |
|---|---|
| SQL 参数化 | 防注入的最基本手段 |
| 密码哈希 vs 加密 | 密码不能“解密”，只能用慢哈希验证 |
| 依赖与版本锁定 | 防止“今天能跑，明天装了个坏版本” |
| 认证 vs 授权 | “你是谁”和“你能干什么”是两件事 |
| 独立审查 | 为什么作者不能自己审 |

### 暂时不用学

- 完整 NIST/OWASP 条文；
- 威胁建模方法论；
- SBOM、供应链签名；
- 渗透测试工具链。

这些在专业报告里，等需要时再查。

---

## 九、日常开发操作指南

下面是一条完整链路。命令都可以直接复制（把路径换成你的）。

### 第 1 步：创建项目

```powershell
$playbook = "D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook"
$py = "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe"

& $py "$playbook\deploy\bootstrap.py" --target "D:\work\my-app" --name "My App" --profile web
cd D:\work\my-app
```

预期：输出 `rules: 30`、`skills: 8`、`git_hooks: true`。

### 第 2 步：在 DSH 中打开项目

把 DSH 的工作目录切到 `D:\work\my-app`。这会决定：

- 加载哪个项目的 `AGENTS.md`；
- 能找到哪些技能。

### 第 3 步：提出需求（让 AI 先规划）

示例说法：

> 先不要改代码。用 feature-planning 技能，为“邮箱密码登录”写 plan.md：目标、非目标、验收标准、风险、涉及文件、回滚方式。

预期：生成 `plan.md`，里面没有代码改动。

### 第 4 步：高风险改动，由你批准

打开 `artifacts/approval.json`；如果文件不存在，就让 AI 先生成一个模板，或自己新建。确认内容后把 `approved_by` 改成你认可的值：

```json
{
  "approved_by": "human:你的名字",
  "timestamp": "2026-11-26T21:30:00+08:00",
  "scope": ["login feature"],
  "decision": "approved"
}
```

**不要**在没看方案的情况下批量批准。

### 第 5 步：让 AI 实现

示例说法：

> 按 plan.md 实现，使用 secure-coding 技能；只改计划内文件；补正向和拒绝路径测试；完成后运行门禁。

预期：代码 + 测试 + 变更说明。

### 第 6 步：跑门禁

```powershell
python automation\gate.py --all
```

预期：`gate: PASS`，各项 `[PASS]`。

如果失败：按第七节处理。

### 第 7 步：独立审查

新开一个 DSH 子会话（**工作目录设为项目目录**），说：

> 你不是作者。用 code-review 技能审查当前 git HEAD；按技能要求写 artifacts/review.json；有阻塞问题就 request-changes。

预期：`review.json` 的 `reviewer` 与 `author` 不同，`verdict` 为 `approve` 或 `request-changes`。

### 第 8 步：提交

```powershell
git add -A
git commit -m "feat: add email login"
```

预期：hook 自动跑门禁，`gate: PASS`，提交成功。

如果失败：提交不会产生，按提示修复后重试。

### 第 9 步：推送前

如果项目已经配置了远程仓库（例如 GitHub）：

```powershell
git push
```

预期：`pre-push` 跑全量门禁，并要求 `review.json` 有效。没有配置远程仓库时，这一步可以跳过。

### 第 10 步：记录与复盘

- 本次门禁记录：`artifacts\gate-*.json`
- 审查记录：`artifacts\review.json`
- 批准记录：`artifacts\approval.json`
- 出过的问题：写进 `docs/KNOWN-LIMITATIONS.md`、项目文档或你使用的任务系统

---

## 十、常见问题（FAQ）

### Q1：为什么门禁说 `DEGRADED`？

表示“这项检查没有真正执行”，常见原因：

- gitleaks / ruff 没装；
- 断网导致依赖漏洞查不了；
- 环境变量没设置。

**处理**：先修工具/网络，不要当成通过。发布前建议加 `--strict`，让降级也算失败。

### Q2：为什么 `git commit` 没有触发检查？

- 可能 `core.hooksPath` 没设置：`git config --get core.hooksPath` 应为 `.githooks`；
- 可能在 DSH 受限沙箱里，`sh` 起不来；
- 可能用了 `--no-verify`。

### Q3：为什么 AI 说“已通过”，但门禁是 FAIL？

AI 的文字不是证据。以 `gate.py` 的输出和 `artifacts/*.json` 为准。

### Q4：技能加载失败怎么办？

确认当前会话的工作目录是项目根（有 `.git` 和 `.dsh/skills`）。子 AI 必须设置 `cwd` 为项目目录。

### Q5：能不能跳过检查先提交？

技术上加 `--no-verify` 可以，但这会让“通过”失去意义。除非你明确记录理由并准备补检，否则不要用。

### Q6：这套东西能保证我的项目安全吗？

不能。它降低常见错误概率、留下证据、迫使审查发生；它不替代专业安全审计、渗透测试和你的判断。

---

## 十一、一页速查

| 我想…… | 命令/位置 |
|---|---|
| 新建项目 | `bootstrap.py --target <目录> --name <名字> --profile web` |
| 跑全部检查 | `python automation\gate.py --all` |
| 发布前严格检查 | `python automation\gate.py --all --require-review --strict` |
| 看最近一次结果 | `artifacts\last-gate.json` |
| 看规则及来源 | `docs\standards\rules.yaml` |
| 看项目约束 | `AGENTS.md` |
| 看技能 | `.dsh\skills\<名字>\SKILL.md` |
| 看已知限制 | `docs\KNOWN-LIMITATIONS.md` |
| 看专业测试报告 | `docs\TEST-REPORT.md` |
| 看部署细节 | `docs\DEPLOYMENT.md` |

**记住三句话**：

1. AI 的手册是提醒，门禁才是拦截。
2. 没有产物（gate/review/approval），就不算通过。
3. 高风险的事，永远由人决定。

---

## 十二、术语小抄（忘了就查）

| 术语 | 一句话解释 |
|---|---|
| Agent | 会自己调用工具、读写文件的 AI 助手 |
| 仓库 / repository | 存代码的文件夹，带修改历史 |
| 提交 / commit | 给代码拍快照并写说明 |
| 钩子 / hook | 提交或推送时自动运行的小程序 |
| 门禁 / gate | 一组检查的总开关，全过才放行 |
| 规则 / rule | 一条具体的工程要求，带编号和来源 |
| 技能 / skill | 按任务加载的操作手册 |
| 环境变量 | 操作系统里的配置，程序运行时读取，不写进代码 |
| 密钥 / secret | 密码、令牌、私钥等能证明身份或解密数据的字符串 |
| 令牌 / token | 一段代表身份的密码串，泄露后别人能冒充你 |
| 依赖 / dependency | 你的项目用到的别人写好的包 |
| 漏洞编号 | GHSA-…、PYSEC-… 等，漏洞数据库里的条目编号 |
| 哈希 / hash | 单向指纹，只能从原文算指纹，不能反推 |
| SQL | 跟数据库说话的语言 |
| API | 程序之间约定好的接口，像餐厅菜单 |
| HTTPS | 加密的网络传输 |
| JSON / YAML | 用键值对或缩进存数据的文本文件 |
| CI | 代码上传后自动运行的检查流水线 |
| 静态检查 | 不运行代码，直接读代码找问题 |
| 覆盖率 | 测试执行到的代码比例 |
| 沙箱 | 限制程序权限的运行环境 |
| 误报 / 漏报 | 没问题却报警 / 有问题却没报 |
| diff | 两次代码的改动对比 |
| push | 把本地提交上传到远程仓库 |
