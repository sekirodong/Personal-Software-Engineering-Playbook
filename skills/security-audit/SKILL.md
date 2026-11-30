---
name: security-audit
description: "Audit an application or change for security weaknesses: secrets, authentication, authorization, injection, data protection, logging, TLS and dependencies, with severity and evidence. Use before release, after a security-relevant change, or when asked for a security review."
license: MIT
compatibility: "DSH; read-only audit plus artifacts/security-audit.md"
metadata:
  version: "1.0.0"
  rules: "SEC-001..SEC-015, DEP-001, DEP-002"
---

# Security Audit

## 适用场景

- 发布前安全检查。
- 认证、授权、密钥、数据访问、第三方集成变更后。
- 收到安全报告或怀疑存在漏洞。

## 执行条件

- 有明确审计范围（模块/端点/变更）。
- 可运行密钥扫描与依赖扫描；不能运行时必须标记为未验证。
- 不修改代码。

## 操作步骤

1. **建立资产与入口清单**：端点、认证方式、数据存储、外部调用、管理入口。
2. **密钥与配置**：
   ```powershell
   tools\bin\gitleaks.exe detect --no-git --source . -f json -r artifacts\gitleaks.json
   ```
   检查 `.env` 是否被跟踪、前端产物是否含服务端密钥。
3. **认证与会话**：密码 KDF、限速、会话 Cookie 属性、登出与过期。
4. **授权**：逐端点核对服务端检查；构造越权用例（IDOR、角色提升）。
5. **注入**：SQL/命令/LDAP/XPath/模板；检查字符串拼接与危险 sink。
6. **数据保护**：传输 TLS、存储加密、日志与错误是否泄露。
7. **依赖**：
   ```powershell
   python automation/dep_scan.py --file requirements.txt
   ```
8. **输出**：`artifacts/security-audit.md`，发现按严重度排序，附规则 ID、证据、修复建议、未验证项。

## 严重度定义

| 级别 | 判定 |
|---|---|
| 严重 | 可直接导致凭据泄露、远程执行、越权访问全部数据 |
| 高 | 可导致越权、注入、敏感数据泄露，需要特定条件 |
| 中 | 防御纵深缺失、信息泄露、配置弱点 |
| 低 | 加固建议，无直接可利用路径 |

## 检查项目

- [ ] 无硬编码密钥；`.env` 未被跟踪
- [ ] 密码使用批准 KDF
- [ ] 登录有限速/反自动化
- [ ] 授权在服务端强制执行
- [ ] 查询参数化，无命令注入
- [ ] 输出编码，无直接 HTML/JS 拼接
- [ ] Cookie 属性正确
- [ ] 外部通信 TLS + 证书校验
- [ ] 日志无敏感信息；错误不泄露堆栈
- [ ] 依赖无未处置 HIGH/CRITICAL
- [ ] 高风险操作有审批与审计记录

## 需要读取的规范资料

- `docs/standards/rules.yaml`（SEC/DEP 规则及来源）
- `AGENTS.md`（项目安全要求）
- 认证与数据访问代码、配置、依赖清单

## 工具调用要求

- 只读代码；可运行 gitleaks、dep_scan、pytest、ruff。
- 可写：`artifacts/security-audit.md`、扫描原始结果。
- 不得利用漏洞做破坏性测试；不得访问生产数据。

## 验收标准

- 覆盖认证、授权、注入、密钥、数据、日志、依赖。
- 每个发现可复现或有明确证据；区分已确认与推测。
- 未验证项单独列出，不用“整体安全”概括。
- 不与代码审查结论重复冒充独立审计。

## 失败处理

- 工具不可用：标记 `degraded`，改人工检查并说明覆盖不足。
- 发现严重漏洞：立即报告，建议停止发布；不自行利用验证。
- 范围不足：列出未覆盖模块，不做过度结论。
