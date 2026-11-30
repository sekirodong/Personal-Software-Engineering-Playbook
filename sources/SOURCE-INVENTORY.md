# 资料来源清单（SOURCE INVENTORY）

本文件是 [第一阶段审计报告](../analysis/00-source-inventory.md) 的配套来源清单，用于人工核对“版本—来源—哈希”。

- 原始资料目录：`开发协议/engineering_standards_download_helper/engineering_source_helper/engineering-standards-sources/`（只读，未修改）
- 全量机器清单：[source-manifest.csv](source-manifest.csv)（336 个文件）
- 补充官方文件：[official-provenance.json](official-provenance.json)
- AUDIT JSON：[source-audit.json](../audit/source-audit.json)

## 1. 标准正文与官方结构化资料

| 资料 | 本地路径 | 版本 / 引用 | 来源 | SHA-256 | 许可 |
|---|---|---|---|---|---|
| NIST SSDF 1.1 正文 | `sources/official/NIST.SP.800-218.pdf` | SP 800-218 v1.1，2022-02，36 页 | [NIST CSRC](https://csrc.nist.gov/pubs/sp/800/218/final) · [PDF](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-218.pdf) | `617746e553a9e2da49bfbd4eef0dfc3094758a39b869314e4173ac36605cde22` | 美国联邦政府作品；文档声明在美国不受版权保护 |
| NIST SSDF 任务表 | `sources/official/NIST.SP.800-218.ssdf-table.xlsx` | 官方 Table 1：42 任务 / 19 实践 / 28 参考文献 | [CSRC 补充材料](https://csrc.nist.gov/files/pubs/sp/800/218/final/docs/nist.sp.800-218.ssdf-table.xlsx) | `f5729c4c6c792cbf6cfbea74eee7cc84c579b2109006fe3cbfa8934eb460bd55` | 同上 |
| ASVS 5.0.0 JSON | `OWASP-ASVS-5.0.0-en.json` | 5.0.0；17 章 / 80 节 / 345 条 | [OWASP/ASVS v5.0.0_release](https://github.com/OWASP/ASVS/releases/tag/v5.0.0_release)（仓库 `5.0/docs_en/`） | `bcdbec214d70abcfad9284a31d4f9e5134305831d628aad3aa85d7e26626cb35` | CC BY-SA 4.0 |
| ASVS 5.0.0 CSV | `OWASP-ASVS-5.0.0-en.csv` | 5.0.0；345 行 | 同上 | `98c8fe911b9edb403af8ee05d3ce8201ecac2659e313b053890a62847cdcf680` | CC BY-SA 4.0 |
| ASVS 5.0.0 发布资产 CSV | `sources/official/ASVS-5.0.0-release-asset-en.csv` | 5.0.0；与仓库版仅换行符不同 | [发布资产](https://github.com/OWASP/ASVS/releases/download/v5.0.0_release/OWASP_Application_Security_Verification_Standard_5.0.0_en.csv) | `6124dba176dc563f66363a11ae0c47f9b86b8a4a84c66a793670bd196ed86cd5` | CC BY-SA 4.0 |
| SAMM 核心模型 | `OWASP-SAMM-core-YAML-source/core-develop/` | `develop` @ `bc2b5474`；与 `v2.2.0` 语义一致 | [owaspsamm/core](https://github.com/owaspsamm/core) · [v2.2.0](https://github.com/owaspsamm/core/releases/tag/v2.2.0)（2026-07-06） | 302 个文件，逐文件哈希见 manifest | CC BY-SA 4.0 |
| SAMM AI 指南 | `OWASP-SAMM-AI-Assisted-Development.md` | 与官网 `main` 一致；最后提交 2026-10-13（`10aa06f`） | [官网页面](https://owaspsamm.org/docs/guides/ai-assisted-development/) · [Markdown 源](https://raw.githubusercontent.com/owaspsamm/website/main/content/en/docs/guides/ai-assisted-development.md) | `def2a4f6e884e0c5759b8a8679fa16dcc048d8f1414d8d25ba530c2100f00c75` | CC BY-SA 4.0 |
| Google Engineering Practices | `Google-Engineering-Practices-Markdown/eng-practices-master/` | `master`；仓库已归档 | [github.com/google/eng-practices](https://github.com/google/eng-practices) | 14 个 Markdown，逐文件哈希见 manifest | CC BY 3.0 |

## 2. 社区转录与派生物（不得作为规范原文）

| 文件 | 性质 | 结论 |
|---|---|---|
| `NIST-SSDF-1.1-community-markdown.md` | 社区转录（time4tea/nist-ssdf-markdown） | 缺 Table 1 与 Appendix A；0 个任务编号；只能读背景 |
| `OWASP-ASVS-5.0.0-en.md` | 本地脚本从官方 JSON 生成 | 345 条与 JSON 一致；仅阅读便利 |
| `sources/derived/NIST.SP.800-218.extracted.txt` | pypdf 从官方 PDF 提取 | 版面相关；检索用，不作为原文 |

## 3. 版本核对记录

| 标准 | 核对方式 | 结论 |
|---|---|---|
| NIST SSDF | CSRC 发布页：发布 2022-02、DOI 10.6028/NIST.SP.800-218、取代 CSWP 13、正式版 2022-02-03 | 1.1 为当前正式版；另有 SP 800-218A（2024-07）为 AI Community Profile |
| ASVS | GitHub Release `v5.0.0_release`：2025-05-30 发布；`latest` 是滚动 bleeding edge | 以 `v5.0.0_release` 为准；本地文件与发布标签逐字节一致 |
| SAMM | GitHub Release `v2.2.0`：2026-07-06；`develop` @ `bc2b5474` | 本地与 v2.2.0 仅 4 处尾随空格差异 |
| Google | GitHub API：`archived=true`、最后推送 2024-09-19、许可证 CC BY 3.0 | 已归档；**归档具体日期待核实** |

## 4. 快速校验

```powershell
# 校验单个文件
Get-FileHash -Algorithm SHA256 "sources\official\NIST.SP.800-218.pdf"

# 重新生成全量清单与审计结果
$py = "C:\Users\10794\.dsh\dsh-runtimes\dsh-next-primary-runtime\dependencies\python\python.exe"
& $py tools\audit_source_pack.py --with-yaml
& $py tools\compare_release_refs.py
```

## 5. 重要提示

1. 官方 NIST 没有 Markdown 版本；本项目不再把社区 Markdown 当作 NIST 原文。
2. 官方 NIST Excel 表不含已退休任务（`PW.3`、`PW.3.1`、`PW.3.2`、`PW.4.3`、`PW.5.2`、`PW.4.5`），引用时不要误用这些编号。
3. ASVS 与 SAMM 的原始下载指向分支；本清单记录的是实际内容对应的发布标签与提交。
4. Google 仓库是历史参考，不是安全标准，也不代表当前 Google 内部实践。
