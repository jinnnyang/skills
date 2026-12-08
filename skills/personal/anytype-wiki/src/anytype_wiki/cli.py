"""anytype-wiki 命令行入口：给没有 Python kernel 的 agent 用。

所有命令输出 JSON；成功退出 0，输入错误 1，运行/网络错误 2。
配置解析与 Python API 相同：ANYTYPE_WIKI_CONFIG > <SKILL DIR>/anytype_wiki.json > cwd。

首次使用（配置缺失就是「未初始化」，这是正常状态，配置文件不随仓库分发）：
  1. anytype-wiki pair --app-name anytype-wiki
  2. 用户在 Anytype Desktop 批准，报 4 位码
  3. anytype-wiki exchange --challenge <id> --code <4位码>
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

import httpx

from . import Client, config_path, get_client, lint, skill_dir

DEFAULT_BASE = "http://127.0.0.1:31009"
DEFAULT_APP = "anytype-wiki"
API_VERSION = "2025-11-08"


def _out(obj) -> None:
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def _json_arg(value: str | None):
    if value is None:
        return None
    if value.startswith("@"):
        return json.loads(pathlib.Path(value[1:]).read_text(encoding="utf-8"))
    return json.loads(value)


def _markdown(args) -> str:
    if getattr(args, "md_file", None):
        return pathlib.Path(args.md_file).read_text(encoding="utf-8")
    return getattr(args, "markdown", None) or ""


def _space(c: Client, name: str | None) -> str:
    if name:
        for s in c.spaces():
            if s["id"] == name or s["name"] == name:
                return s["id"]
        return name
    sid = c.cfg.get("default_space_id")
    if not sid:
        raise RuntimeError("没有指定空间，且配置里没有 default_space_id；用 --space")
    return sid


def _doctor() -> dict:
    path = config_path()
    sd = skill_dir()
    info = {
        "skill_dir": str(sd) if sd else None,
        "config_path": str(path),
        "config_exists": path.exists(),
        "initialized": False,
    }
    base = DEFAULT_BASE
    if path.exists():
        try:
            cfg = json.loads(path.read_text(encoding="ascii"))
            base = cfg.get("base_url", base)
            c = Client(cfg)
            spaces = c.spaces()
            info.update({"initialized": True, "api_ok": True, "spaces": spaces,
                         "default_space_id": cfg.get("default_space_id")})
        except Exception as e:
            info.update({"initialized": True, "api_ok": False, "error": str(e)[:300]})
    try:
        r = httpx.get(base.rstrip("/") + "/v2/spaces", timeout=3, trust_env=False)
        info["desktop_reachable"] = r.status_code in (200, 401, 403)
    except Exception:
        info["desktop_reachable"] = False
    if not info["desktop_reachable"]:
        info["launch_hints"] = {
            "macos": "open -a Anytype",
            "windows": "Start-Process Anytype",
            "linux": "anytype",
        }
        info["next"] = ("先启动 Anytype Desktop（macOS: open -a Anytype；"
                        "Windows: Start-Process Anytype；Linux: anytype），"
                        "等 3–5 秒再跑 anytype-wiki doctor")
    elif not info["config_exists"]:
        info["next"] = "anytype-wiki pair --app-name <名字>"
    elif not info.get("api_ok"):
        info["next"] = "anytype-wiki pair --app-name <名字>（重新认证）"
    return info


def _pair(args) -> dict:
    challenge, instructions = Client.pair(args.app_name, args.base_url)
    return {
        "challenge_id": challenge,
        "instructions": instructions,
        "base_url": args.base_url,
        "next": f"用户在 Desktop 批准后运行：anytype-wiki exchange --challenge {challenge} --code <4位码>",
    }


def _exchange(args) -> dict:
    data = Client.exchange(args.challenge, args.code, args.base_url)
    cfg = {
        "api_key": data["api_key"],
        "base_url": args.base_url,
        "app_name": args.app_name,
        "api_version": API_VERSION,
    }
    c = Client(cfg)
    spaces = c.spaces()
    cfg["spaces"] = [{"id": s["id"], "name": s["name"]} for s in spaces]
    if len(spaces) == 1:
        cfg["default_space_id"] = spaces[0]["id"]
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cfg, ensure_ascii=True, indent=1), encoding="ascii")
    return {
        "config_path": str(path),
        "spaces": spaces,
        "default_space_id": cfg.get("default_space_id"),
        "note": "多个空间时 default_space_id 为空；调用时用 --space，或手工写入配置。",
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="anytype-wiki", description="Anytype Wiki CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("config-path", help="显示技能目录与配置路径")
    sub.add_parser("doctor", help="诊断：未初始化/桌面不可达/认证失效")
    sub.add_parser("spaces", help="列出空间")

    sp = sub.add_parser("pair", help="开始认证（Anytype Desktop 配对）")
    sp.add_argument("--app-name", default=DEFAULT_APP)
    sp.add_argument("--base-url", default=DEFAULT_BASE)

    sp = sub.add_parser("exchange", help="用 4 位码换 API key 并写入配置")
    sp.add_argument("--challenge", required=True)
    sp.add_argument("--code", required=True)
    sp.add_argument("--app-name", default=DEFAULT_APP)
    sp.add_argument("--base-url", default=DEFAULT_BASE)

    for name, help_ in [("types", "列出类型"), ("props", "列出属性")]:
        sp = sub.add_parser(name, help=help_)
        sp.add_argument("--space")

    sp = sub.add_parser("search", help="搜索对象")
    sp.add_argument("--space")
    sp.add_argument("--query")
    sp.add_argument("--type")
    sp.add_argument("--limit", type=int, default=100)

    sp = sub.add_parser("read", help="读取对象")
    sp.add_argument("oid")
    sp.add_argument("--space")
    sp.add_argument("--outline", action="store_true")

    sp = sub.add_parser("create", help="新建对象")
    sp.add_argument("--space")
    sp.add_argument("--type", required=True)
    sp.add_argument("--name", required=True)
    sp.add_argument("--markdown")
    sp.add_argument("--md-file")
    sp.add_argument("--props", help="JSON 字符串或 @file")

    sp = sub.add_parser("insert", help="插入 Markdown 块")
    sp.add_argument("oid")
    sp.add_argument("--space")
    sp.add_argument("--markdown")
    sp.add_argument("--md-file")
    sp.add_argument("--after")
    sp.add_argument("--before")

    sp = sub.add_parser("set-props", help="改属性")
    sp.add_argument("oid")
    sp.add_argument("--space")
    for flag in ("set", "add", "remove", "unset"):
        sp.add_argument("--" + flag, help="JSON 字符串或 @file")

    sp = sub.add_parser("patch", help="原子 PATCH ops")
    sp.add_argument("oid")
    sp.add_argument("--space")
    sp.add_argument("--ops", required=True, help="JSON 字符串或 @file")
    sp.add_argument("--retry")

    sp = sub.add_parser("lint", help="健康检查")
    sp.add_argument("--space")
    sp.add_argument("--stale-days", type=int, default=90)

    sp = sub.add_parser("upload", help="上传文件")
    sp.add_argument("path")
    sp.add_argument("--space")
    sp.add_argument("--dry-run", action="store_true")

    sp = sub.add_parser("embed", help="嵌入文件块")
    sp.add_argument("oid")
    sp.add_argument("file_id")
    sp.add_argument("--space")
    sp.add_argument("--after")

    for name in ("archive", "restore", "delete"):
        sp = sub.add_parser(name, help=name + " 对象")
        sp.add_argument("oid")
        sp.add_argument("--space")

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.cmd == "config-path":
            _out({"skill_dir": str(skill_dir()), "config_path": str(config_path())})
            return 0
        if args.cmd == "doctor":
            _out(_doctor())
            return 0
        if args.cmd == "pair":
            _out(_pair(args))
            return 0
        if args.cmd == "exchange":
            _out(_exchange(args))
            return 0

        c = get_client()
        if args.cmd == "spaces":
            _out(c.spaces())
            return 0
        sid = _space(c, getattr(args, "space", None))
        if args.cmd == "types":
            _out(c.types(sid))
        elif args.cmd == "props":
            _out(c.properties(sid))
        elif args.cmd == "search":
            _out(c.search(sid, query=args.query, type=args.type, limit=args.limit))
        elif args.cmd == "read":
            _out(c.read(sid, args.oid, outline=args.outline))
        elif args.cmd == "create":
            _out(c.create(sid, args.type, args.name, markdown=_markdown(args),
                          properties=_json_arg(args.props)))
        elif args.cmd == "insert":
            _out(c.insert_markdown(sid, args.oid, _markdown(args),
                                   after=args.after, before=args.before))
        elif args.cmd == "set-props":
            _out(c.set_properties(sid, args.oid, set=_json_arg(args.set),
                                  add=_json_arg(args.add), remove=_json_arg(args.remove),
                                  unset=_json_arg(args.unset)))
        elif args.cmd == "patch":
            _out(c.patch(sid, args.oid, _json_arg(args.ops), retry=args.retry))
        elif args.cmd == "lint":
            _out(lint(sid, stale_days=args.stale_days, client=c))
        elif args.cmd == "upload":
            _out(c.upload_file(sid, args.path, dry_run=args.dry_run))
        elif args.cmd == "embed":
            _out(c.embed_file(sid, args.oid, args.file_id, after=args.after))
        elif args.cmd == "archive":
            _out(c.archive(sid, args.oid))
        elif args.cmd == "restore":
            _out(c.restore(sid, args.oid))
        elif args.cmd == "delete":
            _out(c.permanent_delete(sid, args.oid))
        return 0
    except (json.JSONDecodeError, ValueError, OSError) as e:
        print(f"input error: {e}", file=sys.stderr)
        return 1
    except httpx.HTTPError as e:
        print(f"network error: {e}", file=sys.stderr)
        return 2
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
