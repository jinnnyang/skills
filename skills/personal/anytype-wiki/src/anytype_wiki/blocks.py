"""Pure block/text helpers for Anytype objects.

No network, no writes. Used by curation/export code and tests.
"""
from __future__ import annotations

import re
from typing import Any

_SKIP_TEXT_TYPES = {"embed", "image", "file", "audio", "video", "html", "bookmark"}
_FENCE_LANG = re.compile(r"^[A-Za-z0-9_+.-]+$")


def block_text(block: dict) -> str:
    """Return a block's plain text, accepting both string and {"text": ...} forms."""
    text = block.get("text")
    if isinstance(text, dict):
        text = text.get("text")
    return text if isinstance(text, str) else ""


def object_text(obj: dict) -> str:
    """Plain text of all non-empty, non-embedded blocks, one line each."""
    parts = []
    for block in obj.get("blocks", []) or []:
        if block.get("type") in _SKIP_TEXT_TYPES:
            continue
        text = block_text(block).strip()
        if text:
            parts.append(text)
    return "\n".join(parts)


def blocks_to_markdown(blocks: list[dict]) -> str:
    """Best-effort Markdown rendering; never used to write back to Anytype."""
    out: list[str] = []
    for block in blocks or []:
        typ = block.get("type") or ""
        text = block_text(block).strip()
        indent = "  " * max(0, int(block.get("indent") or 0))
        if typ == "divider":
            out.append("---")
            continue
        if typ in _SKIP_TEXT_TYPES:
            continue
        if not text:
            continue
        if typ == "heading_1":
            out.append(f"# {text}")
        elif typ == "heading_2":
            out.append(f"## {text}")
        elif typ == "heading_3":
            out.append(f"### {text}")
        elif typ == "bulleted_list_item":
            out.append(f"{indent}- {text}")
        elif typ == "numbered_list_item":
            out.append(f"{indent}1. {text}")
        elif typ == "quote":
            out.append(f"> {text}")
        elif typ == "code":
            lang = block.get("language") or ""
            lang = lang if isinstance(lang, str) and _FENCE_LANG.match(lang) else ""
            fence = "~~~" if "```" in text else "```"
            out.append(f"{fence}{lang}\n{text}\n{fence}")
        elif typ == "equation":
            out.append(f"$$\n{text}\n$$")
        elif typ == "link":
            target = block.get("object_id") or ""
            out.append(f"- [[{target}]]" if target else f"{indent}- {text}")
        else:
            out.append(f"{indent}{text}")
    return "\n\n".join(out)
