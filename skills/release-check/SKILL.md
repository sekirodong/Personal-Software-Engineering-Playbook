---
name: release-check
description: "Run the pre-release checklist: full gate, dependency and secret scan, migration and config review, rollback plan, changelog and required human approval. Use before tagging, deploying, or merging a release branch."
license: MIT
compatibility: "DSH; gate + read-only checks"
metadata:
  version: "1.0.0"
  rules: "REV-003, DEP-001, AIA-003, SEC-004, QUA-002, QUA-006"
---

# Release Check

## 适用场景

- 发布、部署、打 tag、合并 release 分支之前。
- 依赖升级、配置变更、数据库迁移之后。
- 需要确认“是否可以安全发布”。

## 执行条件

- 代码已合并到待发布分支，工作区干净。
- 有变更说明、迁移脚本、回滚方案。
- 高风险发布已获得人工批准。

## 操作步骤

1. **确认版本**：`git status`、`git log --oneline -20`、版本号与 tag 规则。
2. **全量门禁**：
   ```powershell
   python automation/gate.py --all
   ```
   保存 `artifacts/gate-*.json`。
3. **依赖与密钥**：
   ```powershell
   python automation/dep_scan.py --file requirements.txt
   tools\bin\gitleaks.exe detect --no-git --source . -f json -r artifacts\gitleaks.json
   ```
4. **迁移检查**：是否有破坏性变更、是否可回滚、是否备份。
5. **配置检查**：生产配置是否来自环境；`debug` 是否关闭；密钥是否就位（不读取值）。
6. **审查与加密审批核验**：确认 `artifacts/review.json` 存在且 reviewer ≠ author；高风险变更确认 `artifacts/approval.json` 通过 OpenSSH Ed25519 验签（`python automation/approve.py status`），且 `artifacts/approval-audit.jsonl` 有完整批准与门禁留痕。
7. **发布说明**：变更、风险、回滚步骤、已知问题。
8. **输出**：`artifacts/release-check.md` + 结论（可发布 / 阻断）。

## 发布阻断条件

- 门禁未通过或产物缺失
- 存在未处置的 HIGH/CRITICAL 依赖漏洞
- 发现任何疑似密钥
- 高风险变更无人工批准
- 无回滚方案或迁移不可逆且无备份
- 关键测试缺失或未运行

## 检查项目

- [ ] gate 全量通过并留痕
- [ ] 依赖扫描完成，豁免有记录
- [ ] 密钥扫描无发现
- [ ] 数据库迁移可回滚或有备份
- [ ] 生产配置与密钥注入方式确认
- [ ] review.json 有效
- [ ] approval.json 有效（如需要）
- [ ] 发布说明与回滚步骤完整
- [ ] 监控与告警可用

## 需要读取的规范资料

- `docs/standards/rules.yaml`：REV-003、DEP-001、AIA-003、SEC-004
- `AGENTS.md`：发布流程与高风险路径
- 迁移脚本、配置、变更说明

## 工具调用要求

- 可运行 gate、gitleaks、dep_scan、测试。
- 可写：`artifacts/release-check.md`。
- 不得执行部署、迁移、打 tag、推送；这些需要人工执行或批准。

## 验收标准

- 阻断条件逐项核对并有证据。
- 结论明确：可发布 / 阻断（列出原因）。
- 不把“本地能跑”当作发布依据。
- 人工批准与回滚方案已就位。

## 失败处理

- 任一阻断条件命中：停止发布，输出阻断清单。
- 无法验证生产配置：标记为人工确认项，不假设正确。
- 时间压力下要求跳过检查：拒绝，升级给人工决定。
