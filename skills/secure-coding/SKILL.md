---
name: secure-coding
description: "Implement code changes with security defaults: secrets from env, parameterized SQL, output encoding, server-side authorization, safe cookies/TLS, non-sensitive logs and generic errors. Use when writing or modifying application code, especially auth, database, API clients and configuration."
license: MIT
compatibility: "DSH; edit, run tests and gate"
metadata:
  version: "1.0.0"
  rules: "SEC-001..SEC-015, DEP-001, QUA-001, QUA-002, AIA-002"
---

# Secure Coding

## 适用场景

- 编写或修改业务代码、接口、数据访问、配置。
- 接触认证、授权、密钥、第三方 API、日志、错误处理。
- 修复安全问题或添加安全测试。

## 执行条件

- 已阅读 `AGENTS.md`、`plan.md`（如有）与 `docs/standards/rules.yaml`。
- 工作区干净或明确知道当前未提交改动。
- 高风险变更**必须在执行前获得真实人工授权**（已签名且未过期的 `artifacts/approval.json` 或宿主原生单次确认）；若发现拟改文件超出已批准范围或 `plan.md` 已变动，必须立刻停下重新申请授权。
- AI 严禁创建、修改或伪造 `artifacts/approval.json`。

## 操作步骤

1. **读规则**：加载项目规则中 enforcement=gate 的条目，确认检查范围。
2. **读现状**：找到相似实现、工具函数、配置读取方式；复用而非新建。
3. **最小实现**：一次只做一个功能；不改无关文件，不做全仓库格式化。
4. **默认安全写法**：
   - 秘密：`os.environ["KEY"]`，缺失即失败；不提供硬编码默认值。
   - SQL：占位符 `?`/`%s` 或 ORM；禁止 f-string 拼 SQL。
   - 输出：使用框架转义；禁止把不可信数据直接拼进 HTML/JS。
   - 授权：每个受保护端点显式检查；不依赖前端隐藏。
   - Cookie：`HttpOnly`、`Secure`、`SameSite`。
   - 外部调用：HTTPS、证书校验、超时、重试上限。
   - 日志：只记录事件与标识，不记录密码/token/完整密钥。
   - 错误：对外通用信息，详细堆栈只进日志。
5. **写测试**：正向 + 拒绝路径（未认证、越权、非法输入、外部失败）。
6. **本地验证**：
   ```powershell
   python automation/gate.py --all
   ```
7. **报告**：变更文件、行为、验证命令与结果、遗留风险。

## 禁止模式（出现即停止并修正）

- `API_KEY = "sk-..."`、`password = "..."`、连接串含密码
- `"SELECT ... " + user_input`、`f"SELECT ... {user_input}"`
- `eval(`、`exec(`、`subprocess(..., shell=True)` 拼接外部输入
- `innerHTML =` 拼接不可信数据
- `verify=False`、`http://` 外部端点
- `debug=True`、回显 `traceback`
- `logger.info(password/token)`

## 检查项目

- [ ] 密钥来自环境变量，缺失时失败而非回退到默认值
- [ ] SQL 使用占位符/ORM，无字符串拼接
- [ ] 输出使用框架转义，无直接 HTML/JS 拼接
- [ ] 受保护端点有服务端授权检查
- [ ] Cookie 设置 HttpOnly/Secure/SameSite
- [ ] 外部调用 HTTPS + 证书校验 + 超时
- [ ] 日志无敏感字段
- [ ] 生产错误不暴露堆栈
- [ ] 新增行为有正向与拒绝路径测试

## 需要读取的规范资料

- `docs/standards/rules.yaml`：SEC-001–SEC-015、DEP-001、QUA-001/002
- `AGENTS.md`：项目安全要求与高风险路径
- 相关测试与现有工具函数

## 工具调用要求

- 可写：业务代码、测试、`.env.example`（仅占位）。
- 必须运行：`python automation/gate.py --all`；失败不得宣称完成。
- 不得：提交 `.env`、安装未批准依赖、改门禁配置绕过检查。

## 验收标准

- 门禁通过（密钥、静态检查、测试、依赖）。
- 新增/修改行为有对应测试，拒绝路径被覆盖。
- 无禁止模式；配置从环境读取。
- 交付说明包含验证证据与未覆盖项。

## 失败处理

- 门禁失败：按输出定位修复；不得跳过或禁用规则。
- 依赖漏洞无法升级：记录豁免理由与风险，交人工决定。
- 需求与安全冲突：停止并说明取舍，不默默降低安全要求。
- 发现范围外漏洞：记录报告，不擅自扩大修改。
