#!/usr/bin/env python3
"""Firefly III 操作客户端（纯标准库，无第三方依赖）。

覆盖全部 244 个 API 端点：
  check / meta / list / spec / raw / get / post / put / patch / delete / index

配置按以下顺序解析（先命中者生效）：
  1. --config PATH
  2. 环境变量 FIREFLY_III_CONFIG（指向配置文件）
  3. 环境变量直给 FIREFLY_III_BASE_URL + FIREFLY_III_ACCESS_TOKEN
  4. 当前工作目录的 config.json
  5. 用户级配置 ~/.prime/agent/fireflyiii-admin/config.json
  6. 技能目录下的 config.json（仅作兼容，不建议存放凭证）

退出码：0 成功 / 1 用法错误 / 2 配置或连接失败 / 3 自检失败 / 4 HTTP 4xx-5xx
"""
import calendar
import hashlib
import json
import os
import re
import sys
import tarfile
import urllib.error
import urllib.parse
import urllib.request

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API_DOC_DIR = os.path.join(SKILL_DIR, "references", "api")
USER_CONFIG = os.path.join(os.path.expanduser("~"), ".prime", "agent", "fireflyiii-admin", "config.json")
DEFAULT_TIMEOUT = 30
EXIT_OK, EXIT_USAGE, EXIT_CONFIG, EXIT_CHECK, EXIT_HTTP = 0, 1, 2, 3, 4


class FfError(Exception):
    """配置或连接层面的错误，由 main() 统一转成退出码。"""


def eprint(*a):
    print(*a, file=sys.stderr)


def as_bool(value, default=True):
    """把 JSON 里的 true/false、"true"/"false"、1/0、"yes"/"no" 都正确解析。"""
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() not in ("false", "0", "no", "off", "")


def config_candidates(explicit=None):
    """按优先级返回候选配置文件：显式 > 环境变量指定 > 技能目录 > 当前目录 > 用户级。

    技能目录（<SKILL_DIR>/config.json）是随技能分发的默认位：技能包自带配置时无需任何环境变量或参数。
    """
    if explicit:
        return [(explicit, "命令行 --config")]
    env_path = os.environ.get("FIREFLY_III_CONFIG")
    if env_path:
        return [(env_path, "环境变量 FIREFLY_III_CONFIG")]
    return [
        (os.path.join(SKILL_DIR, "config.json"), "技能目录（默认）"),
        (os.path.join(os.getcwd(), "config.json"), "当前工作目录"),
        (USER_CONFIG, "用户级配置"),
    ]


def _merge_config(file_cfg: dict | None, explicit: str | None = None) -> dict:
    """合并配置文件与环境变量。

    语义：
    - 同源完整（URL+KEY 都来自文件或都来自环境变量，另一处为空）→ 静默。
    - 同一字段在文件与环境变量重复设置，或 URL/KEY 凭证分散在两处 → 向 stderr 输出警告，
      以环境变量覆盖文件值；某字段的环境变量为空则跳过该字段（保留文件值）。
    """
    URL, KEY = "FIREFLY_III_BASE_URL", "FIREFLY_III_ACCESS_TOKEN"
    file_cfg = dict(file_cfg) if file_cfg else {}
    file_values = {k: str(file_cfg.get(k, "") or "").strip() for k in (URL, KEY)}
    env_values = {k: os.environ.get(k, "").strip() for k in (URL, KEY)}

    dup = [k for k in (URL, KEY) if env_values[k] and file_values[k]]
    split = (bool(env_values[URL]) and not env_values[KEY] and bool(file_values[KEY])) or \
            (bool(env_values[KEY]) and not env_values[URL] and bool(file_values[URL]))
    warnings = []
    if dup:
        warnings.append("字段重复定义，以环境变量为准：" + "、".join(dup))
    if split:
        warnings.append("凭证分散在配置文件与环境变量两处（一处提供 URL，另一处提供 KEY），"
                        "建议合并到一处以便排查；合并结果：URL=" +
                        ("环境变量" if env_values[URL] else "文件") + "，KEY=" +
                        ("环境变量" if env_values[KEY] else "文件"))

    for env_name in ("FIREFLY_III_BASE_URL", "FIREFLY_III_ACCESS_TOKEN",
                     "FIREFLY_III_TIMEOUT", "FIREFLY_III_BYPASS_PROXY"):
        raw = os.environ.get(env_name, "").strip()
        if raw:
            file_cfg[env_name] = raw
    if file_cfg.get("_origin") and (dup or split):
        file_cfg["_origin"] += " + 环境变量覆盖(" + ",".join(sorted(dup)) + ")"
    if warnings:
        file_cfg["_warnings"] = warnings
        for w in warnings:
            print("警告：" + w, file=sys.stderr)
    return file_cfg



def load_config(explicit=None):
    """取配置文件（默认技能目录 config.json），再与环境变量合并（重复/分散时警告，环境变量覆盖）。"""
    file_cfg = None
    for path, origin in config_candidates(explicit):
        if not os.path.exists(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                file_cfg = json.load(fh)
        except (json.JSONDecodeError, OSError) as exc:
            raise FfError(f"配置文件无法读取：{path}\n原因：{exc}") from exc
        if not isinstance(file_cfg, dict):
            raise FfError(f"配置文件必须是 JSON 对象：{path}")
        file_cfg["_path"] = path
        file_cfg["_origin"] = origin
        break

    cfg = _merge_config(file_cfg, explicit)

    base = str(cfg.get("FIREFLY_III_BASE_URL", "") or "").strip()
    token = str(cfg.get("FIREFLY_III_ACCESS_TOKEN", "") or "").strip()
    if not base or not token:
        missing = []
        if not base:
            missing.append("FIREFLY_III_BASE_URL")
        if not token:
            missing.append("FIREFLY_III_ACCESS_TOKEN")
        raise FfError(
            "缺少 " + "、".join(missing) + "（文件与环境变量合并后仍缺失）。\n"
            "已尝试的配置文件：\n" + "\n".join(f"  - {p}（{o}）" for p, o in config_candidates(explicit)) + "\n"
            "配置方法（任选其一；URL+KEY 建议放在同一处）：\n"
            "  a) 复制 config.example.json 到 <SKILL_DIR>/config.json 并填 BASE_URL/ACCESS_TOKEN（随技能分发，默认位）\n"
            "  b) 复制到 ~/.prime/agent/fireflyiii-admin/config.json（本机用户级）\n"
            "  c) 设置环境变量 FIREFLY_III_BASE_URL 与 FIREFLY_III_ACCESS_TOKEN\n"
            "  d) 用 --config /path/to/config.json 指定\n"
            "令牌来源：网页登录 → 个人档案(Profile) → OAuth → 个人访问令牌 → 创建新令牌"
        )
    cfg["FIREFLY_III_BASE_URL"] = base
    cfg["FIREFLY_III_ACCESS_TOKEN"] = token
    return cfg




class Client:
    def __init__(self, cfg):
        self.cfg = cfg
        self.base = cfg["FIREFLY_III_BASE_URL"].rstrip("/")
        self.token = cfg["FIREFLY_III_ACCESS_TOKEN"]
        self.timeout = int(cfg.get("FIREFLY_III_TIMEOUT") or DEFAULT_TIMEOUT)
        # 默认绕开系统代理：Windows 上 urllib 读注册表代理，Clash 开启时内网请求会 502
        self.bypass_proxy = as_bool(cfg.get("FIREFLY_III_BYPASS_PROXY"), default=True)
        handler = urllib.request.ProxyHandler({}) if self.bypass_proxy else urllib.request.ProxyHandler()
        self.opener = urllib.request.build_opener(handler)

    def url(self, path):
        """拼接完整 URL，容忍 `v1/x`、`/v1/x`、`x` 三种写法，并修复 MSYS 路径改写。"""
        p = str(path).strip().replace("\\", "/")
        if p.startswith("http://") or p.startswith("https://"):
            return p
        if ":/" in p:  # Git Bash 把 /v1/x 改写成 C:/Programs/Git/.../v1/x
            m = re.search(r"((?:v1|v2|api)/.+)$", p)
            if m:
                p = "/" + m.group(1)
        p = p.lstrip("/")
        if p.startswith("api/"):
            p = p[4:]
        if p.startswith(("v1/", "v2/")):
            return f"{self.base}/api/{p}"
        return f"{self.base}/api/v1/{p}"

    def request(self, method, path, params=None, data=None, raw_body=None, quiet=False):
        url = self.url(path)
        if params:
            clean = {k: v for k, v in params.items() if v is not None and v != ""}
            if clean:
                url += ("&" if "?" in url else "?") + urllib.parse.urlencode(clean, doseq=True)
                if not quiet:
                    warn_unknown_params(method, path, clean)
        if not quiet:
            eprint(f"→ {method.upper()} {url}")
        headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}
        body = None
        if raw_body is not None:
            body = raw_body.encode("utf-8")
            headers["Content-Type"] = "application/json"
        elif data is not None:
            body = json.dumps(data, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=body, headers=headers, method=method.upper())
        try:
            with self.opener.open(req, timeout=self.timeout) as resp:
                return resp.status, decode_body(resp.read())
        except urllib.error.HTTPError as exc:
            return exc.code, decode_body(exc.read())
        except urllib.error.URLError as exc:
            raise FfError(
                f"连接失败：{exc.reason}\n目标：{url}\n"
                "排查：实例是否可达（先 curl 地址）、BASE_URL 是否正确、"
                "代理是否拦截（FIREFLY_III_BYPASS_PROXY 保持 true）"
            ) from exc
        except TimeoutError as exc:
            raise FfError(f"请求超时（{self.timeout}s）：{url}") from exc

    def pages(self, path, params=None, max_pages=50):
        """按 meta.pagination 自动翻页，返回合并后的 data 列表。"""
        out, page = [], 1
        params = dict(params or {})
        while True:
            status, payload = self.request("GET", path, params=dict(params, page=page))
            if status >= 400:
                return status, payload
            if not isinstance(payload, dict) or "data" not in payload:
                return status, payload
            chunk = payload.get("data") or []
            if isinstance(chunk, dict):
                out.append(chunk)
            else:
                out.extend(chunk)
            meta = (payload.get("meta") or {}).get("pagination") or {}
            total_pages = meta.get("total_pages") or 1
            if page >= total_pages or not chunk:
                break
            if page >= max_pages:
                eprint(f"⚠ 已达翻页上限 {max_pages} 页（共 {total_pages} 页），结果被截断。"
                       f"用 --max-pages 提高上限，或改用更窄的筛选条件。")
                break
            page += 1
        return 200, out


def decode_body(raw):
    """把响应体解析成 JSON；非 JSON（CSV 导出、HTML 错误页）返回文本片段而不是抛栈。"""
    text = raw.decode("utf-8", errors="replace")
    if not text.strip():
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        head = text[:800]
        return {"_non_json": True, "bytes": len(raw), "head": head}


def find_endpoint_section(method, path):
    """在 references/api/*.md 中定位某端点的章节，返回 (行列表, 文件名)。"""
    m = str(method).upper()
    p = str(path).strip().replace("\\", "/").lstrip("/")
    if ":/" in p:
        mm = re.search(r"((?:v1|v2)/.+)$", p)
        if mm:
            p = mm.group(1)
    if p.startswith("api/"):
        p = p[4:]
    if not p.startswith(("v1/", "v2/")):
        p = "v1/" + p
    needle = f"## `{m} /{p}`"
    if not os.path.isdir(API_DOC_DIR):
        return None, None
    for name in sorted(os.listdir(API_DOC_DIR)):
        if not name.endswith(".md") or name == "README.md":
            continue
        fp = os.path.join(API_DOC_DIR, name)
        try:
            lines = open(fp, encoding="utf-8").read().split("\n")
        except OSError:
            continue
        for i, ln in enumerate(lines):
            if ln.strip() == needle:
                out = []
                for ln2 in lines[i:]:
                    if out and ln2.startswith("## "):
                        break
                    out.append(ln2)
                return out, name
    return None, None


def warn_unknown_params(method, path, params):
    """参数名拼错时服务端会静默忽略并返回"看着正常"的数据，这里对照手册告警。"""
    section, fname = find_endpoint_section(method, path)
    if not section:
        return
    known, in_query_table = set(), False
    for ln in section:
        if ln.startswith("**查询参数**"):
            in_query_table = True
            continue
        if in_query_table:
            if ln.startswith("**") or ln.startswith("| 参数"):
                if known:
                    break
                continue
            m = re.match(r"\|\s*`([^`]+)`", ln)
            if m:
                known.add(m.group(1))
    if not known:
        return
    unknown = [k for k in params if k not in known]
    if unknown:
        eprint(f"⚠ 手册中 {method.upper()} {path} 没有这些查询参数：{', '.join(unknown)}")
        eprint(f"  该端点支持：{', '.join(sorted(known))}")
        eprint(f"  出处：references/api/{fname}")


def resolve_body(opts):
    """把 --data / --data-file 解析成 payload。

    支持四种写法：
      --data '{"a":1}'     内联 JSON
      --data payload.json  已存在的文件路径（自动识别）
      --data @payload.json 显式文件（curl 风格）
      --data -             从 stdin 读（配合 heredoc）
    """
    data = opts.get("data")
    path = opts.get("data_file")

    if path:
        return read_json_file(path)
    if not data:
        return None
    if data == "-":
        text = sys.stdin.read()
        if not text.strip():
            raise FfError("--data - 需要从 stdin 传入 JSON，但 stdin 是空的")
        return parse_json_text(text, "stdin")
    if data.startswith("@"):
        return read_json_file(data[1:])

    looks_like_file = (
        len(data) < 400
        and "\n" not in data
        and not data.lstrip().startswith(("{", "["))
        and (data.endswith(".json") or os.path.exists(data))
    )
    if looks_like_file:
        if not os.path.exists(data):
            raise FfError(
                f"--data 看起来是文件路径但文件不存在：{data}\n"
                "如果是内联 JSON，请以 { 或 [ 开头；写文件用 heredoc：\n"
                "  cat > payload.json <<'JSON'\n"
                '  {"transactions":[...]}\n'
                "  JSON"
            )
        eprint(f"（按文件读取：{data}）")
        return read_json_file(data)
    return parse_json_text(data, "--data")


def read_json_file(path):
    try:
        text = open(path, encoding="utf-8").read()
    except OSError as exc:
        raise FfError(f"读不到 JSON 文件 {path}：{exc}") from exc
    return parse_json_text(text, path)


def parse_json_text(text, origin):
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise FfError(
            f"{origin} 不是合法 JSON：{exc}\n"
            "推荐写文件再传路径，彻底绕开引号问题：\n"
            "  cat > /tmp/tx.json <<'JSON'\n"
            '  {"transactions":[{"type":"withdrawal","amount":"26.00"}]}\n'
            "  JSON\n"
            "  <PY> <SKILL_DIR>/scripts/ff.py raw POST v1/transactions --data /tmp/tx.json"
        ) from exc


def build_transaction(flags):
    """把命令行开关直接拼成交易 payload——记账不该需要手写 JSON。"""
    missing = [k for k in ("type", "amount", "description") if not flags.get(k)]
    if missing:
        raise FfError("tx 缺少必填参数：" + ", ".join("--" + m for m in missing))

    tx_type = flags["type"]
    if tx_type not in ("withdrawal", "deposit", "transfer", "reconciliation", "opening balance"):
        raise FfError(f"--type 不支持 {tx_type!r}；可用 withdrawal / deposit / transfer")

    split = {
        "type": tx_type,
        "date": normalize_date(flags.get("date")),
        "amount": str(flags["amount"]),
        "description": flags["description"],
    }
    for flag, field in (("source", "source_name"), ("source_id", "source_id"),
                        ("destination", "destination_name"), ("destination_id", "destination_id"),
                        ("category", "category_name"), ("category_id", "category_id"),
                        ("budget", "budget_name"), ("budget_id", "budget_id"),
                        ("notes", "notes"), ("order", "order")):
        if flags.get(flag):
            split[field] = flags[flag]
    if flags.get("tags"):
        split["tags"] = [t.strip() for t in str(flags["tags"]).split(",") if t.strip()]

    payload = {
        "transactions": [split],
        "apply_rules": as_bool(flags.get("apply_rules"), default=True),
        "fire_webhooks": as_bool(flags.get("fire_webhooks"), default=True),
    }
    if flags.get("error_if_duplicate_hash"):
        payload["error_if_duplicate_hash"] = as_bool(flags["error_if_duplicate_hash"], default=False)
    if flags.get("group_title"):
        payload["group_title"] = flags["group_title"]
    return payload


def normalize_date(value):
    """接受 YYYY-MM-DD 或完整 ISO 8601；只给日期时补当前真实时刻（禁止 00:00:00 占位）。"""
    from datetime import datetime
    if not value:
        value = datetime.now().astimezone().date().isoformat()
    v = str(value).strip()
    if len(v) == 10 and v.count("-") == 2:
        now = datetime.now().astimezone()
        off = now.strftime("%z")
        eprint(f"（--date 只给日期，补当前时刻 {now.strftime('%H:%M:%S')}{off[:3]}:{off[3:]}）")
        return f"{v}T{now.strftime('%H:%M:%S')}{off[:3]}:{off[3:]}"
    return v


def upload_binary(cli, endpoint, file_path, content_type="application/octet-stream"):
    """原样把文件字节 POST 上去（Firefly 的 upload 端点收 application/octet-stream）。"""
    if not os.path.exists(file_path):
        raise FfError(f"文件不存在：{file_path}")
    size = os.path.getsize(file_path)
    if size == 0:
        raise FfError(f"文件是空的：{file_path}")
    data = open(file_path, "rb").read()
    url = cli.url(endpoint)
    eprint(f"→ POST {url}  （{file_path}，{size} 字节，{content_type}）")
    req = urllib.request.Request(
        url, data=data, method="POST",
        headers={"Authorization": f"Bearer {cli.token}", "Content-Type": content_type, "Accept": "application/json"},
    )
    try:
        with cli.opener.open(req, timeout=max(cli.timeout, 120)) as resp:
            return resp.status, decode_body(resp.read())
    except urllib.error.HTTPError as exc:
        return exc.code, decode_body(exc.read())
    except urllib.error.URLError as exc:
        raise FfError(f"上传失败：{exc.reason}\n目标：{url}") from exc


def download_binary(cli, endpoint, out_path):
    url = cli.url(endpoint)
    eprint(f"→ GET {url} → {out_path}")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {cli.token}"})
    try:
        with cli.opener.open(req, timeout=max(cli.timeout, 120)) as resp:
            blob = resp.read()
    except urllib.error.HTTPError as exc:
        raise FfError(f"下载失败（HTTP {exc.code}）：{url}") from exc
    except urllib.error.URLError as exc:
        raise FfError(f"下载失败：{exc.reason}\n目标：{url}") from exc
    os.makedirs(os.path.dirname(os.path.abspath(out_path)) or ".", exist_ok=True)
    with open(out_path, "wb") as fh:
        fh.write(blob)
    return len(blob)


ARCHIVE_HELP = """archive 用法:

  archive --year YYYY [--out DIR]              归档整年
  archive --month YYYY-MM [--out DIR]          归档整月
  archive --from YYYY-MM-DD --to YYYY-MM-DD    归档任意区间
  archive --finalize DIR                       把 report.md 一起封成 tar.gz
  archive --purge PKG --yes                    校验通过后删除已备份的交易与附件

默认只打包不删除。置目录默认 ./archive/<期间标签>/
"""


def parse_period(opts):
    """从 --year / --month / --from+--to 解析出 (start, end, label)。"""
    year, month = opts.get("year"), opts.get("month")
    frm, to = opts.get("from"), opts.get("to")
    if year:
        if not re.fullmatch(r"\d{4}", str(year)):
            raise FfError("--year 需要 4 位年份，如 2025")
        return f"{year}-01-01", f"{year}-12-31", str(year)
    if month:
        if not re.fullmatch(r"\d{4}-\d{2}", str(month)):
            raise FfError("--month 需要 YYYY-MM，如 2025-11")
        y, m = map(int, str(month).split("-"))
        last = calendar.monthrange(y, m)[1]
        return f"{y}-{m:02d}-01", f"{y}-{m:02d}-{last:02d}", str(month)
    if frm and to:
        for v, name in ((frm, "--from"), (to, "--to")):
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(v)):
                raise FfError(f"{name} 需要 YYYY-MM-DD，收到 {v!r}")
        if str(frm) >= str(to):
            raise FfError(f"--from ({frm}) 必须早于 --to ({to})")
        return str(frm), str(to), f"{frm}_{to}"
    raise FfError("需要 --year / --month / --from+--to 之一（或用 --finalize / --purge）")


def archive_collect(cli, start, end, out_dir):
    """拉取期间数据并落盘，返回 manifest。"""
    os.makedirs(out_dir, exist_ok=True)
    att_dir = os.path.join(out_dir, "attachments")
    os.makedirs(att_dir, exist_ok=True)
    manifest = {"period": {"start": start, "end": end}, "generated_at": now_iso(),
                "instance": {"base_url": cli.base}, "files": {}, "counts": {}}

    version = None
    st, body = cli.request("GET", "v1/about", quiet=True)
    if st == 200:
        version = ((body or {}).get("data") or {}).get("version")
        manifest["instance"]["version"] = version

    # 1) 交易（原始 JSON，逐页）
    st, txs = cli.pages("v1/transactions", params={"start": start, "end": end, "type": "all"})
    if st != 200:
        raise FfError(f"拉取交易失败（HTTP {st}）：{txs}")
    write_json(os.path.join(out_dir, "transactions.json"), txs)
    manifest["counts"]["transactions"] = len(txs)

    # 2) 官方 CSV 导出（可原样重新导入）
    csv_status, csv_body = cli.request("GET", "v1/data/export/transactions",
                                       params={"start": start, "end": end}, quiet=True)
    if csv_status == 200 and isinstance(csv_body, dict) and csv_body.get("_non_json"):
        text = csv_body.get("head", "")
        # 导出是流式的，_non_json 只截了前 800 字节 → 重新完整拉一次
        text = fetch_raw_text(cli, f"v1/data/export/transactions?start={start}&end={end}")
        p = os.path.join(out_dir, "transactions.csv")
        with open(p, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        manifest["files"]["transactions.csv"] = file_digest(p)
    else:
        eprint("⚠ 官方 CSV 导出不可用，仅保留 JSON（恢复时需自行转换）")

    # 3) 期间内涉及的账户期末余额快照
    accounts_snapshot = capture_account_balances(cli, end)
    write_json(os.path.join(out_dir, "accounts.json"), accounts_snapshot)
    manifest["accounts_snapshot"] = accounts_snapshot

    # 4) 附件（只取挂在本期间分录上的）
    jids = {s.get("transaction_journal_id") for t in txs
            for s in ((t.get("attributes") or {}).get("transactions") or [])}
    jids.discard(None)
    manifest["counts"]["journals"] = len(jids)
    atts = []
    for jid in sorted(jids, key=str):
        st, lst = cli.request("GET", f"v1/transactions/{jid}/attachments", quiet=True)
        if st == 200 and isinstance(lst, dict):
            for a in (lst.get("data") or []):
                atts.append(a)
    manifest["counts"]["attachments"] = len(atts)
    saved = []
    for a in atts:
        attrs = a.get("attributes") or {}
        aid = a.get("id")
        name = f"tj-{attrs.get('attachable_id', aid)}-{aid}.data"
        dest = os.path.join(att_dir, name)
        try:
            n = download_binary(cli, f"v1/attachments/{aid}/download", dest)
        except FfError as exc:
            eprint(f"⚠ 附件 {aid} 下载失败：{exc}")
            continue
        digest = file_digest(dest)
        saved.append({"attachment_id": aid, "attachable_id": attrs.get("attachable_id"),
                      "attachable_type": attrs.get("attachable_type"),
                      "filename": attrs.get("filename"), "instance_hash": attrs.get("hash"),
                      "file": f"attachments/{name}", "bytes": n, "sha256": digest})
    write_json(os.path.join(out_dir, "attachments.json"), saved)
    manifest["attachments"] = saved

    # 5) 校验：实例 hash（MD5）与下载文件必须一致
    mismatches = []
    for s in saved:
        if not s.get("instance_hash"):
            continue
        p = os.path.join(out_dir, s["file"])
        try:
            md5 = hashlib.md5(open(p, "rb").read()).hexdigest()
        except OSError:
            mismatches.append({"attachment_id": s["attachment_id"], "reason": "读不到下载文件"})
            continue
        if md5 != s["instance_hash"]:
            mismatches.append({"attachment_id": s["attachment_id"],
                               "expected": s["instance_hash"], "actual": md5})
    manifest["verified"] = {"attachments_checked": len([s for s in saved if s.get("instance_hash")]),
                            "mismatches": mismatches,
                            "ok": not mismatches}

    write_json(os.path.join(out_dir, "manifest.json"), manifest)
    write_summary(os.path.join(out_dir, "SUMMARY.md"), manifest)
    return manifest


def capture_account_balances(cli, end):
    """记录资产/负债账户在期间末的余额，purge 后用作 opening_balance。"""
    snap = []
    st, accounts = cli.pages("v1/accounts", params={"date": end})
    if st != 200:
        return snap
    for a in accounts:
        attrs = a.get("attributes") or {}
        if attrs.get("type") not in ("asset", "liability"):
            continue
        snap.append({"id": a.get("id"), "name": attrs.get("name"),
                     "type": attrs.get("type"),
                     "account_role": attrs.get("account_role"),
                     "current_balance": attrs.get("current_balance"),
                     "currency_code": attrs.get("currency_code")})
    return snap


def file_digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def write_summary(path, manifest):
    """极简概要，机器生成。分析结论由 agent 写 report.md，不在这里。"""
    c = manifest.get("counts", {})
    p = manifest.get("period", {})
    lines = [
        f"# 归档概要 {p.get('start')} ~ {p.get('end')}", "",
        f"- 生成时间：{manifest.get('generated_at')}",
        f"- 实例：{manifest.get('instance', {}).get('version')} @ {manifest.get('instance', {}).get('base_url')}",
        f"- 交易：{c.get('transactions', 0)} 笔（分录 {c.get('journals', 0)} 条）",
        f"- 附件：{c.get('attachments', 0)} 个",
        f"- 校验：{'通过' if manifest.get('verified', {}).get('ok') else '失败'}", "",
        "| 账户 | 类型 | 期末余额 |", "|---|---|---|",
    ]
    for a in manifest.get("accounts_snapshot", []):
        lines.append(f"| {a.get('name')} | {a.get('type')} | {a.get('current_balance')} {a.get('currency_code') or ''} |")
    lines += ["", "> 分析结论见 `report.md`（由 agent 撰写）。"]
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(lines) + "\n")


def now_iso():
    from datetime import datetime
    return datetime.now().astimezone().isoformat(timespec="seconds")


def fetch_raw_text(cli, endpoint_with_query):
    url = cli.url(endpoint_with_query)
    eprint(f"→ GET {url}")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {cli.token}"})
    try:
        with cli.opener.open(req, timeout=max(cli.timeout, 120)) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        raise FfError(f"导出失败（HTTP {exc.code}）") from exc
    except urllib.error.URLError as exc:
        raise FfError(f"导出失败：{exc.reason}") from exc


def archive_finalize(dir_path):
    """把目录封成 tar.gz；要求 report.md 已存在。"""
    if not os.path.isdir(dir_path):
        raise FfError(f"目录不存在：{dir_path}")
    report = os.path.join(dir_path, "report.md")
    if not os.path.exists(report):
        raise FfError(f"缺少 {report}\n先写分析报告，再 --finalize。脚本不生成 report.md。")
    if not os.path.exists(os.path.join(dir_path, "manifest.json")):
        raise FfError(f"缺少 manifest.json，这个目录不是 archive 产物")
    manifest = json.load(open(os.path.join(dir_path, "manifest.json"), encoding="utf-8"))
    if not manifest.get("verified", {}).get("ok"):
        raise FfError("manifest 校验未通过（附件 MD5 不一致），拒绝封包")
    pkg = os.path.abspath(dir_path).rstrip("/") + ".tar.gz"
    with tarfile.open(pkg, "w:gz") as tar:
        tar.add(dir_path, arcname=os.path.basename(os.path.abspath(dir_path).rstrip("/")))
    size = os.path.getsize(pkg)
    return {"package": pkg, "bytes": size, "sha256": file_digest(pkg),
            "transactions": manifest.get("counts", {}).get("transactions"),
            "attachments": manifest.get("counts", {}).get("attachments")}


def stamp_package_purged(pkg_path, purge_result):
    """在归档包内标注"本期间数据已从实例删除"，避免日后分不清哪份还在实例上。

    原地重写 tar.gz（写临时文件后原子替换）：SUMMARY.md 追加一行，manifest.json 加 purged 字段。
    """
    import io as _io
    tmp = pkg_path + ".tmp"
    stamp_line = (
        f"\n> **本期间数据已从实例删除**：{purge_result['deleted']['transactions']} 笔交易、"
        f"{purge_result['deleted']['attachments']} 个附件，删除时间 {now_iso()}。\n"
        f"> 实例中已无法再查该期间明细，唯一完整记录就是本归档包。\n"
    )
    with tarfile.open(pkg_path, "r:gz") as src_tar:
        with tarfile.open(tmp, "w:gz") as dst_tar:
            for member in src_tar.getmembers():
                data = None
                if member.isfile():
                    fh = src_tar.extractfile(member)
                    data = fh.read() if fh else None
                if data is not None and member.name.endswith("SUMMARY.md"):
                    data = data.decode("utf-8").rstrip("\n").encode("utf-8") + stamp_line.encode("utf-8")
                    member.size = len(data)
                elif data is not None and member.name.endswith("manifest.json"):
                    obj = json.loads(data.decode("utf-8"))
                    obj["purged"] = {"at": now_iso(), "deleted": purge_result["deleted"],
                                     "anchored_accounts": purge_result.get("anchored_accounts", [])}
                    data = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
                    member.size = len(data)
                dst_tar.addfile(member, _io.BytesIO(data) if data is not None else None)
    os.replace(tmp, pkg_path)
    return file_digest(pkg_path)


def is_structural_tx(tx):
    """期初余额调整不是"期间业务数据"，purge 时必须保留，否则余额锚点会被自己删掉。"""
    for s in ((tx.get("attributes") or {}).get("transactions") or []):
        if s.get("type") in ("opening balance", "opening_balance"):
            return True
        for key in ("source_type", "destination_type"):
            if "initial balance" in str(s.get(key) or "").lower():
                return True
    return False


def archive_purge(cli, pkg_path, confirmed):
    """校验包完整性后删除该期间的交易与附件。"""
    if not confirmed:
        raise FfError("--purge 需要同时加 --yes 确认（此操作不可逆）")
    if not os.path.exists(pkg_path):
        raise FfError(f"找不到归档包：{pkg_path}")

    with tarfile.open(pkg_path, "r:gz") as tar:
        names = tar.getnames()
        member = next((n for n in names if n.endswith("manifest.json")), None)
        if not member:
            raise FfError("包里没有 manifest.json，拒绝执行")
        manifest = json.load(tar.extractfile(member))
        if not manifest.get("verified", {}).get("ok"):
            raise FfError("manifest 校验未通过，拒绝删除")
        if manifest.get("purged"):
            eprint(f"⚠ 这个包在 {manifest['purged'].get('at')} 已经执行过 purge；"
                   f"本次只会删除该期间新增的数据（若有）")
        if not any(n.endswith("report.md") for n in names):
            raise FfError("包里没有 report.md（分析报告），拒绝删除。先 --finalize。")

        # 包内每个附件重新算 sha256 复核
        for s in manifest.get("attachments", []):
            arc = next((n for n in names if n.endswith(os.path.basename(s["file"]))), None)
            if not arc:
                raise FfError(f"包内缺少附件 {s['file']}，拒绝删除")
            data = tar.extractfile(arc).read()
            if hashlib.sha256(data).hexdigest() != s.get("sha256"):
                raise FfError(f"附件 {s['file']} 在包内已损坏，拒绝删除")

    period = manifest.get("period", {})
    start, end = period.get("start"), period.get("end")
    if not start or not end:
        raise FfError("manifest 缺少期间信息，拒绝删除")

    # 1) 逐个删附件
    deleted_atts, failed_atts = 0, []
    for s in manifest.get("attachments", []):
        st, _ = cli.request("DELETE", f"v1/attachments/{s['attachment_id']}", quiet=True)
        if st in (204, 200):
            deleted_atts += 1
        else:
            failed_atts.append({"id": s["attachment_id"], "status": st})

    # 2) 删该期间交易
    st, txs = cli.pages("v1/transactions", params={"start": start, "end": end, "type": "all"})
    if st != 200:
        raise FfError(f"重新拉取交易失败（HTTP {st}），中止")
    expected = manifest.get("counts", {}).get("transactions")
    if expected is not None and len(txs) != expected:
        eprint(f"⚠ 期间交易数与归档时不一致（归档 {expected}，现在 {len(txs)}）；"
               f"期间可能有新增交易，本次仍会删除当前全部 {len(txs)} 笔")

    deleted_txs, failed_txs, kept_structural = 0, [], []
    for t in txs:
        if is_structural_tx(t):
            kept_structural.append(t.get("id"))
            continue
        tid = t.get("id")
        st, _ = cli.request("DELETE", f"v1/transactions/{tid}", quiet=True)
        if st in (204, 200):
            deleted_txs += 1
        else:
            failed_txs.append({"id": tid, "status": st})
    if kept_structural:
        eprint(f"保留 {len(kept_structural)} 笔结构性交易（期初余额/余额锚点）：{kept_structural}")

    # 3) 补 opening_balance 锚点
    anchored, anchor_failed = [], []
    for a in manifest.get("accounts_snapshot", []):
        payload = {"opening_balance": a.get("current_balance"),
                   "opening_balance_date": f"{end}T23:59:59"}
        st, body = cli.request("PUT", f"v1/accounts/{a['id']}", data=payload, quiet=True)
        if st in (200, 204):
            anchored.append(a["id"])
        else:
            anchor_failed.append({"id": a["id"], "status": st, "body": body})

    result = {"period": {"start": start, "end": end},
              "deleted": {"attachments": deleted_atts, "transactions": deleted_txs,
                          "failed_attachments": failed_atts, "failed_transactions": failed_txs},
              "kept_structural_transactions": kept_structural,
              "anchored_accounts": anchored, "anchor_failed": anchor_failed}

    # 在包内标注"已从实例删除"，防止日后分不清哪份还在实例上
    if deleted_txs or deleted_atts:
        result["package_sha256"] = stamp_package_purged(pkg_path, result)
        result["package_stamped"] = True
    else:
        result["package_stamped"] = False
    return result


HELP = """Firefly III 操作客户端（纯标准库）

用法: <python> scripts/ff.py <动作> [参数]

动作:
  check                                     连通性 + 鉴权 + 版本自检
  meta                                      一次取账户/分类/标签/预算
  list <端点> [--参数 值]                    自动翻页的 GET，输出合并后的 data 数组
  spec <METHOD> <端点>                       从技能内手册切出该端点的字段/错误码章节
  index [关键词]                             检索端点索引
  tx --amount 26 --description 麻辣烫 --type withdrawal --source 招商信用卡 ...
                                            直接拼交易 payload（多 split 或批量仍用 JSON 文件）
  attach <类型> <ID> <文件>                 建附件元数据并上传字节（一条命令）
                                           类型: TransactionJournal|Transaction|Account|Budget|Bill|PiggyBank|Tag
  attach-list [端点]                        列附件（默认 v1/attachments）
  attach-get <附件ID>                      查附件元数据
  attach-download <附件ID> <保存路径>      下载附件内容
  archive --year YYYY | --month YYYY-MM | --from D --to D [--out DIR]
                                            归档指定期间（默认只打包不删除）
  archive --finalize DIR                    把 report.md 一起封成 tar.gz
  archive --purge PKG --yes                 校验通过后删除该期间交易与附件
  raw <METHOD> <端点> [--data ...]           任意端点直呼（覆盖全部 244 个）
  get|post|put|patch|delete <端点> [--data]  上面几个的简写
  help                                      本帮助

全局选项:
  --config PATH     指定配置文件
  --compact         单行 JSON 输出
  --max-pages N     list 的翻页上限（默认 50，超出会告警）

--data 四种写法（长 payload 用文件，绕开引号问题）:
  --data '{"a":1}'          内联 JSON
  --data payload.json       已存在的文件（自动识别）
  --data @payload.json      显式文件（curl 风格）
  --data -                  从 stdin 读（配合 heredoc / 管道）

tx 动作的开关:
  --type withdrawal|deposit|transfer   --amount 26.00   --description 麻辣烫
  --date 2026-11-26[THH:MM:SS+08:00]（只给日期会补当前时刻）
  --source 招行信用卡 / --source-id 3   --destination 餐饮 / --destination-id 5
  --category 午餐 / --category-id 2     --budget 餐饮预算 / --budget-id 1
  --tags workday,urgent                --notes 备注   --group-title 组标题
  --apply-rules false （规则会改写分类/预算/标签时关掉）

端点写法（等价）: v1/accounts | /v1/accounts | accounts
Windows Git Bash 会把 /v1/x 改写成 C:/.../v1/x，客户端自动修复；优先写不带前导斜杠的形式。

配置（先命中者生效）:
  --config > FIREFLY_III_CONFIG > 环境变量直给 > ./config.json
  > ~/.prime/agent/fireflyiii-admin/config.json > 技能目录/config.json

退出码: 0 成功 / 1 用法错误 / 2 配置或连接失败 / 3 自检失败 / 4 HTTP 4xx-5xx

示例:
  check
  meta
  list v1/accounts --type asset
  list v1/transactions --start 2026-11-01 --end 2026-11-30 --type withdrawal
  spec POST v1/transactions
  tx --type withdrawal --amount 26 --description 麻辣烫 --source 招行信用卡 --destination 餐饮 --category 午餐
  raw POST v1/transactions --data ~/tx.json
  index budget
  attach TransactionJournal 5 receipt.jpg --title 小票 --notes "餐饮发票"
  attach-download 1 ./receipt.jpg
"""


def cmd_check(cli):
    results, ok = {}, True
    for name, path in (("about", "v1/about"), ("user", "v1/about/user")):
        status, body = cli.request("GET", path, quiet=True)
        results[name] = {"status": status, "body": body}
        if status != 200:
            ok = False
    out = {
        "ok": ok,
        "base_url": cli.base,
        "config": cli.cfg.get("_path"),
        "config_source": cli.cfg.get("_origin"),
        "bypass_proxy": cli.bypass_proxy,
        "checks": results,
    }
    if ok:
        out["version"] = ((results["about"]["body"] or {}).get("data") or {}).get("version")
        user = ((results["user"]["body"] or {}).get("data") or {}).get("attributes") or {}
        out["user_id"] = user.get("id")
    else:
        out["hint"] = "401=令牌无效/截断/非个人访问令牌；502=代理拦截；连接失败=地址或服务不可达"
    return (EXIT_OK if ok else EXIT_CHECK), out


def cmd_meta(cli):
    out, ok = {}, True
    for name, path in (("accounts", "v1/accounts"), ("categories", "v1/categories"),
                       ("tags", "v1/tags"), ("budgets", "v1/budgets")):
        status, data = cli.pages(path)
        if status == 200:
            out[name] = data
        else:
            out[name] = {"error": status, "body": data}
            ok = False
    return (EXIT_OK if ok else EXIT_HTTP), out


def cmd_index(query):
    path = os.path.join(SKILL_DIR, "references", "api-index.md")
    if not os.path.exists(path):
        return EXIT_CONFIG, {"error": f"索引文件缺失：{path}"}
    text = open(path, encoding="utf-8").read()
    if not query:
        return EXIT_OK, text
    q = query.lower()
    hits = [ln for ln in text.splitlines() if q in ln.lower()]
    return EXIT_OK, ("\n".join(hits) if hits else f"索引里没有匹配 '{query}' 的行")


def cmd_spec(rest):
    if len(rest) < 2:
        return EXIT_USAGE, "用法: spec <METHOD> <端点>（例：spec POST v1/transactions）"
    section, fname = find_endpoint_section(rest[0], rest[1])
    if not section:
        return EXIT_USAGE, f"手册里没有 {rest[0].upper()} {rest[1]}；用 `index <关键词>` 找端点名"
    return EXIT_OK, f"# 来源：references/api/{fname}\n\n" + "\n".join(section).rstrip()


def split_args(args):
    """把 CLI 参数拆成 (位置参数, 查询参数, 选项)，不动未知 --flag 的顺序。"""
    opts = {"config": None, "compact": False, "max_pages": 50, "data": None, "data_file": None,
            "year": None, "month": None, "from": None, "to": None, "out": None,
            "finalize": None, "purge": None, "yes": False}
    params, positional = {}, []
    i = 0
    while i < len(args):
        a = args[i]
        if a in ("--config", "--max-pages", "--data", "--data-file",
                 "--year", "--month", "--from", "--to", "--out", "--finalize", "--purge"):
            if i + 1 >= len(args):
                raise FfError(f"{a} 缺少值")
            val = args[i + 1]
            key = a.lstrip("-").replace("-", "_")
            if key == "max_pages":
                try:
                    opts["max_pages"] = int(val)
                except ValueError as exc:
                    raise FfError(f"--max-pages 需要整数，收到 {val!r}") from exc
            else:
                opts[key] = val
            i += 2
            continue
        if a == "--compact":
            opts["compact"] = True; i += 1; continue
        if a == "--yes":
            opts["yes"] = True; i += 1; continue
        if a in ("--param", "-p"):
            if i + 1 >= len(args):
                raise FfError("--param 缺少值")
            kv = args[i + 1]
            k, v = (kv.split("=", 1) if "=" in kv else (kv, "true"))
            params[k.lstrip("-")] = v
            i += 2; continue
        if a.startswith("--"):
            key = a.lstrip("-")
            if "=" in key:
                k, v = key.split("=", 1)
                params[k] = v; i += 1
            elif i + 1 < len(args) and not args[i + 1].startswith("--"):
                params[key] = args[i + 1]; i += 2
            else:
                params[key] = "true"; i += 1
            continue
        positional.append(a); i += 1
    return positional, params, opts


def dump(obj, compact=False):
    if isinstance(obj, str):
        print(obj)
    elif obj is None:
        print("{}")
    else:
        print(json.dumps(obj, ensure_ascii=False, indent=None if compact else 2))


def main(argv):
    try:
        positional, params, opts = split_args(list(argv))
    except FfError as exc:
        eprint(f"错误：{exc}")
        return EXIT_USAGE

    if not positional or positional[0] in ("help", "-h", "--help"):
        print(HELP)
        return EXIT_OK

    action, rest = positional[0], positional[1:]

    if action == "index":
        status, result = cmd_index(" ".join(rest))
        dump(result)
        return status

    if action == "spec":
        status, result = cmd_spec(rest)
        dump(result)
        return status

    try:
        cfg = load_config(opts["config"])
        cli = Client(cfg)
    except FfError as exc:
        eprint(f"错误：{exc}")
        return EXIT_CONFIG

    try:
        if action == "check":
            status, result = cmd_check(cli)
            dump(result, opts["compact"])
            return status

        if action == "meta":
            status, result = cmd_meta(cli)
            dump(result, opts["compact"])
            return status

        try:
            body = resolve_body(opts)
        except FfError as exc:
            eprint(f"错误：{exc}")
            return EXIT_USAGE

        if action == "archive":
            if opts["finalize"]:
                dump(archive_finalize(opts["finalize"]), opts["compact"])
                return EXIT_OK
            if opts["purge"]:
                res = archive_purge(cli, opts["purge"], opts["yes"])
                dump(res, opts["compact"])
                return EXIT_OK
            start, end, label = parse_period(opts)
            out_dir = os.path.join(opts["out"] or "./archive", label)
            manifest = archive_collect(cli, start, end, out_dir)
            dump({"archive_dir": os.path.abspath(out_dir),
                  "period": manifest["period"],
                  "counts": manifest["counts"],
                  "verified": manifest["verified"]["ok"],
                  "next": "写 report.md 后执行 `archive --finalize " + os.path.abspath(out_dir) + "`"},
                 opts["compact"])
            return EXIT_OK if manifest["verified"]["ok"] else EXIT_CHECK

        if action in ("attach", "attach-list", "attach-get", "attach-download"):
            if action == "attach-list":
                target = rest[0] if rest else "v1/attachments"
                status, result = cli.pages(target if target.startswith(("v1", "/v1", "api")) else f"v1/{target}")
                dump(result, opts["compact"])
                return EXIT_OK if status < 400 else EXIT_HTTP

            if action == "attach-get":
                if not rest:
                    eprint("用法: attach-get <附件ID>")
                    return EXIT_USAGE
                status, result = cli.request("GET", f"v1/attachments/{rest[0]}")
                dump(result, opts["compact"])
                return EXIT_OK if status < 400 else EXIT_HTTP

            if action == "attach-download":
                if len(rest) < 2:
                    eprint("用法: attach-download <附件ID> <保存路径>")
                    return EXIT_USAGE
                n = download_binary(cli, f"v1/attachments/{rest[0]}/download", rest[1])
                print(json.dumps({"saved": rest[1], "bytes": n}, ensure_ascii=False))
                return EXIT_OK

            # attach: 一步完成「建元数据 + 传字节」
            if len(rest) < 3:
                eprint("用法: attach <attachable_type> <attachable_id> <文件> "
                       "[--title 标题] [--notes 备注] [--filename 存储名]")
                eprint("attachable_type: TransactionJournal | Transaction | Account | Budget | Bill | PiggyBank | Tag")
                return EXIT_USAGE
            a_type, a_id, file_path = rest[0], rest[1], rest[2]
            if not os.path.exists(file_path):
                eprint(f"文件不存在：{file_path}")
                return EXIT_USAGE
            meta = {
                "filename": params.get("filename") or os.path.basename(file_path),
                "attachable_type": a_type,
                "attachable_id": a_id,
            }
            if params.get("title"):
                meta["title"] = params["title"]
            if params.get("notes"):
                meta["notes"] = params["notes"]
            status, created = cli.request("POST", "v1/attachments", data=meta)
            if status >= 400:
                dump(created, opts["compact"])
                return EXIT_HTTP
            aid = ((created or {}).get("data") or {}).get("id")
            if not aid:
                eprint(f"建元数据失败（未拿到附件 ID）：{created}")
                return EXIT_HTTP
            up_status, up_body = upload_binary(cli, f"v1/attachments/{aid}/upload", file_path)
            out = {"attachment_id": aid, "attachable": f"{a_type}/{a_id}",
                   "file": file_path, "upload_status": up_status}
            if up_status >= 400:
                out["error"] = up_body
            dump(out, opts["compact"])
            return EXIT_OK if up_status < 400 else EXIT_HTTP

        if action == "tx":
            try:
                payload = build_transaction(params)
            except FfError as exc:
                eprint(f"错误：{exc}")
                return EXIT_USAGE
            status, result = cli.request("POST", "v1/transactions", data=payload)
            dump(result if result is not None else {"status": status}, opts["compact"])
            return EXIT_OK if status < 400 else EXIT_HTTP

        if action == "list":
            if not rest:
                eprint("用法: list <端点> [--参数 值]")
                return EXIT_USAGE
            status, result = cli.pages(rest[0], params=params, max_pages=opts["max_pages"])
            dump(result, opts["compact"])
            return EXIT_OK if status < 400 else EXIT_HTTP

        if action in ("raw", "get", "post", "put", "patch", "delete"):
            if action == "raw":
                if len(rest) < 2:
                    eprint("用法: raw <METHOD> <端点> [--data JSON]")
                    return EXIT_USAGE
                method, path = rest[0].upper(), rest[1]
            else:
                if not rest:
                    eprint(f"用法: {action} <端点> [--data JSON]")
                    return EXIT_USAGE
                method, path = action.upper(), rest[0]
            status, result = cli.request(method, path, params=params, data=body)
            dump(result if result is not None else {"status": status}, opts["compact"])
            return EXIT_OK if status < 400 else EXIT_HTTP

    except FfError as exc:
        eprint(f"错误：{exc}")
        return EXIT_CONFIG

    eprint(f"未知动作: {action}")
    eprint("用 `help` 查看用法")
    return EXIT_USAGE


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
