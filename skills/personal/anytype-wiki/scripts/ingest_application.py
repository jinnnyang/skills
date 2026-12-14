"""Convert Technology-Lectotype markdown notes into Handbook objects.

Rules:
- H1 becomes the object name; body is created as markdown (tables/fences preserved by the server).
- ```mermaid fences are replaced by sentinel paragraphs, then swapped for embed blocks with
  processor=mermaid after creation (a fenced mermaid becomes a code block and does not render).
- local image links are replaced by sentinels, uploaded, and embedded as image blocks.
- properties: tags (topic), wiki_state (成型/草稿), source_link, 调研日期, linked_projects.
"""
from __future__ import annotations
import re, time, pathlib

SENT = "PLACEHOLDER{}TOKEN"
FENCE = re.compile(r"```mermaid[ \t]*\n(.*?)```", re.S)
LOCAL_IMG = re.compile(r"!\[[^\]]*\]\((?!https?://)([^)]+)\)")
DATE = re.compile(r"(\d{4}-\d{2}-\d{2})")

TAG_RULES = [
    ("cadcraft", "CAD与工程自动化"),
    ("codex", "Codex生态"),
    ("adr-", "Codex生态"),
    ("doubao", "Codex生态"),
    ("immich", "自托管与虚拟化"),
    ("photoprism", "自托管与虚拟化"),
    ("keeppass", "KeePass插件"),
    ("pi-", "Agent框架与协议"),
    ("termux", "Linux与命令行"),
    ("context", "应用选型"),
]
DRAFT = ("方案", "可行性", "讨论")
MANUAL = {
    "CADCraft-集成排障手册",
    "Codex-Desktop-便携化-排障手册",
    "Codex-会话数据重置手册",
    "CodexHost-Portable-排障手册",
}


def tag_for(path) -> str:
    key = str(path).lower()
    for needle, tag in TAG_RULES:
        if needle in key:
            return tag
    return "应用选型"

def clean_title(s: str) -> str:
    return s.replace("`", "").replace("*", "").strip()


def parse(path: pathlib.Path):
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines) if l.startswith("# ")), None)
    title = clean_title(lines[idx][2:].strip()) if idx is not None else path.stem
    body = "\n".join(lines[idx + 1:]) if idx is not None else text
    header = "\n".join(lines[:20])
    m = DATE.search(header)
    date = m.group(1) if m else ""
    if not date:
        m2 = re.search(r"(20\d{2})(\d{2})(\d{2})", path.stem)
        if m2:
            date = f"{m2.group(1)}-{m2.group(2)}-{m2.group(3)}"
    urls = re.findall(r"https?://[^\s<>)\]]+", header)
    urls = [u.rstrip(".,;，。；、") for u in urls]
    src = next((u for u in urls if "github.com" in u), urls[0] if urls else "")
    return title, body, date, src


def prepare(body: str):
    payloads = []

    def fence(m):
        i = len(payloads)
        payloads.append(("mermaid", m.group(1).strip()))
        return f"\n\n{SENT.format(i)}\n\n"

    body = FENCE.sub(fence, body)

    def img(m):
        i = len(payloads)
        payloads.append(("image", m.group(1)))
        return f"\n\n{SENT.format(i)}\n\n"

    body = LOCAL_IMG.sub(img, body)
    return body, payloads


def props_for(rel: pathlib.Path, date: str, src: str, project_id: str | None):
    p = {"tags": [tag_for(rel)]}
    if date:
        p["调研日期"] = date
    if src:
        p["source_link"] = src
    p["wiki_state"] = "草稿" if any(k in rel.name for k in DRAFT) else "成型"
    return p


def convert(client, space, path, rel, *, project_id=None, dry=False, pause=1.1):
    title, body, date, src = parse(path)
    body, payloads = prepare(body)
    type_key = "manual" if path.stem in MANUAL else "research"
    props = props_for(rel, date, src, project_id)
    if dry:
        return {"title": title, "type": type_key, "props": props,
                "payloads": [(k, v[:60]) for k, v in payloads]}
    obj = client._req("POST", f"/v2/spaces/{space}/objects",
                      json_body={"type": type_key, "name": title, "markdown": body,
                                 "properties": props},
                      params={"create_missing_options": "true"})
    time.sleep(pause)
    o = client.read(space, obj["id"])
    sent = {b["id"]: re.match(r"PLACEHOLDER(\d+)TOKEN", b.get("text") or "")
            for b in o["blocks"] if re.match(r"PLACEHOLDER(\d+)TOKEN", b.get("text") or "")}
    ops = []
    for bid, m in sent.items():
        i = int(m.group(1))
        kind, data = payloads[i]
        if kind == "mermaid":
            ops.append({"op": "insert_blocks",
                        "blocks": [{"type": "embed", "processor": "mermaid", "text": data}],
                        "after": bid})
        else:
            fp = (path.parent / data).resolve()
            f = client.upload_file(space, fp)
            time.sleep(pause)
            ops.append({"op": "insert_blocks",
                        "blocks": [{"type": "image", "object_id": f["id"], "style": "embed"}],
                        "after": bid})
        ops.append({"op": "delete_block", "id": bid})
    if ops:
        client.patch(space, obj["id"], ops)
        time.sleep(pause)
    return {"id": obj["id"], "title": title, "type": type_key, "blocks": len(o["blocks"]),
            "payloads": len(payloads), "ops": len(ops)}
