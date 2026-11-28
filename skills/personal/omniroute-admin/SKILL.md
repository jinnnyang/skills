---
name: omniroute-admin
description: 操作 OmniRoute 网关的管理 API —— 健康断言、combo 成员查询与增删、供应商连接清单、模型真实可用性探测、API Key 与 CLI 令牌管理、关键设置读写。当用户提到 OmniRoute、网关地址、combo / 路由组合、供应商连接、某个模型到底能不能用、管理 API 怎么调用、批量改成员或清理失效模型时使用。
---

# OmniRoute 管理（omniroute-admin）

直接调用管理 API 完成配置查看与修改，不需要 SSH、不需要浏览器。

## 先配置认证（三选一，一次即可）

管理 API 有三种凭证，按优先级自动选用（见 `references/auth-and-limits.md`）：

**首次使用（初始化）**：本技能不带任何默认网关地址与密钥。第一次运行前，先确认 `~/.omniroute-admin.json` 已存在且 `base`、`admin_key` 都不是占位符；没有就向用户索要网关地址和 API Key（或让用户自行填写），写好后再调任何命令。代码层面，`base` 为空时调用会直接报「网关地址未配置（首次使用）」。

| 方式 | 环境变量 | 说明 |
|---|---|---|
| manage scope 的 API Key | `OMNIROUTE_ADMIN_KEY=sk-…` | 长期自动化首选 |
| 面板会话 JWT（自签） | `OMNIROUTE_JWT_SECRET=…` | 服务器 `/opt/omniroute/.env` 里的 `JWT_SECRET`，**等价完全管理权** |
| 已有面板 cookie | `OMNIROUTE_AUTH_TOKEN=…` | 临时用 |

或写入 `~/.omniroute-admin.json`：

```json
{"base": "<网关地址，如 https://gateway.example.com>", "admin_key": "<sk-… 占位符，用户自行填入>", "verify_tls": true}
```

集群地址就是 `base` 本身（或 `OMNIROUTE_BASE` 环境变量）；首次使用必须先填真实地址。

## 缺少认证信息时：先问，不要自取

认证缺失（报「缺少认证信息：设置 OMNIROUTE_ADMIN_KEY、OMNIROUTE_JWT_SECRET…」）时，按顺序处理：

1. **先检查本地是否已有配置**：`~/.omniroute-admin.json` 存在且凭据非占位符 → 直接用，什么都不用问。
2. **没有就停下来问 user**：现成的 key（哪怕只记得「有」）、面板 cookie，或让 user 自己填 `~/.omniroute-admin.json`（agent 可先写好带占位符的模板）。**绝大多数情况 user 手里有现成凭证。**
3. **只在 user 明确同意后才走 SSH** 读服务器 `/opt/omniroute/.env` 取 `JWT_SECRET`。取回来的 secret 只放进程环境变量（内核重启即失），**严禁明文落盘**——曾因留了临时文件被要求整改。
4. **长期方案**（问一次即可）：`om.create_key("ops", scopes=["manage"])` 生成 manage key（明文只显示一次），写入 `~/.omniroute-admin.json`，此后不再依赖 SSH 与临时文件。

原则：SSH 是最后的引导手段，不是默认路径；`~/.omniroute-admin/` **目录**是写操作备份（无密钥），凭据只认 `~/.omniroute-admin.json` **文件**。

## 常用调用

```python
await omniroute_admin("health")                  # 断言 status=healthy 且 setupComplete=true
await omniroute_admin("combos")                  # 全部 combo：名称/策略/成员数
await omniroute_admin("members", "light")        # 某 combo 的成员清单
await omniroute_admin("providers")               # 供应商连接（provider/账号/启用/优先级/测试状态）
await omniroute_admin("probe", "light")          # 逐个真实探测该 combo 的成员是否可用
await omniroute_admin("keys")                    # API Key 元数据（不含明文）
await omniroute_admin("settings")                # hideAllProviders / hidePaidModels 等关键项
await omniroute_admin("probe_provider", "bai")   # 某供应商（该 Key）实际能用哪些模型
await omniroute_admin("checkup")                 # 一键体检（含真实探测，约 2~4 分钟）
await omniroute_admin("checkup", "fast")         # 只做静态检查，不调上游、不耗 token
```

细粒度函数（同一个模块）：

```python
om = omniroute_admin

om.combo("heavy")                                   # 单个 combo 的完整定义
om.set_combo_members("light", drop=["opencode-go/deepseek-v4-flash"])   # 改成员（自动备份）
om.set_combo_members("light", add=["bai/gemini-3.5-flash-lite"])
om.set_combo_members("norm", config_patch={"candidatePool": ["bai", "opencode-go"]})
om.dangling_members(om.members_of(om.combo("heavy")))   # 找出引用了不存在供应商的成员

om.probe(members=["bai/glm-5.3-flash", "volcengine-agent/minimax-m3"])   # 批量探测
om.test_model("bai", "glm-5.3-flash")               # 单模型真实调用

conn = om.add_connection("bai", "bai-key2", api_key="sk-…", priority=2)   # 加连接（Key 服务端加密）
om.sync_models(conn["id"])                          # 同步该 Key 的模型目录
om.probe_provider("bai")                            # 按这个 Key 探可用模型（不同 Key 权限可能不同）

om.create_key("ops", scopes=["manage"])             # 返回明文 key，只此一次
om.grant_scope("ops", ["manage"])
om.delete_key("ops", confirm=True)                  # 破坏性，必须 confirm
om.issue_cli_token("readonly", scope="read", days=1)
om.revoke_cli_token("<tok_id>", confirm=True)
om.patch_settings(hideAllProviders=True)

om.request("GET", "/api/any/endpoint")              # 其它端点直接调，认证自动带上
```

## 一键体检

```python
print(await omniroute_admin("checkup"))          # 完整版
print(await omniroute_admin.checkup(probe_models=False))   # 静态版
```

检查项与判读：

| 段 | 检查内容 | 判读 |
|---|---|---|
| `[健康]` | `status=healthy` 且 `setupComplete=true` | 任一不符即异常（`setupComplete:false` 会让面板 500） |
| `[连接]` | 连接总数、停用条数、`lastError` | 有 `lastError` 会列出前 5 条 |
| `[combo]` | 悬空模型引用、悬空 `candidatePool`、单供应商 combo | 前两项必须为 0；单供应商 = 无同行回退 |
| `[冗余]` | 有连接但 0 个 combo 引用的对话供应商 | `nvidia` 之类空转；工具类（`tavily-search`/`firecrawl`）不计 |
| `[探测]` | 去重成员逐个真实调用（按 `norm`/`light`/`heavy` 优先，默认上限 30） | 失败项逐个列出，并给出最慢 3 个 |
| `[结论]` | `✅ 无问题` / `⚠️ 有改进项` / `❌ 需要处理` | 悬空引用或探测失败 = ❌ |

探测会消耗上游 token；只想看配置是否干净时用 `"fast"`。

## 操作纪律

1. **写操作前先看现状**：`combos()` / `combo(name)` 确认成员；`set_combo_members` 会自动把改前定义备份到 `~/.omniroute-admin/backups/`。
2. **`probe` / `test_model` 会真实消耗上游 token**：只测要用的模型，别全目录盲扫。
3. **改完必须验证**：改成员后跑一次 `probe(combo_name=...)`，确认 0 失败。
4. **测权限时只带一种凭证**：cookie 与 Bearer 同时发送时 cookie 全权限会掩盖令牌限制（已踩过）。
5. **combo 里的 `candidatePool` 是供应商 id 列表**，空数组等于「不限供应商」；写错成不存在的 id 会静默失效。
6. 生产事故复盘与历史坑见项目文档 `OmniRoute SysOps Context/` 的 01/19/21/23 篇；供应商与模型实况见 24 篇，管理 API 细节见 25 篇。

## 参考

- `references/auth-and-limits.md` —— 四条认证通道、CSRF/Origin 规则、权限矩阵实测、常见错误码
- `references/endpoints.md` —— 常用端点与字段速查
