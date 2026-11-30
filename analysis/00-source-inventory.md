# 00 · 资料来源审计与完整性检查

- **项目**：Personal Software Engineering Playbook
- **阶段**：第一阶段（只审计资料，不产出工程规范）
- **审计日期**：2026-11-25（Asia/Shanghai）
- **原始资料位置**：`开发协议/engineering_standards_download_helper/engineering_source_helper/engineering-standards-sources/`
- **原始资料状态**：只读。本轮没有修改、移动或删除任何原始文件。
- **机器可读结果**：[source-audit.json](../audit/source-audit.json)、[source-manifest.csv](../sources/source-manifest.csv)、[official-provenance.json](../sources/official-provenance.json)、[ref-comparison.json](../audit/ref-comparison.json)

---

## 结论摘要

1. **四套标准都有可用于研究的文本或结构化输入**，但质量不同：ASVS 是官方 JSON/CSV；SAMM 是官方 YAML 模型与官方 AI 指南 Markdown；Google 是官方仓库 Markdown；NIST 需要官方 PDF + 官方 Excel 表补充。
2. **NIST 原有 Markdown 不能用于条款级研究**。它是社区转录，Table 1（SSDF 的 42 个任务）被替换成指向 `nist-ssdf-practices.md` 的链接，而该文件没有下载；Appendix A 也被删除。本轮已从 NIST 官方页面补齐 **PDF（36 页）** 与 **官方 Excel 任务表（42 个任务、19 个实践）**，NIST 输入缺口已解决。
3. **ASVS 三格式完全一致**：JSON、CSV 与本地生成的 Markdown 都是 345 条要求，要求编号、描述、等级零差异。下载脚本使用的是 `v5.0.0` 分支而不是 `v5.0.0_release` 标签，但下载结果与发布标签逐字节一致。
4. **SAMM 模型结构完整**：302 个 YAML 文件全部可解析，无重复 GUID、无断链，45 个实践等级各含 2 个活动、90 个活动各含 1 个问题。本地快照来自 `develop` 分支（`bc2b5474`），与发布标签 `v2.2.0` 仅 4 处行尾空格差异，语义一致。
5. **Google 仓库确认已归档**（GitHub API `archived=true`，最后一次推送 2024-09-19，许可为 CC BY 3.0）。SOURCE-README 所称“2025-11-21 归档”未能在公开 API 中核实，标记为待核实。
6. **一个需要你决策的缺口**：NIST SP 800-218A（2024 年 7 月正式版，生成式 AI 与双用途基础模型的 SSDF Community Profile）不在资料包内。它与“AI 辅助写代码”不是同一问题，但对 AI 相关规范有参考价值。建议作为 NIST 报告的“可选增补”，不默认纳入四标准主线。

---

## 0. 审计范围、方法与可复现性

### 0.1 审计范围

| 范围 | 内容 |
|---|---|
| 主资料包 | `engineering-standards-sources/`，336 个文件，合计 1,040,452 字节 |
| 下载脚本 | `download_engineering_sources.ps1`、`README.md`、`SOURCE-README.md`、`engineering_standards_download_helper.zip` |
| 本轮补充 | NIST 官方 PDF、NIST 官方 Excel 任务表、ASVS 5.0.0 发布资产 CSV、PDF 提取文本（派生物） |
| 官方元数据核对 | NIST CSRC 页面、OWASP ASVS GitHub Release、OWASP SAMM GitHub Release、SAMM 官网、GitHub API |

### 0.2 方法与工具

- 全量文件哈希：SHA-256，逐文件写入 [source-manifest.csv](../sources/source-manifest.csv)。
- 结构化解析：ASVS JSON / CSV 用 Python 标准库解析并逐条比对；SAMM 302 个 YAML 用 PyYAML 解析；NIST Excel 用 openpyxl；NIST PDF 用 pypdf 提取文本并核对元数据。
- 官方引用核对：通过官方页面与 GitHub API 确认发布日期、发布标签、归档状态与资产哈希。
- 脚本：[audit_source_pack.py](../tools/audit_source_pack.py)、[compare_release_refs.py](../tools/compare_release_refs.py)。
- 依赖：PyYAML 6.0.4、pypdf 7.1.1，直接解包到 `tools/_vendor/`，不改动系统 Python 环境。

### 0.3 复现命令

```powershell
$py = "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe"
& $py tools\audit_source_pack.py --with-yaml
& $py tools\compare_release_refs.py
```

### 0.4 审计的已知局限

- NIST 官方只提供 PDF 与 Excel，没有官方 Markdown。PDF 文本提取会受换行、连字符影响，因此本轮对 PDF 只做元数据核对与“关键词存在性”检查，**条款文字以官方 Excel 表为准**。
- Google 仓库的归档状态可由 API 的 `archived` 字段确认；**归档的具体日期**没有公开 API 字段可核，标为待核实。
- 本轮没有逐句比对 NIST 社区 Markdown 与官方 PDF 的措辞差异；由于该文件本身缺少 Table 1，已不把它作为规范原文来源。

---

## 1. 已找到的资料

### 1.1 资料包总览

| 指标 | 结果 |
|---|---|
| 文件总数 | 336 |
| 总字节数 | 1,040,452 |
| 文本类文件 | 333（UTF-8 全部可解码） |
| 非文本/无扩展名文件 | 3：Google `LICENSE`、SAMM `.gitignore`、SAMM `.yamllint` |
| 内容完全重复的文件 | 0 |
| UTF-8 BOM | 2：`OWASP-ASVS-5.0.0-en.md`、`SOURCE-README.md`（均为脚本生成物） |
| CRLF 换行 | 2：同上（不影响解析） |
| 无法解码或损坏文件 | 0 |

### 1.2 逐项清单

“权威性”判定：**官方原始** = 标准组织直接发布；**官方结构化数据** = 官方仓库/页面提供的机器可读数据；**官方社区指南** = 官方项目发布但非标准正文；**社区转录** = 第三方制作；**本地派生** = 本项目生成；**工具脚本** = 下载辅助。

| # | 文件 / 目录 | 格式 | 来源 URL | 版本 | 权威性 | 完整性 | 直接分析 | 需补充 |
|---|---|---|---|---|---|---|---|---|
| 1 | `NIST-SSDF-1.1-community-markdown.md` | Markdown | [time4tea/nist-ssdf-markdown](https://raw.githubusercontent.com/time4tea/nist-ssdf-markdown/main/NIST.SP.800-218.md) | SSDF 1.1（2022-02） | 社区转录（非 NIST 官方） | **不完整**：Table 1 被替换为指向缺失文件 `nist-ssdf-practices.md`；Appendix A 删除 | ❌ 不可用于条款级研究 | 必须用官方 PDF + 官方 Excel 表替代 |
| 2 | `OWASP-ASVS-5.0.0-en.json` | JSON | [OWASP/ASVS v5.0.0_release](https://github.com/OWASP/ASVS/releases/tag/v5.0.0_release) | 5.0.0 | **官方结构化数据** | 完整：17 章、80 节、345 条 | ✅ 首选 | 无 |
| 3 | `OWASP-ASVS-5.0.0-en.csv` | CSV | 同上（仓库 `5.0/docs_en/`） | 5.0.0 | **官方结构化数据** | 完整：345 行，7 列 | ✅ 交叉核对 | 无 |
| 4 | `OWASP-ASVS-5.0.0-en.md` | Markdown | 由本地脚本从 JSON 生成 | 5.0.0 | 本地派生 | 完整：345 条 | ⚠️ 仅阅读便利 | 无（不作为原文） |
| 5 | `OWASP-SAMM-AI-Assisted-Development.md` | Markdown | [owaspsamm/website](https://raw.githubusercontent.com/owaspsamm/website/main/content/en/docs/guides/ai-assisted-development.md) | 与官网 main 一致（最后一次提交 2026-10-13） | **官方社区指南** | 完整：680 行、21 个标题 | ✅ 可用 | 无 |
| 6 | `OWASP-SAMM-core-YAML-source/core-develop/` | YAML ×302 | [owaspsamm/core](https://github.com/owaspsamm/core) | `develop` @ `bc2b5474`；最新发布 `v2.2.0` | **官方结构化数据** | 完整：5 业务功能、15 实践、45 实践等级、30 流、90 活动、90 问题、24 答案集 | ✅ 可用 | 建议改为固定 `v2.2.0` |
| 7 | `Google-Engineering-Practices-Markdown/eng-practices-master/` | Markdown ×14 | [google/eng-practices](https://github.com/google/eng-practices) | `master`，仓库已归档 | **官方原始（历史参考）** | 完整：14 篇、11,611 词、54 个内部链接 0 断链 | ✅ 可用（仅限其自身主题） | 无 |
| 8 | `SOURCE-README.md` | Markdown | 下载脚本生成 | — | 本地说明 | 完整 | ⚠️ 仅作来源提示 | 其中“2025-11-21 归档”待核实 |
| 9 | `download_engineering_sources.ps1` + `README.md` | PowerShell / Markdown | 资料包自带 | — | 工具脚本 | 完整 | ⚠️ 仅用于理解下载方式 | 脚本将 ASVS 指向分支而非发布标签，将 SAMM 指向 `develop` |
| 10 | `engineering_standards_download_helper.zip` | ZIP | 资料包上层 | — | 工具脚本 | 仅含脚本与 README，3 个条目 | ❌ 不含标准数据 | 无 |

### 1.3 本轮补齐的官方文件

| 文件 | 格式 | 来源 URL | 版本/标识 | 字节数 | 完整性 |
|---|---|---|---|---|---|
| [NIST.SP.800-218.pdf](../sources/official/NIST.SP.800-218.pdf) | PDF | [NIST CSRC 下载地址](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf) | 800-218 v1.1，2022-02，36 页 | 739,891 | ✅ 文本型 PDF，可提取 107,685 字符 |
| [NIST.SP.800-218.ssdf-table.xlsx](../sources/official/NIST.SP.800-218.ssdf-table.xlsx) | XLSX | [CSRC 补充材料](https://csrc.nist.gov/files/pubs/sp/800/218/final/docs/nist.sp.800-218.ssdf-table.xlsx) | 官方 Table 1 | 50,039 | ✅ 42 任务、19 实践、28 条参考文献 |
| [ASVS-5.0.0-release-asset-en.csv](../sources/official/ASVS-5.0.0-release-asset-en.csv) | CSV | [ASVS 5.0.0 发布资产](https://github.com/OWASP/ASVS/releases/download/v5.0.0_release/OWASP_Application_Security_Verification_Standard_5.0.0_en.csv) | 5.0.0，CRLF 版本 | 105,446 | ✅ 345 行，内容与仓库版一致 |
| [NIST.SP.800-218.extracted.txt](../sources/derived/NIST.SP.800-218.extracted.txt) | 纯文本 | 由 PDF 提取 | 派生物 | 110,195 | ⚠️ 版面相关，不作为原文 |

---

## 2. 版本与来源可靠性

### 2.1 NIST SSDF（SP 800-218 v1.1）

**官方核对结果**（[CSRC 发布页](https://csrc.nist.gov/pubs/sp/800/218/final)，2026-11-25 读取）：

- 标题：*Secure Software Development Framework (SSDF) Version 1.1: Recommendations for Mitigating the Risk of Software Vulnerabilities*
- 发布日期：**2022 年 2 月**；DOI：`10.6028/NIST.SP.800-218`
- 取代：CSWP 13（2020-04-23）
- 文档历史：2021-09-30 草案 → **2022-02-03 正式版**
- 补充材料：官方提供 **Excel 版 SSDF 表**；另有 SP 800-218A（2024-07 正式版）

**本地材料判定**：

- 社区 Markdown 的标题、作者、DOI、日期与官方一致，但**缺少 Table 1**：文件第 436 行写的是 `See [nist-ssdf-practices.md](nist-ssdf-practices.md)`，该文件未下载；第 653 行注明 Appendix A “Removed in this Markdown Version”。全文检索到 **0 个任务编号**（`PO.x.y` 形式）。
- 因此该文件只能用于了解 SSDF 的背景、目的、术语和执行摘要，**不能用于提取 42 个任务或引用条款原文**。
- 本轮补齐的官方 PDF 元数据与 36 页正文一致（`/DOI Value = NIST.SP.800-218`、`/PublicationDate = February 2022`，创建时间 2022-01-31），可确认是正式版而非草案。
- 官方 Excel 表包含 4 个工作表：`SSDF`（42 任务）、`Groups`（4 个实践组）、`Practices`（19 个实践）、`References`（28 条）。任务分布：PO 13、PS 4、PW 16、RV 9。

**关键版本细节（容易误用）**：官方 PDF 的 Change Log 明确列出已退休标识 `PW.3`、`PW.3.1`、`PW.3.2`、`PW.4.3`、`PW.5.2`，并另记 “Deleted PW.4.5”。这些编号在 PDF 中仍会出现（作为 “Formerly …” 说明或变更日志），**不是现行任务**。现行任务以官方 Excel 表的 42 行为准。若只按 PDF 正则抓取编号，会多出已退休项。

### 2.2 OWASP ASVS 5.0.0

**官方核对结果**（[v5.0.0_release](https://github.com/OWASP/ASVS/releases/tag/v5.0.0_release)，2026-11-25 读取）：

- 发布名称：*OWASP Application Security Verification Standard 5.0.0*
- 发布时间：**2025-05-30**
- 发布资产包含 JSON、CSV、XML、PDF、DOCX、flat JSON、legacy 格式；其中 JSON 资产 149,407 字节，SHA-256 前 16 位 `bcdbec214d70abcf`
- 仓库中同时存在 **分支 `v5.0.0`**（`180622b1`）与 **标签 `v5.0.0_release`**（`5cf9b032`）。下载脚本使用的是分支，因此严格来说不是“发布标签”；但本轮比对显示两者文件逐字节一致。
- GitHub 的 `latest` 发布是一个**滚动重建的 bleeding edge 版本**（2026-11-24 生成，正文明确说明 “should be used for testing and preview purposes only … latest stable release is v5.0.0”）。**不能用 `latest` 代替 5.0.0。**

**本地材料判定**：

- JSON `Version = 5.0.0`，17 章、80 节、345 条要求；等级分布 L1 70、L2 183、L3 92；要求编号无重复。
- CSV 345 行，列名为 `chapter_id, chapter_name, section_id, section_name, req_id, req_description, L`；与 JSON 逐条比对：编号集合一致、描述零差异、等级零差异。
- 本地生成的 Markdown 渲染了 345 条、17 章，与 JSON 计数一致。
- 发布资产 CSV 与仓库 CSV 内容一致，差异仅为换行符（发布资产 346 个 CRLF；仓库版 347 个 LF），字节数差 346。

### 2.3 OWASP SAMM

**官方核对结果**（[owaspsamm/core v2.2.0](https://github.com/owaspsamm/core/releases/tag/v2.2.0)，2026-11-25 读取）：

- 最新发布：**v2.2.0**，发布时间 **2026-07-06**，附 `samm.tar.gz` 与 `SAMM_spreadsheet.xlsx`
- 官方模型页（[owaspsamm.org/model](https://owaspsamm.org/model/)）确认 5 个业务功能、15 个安全实践
- AI 指南由官方网站在 2026-10-13 提交（commit `10aa06f`），本地 Markdown 与官网仓库 `main` 分支文件 **SHA-256 完全一致**

**本地材料判定**：

- SAMM 模型以 YAML 维护，本地快照来自 `develop` 分支 `bc2b5474`。与 `v2.2.0` 对比：302 个文件全部存在，**仅 4 个活动文件各有一行行尾空格差异**（`relatedActivities:` 后的尾随空格），无语义差异（见 [ref-comparison.json](../audit/ref-comparison.json)）。
- 结构完整性：5 业务功能、15 实践、45 实践等级、30 流、3 成熟度等级、90 活动、90 问题、24 答案集；45 个实践等级各含 2 个活动；90 个活动各含 1 个问题；无重复 GUID；`function / practice / maturityLevel / stream / activity / answerSet / relatedActivities` 引用全部可解析。
- AI 指南是“官方社区指南”，不是 SAMM 模型正文；引用时必须区分。

### 2.4 Google Engineering Practices

**官方核对结果**（[GitHub API](https://api.github.com/repos/google/eng-practices)，2026-11-25 读取）：

- `archived = true`，默认分支 `master`，最后推送 `2024-09-19`
- 许可：仓库 `LICENSE` 为 **CC BY 3.0**，README 也写明 “CC-By 3.0 License”
- 仓库内容：14 篇 Markdown，集中在代码审查（Reviewer / Developer 两套指南），不是安全标准

**本地材料判定**：

- 完整：14 篇、11,611 词、54 个内部 Markdown 链接，0 断链
- 归档状态已确认；**具体归档日期待核实**。SOURCE-README 称 2025-11-21，但 GitHub API 只暴露 `archived` 布尔值，无法确认该日期。
- 研究时应作为**历史工程参考**，不能描述为持续更新标准，也不能当作安全合规标准。

### 2.5 权威性总表

| 资料 | 权威等级 | 可否作为规范原文 | 备注 |
|---|---|---|---|
| NIST SP 800-218 v1.1 官方 PDF | A（标准正文） | ✅ | 美国联邦政府作品，文档声明在美国不受版权保护 |
| NIST SSDF 官方 Excel 表 | A（标准正文的结构化副本） | ✅ | 与 PDF 的 42 个任务一致 |
| NIST 社区 Markdown | D（社区转录且不完整） | ❌ | 只可用于背景阅读 |
| ASVS 5.0.0 官方 JSON/CSV | A（标准正文） | ✅ | CC BY-SA 4.0（见仓库 `LICENSE.md`） |
| ASVS 本地生成 Markdown | C（派生物） | ❌ | 仅阅读便利 |
| SAMM 官方 YAML | A（模型源数据） | ✅ | CC BY-SA 4.0 |
| SAMM AI 指南 | B（官方指南） | ⚠️ 作为“指南”引用 | 非模型正文，不改变核心模型 |
| Google Engineering Practices | B（官方工程实践，已归档） | ⚠️ 作为历史参考 | CC BY 3.0；不是安全标准 |

---

## 3. 完整性与一致性检查

### 3.1 文件级检查

| 检查项 | 结果 |
|---|---|
| SHA-256 全量计算 | 336/336 完成 |
| 内容重复 | 0 组 |
| UTF-8 解码 | 333/333 文本文件通过 |
| BOM | 2 个（均为脚本生成物） |
| CRLF | 2 个（同上） |
| 损坏/截断 | 未发现；所有结构化文件均可解析 |
| 压缩包 | 上层 ZIP 仅含脚本与 README，不含重复数据 |

### 3.2 ASVS 三格式一致性

| 检查项 | JSON | CSV | Markdown |
|---|---|---|---|
| 要求数 | 345 | 345 | 345 |
| 章节数 | 17 | 17（由 `chapter_id` 去重） | 17 |
| 重复编号 | 0 | 0 | 0 |
| 描述差异 | — | **0** | 由 JSON 生成 |
| 等级差异 | — | **0** | 由 JSON 生成 |
| 等级分布 | L1 70 / L2 183 / L3 92 | 一致 | 一致 |

**结论**：三种格式没有内容差异；JSON 作为机器可读主源，CSV 作为表格核对源，Markdown 仅作阅读。

### 3.3 SAMM 结构化模型一致性

| 检查项 | 结果 |
|---|---|
| YAML 解析 | 302/302 成功，0 错误 |
| 业务功能 / 实践 / 实践等级 | 5 / 15 / 45 |
| 流 / 活动 / 问题 / 答案集 | 30 / 90 / 90 / 24 |
| 成熟度等级 | 3 |
| 重复 GUID | 0 |
| 断链引用 | 0 |
| 每个实践等级的活动数 | 45 个等级全部为 2（A/B） |
| 每个活动的问题数 | 90 个活动全部为 1 |
| 与 v2.2.0 的差异 | 4 个文件、各 1 行尾随空格，无语义差异 |

### 3.4 NIST：社区转录 vs 官方 PDF / Excel

| 检查项 | 社区 Markdown | 官方 PDF | 官方 Excel |
|---|---|---|---|
| 版本标识 | 1.1 / 2022-02 | 1.1 / 2022-02 | 1.1 |
| 实践数 | 0（未包含） | 19 | 19 |
| 任务数 | 0 | 42（现行） | 42 |
| 任务正文 | 缺失 | 有 | 有（结构化） |
| 参考文献 | 有 | 有 | 28 条 |
| Appendix A | 明确删除 | 有 | — |
| 可用于条款引用 | ❌ | ✅ | ✅（首选） |

**交叉验证**：对 Excel 中 42 个任务的摘要做“关键词存在性”检查，42/42 都能在 PDF 提取文本中找到对应词（PDF 换行/连字符导致无法做逐字子串匹配）。这只能证明“内容存在”，不等于逐字一致；条款原文仍以 Excel 表为准。

### 3.5 Google 仓库

| 检查项 | 结果 |
|---|---|
| Markdown 文件 | 14 |
| 总词数 | 11,611 |
| 内部 Markdown 链接 | 54，0 断链 |
| README / LICENSE | 均有 |
| 许可 | CC BY 3.0 |
| 仓库状态 | 已归档（API `archived=true`），最后推送 2024-09-19 |

### 3.6 检查项汇总

| 检查 | 通过 | 说明 |
|---|---|---|
| 文件可读、可解析 | ✅ | 无损坏文件 |
| 重复资料 | ✅ | 0 组 |
| 版本标识 | ✅ | 四套资料均可定位版本 |
| 官方/社区区分 | ✅ | 已在清单中逐项标注 |
| 格式间内容一致性 | ✅ | ASVS 三格式一致；SAMM 结构化完整；NIST Excel 与 PDF 任务数一致 |
| 官方发布标签对应 | ⚠️ | ASVS/SAMM 原下载指向分支；内容已核对，建议改用标签 |
| 归档日期 | ⚠️ | Google 归档状态确认，日期待核实 |

---

## 4. 可直接用于分析的文件

### A 级：可直接作为规范原文

| 文件 | 用途 | 建议 |
|---|---|---|
| `sources/official/NIST.SP.800-218.pdf` | SSDF 正文、目的、实践描述、变更日志 | 条款以任务编号 + Excel 行为定位 |
| `sources/official/NIST.SP.800-218.ssdf-table.xlsx` | 42 个任务、19 个实践、示例与参考文献 | **NIST 任务文字的首选来源** |
| `OWASP-ASVS-5.0.0-en.json` | 345 条要求、章节、等级 | ASVS 报告的主输入 |
| `OWASP-SAMM-core-YAML-source/core-develop/model/` | 5/15/45/30/90/90 模型 | SAMM 报告的主输入；引用文件路径 + GUID |
| `OWASP-SAMM-AI-Assisted-Development.md` | AI 辅助开发的逐流指南 | AI 章节的官方依据，标注为“指南” |
| `Google-Engineering-Practices-Markdown/.../review/` | 代码审查、CL 规范 | 作为历史工程参考 |

### B 级：辅助核对或派生物

| 文件 | 用途 | 限制 |
|---|---|---|
| `OWASP-ASVS-5.0.0-en.csv` | 表格化核对 | 与 JSON 一致，不额外提供信息 |
| `ASVS-5.0.0-release-asset-en.csv` | 发布资产核对 | 仅换行符不同 |
| `OWASP-ASVS-5.0.0-en.md` | 阅读便利 | 派生物，不引用 |
| `sources/derived/NIST.SP.800-218.extracted.txt` | 全文检索、页码定位 | 版面相关，可能丢失表格结构 |

### C 级：不可作为规范原文

| 文件 | 原因 |
|---|---|
| `NIST-SSDF-1.1-community-markdown.md` | 社区转录，缺 Table 1 与 Appendix A，0 个任务编号 |
| `SOURCE-README.md` | 下载脚本生成的说明，不是标准 |
| `download_engineering_sources.ps1` | 工具脚本 |

---

## 5. 缺失、差异与待核实

| # | 事项 | 影响 | 状态 | 建议 |
|---|---|---|---|---|
| 1 | NIST 社区 Markdown 缺 Table 1 与 Appendix A | **高**：无法提取 42 个任务 | ✅ 已解决 | 使用官方 PDF + 官方 Excel 表，社区版仅作背景 |
| 2 | NIST 官方不提供 Markdown | 中：需要 PDF/Excel 解析 | ✅ 已解决 | 以 Excel 为任务文字主源，PDF 为正文与变更日志 |
| 3 | ASVS 下载指向分支 `v5.0.0` 而非标签 `v5.0.0_release` | 中：版本可复现性弱 | ✅ 内容已验证一致 | 修改下载脚本，固定到 `v5.0.0_release` |
| 4 | SAMM 下载指向 `develop` 而非发布标签 | 中：版本可能漂移 | ✅ 语义已验证一致 | 固定到 `v2.2.0`，或记录 `develop` 提交号 |
| 5 | Google 归档日期无法核实 | 低：不影响内容 | ⚠️ 待核实 | 报告中只写“已归档”，不写具体日期 |
| 6 | 缺少 NIST SP 800-218A（AI Community Profile） | 中：AI 规范可参考 | ⏳ 待决策 | 建议作为 NIST 报告的可选增补；其范围是 AI 模型开发，不等于“AI 辅助写代码” |
| 7 | ASVS 的 PDF/DOCX/XML/flat JSON/映射文件未下载 | 低 | 忽略 | JSON 已足够；如需 v4.0.3→5.0.0 迁移映射，再单独取 |
| 8 | SAMM 官网 PDF 未下载 | 低 | 忽略 | YAML 为官方源数据，PDF 只是排版产物 |
| 9 | 社区版 Markdown 第 436 行引用的 `nist-ssdf-practices.md` 未下载 | 低 | 不需要 | 官方 Excel 已覆盖；如要研究社区转录差异，可另行获取 |
| 10 | 官方 PDF 的表格文本提取不完整 | 中：不能作为任务文字来源 | ⚠️ 已知 | 一律以 Excel 的 `SSDF` 工作表为准 |

### 关于 NIST SP 800-218A 的说明

官方页面（[CSRC SP 800-218A](https://csrc.nist.gov/pubs/sp/800/218/a/final)，2026-11-25 读取）显示：

- 标题：*Secure Software Development Practices for Generative AI and Dual-Use Foundation Models: An SSDF Community Profile*
- 正式发布日期：**2024 年 7 月**（草案 2024-04-29，正式 2024-07-26）
- 定位：在 SSDF 1.1 之上**增加**面向 AI 模型开发的实践、任务、建议与参考，不是 SSDF 1.1 的替代版本
- 适用对象：AI 模型生产者、使用模型的 AI 系统生产者、AI 系统采购者

它与本项目的“AI 辅助编程”（人用 AI 写软件）不是同一问题，但两者都属于“AI 参与软件生产”的风险面。是否纳入，需要你确认。

---

## 6. 第二阶段引用与写作约束

### 6.1 每类资料的引用格式

| 标准 | 引用格式（示例） | 精确定位 |
|---|---|---|
| NIST SSDF | `NIST SP 800-218 v1.1, Task PO.1.1` | 官方 Excel `SSDF` 工作表对应行（任务顺序即行号，PO.1.1 = 第 2 行，RV.3.4 = 第 43 行）；实践描述见 `Practices` 工作表 |
| OWASP ASVS | `OWASP ASVS 5.0.0, V6.2.1 (Level 2)` | JSON 路径 `Requirements[chapter].Items[section].Items[requirement]`；CSV 行按 `req_id` 定位 |
| OWASP SAMM | `OWASP SAMM v2.2.0, Design / Secure Architecture (D-SA), Stream D-SA-A, Level 2, Activity D-SA-2-A` | YAML 文件路径 + GUID（`model/activities/D-SA-2-A.yml`） |
| SAMM AI 指南 | `OWASP SAMM Guidance for AI-Assisted Development, §V-ST-B` | 官网锚点或 Markdown 标题 |
| Google | `Google eng-practices, review/developer/small-cls.md` | 文件路径 + 小节标题 |

### 6.2 硬性约束

1. **NIST 规范条文只引用官方 PDF/Excel**；不得把社区 Markdown 的措辞当作 NIST 原文。
2. **不得把 PDF 的 “Notional Implementation Examples” 当作强制要求**。SSDF 明确说明示例不是必须采用的方案；实践是结果导向的。
3. **不得把已退休的 NIST 编号当作现行任务**（`PW.3`、`PW.3.1`、`PW.3.2`、`PW.4.3`、`PW.5.2`、`PW.4.5`）。
4. **ASVS 必须保留等级（L1/L2/L3）**，不能把所有要求都标成 MUST；等级决定适用性。
5. **SAMM 是成熟度模型，不是要求清单**。SAMM 的活动/问题用于评估与改进，不应直接改写成“必须执行”的规则，除非明确标注这是本项目的工程决策。
6. **Google 材料只用于代码审查与变更管理**，不得引申为安全标准；需注明“已归档、历史参考”。
7. 每条规则都需要区分：标准原文要求 / 本项目工程决策 / 工具实现建议。

---

## 7. 第二阶段执行计划

第二阶段为“四份资料独立研究”，每份报告独立成文，不先做混合总结。

### 7.1 报告 01：NIST SSDF

- **输入**：官方 PDF（正文、变更日志）+ 官方 Excel（42 任务、19 实践、28 参考文献）
- **产出**：`analysis/01-NIST-SSDF.md`
- **重点**：
  - 4 个实践组（PO/PS/PW/RV）与 19 个实践、42 个任务的结构化清单
  - 每个任务：任务原文摘要、示例、参考标准映射、对应本项目规范域
  - 区分“结果要求”与“实现示例”
  - 对个人开发者：哪些任务是项目级可执行、哪些是组织级（如 PO.2 角色与培训）需要降级处理
  - 明确已退休编号，避免误引
- **验收**：42 个任务全覆盖；每个任务可定位到 Excel 行；不出现社区 Markdown 的措辞作为原文。

### 7.2 报告 02：OWASP ASVS

- **输入**：官方 JSON（345 条）
- **产出**：`analysis/02-OWASP-ASVS.md`
- **重点**：
  - 17 章结构与 345 条要求清单（按章、按等级）
  - 对个人项目：L1 基线、L2 推荐、L3 高保障的取舍
  - 身份认证、访问控制、输入验证、密钥与密码学、数据保护、API、文件处理、日志与错误、配置安全
  - 每条要求 → 可自动检查 / 需人工判断 / 仅设计约束
- **验收**：345 条全覆盖并可定位；等级不丢失；不把 ASVS 条款改写成比原文更宽或更严的要求。

### 7.3 报告 03：OWASP SAMM

- **输入**：官方 YAML + 官方 AI 指南
- **产出**：`analysis/03-OWASP-SAMM.md`
- **重点**：
  - 5 业务功能、15 实践、45 实践等级、90 活动的结构
  - 成熟度等级 1–3 的评估问题与答案集
  - AI 指南逐流（G/D/I/V/O）的要点：AI 风险偏好、Agent 指令文件、权限与自治级别、确定性门禁、AI 生成代码审查
  - 对个人开发者：把“组织级”实践降级为“个人级”检查清单，明确降级理由
- **验收**：不把成熟度模型写成强制要求；AI 指南与核心模型分开引用。

### 7.4 报告 04：Google Engineering Practices

- **输入**：14 篇 Markdown
- **产出**：`analysis/04-Google-Engineering-Practices.md`
- **重点**：
  - 代码审查标准（reviewer/standard.md）、审查关注点（looking-for.md）、导航（navigate.md）、速度（speed.md）、pushback
  - CL 描述（cl-descriptions.md）、小 CL（small-cls.md）、处理评论（handling-comments.md）、紧急情况（emergencies.md）
  - 对 AI 辅助开发的映射：大 diff、审查范围、变更描述、审查速度与质量
  - 明确其历史属性与适用范围
- **验收**：14 篇全覆盖；不把它当安全标准；引用到文件与小节。

### 7.5 统一交付与审核

- 每份报告必须包含任务书要求的 12 个部分：定位与目的、适用范围、核心概念、章节结构、主要要求与实践、典型风险、验证方法、自动化方式、对 AI 辅助开发的意义、对个人开发者的适用性、不适合照搬的内容、来源与条款引用。
- 第二阶段完成后先做一次**内部一致性检查**（编号、引用、等级、术语），再进入第三阶段交叉对照。
- 按项目要求安排**独立审核 Agent**：第二阶段结束（四份报告完成）后先对照原始资料做一次来源与条款复核；第四阶段（个人规范）完成后再做一次整体审核。重点查：遗漏、误读、伪造条款、强制/建议混淆、自动化方案可执行性。

### 7.6 建议的执行顺序

1. ASVS（结构最清晰，可先建立规则编号与字段模板）
2. NIST SSDF（任务级，补全流程与组织维度）
3. SAMM（成熟度与 AI 指南，补全评估与 AI 治理）
4. Google（审查与变更管理，补全协作规范）
5. 交叉对照（第三阶段）

---

## 8. 需要你确认的决策

1. **是否纳入 NIST SP 800-218A**（AI 的 SSDF Community Profile）作为 NIST 报告的可选增补？
   - 建议：纳入，但单独成节，明确其范围是“AI 模型开发”，不能直接等同于“AI 辅助编程”。
2. **项目目录位置**：当前为 `D:\AI\AI\dsh-blue\Personal-Software-Engineering-Playbook`。如需放到其他盘符或路径，请在第二阶段开始前说明。
3. **NIST 任务文字以官方 Excel 为准**是否确认？（建议确认；PDF 表格提取不适合做逐字引用。）
4. **是否允许在第二阶段为研究目的访问官方网页/仓库**（只读，不下载无关内容）？本轮已按此方式核对版本；若不允许，后续只能依赖本地文件，版本核对能力会下降。

---

## 附录 A：关键文件哈希（SHA-256）

| 文件 | 字节数 | SHA-256 |
|---|---|---|
| NIST.SP.800-218.pdf | 739,891 | `617746e553a9e2da49bfbd4eef0dfc3094758a39b869314e4173ac36605cde22` |
| NIST.SP.800-218.ssdf-table.xlsx | 50,039 | `f5729c4c6c792cbf6cfbea74eee7cc84c579b2109006fe3cbfa8934eb460bd55` |
| OWASP-ASVS-5.0.0-en.json | 149,407 | `bcdbec214d70abcfad9284a31d4f9e5134305831d628aad3aa85d7e26626cb35` |
| OWASP-ASVS-5.0.0-en.csv | 105,100 | `98c8fe911b9edb403af8ee05d3ce8201ecac2659e313b053890a62847cdcf680` |
| ASVS-5.0.0-release-asset-en.csv | 105,446 | `6124dba176dc563f66363a11ae0c47f9b86b8a4a84c66a793670bd196ed86cd5` |
| OWASP-SAMM-AI-Assisted-Development.md | 67,052 | `def2a4f6e884e0c5759b8a8679fa16dcc048d8f1414d8d25ba530c2100f00c75` |
| NIST-SSDF-1.1-community-markdown.md | 36,724 | `be9e7c0fc7e17a7a7da8a55d6add1ad8875eb7fe9b0a943f9d803a9fe0509437` |
| OWASP-ASVS-5.0.0-en.md | 95,236 | `1a1a5a1b5838892c9aba438d1e131689150eb1b2ed30c0c8b80bfd6941518781` |

完整哈希见 [source-manifest.csv](../sources/source-manifest.csv)。

## 附录 B：审计产物索引

| 文件 | 内容 |
|---|---|
| [source-manifest.csv](../sources/source-manifest.csv) | 336 个文件的路径、扩展名、字节数、SHA-256、类型、修改时间 |
| [source-audit.json](../audit/source-audit.json) | ASVS、SAMM、NIST、Google 的解析结果与一致性检查 |
| [official-provenance.json](../sources/official-provenance.json) | 补充官方文件的来源、许可、检索时间、哈希 |
| [ref-comparison.json](../audit/ref-comparison.json) | ASVS 与 SAMM 本地快照对官方发布标签的比对 |
| [audit_source_pack.py](../tools/audit_source_pack.py) | 可复现审计脚本 |
| [compare_release_refs.py](../tools/compare_release_refs.py) | 发布标签比对脚本 |
| [write_provenance.py](../tools/write_provenance.py) | 生成 official-provenance.json 的来源记录脚本 |
