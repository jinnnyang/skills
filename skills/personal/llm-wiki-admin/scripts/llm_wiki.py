#!/usr/bin/env python3
"""Query the local LLM Wiki app from an agent or shell.

The wiki runs as a Docker service (llm-wiki) and exposes an HTTP API on
127.0.0.1:19828. This module is a thin, dependency-light client for the
portions agents need most: status, file tree, page read, search, chat,
graph, reviews, and (explicitly) page writes.

Token resolution order:
  1. LLM_WIKI_API_TOKEN
  2. LLM_WIKI_API_TOKEN=... in ~/Docker/llm-wiki/.env

Project resolution order:
  1. --project argument
  2. LLM_WIKI_PROJECT_ID
  3. the math-reference UUID (the default wiki on this machine)

Examples:
  llm-wiki status
  llm-wiki search "费马小定理" --top-k 5
  llm-wiki read wiki/sources/fermat-little-theorem.md
  llm-wiki chat "费马小定理和欧拉定理是什么关系？"
  llm-wiki files --root wiki --depth 2
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_BASE = "http://127.0.0.1:19828"
DEFAULT_PROJECT = "e21b1724-01c4-4331-9523-d57dc4fa9e51"
ENV_FILE = Path.home() / "Docker" / "llm-wiki" / ".env"
DEFAULT_CONFIG_PATH = Path.home() / ".config" / "llm-wiki" / "config.json"

_CONFIG_PATH: Path | None = None
_ACTIVE_PROFILE: str | None = None
_CONFIG_CACHE: dict[str, Any] | None = None


def set_config_path(path: str | os.PathLike[str] | None) -> None:
    """Override the config file path (also settable via LLM_WIKI_CONFIG)."""
    global _CONFIG_PATH, _CONFIG_CACHE
    _CONFIG_PATH = Path(path).expanduser() if path else None
    _CONFIG_CACHE = None


def _config_file() -> Path:
    if _CONFIG_PATH:
        return _CONFIG_PATH
    env = os.environ.get("LLM_WIKI_CONFIG")
    if env:
        return Path(env).expanduser()
    return DEFAULT_CONFIG_PATH


def load_config(force: bool = False) -> dict[str, Any]:
    """Load the JSON config. Missing file means built-in local defaults."""
    global _CONFIG_CACHE
    if _CONFIG_CACHE is not None and not force:
        return _CONFIG_CACHE
    path = _config_file()
    if not path.exists():
        _CONFIG_CACHE = {"default_profile": "local", "profiles": {"local": {}}}
        return _CONFIG_CACHE
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise RuntimeError(f"Cannot read LLM Wiki config {path}: {error}") from error
    if not isinstance(data, dict):
        raise RuntimeError(f"Invalid LLM Wiki config {path}: expected a JSON object")
    data.setdefault("default_profile", "local")
    data.setdefault("profiles", {})
    _CONFIG_CACHE = data
    return data


def use_profile(name: str | None) -> None:
    """Select a profile for this process. None clears the explicit choice."""
    global _ACTIVE_PROFILE
    if name:
        config = load_config()
        if name not in config.get("profiles", {}):
            available = ", ".join(config.get("profiles", {})) or "none"
            raise RuntimeError(f"Unknown profile '{name}'. Available: {available}")
        _ACTIVE_PROFILE = name
    else:
        _ACTIVE_PROFILE = None
    _PROJECT_CACHE.clear()


def current_profile() -> str:
    if _ACTIVE_PROFILE:
        return _ACTIVE_PROFILE
    env = os.environ.get("LLM_WIKI_PROFILE")
    if env:
        return env
    return str(load_config().get("default_profile") or "local")


def profile_config() -> dict[str, Any]:
    config = load_config()
    profiles = config.get("profiles", {})
    value = profiles.get(current_profile(), {})
    return value if isinstance(value, dict) else {}


def list_profiles() -> dict[str, Any]:
    config = load_config()
    active = current_profile()
    rows = {}
    for name, value in (config.get("profiles", {}) or {}).items():
        value = value if isinstance(value, dict) else {}
        if value.get("token"):
            token_source = "inline"
        elif value.get("token_file"):
            token_source = f"file:{value['token_file']}"
            if not Path(str(value["token_file"])).expanduser().exists():
                token_source += " (missing)"
        elif value.get("token_env"):
            token_source = f"env:{value['token_env']}"
            if not os.environ.get(str(value["token_env"])):
                token_source += " (unset)"
                if _is_private_base(str(value.get("base_url", DEFAULT_BASE))):
                    token_source += "; legacy .env fallback"
        elif name == "local":
            token_source = f"legacy:{ENV_FILE}"
        else:
            token_source = "none"
        rows[name] = {
            "base_url": value.get("base_url", DEFAULT_BASE),
            "project": value.get("project", DEFAULT_PROJECT),
            "token_source": token_source,
            "verify_tls": value.get("verify_tls", True),
        }
    return {"config": str(_config_file()), "default": config.get("default_profile"), "active": active, "profiles": rows}


def _read_env(name: str) -> str | None:
    value = os.environ.get(name)
    if value:
        return value
    try:
        text = ENV_FILE.read_text()
    except OSError:
        return None
    match = re.search(rf"^{re.escape(name)}=(.*)$", text, re.MULTILINE)
    if not match:
        return None
    return match.group(1).strip().strip("'\"")


def _is_private_base(base: str) -> bool:
    try:
        host = urllib.parse.urlsplit(base).hostname
    except ValueError:
        return False
    if not host:
        return False
    host = host.lower().rstrip(".")
    if host == "localhost" or host.endswith(".hs.local"):
        return True
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return False
    return address.is_loopback or address in ipaddress.ip_network("100.64.0.0/10")


def is_public_profile() -> bool:
    """True when the active profile points at a non-private (public internet) endpoint."""
    return not _is_private_base(_base())


def _token() -> str:
    prof = profile_config()

    token = prof.get("token")
    if token:
        return str(token).strip()

    token_file = prof.get("token_file")
    if token_file:
        path = Path(str(token_file)).expanduser()
        try:
            # POSIX mode bits are meaningful; Windows reports synthetic 0o666
            # for ordinary files, so enforce 0600 only on POSIX. On Windows,
            # protect the token file with NTFS ACLs instead.
            if os.name == "posix":
                mode = path.stat().st_mode & 0o777
                if mode & 0o077:
                    raise RuntimeError(f"Token file {path} is too permissive ({oct(mode)}); chmod 600 it.")
            value = path.read_text().strip()
            if value:
                return value
        except FileNotFoundError:
            pass
        except OSError as error:
            raise RuntimeError(f"Cannot read token file {path}: {error}") from error

    token_env = prof.get("token_env")
    if token_env and os.environ.get(str(token_env)):
        return os.environ[str(token_env)].strip()

    # A global env token is only a local convenience. It must not be sent to a
    # profile with its own base_url, or a `--profile remote` typo would leak the
    # local token to a public host.
    if current_profile() == "local" and not any(prof.get(k) for k in ("token", "token_file", "token_env")):
        env = os.environ.get("LLM_WIKI_API_TOKEN")
        if env:
            return env.strip()

    base = _base()
    if _is_private_base(base):
        legacy = _read_env("LLM_WIKI_API_TOKEN")
        if legacy:
            return legacy

    raise RuntimeError(
        "No API token found for profile "
        f"'{current_profile()}'. Add token/token_file/token_env to {_config_file()}; "
        "the local .env fallback is only used for private endpoints."
    )


def _base() -> str:
    env = os.environ.get("LLM_WIKI_API_BASE_URL")
    if env:
        base = env.rstrip("/")
    else:
        base = str(profile_config().get("base_url") or DEFAULT_BASE).rstrip("/")
    if base.startswith("http://") and not _is_private_base(base):
        raise RuntimeError(
            f"Refusing plain HTTP for {current_profile()} ({base}). "
            "Use an https:// endpoint; the API token must not cross the public internet in clear text."
        )
    return base


def _ssl_context() -> ssl.SSLContext | None:
    if profile_config().get("verify_tls", True):
        return None
    if is_public_profile():
        raise RuntimeError(
            "verify_tls=false is not allowed for a public profile; the token must not be sent "
            "over an unverified TLS connection."
        )
    if _base().startswith("https://"):
        print("llm-wiki: warning: TLS verification is disabled for this private endpoint", file=sys.stderr)
    return ssl._create_unverified_context()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Refuse redirects so the API token is never forwarded to another host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url,
            code,
            f"refusing redirect to {newurl} (token would be forwarded)",
            headers,
            fp,
        )


def _opener(context: ssl.SSLContext | None) -> urllib.request.OpenerDirector:
    handlers: list[urllib.request.BaseHandler] = [_NoRedirect()]
    if context is not None:
        handlers.append(urllib.request.HTTPSHandler(context=context))
    return urllib.request.build_opener(*handlers)


_PROJECT_CACHE: dict[str, str] = {}
_UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


def resolve_project(project: str | None = None) -> str:
    """Resolve current / UUID / absolute path / project name to an API project id."""
    requested = (
        project
        or os.environ.get("LLM_WIKI_PROJECT_ID")
        or profile_config().get("project")
        or DEFAULT_PROJECT
    ).strip()
    if requested in _PROJECT_CACHE:
        return _PROJECT_CACHE[requested]
    if requested == "current":
        return "current"
    if _UUID_RE.fullmatch(requested):
        _PROJECT_CACHE[requested] = requested
        return requested
    if requested.startswith(("/", "~")):
        resolved = str(Path(requested).expanduser())
        _PROJECT_CACHE[requested] = resolved
        return resolved

    data = projects()
    items = data.get("projects", []) or []
    exact = [p for p in items if str(p.get("name", "")).lower() == requested.lower()]
    matches = exact or [p for p in items if requested.lower() in str(p.get("name", "")).lower()]
    if len(matches) == 1:
        resolved = str(matches[0]["id"])
        _PROJECT_CACHE[requested] = resolved
        return resolved
    available = ", ".join(f"{p.get('name')} ({p.get('id')})" for p in items) or "none"
    if not matches:
        raise RuntimeError(f"Unknown project '{requested}'. Available: {available}")
    names = ", ".join(f"{p.get('name')} ({p.get('id')})" for p in matches)
    raise RuntimeError(f"Ambiguous project '{requested}'. Matches: {names}")


def _project(project: str | None = None) -> str:
    return resolve_project(project)


def _project_segment(project: str | None = None) -> str:
    return urllib.parse.quote(_project(project), safe="")


def _request(
    method: str,
    path: str,
    params: dict[str, Any] | None = None,
    body: dict[str, Any] | None = None,
    timeout: float = 60.0,
) -> Any:
    url = f"{_base()}/api/v1{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode("utf-8") if body is not None else None
    request = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "X-LLM-Wiki-Token": _token(),
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    profile_timeout = profile_config().get("timeout", 0)
    try:
        effective_timeout = max(float(timeout or 0), float(profile_timeout or 0)) or 60.0
    except (TypeError, ValueError):
        effective_timeout = float(timeout or 60.0)
    try:
        context = _ssl_context()
        with _opener(context).open(request, timeout=effective_timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:500]
        if not detail:
            detail = str(error.reason or error)
        if error.code in (401, 403):
            raise RuntimeError(
                f"HTTP {error.code}: token rejected for profile '{current_profile()}' "
                f"({_base()}). Check that profile's token/token_file/token_env. {detail}"
            ) from error
        if error.code == 503:
            raise RuntimeError(
                f"HTTP 503: the API at {_base()} is disabled. Enable the local HTTP API in "
                f"Settings -> API + MCP on that instance. {detail}"
            ) from error
        raise RuntimeError(f"HTTP {error.code}: {detail}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(
            f"Cannot reach the LLM Wiki API at {_base()} for profile '{current_profile()}' "
            f"({error.reason}). Is the target running and reachable?"
        ) from error


def _get(path: str, params: dict[str, Any] | None = None, timeout: float = 60.0) -> Any:
    return _request("GET", path, params=params, timeout=timeout)


def _post(path: str, body: dict[str, Any] | None = None, timeout: float = 300.0) -> Any:
    return _request("POST", path, body=body or {}, timeout=timeout)


def health() -> dict[str, Any]:
    """Liveness and auth configuration (no token required)."""
    return _get("/health")


def status() -> dict[str, Any]:
    """Health plus the app's known and current projects."""
    health_data = health()
    try:
        project_data = _get("/projects")
    except Exception:
        project_data = {"projects": [], "currentProject": None}
    return {**health_data, **project_data, "profile": current_profile(), "baseUrl": _base(), "configPath": str(_config_file())}


def projects() -> dict[str, Any]:
    return _get("/projects")


def files(
    root: str = "wiki",
    recursive: bool = True,
    max_files: int = 10000,
    project: str | None = None,
) -> dict[str, Any]:
    """List the project tree. root is wiki, sources, or all."""
    return _get(
        f"/projects/{_project_segment(project)}/files",
        {"root": root, "recursive": str(recursive).lower(), "maxFiles": max_files},
    )


def read(path: str, project: str | None = None) -> str:
    """Read one Markdown/text page (for example wiki/index.md)."""
    data = _get(
        f"/projects/{_project_segment(project)}/files/content",
        {"path": path},
    )
    return data.get("content", "")


def search(
    query: str,
    top_k: int = 8,
    include_content: bool = False,
    project: str | None = None,
) -> dict[str, Any]:
    """Hybrid keyword + vector search over the wiki."""
    return _post(
        f"/projects/{_project_segment(project)}/search",
        {"query": query, "topK": top_k, "includeContent": include_content},
    )


def chat(
    message: str,
    mode: str = "standard",
    session_id: str | None = None,
    top_k: int = 8,
    include_content: bool = False,
    wiki: bool = True,
    web: bool = False,
    project: str | None = None,
    timeout: float = 600.0,
) -> dict[str, Any]:
    """Ask the wiki's own agent. Returns answer, references, and tool events."""
    body = {
        "message": message,
        "mode": mode,
        "topK": top_k,
        "includeContent": include_content,
        "wiki": wiki,
        "web": web,
    }
    if session_id:
        body["sessionId"] = session_id
    return _post(f"/projects/{_project_segment(project)}/chat", body, timeout=timeout)


def graph(
    q: str | None = None,
    node_type: str | None = None,
    limit: int = 100,
    offset: int = 0,
    edge_scope: str = "page",
    project: str | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {"limit": limit, "offset": offset, "edge_scope": edge_scope}
    if q:
        params["q"] = q
    if node_type:
        params["node_type"] = node_type
    return _get(f"/projects/{_project_segment(project)}/graph", params)


def reviews(
    status: str = "unresolved",
    type: str | None = None,
    limit: int = 50,
    project: str | None = None,
) -> dict[str, Any]:
    params: dict[str, Any] = {"status": status, "limit": limit}
    if type:
        params["type"] = type
    return _get(f"/projects/{_project_segment(project)}/reviews", params)


def write_page(
    path: str,
    content: str,
    allow_overwrite: bool = False,
    project: str | None = None,
) -> dict[str, Any]:
    """Create or replace a page under wiki/. Use deliberately."""
    return _post(
        f"/projects/{_project_segment(project)}/pages/write",
        {"path": path, "content": content, "allowOverwrite": allow_overwrite},
    )


def rescan(project: str | None = None) -> dict[str, Any]:
    return _post(f"/projects/{_project_segment(project)}/sources/rescan", {}, timeout=60.0)


def _print_tree(nodes: list[dict[str, Any]], depth: int = 0) -> None:
    for node in nodes:
        print("  " * depth + ("📁 " if node.get("isDir") else "📄 ") + str(node.get("name")))
        children = node.get("children") or []
        if children:
            _print_tree(children, depth + 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="llm-wiki", description="Query the local LLM Wiki.")
    parser.add_argument("--project", help="project UUID/path/name/current, default from profile")
    parser.add_argument("--profile", help="connection profile from the config (for example local or remote)")
    parser.add_argument("--config", help="config file path (default ~/.config/llm-wiki/config.json)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status")
    sub.add_parser("projects")
    p_profiles = sub.add_parser("profiles")
    p_profiles.add_argument("--json", action="store_true")
    sub.add_parser("config")

    p_files = sub.add_parser("files")
    p_files.add_argument("--root", default="wiki", choices=["wiki", "sources", "all"])
    p_files.add_argument("--no-recursive", action="store_true")
    p_files.add_argument("--json", action="store_true")

    p_read = sub.add_parser("read")
    p_read.add_argument("path")

    p_search = sub.add_parser("search")
    p_search.add_argument("query")
    p_search.add_argument("--top-k", type=int, default=8)
    p_search.add_argument("--include-content", action="store_true")
    p_search.add_argument("--json", action="store_true")

    p_chat = sub.add_parser("chat")
    p_chat.add_argument("message")
    p_chat.add_argument("--mode", default="standard")
    p_chat.add_argument("--session-id")
    p_chat.add_argument("--top-k", type=int, default=8)
    p_chat.add_argument("--web", action="store_true")
    p_chat.add_argument("--json", action="store_true")

    p_graph = sub.add_parser("graph")
    p_graph.add_argument("--q")
    p_graph.add_argument("--node-type")
    p_graph.add_argument("--limit", type=int, default=100)
    p_graph.add_argument("--json", action="store_true")

    p_reviews = sub.add_parser("reviews")
    p_reviews.add_argument("--status", default="unresolved", choices=["unresolved", "resolved", "all"])
    p_reviews.add_argument("--type")
    p_reviews.add_argument("--limit", type=int, default=50)
    p_reviews.add_argument("--json", action="store_true")

    p_rescan = sub.add_parser("rescan")

    args = parser.parse_args(argv)

    if args.config:
        set_config_path(args.config)
    if args.profile:
        use_profile(args.profile)

    if args.cmd == "status":
        print(json.dumps(status(), ensure_ascii=False, indent=2))
    elif args.cmd == "projects":
        print(json.dumps(projects(), ensure_ascii=False, indent=2))
    elif args.cmd == "profiles":
        data = list_profiles()
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"config: {data['config']}")
            print(f"default: {data['default']} | active: {data['active']}")
            for name, row in data["profiles"].items():
                print(f"- {name}: {row['base_url']} | project={row['project']} | token={row['token_source']}")
    elif args.cmd == "config":
        print(_config_file())
    elif args.cmd == "files":
        data = files(root=args.root, recursive=not args.no_recursive, project=args.project)
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            _print_tree(data.get("files", []))
    elif args.cmd == "read":
        print(read(args.path, project=args.project))
    elif args.cmd == "search":
        data = search(args.query, args.top_k, args.include_content, project=args.project)
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"Mode: {data.get('mode')} | token hits: {data.get('tokenHits')} | vector hits: {data.get('vectorHits')}\n")
            for i, r in enumerate(data.get("results", []), 1):
                print(f"{i}. {r.get('title')}\n   {r.get('path')}\n   score: {r.get('score')}\n   {r.get('snippet', '')}\n")
    elif args.cmd == "chat":
        data = chat(
            args.message, mode=args.mode, session_id=args.session_id,
            top_k=args.top_k, web=args.web, project=args.project,
        )
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(data.get("message", {}).get("content", ""))
            refs = data.get("references") or []
            if refs:
                print("\nReferences:")
                for ref in refs:
                    print(f"- {ref.get('title')} ({ref.get('path')})")
    elif args.cmd == "graph":
        data = graph(q=args.q, node_type=args.node_type, limit=args.limit, project=args.project)
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"nodes: {data.get('totalCount')} | returned: {len(data.get('nodes', []))}")
            for node in data.get("nodes", [])[:30]:
                print(f"- [{node.get('type')}] {node.get('label')} {node.get('path') or ''}")
    elif args.cmd == "reviews":
        data = reviews(args.status, args.type, args.limit, project=args.project)
        if args.json:
            print(json.dumps(data, ensure_ascii=False, indent=2))
        else:
            print(f"count: {data.get('count')}")
            for item in data.get("reviews", []):
                print(f"- [{item.get('type')}] {item.get('title')} ({item.get('sourcePath') or ''})")
    elif args.cmd == "rescan":
        print(json.dumps(rescan(project=args.project), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:
        print(f"llm-wiki: {error}", file=sys.stderr)
        raise SystemExit(1)
