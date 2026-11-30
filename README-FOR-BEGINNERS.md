# 从这里开始（三份文档）

原来的 885 行通俗说明已经拆成三份，按需要看：

| 文档 | 什么时候看 | 大概长度 |
|---|---|---|
| [QUICK-START.md](QUICK-START.md) | **第一次用、只想赶紧跑起来** | 一页 |
| [USER-GUIDE.md](USER-GUIDE.md) | 日常开发：什么时候做方案、跑检查、审查、提交 | 中等 |
| [TECHNICAL-REFERENCE.md](TECHNICAL-REFERENCE.md) | 想知道原理、工具配置、错误细节、限制 | 较长 |

## 如果你只读一份

读 [QUICK-START.md](QUICK-START.md)。它包含：

- 一次性安装工具；
- 新建项目；
- 让 DSH 开发；
- 跑检查；
- 提交。

## 三句话先记住

1. **AGENTS.md 和 Skills 是提醒，不是强制。** 真正会拦你的是 Git Hook 和门禁脚本；审批文件只是流程记录，不能证明是真人批准的。
2. **门禁只有 PASS / WARN / FAIL / SKIP / DEGRADED 五种状态。** WARN 不拦，FAIL 才拦，DEGRADED 不算通过。
3. **这套东西不能保证没有安全问题。** 它只拦已知的常见错误；完整限制见 [TECHNICAL-REFERENCE.md](TECHNICAL-REFERENCE.md) 和 [docs/KNOWN-LIMITATIONS.md](docs/KNOWN-LIMITATIONS.md)。

## 原文档

拆分前的 885 行版本保留在 [docs/archive/README-FOR-BEGINNERS-v1.md](docs/archive/README-FOR-BEGINNERS-v1.md)，仅作历史参考。
