# Plan: 登录应用初始实现（模拟项目）

## 目标

实现一个最小 Web 应用后端，具备用户注册/登录、SQLite 存储、第三方 API 调用与密钥管理，并通过 playbook 门禁。

## 非目标

- 不做前端页面与真实部署。
- 不接真实第三方付费 API。
- 不做密码找回、MFA、限速中间件（记录为后续项）。

## 验收标准

- [ ] 密码使用 scrypt 存储，校验使用常量时间比较
- [ ] 登录成功创建随机会话；错误密码失败
- [ ] 查询全部参数化；注入字符串不能绕过
- [ ] 用户只能读取自己的资料（服务端校验）
- [ ] 第三方 API 仅允许 HTTPS，超时 5 秒，失败转 ApiError
- [ ] 缺少环境变量时启动失败，不回退到默认密钥
- [ ] pytest 全部通过；ruff 无 error；gitleaks 无发现

## 涉及文件与接口

- `app/settings.py`：环境变量加载
- `app/auth.py`：密码哈希、会话
- `app/db.py`：SQLite 访问
- `app/service.py`：注册、登录后资料读取与授权
- `app/api_client.py`：第三方 API 客户端
- `tests/*`

## 数据与迁移

- 首次启动执行 `CREATE TABLE IF NOT EXISTS`；无破坏性迁移。
- 回滚：删除本地 `app.db` 即可重建（仅模拟数据）。

## 安全与权限影响

- 认证：邮箱 + 密码（scrypt），会话令牌 32 字节随机。
- 授权：会话用户只能读取自己的资料。
- 密钥：`THIRD_PARTY_API_KEY`、`SESSION_SECRET` 只从环境读取。

## 风险与缓解

- 会话 24 小时过期；主动撤销与会话轮换记录为后续项。
- 无限速：记录为后续项。
- SQLite 并发有限：模拟项目可接受。

## 回滚方式

- 代码：`git revert` 本次提交。
- 数据：删除本地数据库文件，不影响其他系统。

## 验证计划（命令）

```powershell
python -m pytest -q
python automation/gate.py --all
```

## 需要人工批准的事项

- 本次为初始实现，涉及认证与密钥读取；已由项目所有者批准（见 artifacts/approval.json）。
