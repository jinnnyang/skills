# 认证与限制（2026-11-18 生产实测）

## 四条认证通道

| # | 凭证 | 携带位置 | 权限 |
|---|---|---|---|
| 1 | 面板会话 JWT | `Cookie: auth_token=<jwt>` | 全权限 |
| 2 | API Key（`sk-…`） | `Authorization: Bearer sk-…` | 需 `scopes` 含 `manage` 或 `admin` |
| 3 | CLI 访问令牌（`oma_…`） | `Authorization: Bearer oma_…` | `read` ⊂ `write` ⊂ `admin` |
| 4 | 内部服务令牌 | `x-omniroute-internal-service-token` + 回环 | 全权限（仅容器内部） |

适用面：`/api/*`，排除 `/api/v1/*`（推理面）与公开白名单（`/api/health`、`/api/monitoring/health`、`/api/auth/{login,logout,status}`、`/api/init`、`/api/settings/require-login`）。

## 自签 JWT 的细节

- 算法 HS256，密钥 = 服务器 `JWT_SECRET`（`docker exec omniroute printenv JWT_SECRET`）。
- 代码只 `jwtVerify(token, secret)`：**只校验签名与 `exp`，不校验其它 claim**。
- 面板登录签出的有效期 30 天；本技能默认签 1 天并进程内缓存。
- 结论：`JWT_SECRET` 泄露 = 完全接管，不亚于管理密码。

## CSRF / Origin

中央 authz 管线对「面板会话 + 写方法（POST/PUT/PATCH/DELETE）」要求：

- 合法 `Origin` 头，**或** 合法 `x-omniroute-csrf` 令牌（`/api/auth/csrf` 签发，TTL 10 分钟）。

关键实现细节：`validateBrowserMutationOrigin()` 在**没有 `Origin` 头时直接放行**。因此 curl / httpx / 本技能都不需要处理 CSRF；只有浏览器跨站写入会被拦。

## 权限矩阵（真实请求结果）

| 凭证 | `GET /api/combos` | `PUT /api/combos/<id>` | `POST /api/models/test` | `POST /v1/chat/completions` |
|---|---|---|---|---|
| 无凭证 | 401 `AUTH_001` | 401 | 401 | 401 |
| `oma_` read | 200 | 403 `AUTH_SCOPE: scope 'read' is insufficient; 'write' required` | 403 | — |
| `sk-` 无 scope | 403 `Invalid management token` | 403 | 403 | 200 |
| `sk-` manage | 200 | 200 | 200 | 200 |
| 面板 JWT | 200 | 200 | 200 | — |

`oma_` 的 scope 按 HTTP 方法推断：`GET/HEAD/OPTIONS → read`，写方法 → `write`。强制 `admin`（任何方法）的前缀：`/api/cli/tokens`、`/api/auth`、`/api/policy`、`/api/services`、`/api/mcp`；仅在写操作时要求 `admin`：`/api/providers`、`/api/cli-tools/apply`。

## 限制与坑

| 项 | 表现 |
|---|---|
| 管理 API 无独立限流 | 只有推理侧的并发队列参数（`RATE_LIMIT_MAX_WAIT_MS` 等）；批量任务自己控节奏 |
| 登录爆破锁 | 同 IP 15 分钟内失败 5 次 → 锁 15 分钟。脚本别用面板密码反复试 |
| API Key 不接受 URL 传参 | 管理路由只认请求头；`/api/v1/*` 才允许 query |
| `oma_` 进不去的路由 | `/api/services`、`/api/mcp` 等 spawn 进程的 LOCAL_ONLY 路由，admin scope 也不行 |
| `POST /api/models/test` | 每次真实调用上游，消耗 token/额度 |
| 明文 Key 只出现一次 | 库里只存 `key_hash`（SHA-256）与 `key_prefix`，无法反查 |
| 本机 curl 打 127.0.0.1 | 必须 `-H 'Host: aptapi.dev'` 且 `-k`，否则 nginx 400/证书错误 |
| SSH 不可用时 | 管理 API 可直连公网域名，是唯一管理通道（2026-11-18 实测） |
| 测试权限矩阵 | 只带一种凭证；cookie 与 Bearer 并存时 cookie 全权限会掩盖令牌限制 |

## 常见错误码

| 响应 | 含义 | 处理 |
|---|---|---|
| `401 AUTH_001 Authentication required` | 没带任何凭证 | 配置认证 |
| `403 AUTH_001 Invalid management token` | Key 有效但缺 `manage`/`admin` scope | `grant_scope(name, ["manage"])` |
| `403 AUTH_SCOPE: scope 'read' is insufficient; 'write' required` | `oma_` 令牌权限不足 | 换 write/admin 令牌 |
| `503 Service temporarily unavailable` | 认证后端（DB）异常 | 稍后重试，不要当成鉴权失败 |
