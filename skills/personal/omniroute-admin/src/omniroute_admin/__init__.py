"""OmniRoute 管理 API 客户端。

通过管理 API 只读查询与安全修改 OmniRoute 配置：健康、combo、供应商连接、
模型目录、模型可用性探测、API Key、CLI 令牌、设置。

认证（按优先级自动选择，任一即可）：
  1. ``OMNIROUTE_ADMIN_KEY`` / 配置文件 ``admin_key``    —— manage scope 的 sk- 密钥
  2. ``OMNIROUTE_JWT_SECRET`` / 配置文件 ``jwt_secret``  —— 自签 HS256 面板会话 JWT
  3. 配置文件 ``auth_token``                              —— 已有的面板 cookie

配置文件默认 ``~/.omniroute-admin.json``，可用 ``OMNIROUTE_ADMIN_CONFIG`` 覆盖::

    {"base": "https://gateway.example.com", "jwt_secret": "...", "verify_tls": true}
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time
from pathlib import Path
from typing import Any

import httpx

DEFAULT_BASE = ""  # 无默认地址：首次使用必须由用户在 ~/.omniroute-admin.json 配置
CONFIG_PATH = Path(os.environ.get("OMNIROUTE_ADMIN_CONFIG", str(Path.home() / ".omniroute-admin.json")))
BACKUP_DIR = Path(os.environ.get("OMNIROUTE_ADMIN_BACKUP_DIR", str(Path.home() / ".omniroute-admin" / "backups")))
TIMEOUT = 60.0

# 工具类供应商（搜索/抓取），不承接 chat 流量，因此「无 combo 引用」属正常，不计入空转告警。
TOOL_PROVIDERS = {"tavily-search", "firecrawl"}

_token_cache: dict[str, Any] = {}


class OmniRouteError(RuntimeError):
    """管理 API 返回非 2xx 时抛出，消息里带 code/message。"""


# ── 配置与认证 ────────────────────────────────────────────────────────────────


def config() -> dict[str, Any]:
    """读取生效配置（env 覆盖文件）。不返回密钥以外的任何多余字段。"""
    cfg: dict[str, Any] = {"base": DEFAULT_BASE, "verify_tls": True}
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text("utf-8")))
        except Exception as exc:  # 配置坏了要明确报出来，不要静默
            raise OmniRouteError(f"无法解析 {CONFIG_PATH}: {exc}") from exc
    for env_key, cfg_key in (
        ("OMNIROUTE_BASE", "base"),
        ("OMNIROUTE_ADMIN_KEY", "admin_key"),
        ("OMNIROUTE_JWT_SECRET", "jwt_secret"),
        ("OMNIROUTE_AUTH_TOKEN", "auth_token"),
    ):
        if os.environ.get(env_key):
            cfg[cfg_key] = os.environ[env_key]
    cfg["base"] = str(cfg.get("base") or DEFAULT_BASE).rstrip("/")
    if os.environ.get("OMNIROUTE_VERIFY_TLS"):
        cfg["verify_tls"] = os.environ["OMNIROUTE_VERIFY_TLS"].lower() not in {"0", "false", "no"}
    return cfg


def _b64u(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def mint_jwt(secret: str, ttl_seconds: int = 86400) -> str:
    """用 JWT_SECRET 自签面板会话 JWT（HS256）。

    OmniRoute 只校验签名与 exp，不校验其它 claim —— 因此 JWT_SECRET 等价于完全管理权限。
    """
    now = int(time.time())
    header = _b64u(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload = _b64u(json.dumps({"authenticated": True, "iat": now, "exp": now + ttl_seconds}, separators=(",", ":")).encode())
    signing_input = f"{header}.{payload}".encode()
    sig = _b64u(hmac.new(secret.encode(), signing_input, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def _auth_headers(cfg: dict[str, Any]) -> dict[str, str]:
    if cfg.get("admin_key"):
        return {"Authorization": f"Bearer {cfg['admin_key']}"}
    if cfg.get("auth_token"):
        return {"Cookie": f"auth_token={cfg['auth_token']}"}
    if cfg.get("jwt_secret"):
        cached = _token_cache.get("jwt")
        if cached and cached[0] - 120 > time.time():
            return {"Cookie": f"auth_token={cached[1]}"}
        token = mint_jwt(cfg["jwt_secret"])
        _token_cache["jwt"] = (time.time() + 86400, token)
        return {"Cookie": f"auth_token={token}"}
    raise OmniRouteError(
        "缺少认证信息：设置 OMNIROUTE_ADMIN_KEY、OMNIROUTE_JWT_SECRET，或写入 "
        f"{CONFIG_PATH}（auth_token / admin_key / jwt_secret 任一）"
    )


# ── HTTP 底座 ────────────────────────────────────────────────────────────────


def request(
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
    *,
    base: str | None = None,
    tries: int = 5,
) -> Any:
    """直接调用管理 API（路径以 /api/ 开头），返回解析后的 JSON。

    对网络抖动（TLS EOF / 连接重置）自动重试（默认 5 次，递增退避）；4xx/5xx 直接抛 OmniRouteError。
    """
    cfg = config()
    _base = base or cfg["base"]
    if not _base:
        raise OmniRouteError(
            "OmniRoute 网关地址未配置（首次使用）。请在 ~/.omniroute-admin.json 写入 "
            '{"base": "<网关地址>", "admin_key": "<sk-…>"，'
            "或设置 OMNIROUTE_BASE / OMNIROUTE_ADMIN_KEY 环境变量；地址与密钥向用户索要。"
        )
    url = _base + (path if path.startswith("/") else "/" + path)
    headers = {"Accept": "application/json", **_auth_headers(cfg)}
    if body is not None:
        headers["Content-Type"] = "application/json"

    last_error: Exception | None = None
    for attempt in range(tries):
        try:
            resp = httpx.request(
                method.upper(),
                url,
                headers=headers,
                json=body,
                timeout=TIMEOUT,
                verify=cfg.get("verify_tls", True),
            )
        except Exception as exc:  # 网络层
            last_error = exc
            time.sleep(1.5 * (attempt + 1))
            continue

        text = resp.text
        try:
            data = resp.json()
        except Exception:
            data = text
        if resp.status_code >= 400:
            detail = data.get("error") if isinstance(data, dict) else data
            raise OmniRouteError(f"{method.upper()} {path} -> HTTP {resp.status_code}: {detail}")
        return data

    raise OmniRouteError(f"{method.upper()} {path} 网络失败（已重试 {tries} 次）: {last_error}")


# ── 健康与版本 ───────────────────────────────────────────────────────────────


def health() -> dict[str, Any]:
    """健康检查（公开端点）。生产基线：status=healthy 且 setupComplete=True。"""
    return request("GET", "/api/monitoring/health")


def check_health() -> str:
    """健康断言：同时检查 status 与 setupComplete，返回可读结论。"""
    data = health()
    status = data.get("status")
    setup = data.get("setupComplete")
    problems = []
    if status != "healthy":
        problems.append(f"status={status!r}")
    if setup is not True:
        problems.append(f"setupComplete={setup!r}（False 会导致面板 500 / Minified React error #441，docker restart 可恢复）")
    return "OK healthy，setupComplete=true" if not problems else "异常: " + "；".join(problems)


# ── Combo ────────────────────────────────────────────────────────────────────


def combos() -> list[dict[str, Any]]:
    """所有 combo 的概要：名称、id、策略、成员列表。"""
    data = request("GET", "/api/combos")
    raw = data.get("combos", data) if isinstance(data, dict) else data
    if isinstance(raw, dict):
        raw = list(raw.values())
    out = []
    for combo in raw:
        out.append(
            {
                "name": combo.get("name"),
                "id": combo.get("id"),
                "strategy": combo.get("strategy"),
                "members": members_of(combo),
                "steps": combo.get("models") or [],
                "candidatePool": (combo.get("config") or {}).get("candidatePool") or [],
            }
        )
    return out


def members_of(combo: dict[str, Any]) -> list[str]:
    """提取 combo 的成员模型名（条数 >1 时即 `provider/model` 形式）。"""
    return [step.get("model") for step in (combo.get("models") or []) if step.get("model")]


def combo(name: str) -> dict[str, Any]:
    """按名称取单个 combo 的完整定义（名称 → id 自动解析）。"""
    for summary in combos():
        if summary["name"] == name:
            return request("GET", f"/api/combos/{summary['id']}")
    raise OmniRouteError(f"combo 不存在: {name}")


def _resolve_combo(name_or_id: str) -> dict[str, Any]:
    for summary in combos():
        if name_or_id in (summary["name"], summary["id"]):
            return summary
    raise OmniRouteError(f"combo 不存在: {name_or_id}")


def _model_entry(combo_name: str, member: str, weight: int = 0) -> dict[str, Any]:
    provider, _, model = member.partition("/")
    slug = (provider + "-" + model).replace("/", "-").replace(".", "-").lower()
    return {
        "id": f"{combo_name.replace('/', '-')}-{slug}",
        "kind": "model",
        "model": member,
        "providerId": provider,
        "weight": weight,
    }


def set_combo_members(
    name: str,
    *,
    members: list[str] | None = None,
    add: list[str] | None = None,
    drop: list[str] | None = None,
    config_patch: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """改写 combo 的成员（`provider/model` 形式），改前自动备份到 BACKUP_DIR。

    参数：
      members      —— 直接给出完整成员列表（覆盖式）
      add / drop   —— 增量增删（与 members 互斥）
      config_patch —— 需要同时修改 config（如 candidatePool）时传入，局部合并

    返回 {"combo": 名称, "before": [...], "after": [...], "backup": 路径}
    """
    if members is not None and (add or drop):
        raise OmniRouteError("members 与 add/drop 不能同时使用")

    summary = _resolve_combo(name)
    current = request("GET", f"/api/combos/{summary['id']}")
    before = members_of(current)

    if members is not None:
        after = list(dict.fromkeys(members))
    else:
        after = [m for m in before if m not in set(drop or [])]
        for extra in add or []:
            if extra not in after:
                after.append(extra)

    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    backup = BACKUP_DIR / f"{time.strftime('%Y%m%dT%H%M%S')}-{summary['name'].replace('/', '-')}.json"
    backup.write_text(json.dumps(current, ensure_ascii=False, indent=1), encoding="utf-8")

    body: dict[str, Any] = {"models": [_model_entry(summary["name"], m) for m in after]}
    if config_patch:
        body["config"] = {**(current.get("config") or {}), **config_patch}
    request("PUT", f"/api/combos/{summary['id']}", body)
    return {"combo": summary["name"], "before": before, "after": after, "backup": str(backup)}


def dangling_members(members: list[str], live_providers: set[str] | None = None) -> list[str]:
    """找出引用了不存在供应商的成员（传入 live_providers 时按其判断）。"""
    live = live_providers or {c["provider"] for c in providers()}
    return [m for m in members if m.split("/", 1)[0] not in live]


# ── 供应商连接 ───────────────────────────────────────────────────────────────


def providers() -> list[dict[str, Any]]:
    """供应商连接列表（provider / 名称 / 是否启用 / 优先级 / 测试状态）。"""
    data = request("GET", "/api/providers")
    raw = data
    for key in ("connections", "providers", "data"):
        if isinstance(data, dict) and isinstance(data.get(key), list):
            raw = data[key]
            break
    out = []
    for conn in raw if isinstance(raw, list) else []:
        out.append(
            {
                "provider": conn.get("provider"),
                "name": conn.get("name") or conn.get("displayName"),
                "isActive": conn.get("isActive", conn.get("is_active")),
                "priority": conn.get("priority"),
                "testStatus": conn.get("testStatus") or conn.get("test_status"),
                "lastError": conn.get("lastError") or conn.get("last_error"),
            }
        )
    return out


# ── 模型目录与可用性 ────────────────────────────────────────────────────────


def models() -> list[dict[str, Any]]:
    """当前可用模型目录（/api/models，只含有活动连接的供应商）。"""
    data = request("GET", "/api/models")
    raw = data.get("models", data) if isinstance(data, dict) else data
    if isinstance(raw, dict):
        raw = list(raw.values())
    return raw


def synced_models(provider: str | None = None) -> Any:
    """供应商同步目录（上游真实模型清单）。不传 provider 则返回 all。"""
    path = "/api/synced-available-models"
    if provider:
        path += f"?provider={provider}"
    return request("GET", path)


def test_model(provider: str, model: str, *, connection_id: str | None = None) -> dict[str, Any]:
    """真实调用一次上游模型（会消耗 token）：返回 status / latencyMs / error。

    同供应商有多条连接（不同 Key）时必须传 connection_id —— 否则会按路由规则落到
    任意一条连接上，测的就不是你想测的那把 Key。
    """
    body: dict[str, Any] = {"providerId": provider, "modelId": model}
    if connection_id:
        body["connectionId"] = connection_id
    return request("POST", "/api/models/test", body)


def probe(members: list[str] | None = None, *, combo_name: str | None = None, pause: float = 0.4) -> dict[str, Any]:
    """批量探测成员可用性，返回 {"ok": [...], "failed": [...]}。

    members 传 `provider/model` 列表；或传 combo_name 探测该 combo 的去重成员。
    逐个串行执行（管理 API 无独立限流，但上游有），每个之间 sleep pause 秒。
    """
    targets = members
    if targets is None:
        if not combo_name:
            raise OmniRouteError("需要 members 或 combo_name")
        targets = members_of(combo(combo_name))
    targets = list(dict.fromkeys(targets))

    ok: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    for member in targets:
        provider, _, model = member.partition("/")
        if not model:
            failed.append({"member": member, "error": "缺少 provider/ 前缀"})
            continue
        try:
            result = test_model(provider, model)
        except OmniRouteError as exc:
            failed.append({"member": member, "error": str(exc)})
            time.sleep(pause)
            continue
        if result.get("status") == "ok":
            ok.append({"member": member, "latencyMs": result.get("latencyMs")})
        else:
            failed.append({"member": member, "error": str(result.get("error"))[:160]})
        time.sleep(pause)
    return {"ok": ok, "failed": failed, "total": len(targets)}


# ── API Key 与 CLI 令牌 ──────────────────────────────────────────────────────


def keys() -> list[dict[str, Any]]:
    """API Key 列表（只返回元数据，永远不含明文与 hash）。"""
    data = request("GET", "/api/keys")
    raw = data.get("keys", data) if isinstance(data, dict) else data
    if isinstance(raw, dict):
        raw = list(raw.values())
    keep = ("id", "name", "scopes", "modelAccessMode", "allowedCombos", "createdAt", "lastUsedAt")
    return [{k: key.get(k) for k in keep if k in key} for key in raw if isinstance(key, dict)]


def create_key(name: str, scopes: list[str] | None = None) -> dict[str, Any]:
    """新建 API Key，返回的 key 字段是**唯一一次**的明文，请即刻转存。"""
    created = request("POST", "/api/keys", {"name": name})
    if scopes:
        request("PATCH", f"/api/keys/{created['id']}", {"scopes": scopes})
        created["scopes"] = scopes
    return created


def grant_scope(name_or_id: str, scopes: list[str]) -> dict[str, Any]:
    """给已有 Key 追加 scope（如 ["manage"]）；管理 API 需要 manage 或 admin。"""
    key_id = _resolve_key(name_or_id)
    request("PATCH", f"/api/keys/{key_id}", {"scopes": scopes})
    return {"id": key_id, "scopes": scopes}


def delete_key(name_or_id: str, *, confirm: bool = False) -> dict[str, Any]:
    """删除 API Key。破坏性操作，必须显式 confirm=True。"""
    if not confirm:
        raise OmniRouteError("删除 Key 需要 confirm=True")
    key_id = _resolve_key(name_or_id)
    request("DELETE", f"/api/keys/{key_id}")
    return {"deleted": key_id}


def _resolve_key(name_or_id: str) -> str:
    for key in keys():
        if name_or_id in (key.get("name"), key.get("id")):
            return key["id"]
    raise OmniRouteError(f"API Key 不存在: {name_or_id}")


def cli_tokens() -> list[dict[str, Any]]:
    """CLI 访问令牌（oma_…）列表，含 revokedAt。"""
    data = request("GET", "/api/cli/tokens")
    raw = data.get("tokens", data) if isinstance(data, dict) else data
    return raw if isinstance(raw, list) else []


def issue_cli_token(name: str, scope: str = "read", days: int = 1) -> dict[str, Any]:
    """签发 oma_ 令牌（read ⊂ write ⊂ admin）。返回 token 明文，只此一次。"""
    return request("POST", "/api/cli/tokens", {"name": name, "scope": scope, "expiresInDays": days})


def revoke_cli_token(token_id: str, *, confirm: bool = False) -> dict[str, Any]:
    """吊销 oma_ 令牌（幂等）。破坏性操作，必须显式 confirm=True。"""
    if not confirm:
        raise OmniRouteError("吊销令牌需要 confirm=True")
    request("DELETE", f"/api/cli/tokens/{token_id}")
    return {"revoked": token_id}


# ── 设置 ────────────────────────────────────────────────────────────────────


def settings() -> dict[str, Any]:
    """读设置（只挑常用项返回，避免整份配置刷屏）。"""
    data = request("GET", "/api/settings")
    interesting = (
        "hideAllProviders",
        "hideNoauthProviders",
        "hidePaidModels",
        "requireLogin",
        "cloudEnabled",
        "stickyRoundRobinLimit",
    )
    return {k: data.get(k) for k in interesting if k in data} if isinstance(data, dict) else {}


def patch_settings(**changes: Any) -> dict[str, Any]:
    """局部修改设置，例如 patch_settings(hideAllProviders=True)。"""
    return request("PATCH", "/api/settings", changes)


# ── 统一入口（CLI / 便捷调用） ──────────────────────────────────────────────


def run(action: str = "health", target: str = "", confirm: bool = False) -> str:
    """OmniRoute 管理操作入口。

    action:
      health            健康断言（默认）
      combos            combo 概览
      combo <name>      单个 combo 的成员
      providers         供应商连接
      models            模型目录
      members <combo>   该 combo 去重后的成员清单
      probe <combo>     逐个真实探测该 combo 的成员是否可用
      keys              API Key 元数据
      settings          关键设置项
      probe_provider <供应商>  该供应商（该 Key）实际能用哪些模型
      checkup           一键体检（健康 + 连接 + 悬空引用 + 冗余 + 成员可用性）
                        target 可传 "fast" 只做静态检查（不探测，不消耗 token）

    示例：
      await omniroute_admin("health")
      await omniroute_admin("probe", "light")
      await omniroute_admin.set_combo_members("light", drop=["opencode-go/deepseek-v4-flash"])
    """
    if action == "health":
        return check_health()
    if action == "combos":
        return "\n".join(f"{c['name']:<20} {c['strategy'] or '':<18} {len(c['members'])} 成员" for c in combos())
    if action == "combo":
        return "\n".join(members_of(combo(target)))
    if action == "members":
        return "\n".join(members_of(combo(target)))
    if action == "providers":
        return "\n".join(
            f"{p['provider']:<20} {str(p['name']):<16} active={p['isActive']} prio={p['priority']} status={p['testStatus']}"
            for p in providers()
        )
    if action == "models":
        return "\n".join(f"{m.get('provider'):<20} {m.get('model')}" for m in models())
    if action == "probe":
        result = probe(combo_name=target)
        lines = [f"探测 {result['total']} 个成员：可用 {len(result['ok'])}，失败 {len(result['failed'])}"]
        lines += [f"  OK   {item['member']} ({item.get('latencyMs')} ms)" for item in result["ok"]]
        lines += [f"  FAIL {item['member']}: {item['error']}" for item in result["failed"]]
        return "\n".join(lines)
    if action == "keys":
        return "\n".join(f"{str(k.get('name')):<28} {k.get('scopes')} id={k.get('id')}" for k in keys())
    if action == "settings":
        return json.dumps(settings(), ensure_ascii=False)
    if action == "probe_provider":
        if not target:
            raise OmniRouteError("需要 target=供应商 id，例如 probe_provider bai")
        result = probe_provider(target)
        head = (f"{result['provider']}: 探测 {result['total']} 个对话模型（跳过非对话 {result['skippedNonChat']} 个）"
                f"→ 可用 {len(result['ok'])}，不可用 {len(result['failed'])}")
        lines = [head]
        lines += [f"  OK   {item['model']} ({item['latencyMs']} ms)" for item in result["ok"]]
        lines += [f"  FAIL {item['model']}: {item['error']}" for item in result["failed"]]
        if result["summary"]:
            lines.append("  失败归类: " + "，".join(f"{k} {v}" for k, v in result["summary"].items()))
        return "\n".join(lines)
    if action == "checkup":
        return checkup(probe_models=target != "fast")
    raise OmniRouteError(f"未知 action: {action}")


# ── 一键体检 ────────────────────────────────────────────────────────────────


def _providers_of(members: list[str]) -> set[str]:
    return {m.split("/", 1)[0] for m in members if "/" in m}


def checkup(*, probe_models: bool = True, max_probe: int = 30, pause: float = 0.4) -> str:
    """一键体检：健康 → 连接 → combo 悬空引用 → 供应商冗余 → 成员真实可用性。

    probe_models=True 时会对去重后的成员逐个真实调用（受 max_probe 限制，按 combo
    优先级排序），会消耗上游 token；probe_models=False 只做静态检查。
    """
    report: list[str] = []

    # 1. 健康
    try:
        report.append("[健康] " + check_health())
    except OmniRouteError as exc:
        return "[健康] 无法连接管理 API: " + str(exc)

    # 2. 连接
    conns = providers()
    live = {c["provider"] for c in conns if c.get("provider")}
    inactive = [c for c in conns if not c.get("isActive", True)]
    errored = [c for c in conns if c.get("lastError")]
    report.append(
        f"[连接] 共 {len(conns)} 条 / {len(live)} 个供应商"
        + (f"；停用 {len(inactive)} 条" if inactive else "；全部启用")
        + (f"；最近错误 {len(errored)} 条" if errored else "")
    )
    for conn in errored[:5]:
        report.append(f"    ! {conn['provider']}/{conn['name']}: {str(conn['lastError'])[:80]}")

    # 3. combo 静态检查
    summaries = combos()
    dangling: list[str] = []
    dangling_pool: list[str] = []
    single_provider: list[str] = []
    referenced: set[str] = set()
    all_members: list[str] = []
    for summary in summaries:
        members = summary["members"]
        all_members.extend(members)
        referenced |= _providers_of(members)
        for member in members:
            if _providers_of([member]) - live:
                dangling.append(f"{summary['name']}: {member}")
        for entry in summary.get("candidatePool") or []:
            if entry not in live:
                dangling_pool.append(f"{summary['name']}: {entry}")
        provs = _providers_of(members)
        if len(members) > 1 and len(provs) == 1:
            single_provider.append(f"{summary['name']}（仅 {next(iter(provs))}，{len(members)} 成员）")

    report.append(f"[combo] 共 {len(summaries)} 个，成员合计 {len(all_members)} 条（去重 {len(set(all_members))}）")
    report.append("    悬空模型引用: " + (f"{len(dangling)} 条" if dangling else "0 ✅"))
    report.extend("      - " + item for item in dangling[:10])
    report.append("    悬空 candidatePool: " + (f"{len(dangling_pool)} 条" if dangling_pool else "0 ✅"))
    report.extend("      - " + item for item in dangling_pool[:10])
    report.append("    单供应商 combo（无同行回退）: " + ("0 ✅" if not single_provider else f"{len(single_provider)} 个"))
    report.extend("      - " + item for item in single_provider[:10])

    # 4. 同供应商多条连接但成员没钉 connectionId（同一 Key 的不同模型价格可能差很多）
    conn_count: dict[str, int] = {}
    for conn in conns:
        prov = conn.get("provider")
        if prov:
            conn_count[prov] = conn_count.get(prov, 0) + 1
    unpinned: list[str] = []
    for summary in summaries:
        members = summary["members"]
        for member in members:
            prov = member.split("/", 1)[0]
            if conn_count.get(prov, 0) < 2:
                continue
            steps = [s for s in (summary.get("steps") or []) if s.get("model") == member]
            pinned = any(s.get("connectionId") for s in steps)
            if not pinned:
                unpinned.append(f"{summary['name']}: {member}（{prov} 有 {conn_count[prov]} 条连接，未指定 connectionId）")
    report.append(
        "[绑定] 多连接供应商的未钉住成员: "
        + ("0 ✅" if not unpinned else f"{len(unpinned)} 条（可能落到不划算的 Key 上）")
    )
    report.extend("      - " + item for item in unpinned[:10])

    # 5. 空转供应商
    idle = sorted(live - referenced - TOOL_PROVIDERS)
    tools = sorted(live & TOOL_PROVIDERS)
    report.append(
        "[冗余] 空转的对话供应商: "
        + ("无 ✅" if not idle else ", ".join(idle) + "（有连接但 0 个 combo 引用）")
        + (f"；工具类（{', '.join(tools)}）不计" if tools else "")
    )

    # 5. 成员可用性
    if not probe_models:
        report.append("[探测] 已跳过（probe_models=False）")
        return "\n".join(report)

    priority = ["norm", "light", "heavy"]
    ordered = sorted(summaries, key=lambda s: (s["name"] not in priority, s["name"]))
    by_name = {s["name"]: s["members"] for s in ordered}
    targets: list[str] = []
    for summary in ordered:
        for member in by_name[summary["name"]]:
            if member not in targets:
                targets.append(member)
    planned = targets[:max_probe]
    result = probe(planned, pause=pause)
    report.append(
        f"[探测] 检查 {result['total']} 个成员（上限 {max_probe}）："
        f"可用 {len(result['ok'])}，失败 {len(result['failed'])}"
        + ("（已达上限，余下未测）" if len(targets) > max_probe else "")
    )
    for item in result["failed"]:
        report.append(f"    ✗ {item['member']}: {item['error']}")
    slowest = sorted(result["ok"], key=lambda i: i.get("latencyMs") or 0, reverse=True)[:3]
    if slowest:
        report.append("    最慢: " + ", ".join(f"{i['member']} {i['latencyMs']}ms" for i in slowest))

    verdict = "✅ 无问题"
    if dangling or dangling_pool or result["failed"]:
        verdict = "❌ 需要处理"
    elif single_provider or idle:
        verdict = "⚠️ 有改进项"
    report.append("[结论] " + verdict)
    return "\n".join(report)


# ── 按供应商探测可用模型（不同 Key 权限不同时必用） ──────────────────────────

# 非对话模型（图像/视频/语音/嵌入/重排），探测前过滤，避免浪费配额。
NON_CHAT_PATTERN = (
    "image", "video", "audio", "tts", "asr", "embed", "rerank", "ocr",
    "seedance", "seedream", "kling", "flux", "whisper", "speech", "sora", "veo", "music",
)


def _classify_probe_error(error: str) -> str:
    """把探测失败归到可操作的几类，便于一眼判断是额度、套餐还是目录问题。"""
    lowered = error.lower()
    if "402" in error or "requires an" in lowered and "api key" in lowered:
        return "额度/套餐不覆盖"
    if "404" in error and "does not support" in lowered:
        return "套餐不含该模型"
    if "live catalog" in lowered:
        return "目录中不存在"
    if "text content" in lowered:
        return "空正文"
    if "401" in error:
        return "鉴权失败（Key 失效）"
    if "410" in error:
        return "上游已下线（410 Gone）"
    if "http 5" in lowered:
        return "上游 5xx"
    return "其它"


def provider_catalog(provider: str) -> list[str]:
    """某供应商的模型清单：优先取同步目录，退回 /api/models。"""
    try:
        data = synced_models(provider)
    except OmniRouteError:
        data = {}
    raw = data.get("models", data) if isinstance(data, dict) else data
    ids = []
    if isinstance(raw, list):
        ids = [m.get("modelId") or m.get("id") for m in raw if isinstance(m, dict)]
    ids = [i for i in ids if i]
    if not ids:
        ids = [m["model"] for m in models() if m.get("provider") == provider]
    return list(dict.fromkeys(ids))


def probe_provider(
    provider: str,
    *,
    connection_id: str | None = None,
    members: list[str] | None = None,
    max_models: int = 40,
    include_non_chat: bool = False,
    pause: float = 0.3,
) -> dict[str, Any]:
    """逐模型探测某供应商（或某条连接）实际能用的模型。

    用途：同一个供应商的不同 API Key 可用模型不同（例如 bai / opencode-go 的套餐差异），
    换 Key 后必须按 Key 重新探测，不能沿用旧结论。

    返回 {"provider":…, "total":…, "ok":[{model,latencyMs}], "failed":[{model,error}],
          "umbrella": {错误摘要: 条数}（便于一眼看出是 402 额度 / 404 套餐 / 目录缺失）}
    """
    targets = members if members is not None else provider_catalog(provider)
    if not include_non_chat:
        lowered = [t.lower() for t in targets]
        keep = [t for t, low in zip(targets, lowered) if not any(k in low for k in NON_CHAT_PATTERN)]
        skipped = len(targets) - len(keep)
        targets = keep
    else:
        skipped = 0
    targets = list(dict.fromkeys(targets))[:max_models]

    ok: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    buckets: dict[str, int] = {}
    for model in targets:
        error: str | None = None
        try:
            result = test_model(provider, model, connection_id=connection_id)
        except OmniRouteError as exc:
            error = str(exc)
            result = {}
        if not error and result.get("status") == "ok":
            ok.append({"model": model, "latencyMs": result.get("latencyMs")})
        else:
            error = (error or str(result.get("error")))[:200]
            failed.append({"model": model, "error": error})
            bucket = _classify_probe_error(error)
            buckets[bucket] = buckets.get(bucket, 0) + 1
        time.sleep(pause)
    return {"provider": provider, "connectionId": connection_id, "total": len(targets), "skippedNonChat": skipped,
            "ok": ok, "failed": failed, "summary": buckets,
            "umbrella": buckets}


# ── 供应商连接与模型同步 ────────────────────────────────────────────────────


def add_connection(
    provider: str,
    name: str,
    api_key: str,
    *,
    priority: int | None = None,
    provider_specific_data: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """新增一条供应商连接（写入 apiKey 由服务端加密存储）。

    返回创建结果（含新连接 id）。同一 provider 可以有多条连接（不同账号/不同 Key），
    名称用来区分；不同 Key 的权限可能不同，加完务必用 probe_connection() 探一遍。
    """
    body: dict[str, Any] = {"provider": provider, "name": name, "apiKey": api_key}
    if priority is not None:
        body["priority"] = priority
    if provider_specific_data is not None:
        body["providerSpecificData"] = provider_specific_data
    data = request("POST", "/api/providers", body)
    # 服务端返回 {"connection": {...}}；兼容直接返回对象的情况
    return data.get("connection", data) if isinstance(data, dict) else data


def sync_models(connection_id: str) -> Any:
    """触发该连接的模型目录同步（加完新 Key 后先同步，再探测模型）。"""
    return request("POST", f"/api/providers/{connection_id}/sync-models", {})


def probe_connection(provider: str, name: str | None = None, **kwargs: Any) -> dict[str, Any]:
    """探测某条连接实际能用哪些模型；同名多条时用 name 指明（结果里带 connectionId）。"""
    result = probe_provider(provider, **kwargs)
    result["connection"] = name or provider
    return result
