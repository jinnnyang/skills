"""Anytype v2 local API client + wiki lint helpers.

Every fact in this module was verified live against Anytype Desktop 0.57.7.0
(API version header 2025-11-08) on 2026-12-05; see references/api-v2-facts.md
for the full probe report and pitfalls.
"""

from __future__ import annotations

import json
import os
import pathlib
import random
import string
import mimetypes
import re
from typing import Any

import httpx

from .blocks import block_text, blocks_to_markdown, object_text

_CONFIG_NAME = "anytype_wiki.json"


def skill_dir() -> pathlib.Path | None:
    """含 SKILL.md 的目录；找不到（例如装进 site-packages）时返回 None。"""
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "SKILL.md").exists():
            return parent
    return None


def config_path() -> pathlib.Path:
    """配置位置：环境变量 > <SKILL DIR>/anytype_wiki.json > 当前目录。"""
    env = os.environ.get("ANYTYPE_WIKI_CONFIG")
    if env:
        return pathlib.Path(env).expanduser()
    sd = skill_dir()
    return (sd if sd else pathlib.Path.cwd()) / _CONFIG_NAME


def _unreachable(base: str) -> RuntimeError:
    return RuntimeError(
        f"连不上 Anytype Desktop（{base}）。它可能没启动，或 base_url/端口不对。"
        f"先启动 Anytype Desktop，再重试；检查状态用 `anytype-wiki doctor`。")


class PermanentDeleteRefused(RuntimeError):
    """永久删除被 API 拒绝；原异常保留在 __cause__，调用方应改用 archive()。"""


def _load_cfg() -> dict:
    path = config_path()
    if not path.exists():
        raise RuntimeError(
            f"未初始化：没有配置文件 {path}（它含 API key，不随技能目录分发，缺失是正常状态）。"
            f"运行 `anytype-wiki pair --app-name <名字>` 开始认证；"
            f"或把 ANYTYPE_WIKI_CONFIG 指向已有配置。")
    return json.loads(path.read_text(encoding="ascii"))


class Client:
    """Thin Anytype v2 REST client. All methods raise RuntimeError on non-2xx."""

    def __init__(self, cfg: dict | None = None):
        self.cfg = cfg or _load_cfg()
        self.skill_dir = skill_dir()
        self.config_path = config_path()
        self.base = self.cfg["base_url"].rstrip("/")
        self.h = {"Authorization": f"Bearer {self.cfg['api_key']}",
                  "Anytype-Version": self.cfg.get("api_version", "2025-11-08")}

    # -- low level --------------------------------------------------------
    def _req(self, method: str, path: str, *, params=None, json_body=None,
             data=None, files=None, headers=None, timeout=30) -> Any:
        try:
            r = httpx.request(method, self.base + path, headers={**self.h, **(headers or {})},
                              params=params, json=json_body, data=data, files=files,
                              timeout=timeout, trust_env=False)
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise _unreachable(self.base) from e
        if r.status_code >= 300:
            raise RuntimeError(f"{method} {path} -> {r.status_code}: {r.text[:500]}")
        return r.json() if r.content and "json" in r.headers.get("content-type", "") else r.content

    def _idem(self) -> str:
        # v2 rule: fresh random key per logical mutation; reuse ONLY for the identical retry
        return "".join(random.choices(string.ascii_lowercase + string.digits, k=24))

    # -- pair / spaces ----------------------------------------------------
    @staticmethod
    def pair(app_name: str, base_url: str = "http://127.0.0.1:31009") -> tuple[str, str]:
        """challenge flow: returns (challenge_id, instructions). Code entry is manual."""
        try:
            r = httpx.post(base_url.rstrip("/") + "/v2/auth/challenges",
                           json={"app_name": app_name}, timeout=10, trust_env=False)
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise _unreachable(base_url) from e
        if r.status_code != 201:
            raise RuntimeError(f"challenge failed: {r.text}")
        return r.json()["challenge_id"], (
            "User approves in Anytype Desktop and reports the 4-digit code; "
            "then call Client.exchange(challenge_id, code).")

    @staticmethod
    def exchange(challenge_id: str, code: str, base_url: str = "http://127.0.0.1:31009") -> dict:
        """Exchange a 4-digit code for an api_key. Code is a string (leading zeros!)."""
        try:
            r = httpx.post(base_url.rstrip("/") + "/v2/auth/api_keys",
                           json={"challenge_id": challenge_id, "code": code}, timeout=10,
                           trust_env=False)
        except (httpx.ConnectError, httpx.ConnectTimeout) as e:
            raise _unreachable(base_url) from e
        if r.status_code != 201:
            raise RuntimeError(f"exchange failed: {r.text}")
        return r.json()  # {api_key, grant}

    def _pages(self, path: str, *, params: dict | None = None) -> list[dict]:
        """GET every page of a list endpoint (server default is 25 per page)."""
        out, offset = [], 0
        while True:
            q = {**(params or {}), "limit": 1000, "offset": offset}
            r = self._req("GET", path, params=q)
            page = r.get("data") or []
            out.extend(page)
            offset += len(page)
            if not r.get("has_more") or not page:
                break
        return out

    def spaces(self) -> list[dict]:
        return self._pages("/v2/spaces")

    def space_id(self, name: str) -> str:
        for s in self.spaces():
            if s["name"] == name:
                return s["id"]
        raise RuntimeError(f"space {name!r} not found; have {[s['name'] for s in self.spaces()]}")

    # -- read -------------------------------------------------------------
    def read(self, space: str, oid: str, *, outline=False, full=False) -> dict:
        params = {}
        if outline: params["outline"] = "true"
        if full: params["ids"] = "full"
        return self._req("GET", f"/v2/spaces/{space}/objects/{oid}", params=params)

    def list(self, space: str, *, limit=100, offset=0) -> dict:
        return self._req("GET", f"/v2/spaces/{space}/objects",
                         params={"limit": min(limit, 1000), "offset": offset})

    def iter_objects(self, space: str, *, page_size: int = 1000):
        """Yield every live object, following has_more until the space is exhausted."""
        offset = 0
        while True:
            data = self.list(space, limit=page_size, offset=offset)
            page = data.get("data") or []
            yield from page
            offset += len(page)
            if not data.get("has_more") or not page:
                break

    def search(self, space: str | None, *, query=None, type=None, filter=None,
               sorts=None, fields=None, limit=100, offset=0) -> dict:
        body: dict[str, Any] = {}
        if query: body["query"] = query
        if type: body["type"] = type
        if filter: body["filter"] = filter
        if sorts: body["sorts"] = sorts
        if fields: body["fields"] = fields
        # NOTE verified: file rows appear only when a file type is named in `type`
        path = "/v2/search" if space is None else f"/v2/spaces/{space}/search"
        return self._req("POST", path, json_body=body,
                         params={"limit": min(limit, 1000), "offset": offset})

    # -- write (PATCH ops; verified ops only) -----------------------------
    def patch(self, space: str, oid: str, ops: list[dict], *, retry: str | None = None) -> dict:
        """Atomic ops batch. For an identical retry pass the SAME retry key."""
        headers = {"Idempotency-Key": retry or self._idem()}
        return self._req("PATCH", f"/v2/spaces/{space}/objects/{oid}",
                         json_body={"ops": ops}, headers=headers)

    def insert_markdown(self, space: str, oid: str, markdown: str, *, after=None, before=None) -> dict:
        op = {"op": "insert_blocks", "markdown": markdown}
        if after: op["after"] = after
        if before: op["before"] = before
        return self.patch(space, oid, [op])

    def replace_text(self, space: str, oid: str, find: str, replace: str, *, block_id=None) -> dict:
        op = {"op": "replace_text", "find": find, "replace": replace}
        if block_id: op["id"] = block_id  # optional; find must match exactly ONE block
        return self.patch(space, oid, [op])

    def set_properties(self, space: str, oid: str, *, set=None, add=None, remove=None, unset=None) -> dict:
        op: dict[str, Any] = {"op": "set_properties"}
        if set: op["set"] = set        # scalars; select values are option NAMES (case-sensitive)
        if add: op["add"] = add        # per-entry list edits; never rewrite the array
        if remove: op["remove"] = remove
        if unset: op["unset"] = unset
        return self.patch(space, oid, [op])

    def create(self, space: str, type_key: str, name: str, markdown: str = "",
               properties: dict | None = None) -> dict:
        """Verified: body fields are type(key or display name), name, markdown, properties(dict).
        Input accepts display names (Chinese OK) for property keys and 'YYYY-MM-DD' dates;
        responses serve snake_case slugs. Response does NOT echo custom props — re-read."""
        body: dict[str, Any] = {"type": type_key, "name": name}
        if markdown: body["markdown"] = markdown
        if properties: body["properties"] = properties
        return self._req("POST", f"/v2/spaces/{space}/objects",
                         json_body=body, headers={"Idempotency-Key": self._idem()})

    # -- files (v2 killer feature) ----------------------------------------
    def upload_file(self, space: str, path: str | pathlib.Path, *, dry_run=False) -> dict:
        p = pathlib.Path(path)
        mime = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
        params = {"dry_run": "true"} if dry_run else None
        with open(p, "rb") as f:
            return self._req("POST", f"/v2/spaces/{space}/files",
                             files={"file": (p.name, f, mime)}, params=params, timeout=300)

    def embed_file(self, space: str, oid: str, file_id: str, *, after=None) -> dict:
        """Embed an uploaded file as an inline preview block.
        Block shapes are governed by GET /v2/schemas/document ($defs.blockCore;
        file/image/video/audio/pdf branch, style in auto|link|embed):
          pdf   -> {type: 'pdf',   object_id, name, mime_type, size, style: 'embed'}
          image -> {type: 'image', object_id, style: 'embed'}
        others fall back to a link card block (no inline preview).
        NOTE {type:'image', file_id:...} and width are REJECTED by the server."""
        mime = mimetypes.guess_type(file_id)[0]  # unknown by id; caller decides or we probe
        # read the file object to get its real mime_type
        fobj = self.read(space, file_id)
        fmime = (fobj.get("properties") or {}).get("file_mime_type", "")
        if fmime.startswith("image/"):
            block = {"type": "image", "object_id": file_id, "style": "embed"}
        elif fmime == "application/pdf":
            block = {"type": "pdf", "object_id": file_id, "style": "embed"}
        else:
            block = {"type": "link", "object_id": file_id, "card_style": "card"}
        op = {"op": "insert_blocks", "blocks": [block]}
        if after: op["after"] = after
        return self.patch(space, oid, [op])

    # -- lifecycle --------------------------------------------------------
    def archive(self, space: str, oid: str) -> dict:
        return self._req("DELETE", f"/v2/spaces/{space}/objects/{oid}",
                         headers={"Idempotency-Key": self._idem()})

    def restore(self, space: str, oid: str) -> dict:
        return self._req("POST", f"/v2/spaces/{space}/objects/{oid}/restore",
                         headers={"Idempotency-Key": self._idem()})

    def permanent_delete(self, space: str, oid: str) -> dict:
        """Permanently delete an object created by THIS key.

        Anytype refuses permanent deletion for objects created by another app key;
        those must be archived instead. The original RuntimeError is kept as
        __cause__ so callers can inspect the API response.
        """
        try:
            return self._req("DELETE", f"/v2/spaces/{space}/objects/{oid}",
                             params={"permanent": "true"},
                             headers={"Idempotency-Key": self._idem()})
        except RuntimeError as exc:
            message = str(exc)
            if "-> 403:" in message:
                raise PermanentDeleteRefused(
                    f"永久删除被拒绝（对象 {oid}）：Anytype 只允许永久删除本应用 key 创建的对象。"
                    f"请改用 archive() 移入 Bin；需要恢复时用 restore()。原始错误：{message}"
                ) from exc
            if "-> 404:" in message:
                raise PermanentDeleteRefused(
                    f"永久删除失败（对象 {oid}）：对象不存在、已删除，或不在当前空间。"
                    f"原始错误：{message}"
                ) from exc
            raise

    # -- collections / queries / types ------------------------------------
    def collection_items(self, space: str, coll_id: str) -> list[dict]:
        return self._pages(f"/v2/spaces/{space}/collections/{coll_id}/objects")

    def query_items(self, space: str, query_id: str) -> list[dict]:
        return self._pages(f"/v2/spaces/{space}/queries/{query_id}/objects")

    def set_type(self, space: str, oid: str, type_key: str) -> dict:
        # verified via GET /v2/schemas/ops/set_type: key, api key or display name accepted
        return self.patch(space, oid, [{"op": "set_type", "type": type_key}])

    def add_items(self, space: str, coll_id: str, items: list[str]) -> dict:
        return self.patch(space, coll_id, [{"op": "add_items", "items": items}])

    def remove_items(self, space: str, coll_id: str, items: list[str]) -> dict:
        return self.patch(space, coll_id, [{"op": "remove_items", "items": items}])

    def types(self, space: str) -> list[dict]:
        return self._pages(f"/v2/spaces/{space}/types")

    def properties(self, space: str) -> list[dict]:
        return self._pages(f"/v2/spaces/{space}/properties")

    def create_type(self, space: str, name: str, *, emoji=None) -> dict:
        body: dict[str, Any] = {"name": name}
        if emoji: body["icon"] = {"format": "emoji", "emoji": emoji}  # verified shape
        return self._req("POST", f"/v2/spaces/{space}/types",
                         json_body=body, headers={"Idempotency-Key": self._idem()})

    def create_property(self, space: str, name: str, fmt: str = "text") -> dict:
        return self._req("POST", f"/v2/spaces/{space}/properties",
                         json_body={"name": name, "format": fmt},
                         headers={"Idempotency-Key": self._idem()})


# -- read helpers ----------------------------------------------------------
def iter_objects(space: str, *, client: Client | None = None, page_size: int = 1000):
    """Yield every live object in a space; convenience wrapper for scripts."""
    yield from (client or Client()).iter_objects(space, page_size=page_size)


# -- lint ------------------------------------------------------------------
def lint(space: str | None = None, *, stale_days=90, client: Client | None = None) -> dict:
    """Wiki health check. Verified constraint: v2 has NO backlinks surface, so
    orphan detection scans link blocks on every object (fine for ~100-page wikis).

    Checks (workbuddy-wiki's seven, adapted to Anytype):
      orphans        - no inbound link block from any object in the space
      dangling_text  - [[...]] targets in body text that match no object name
      duplicates     - objects sharing one name
      untyped        - generic note/page objects in a wiki space
      stale          - untouched for > stale_days
      collection_gaps- collection rows pointing at archived/missing objects
      dead_ends      - no outbound links at all
      wanted_pages   - unresolved [[...]] targets, ranked by inbound count
      pending_concepts- 候选概念 values aggregated; ready when >= 2 sources
    """
    c = client or Client()
    if space is None:
        sid = c.cfg.get("default_space_id")
        if not sid:
            raise RuntimeError("lint: 未指定空间，且配置里没有 default_space_id")
    else:
        sid = next((s["id"] for s in c.spaces()
                    if s["id"] == space or s["name"] == space), space)
    rows, seen, data = [], 0, None
    while True:
        data = c.list(sid, limit=1000, offset=seen)
        page = data["data"]
        rows.extend(page)
        seen += len(page)
        if not data.get("has_more") or not page: break

    by_id = {r["id"]: r for r in rows}
    name_count: dict[str, list[str]] = {}
    for r in rows:
        name_count.setdefault(r.get("name") or "", []).append(r["id"])

    inbound: dict[str, set] = {rid: set() for rid in by_id}
    outbound: dict[str, set] = {rid: set() for rid in by_id}
    text_ref: set[str] = set()
    wiki_refs: list[tuple[str, list[str]]] = []
    cand_counts: dict[str, int] = {}
    stale_hit: set[str] = set()
    try:
        pmap = {p.get("name"): (p.get("key") or p.get("id")) for p in c.properties(sid)}
    except RuntimeError:
        pmap = {}
    key_cand = pmap.get("候选概念")
    key_due = pmap.get("复查日期")
    results = {"space": sid, "total_objects": len(rows), "orphans": [], "dangling_text": [],
               "duplicates": [], "untyped": [], "stale": [], "dead_ends": [],
               "wanted_pages": [], "pending_concepts": [], "collection_gaps": []}
    import datetime as _dt
    now = _dt.datetime.now(_dt.timezone.utc)

    def _pval(props: dict, key, name):
        v = props.get(key) if key else None
        return v if v is not None else props.get(name)

    def _eligible(row) -> bool:
        return row.get("type") not in (
            "file", "image", "audio", "chat_derived", "participant", "query", "collection",
            "wiki_log", "wiki_memory", "template")

    for rid, row in by_id.items():
        t = row.get("type")
        if not _eligible(row):
            continue
        try:
            full = c.read(sid, rid)
        except RuntimeError:
            continue
        blocks = full.get("blocks", [])
        for b in blocks:
            if b.get("type") == "link":
                tgt = b.get("object_id")
                if tgt:
                    outbound[rid].add(tgt)
                    if tgt in inbound: inbound[tgt].add(rid)
            if b.get("type") in ("code", "equation"):
                continue  # 代码/公式里的 [[...]] 不算引用
            txt = (b.get("text") or {}).get("text") if isinstance(b.get("text"), dict) else b.get("text")
            if isinstance(txt, str) and "[[" in txt:
                refs = [m.strip("[]# ") for m in _refs(txt)]
                if refs:
                    wiki_refs.append((rid, refs))
                    text_ref.add(rid)
        props = full.get("properties", {})
        cand_val = _pval(props, key_cand, "候选概念")
        if cand_val:
            for nm in str(cand_val).split(","):
                nm = nm.strip()
                if nm:
                    cand_counts[nm] = cand_counts.get(nm, 0) + 1
        due = _pval(props, key_due, "复查日期")
        if due:
            try:
                if _dt.date.today() >= _dt.date.fromisoformat(str(due)[:10]):
                    stale_hit.add(rid)
            except ValueError:
                pass
        else:
            lmd = props.get("last_modified_date")
            if lmd:
                try:
                    lm = _dt.datetime.fromisoformat(lmd.replace("Z", "+00:00"))
                    if (now - lm).days > stale_days: stale_hit.add(rid)
                except ValueError:
                    pass
        if t in ("note", "page"):
            results["untyped"].append(rid)

    for rid, refs in wiki_refs:
        for ref in refs:
            if ref and ref not in name_count:
                results["dangling_text"].append({"object": rid, "ref": ref})

    wanted: dict[str, int] = {}
    for rid, refs in wiki_refs:
        for ref in refs:
            if ref and ref not in name_count:
                wanted[ref] = wanted.get(ref, 0) + 1
    results["wanted_pages"] = [{"ref": k, "inbound_count": v}
                               for k, v in sorted(wanted.items(), key=lambda kv: -kv[1])]
    results["pending_concepts"] = [{"name": k, "count": v, "ready": v >= 2}
                                   for k, v in sorted(cand_counts.items(), key=lambda kv: -kv[1])]
    results["stale"] = sorted(stale_hit)

    for rid in by_id:
        row = by_id[rid]
        if not _eligible(row):
            continue
        if not inbound[rid]:
            results["orphans"].append(rid)
        if not outbound[rid] and rid not in text_ref:
            results["dead_ends"].append(rid)

    for nm, ids in name_count.items():
        if nm and len(ids) > 1:
            results["duplicates"].append({"name": nm, "ids": ids})

    for rid, row in by_id.items():
        if row.get("type") != "collection":
            continue
        try:
            items = c.collection_items(sid, rid)
        except RuntimeError:
            continue
        for it in items:
            iid = it.get("id") if isinstance(it, dict) else it
            if iid and (iid not in by_id or by_id[iid].get("archived")):
                results["collection_gaps"].append({"collection": rid, "object": iid})
    return results


def _refs(text: str) -> list[str]:
    import re
    return re.findall(r"\[\[([^\]|]+)(?:\|[^\]]*)?\]\]", text)


def get_client() -> Client:
    """Preferred entry: c = anytype_wiki.get_client()"""
    return Client()


# Deterministic write primitive; imported late to keep the module import order simple.
from .curate import merge_blocks  # noqa: E402
