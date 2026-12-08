"""Deterministic editing helpers; the caller decides what to keep or archive.

No agent, no planning, no automatic keeper selection. Every function takes
explicit object ids and defaults to a read-only preview.
"""
from __future__ import annotations

import datetime
import json
import pathlib
from typing import Any

from .blocks import block_text, blocks_to_markdown

_SKIP_MERGE_TYPES = {"embed", "image", "file", "audio", "video", "html", "bookmark", "divider"}


def _norm_text(text: str) -> str:
    """Line-ending/trailing-space-insensitive key; internal spacing stays intact."""
    return "\n".join(line.rstrip() for line in text.strip().splitlines())


def _preview(blocks: list[dict], limit: int = 240) -> list[dict]:
    return [{"type": b.get("type"), "text": block_text(b)[:limit]} for b in blocks]


def _object_name(obj: dict) -> str:
    return ((obj.get("name") or (obj.get("properties") or {}).get("name") or "")
            .replace("\n", " ").strip())


def merge_blocks(
    space: str,
    keep: str,
    dup: str,
    *,
    client: Any = None,
    unique_only: bool = True,
    dry_run: bool = True,
    backup_path: str | pathlib.Path | None = None,
) -> dict:
    """Append blocks that exist only in ``dup`` to ``keep``.

    The caller passes both ids explicitly. ``dup`` is never archived, renamed,
    or modified. ``dry_run=True`` is the default and performs no write.

    Matching is by normalized block text (trailing whitespace/line endings
    ignored). Empty blocks and non-text blocks (image/embed/html/link/etc.) are
    never appended. For types with ``properties.name``, the matching first block
    is skipped; notes store their name in the first block and have no separate
    name property, so that block is treated as content.

    Returns a dict with ``appended``, ``skipped``, ``preview``, ``markdown``,
    ``warnings``, before/after block counts, and ``applied``.
    """
    if keep == dup:
        raise ValueError("merge_blocks: keep and dup must be different object ids")
    if client is None:
        from . import Client
        client = Client()

    keep_obj = client.read(space, keep)
    dup_obj = client.read(space, dup)
    keep_blocks = keep_obj.get("blocks") or []
    dup_blocks = dup_obj.get("blocks") or []
    keep_keys = {
        _norm_text(block_text(b))
        for b in keep_blocks
        if block_text(b).strip() and b.get("type") not in _SKIP_MERGE_TYPES
    }

    unique: list[dict] = []
    seen: set[str] = set()
    skipped = 0
    dup_name = _object_name(dup_obj)
    dup_name_key = _norm_text(dup_name)
    for index, block in enumerate(dup_blocks):
        text = block_text(block).strip()
        typ = block.get("type")
        if not text or typ in _SKIP_MERGE_TYPES:
            skipped += 1
            continue
        if index == 0 and dup_name_key and _norm_text(text) == dup_name_key:
            skipped += 1  # Anytype's first block is the object name; the header already carries it.
            continue
        key = _norm_text(text)
        if unique_only and (key in keep_keys or key in seen):
            skipped += 1
            continue
        if key in seen:
            skipped += 1
            continue
        seen.add(key)
        unique.append(block)

    warnings: list[str] = []
    if keep_obj.get("type") != dup_obj.get("type"):
        warnings.append(
            f"类型不同：keep={keep_obj.get('type')}，dup={dup_obj.get('type')}；"
            "归档 dup 不会迁移它的类型或属性。"
        )
    link_count = sum(1 for b in dup_blocks if b.get("type") == "link")
    if link_count:
        warnings.append(
            f"dup 含 {link_count} 个 link block；归档 dup 后这些入链会变成死链。"
        )

    body = blocks_to_markdown(unique) if unique else ""
    if not body:
        return {
            "space": space, "keep": keep, "dup": dup,
            "dry_run": dry_run, "applied": False,
            "appended": 0, "skipped": skipped,
            "before_blocks": len(keep_blocks), "after_blocks": len(keep_blocks),
            "preview": [], "markdown": "", "warnings": warnings,
        }

    display_name = dup_name or dup
    markdown = f"## 合并自 {display_name}（{dup}）\n\n{body}"
    result = {
        "space": space, "keep": keep, "dup": dup,
        "dry_run": dry_run, "applied": False,
        "appended": len(unique), "skipped": skipped,
        "before_blocks": len(keep_blocks), "after_blocks": len(keep_blocks),
        "preview": _preview(unique), "markdown": markdown, "warnings": warnings,
    }
    if dry_run:
        return result

    if backup_path is not None:
        path = pathlib.Path(backup_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "space": space, "keep": keep, "dup": dup,
            "keep_object": keep_obj, "dup_object": dup_obj,
        }
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
        result["backup_path"] = str(path)

    last_id = keep_blocks[-1].get("id") if keep_blocks else None
    if last_id:
        client.insert_markdown(space, keep, markdown, after=last_id)
    else:
        client.insert_markdown(space, keep, markdown)
    after = client.read(space, keep)
    result["applied"] = True
    result["after_blocks"] = len(after.get("blocks") or [])
    return result
