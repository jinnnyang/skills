"""md -> Anytype 转换管线（Notebooks 989 页迁移提炼）。

要点：
- 批量 create 前必须拉全量 list 建「已存在标题」集合做 dedupe（同标题页只能 permanent delete 清理）
- PATCH 1 rps 限速：每写操作后 sleep(1.05)
- add_items 后必须回读 collection_items 全量对账（读接口默认 25，25 是读上限不是写入失败）
- frontmatter 剥离 -> tags 映射；[[wikilink]] 剥壳留文本并记录 dangling；
  失效图片引用就地标注；$$..$$ -> equation 块（insert+delete，不能 update_block 重类型）
"""
from __future__ import annotations

import re
import time
import mimetypes
from collections import Counter

IMG_RE = re.compile(r'!\[([^\]]*)\]\(([^)]+)\)')
LINK_RE = re.compile(r'\[\[([^\]|]+)(?:\|[^\]]*)?\]\]')
DISPLAY_MATH_RE = re.compile(r'\$\$(.+?)\$\$', re.S)


def strip_frontmatter(txt: str):
    """-> (body, tags list)"""
    fm_tags = []
    if txt.startswith("---"):
        end = txt.find("---", 3)
        fm, txt = txt[3:end], txt[end + 3:].lstrip("\n")
        m = re.search(r"tags:\s*\n((?:\s*-\s*.+\n)+)", fm) or re.search(r"tags:\s*\[([^\]]+)\]", fm)
        if m:
            raw = m.group(1) or m.group(2)
            fm_tags = [x.strip(" -\n\"'") for x in re.split(r"[,\n]", raw) if x.strip(" -\n\"'")]
    return txt.strip(), fm_tags


def clean_wikilinks(txt: str):
    """[[a|b]] -> a (keep text), return (txt, dangling targets)"""
    targets = [m.strip() for m in LINK_RE.findall(txt)]
    return LINK_RE.sub(lambda m: (m.group(1) or "").strip(), txt), targets


def clean_images(txt: str, *, resolve=None):
    """失效本地图引用就地标注；resolve(path)->bool 可判存在。返回 (txt, stripped_count)"""
    n = 0
    def repl(m):
        nonlocal n
        n += 1
        return f"（图缺失：原引用 {m.group(2)[:60]}）"
    if resolve is not None:
        def repl2(m):
            nonlocal n
            if resolve(m.group(2)):
                return m.group(0)
            n += 1
            return f"（图缺失：原引用 {m.group(2)[:60]}）"
        return IMG_RE.sub(repl2, txt), n
    return IMG_RE.sub(repl, txt), n


def extract_display_math_blocks(txt: str):
    return DISPLAY_MATH_RE.findall(txt)


def math_to_equation_ops(client, space: str, oid: str) -> int:
    """把页面里的 $$..$$ 纯文本段落转成 equation 块（insert+delete）。返回转换数。"""
    f = client.read(space, oid)
    ops = []
    for b in f.get("blocks", []):
        if b["type"] != "paragraph":
            continue
        tx = (b.get("text") or "").strip()
        if tx.startswith("$$") and tx.endswith("$$") and len(tx) > 4:
            ops.append({"op": "insert_blocks", "before": b["id"],
                        "blocks": [{"type": "equation", "processor": "latex",
                                    "text": tx[2:-2].strip()}]})
            ops.append({"op": "delete_block", "id": b["id"]})
    if ops:
        client.patch(space, oid, ops)
    return len(ops) // 2


class BatchMigrator:
    """带 checkpoint 的批量迁移器。usage:
        m = BatchMigrator(client, space="x4sk5i", log_id=LOG_ID)
        m.load_existing_titles()
        m.run(files, type_key="manual", tagger=my_tagger)
        中断后重新 load_existing_titles() 续跑。"""

    def __init__(self, client, space: str, log_id: str | None = None, delay=1.05):
        self.c = client
        self.space = space
        self.log_id = log_id
        self.delay = delay
        self.titles: set[str] = set()

    def load_existing_titles(self):
        rows, off = [], 0
        while True:
            d = self.c.list(self.space, limit=1000, offset=off)
            rows.extend(d["data"]); off += len(d["data"])
            if not d.get("has_more") or not d["data"]:
                break
        self.titles = {r.get("name") for r in rows if r.get("name")}
        self._space_rows = rows
        return len(self.titles)

    def run(self, files, type_key: str, tagger=None, extra_props=None, on_progress=None):
        ok, fail = [], []
        for i, q in enumerate(files):
            title = q.stem
            if title in self.titles:
                continue  # dedupe
            try:
                body, fm_tags = strip_frontmatter(q.read_text(encoding="utf-8", errors="replace"))
                body, targets = clean_wikilinks(body)
                body, _ = clean_images(body)
                props = dict(extra_props or {})
                if tagger:
                    tg = tagger(title, body, fm_tags)
                    if tg: props["tags"] = tg
                r = self.c.create(self.space, type_key, title, markdown=body, properties=props or None)
                ok.append((title, r["id"])); self.titles.add(title)
                time.sleep(self.delay)
                if on_progress and (i + 1) % 25 == 0:
                    on_progress(i + 1, len(files))
            except Exception as e:
                fail.append((q.name, str(e)[:120])); time.sleep(self.delay)
        return ok, fail

    def add_to_collection_checked(self, coll_id: str, ids: list[str]) -> int:
        """按 50 分块 add_items，回读补漏，返回实际成员数。

        不依赖 API 回执里的 total；以 collection_items() 的全量结果为准。
        """
        wanted = list(dict.fromkeys(ids))
        for _ in range(3):
            current = {
                (item.get("id") if isinstance(item, dict) else item)
                for item in self.c.collection_items(self.space, coll_id)
            }
            missing = [oid for oid in wanted if oid not in current]
            if not missing:
                break
            for start in range(0, len(missing), 50):
                self.c.add_items(self.space, coll_id, missing[start:start + 50])
                time.sleep(self.delay)
        return len(self.c.collection_items(self.space, coll_id))
