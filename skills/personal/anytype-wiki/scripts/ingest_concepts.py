"""Create Handbook concept pages from drafted markdown files.

Draft format: YAML front matter (title, sources[relative paths], tags[one]) + body.
Sources are resolved through lectotype_manifest.json; missing ones are reported, not guessed.
"""
from __future__ import annotations
import datetime as dt, json, pathlib, re, time
import yaml

FRONT = re.compile(r"^---\n(.*?)\n---\n?", re.S)


def parse(path: pathlib.Path):
    text = path.read_text(encoding="utf-8")
    m = FRONT.match(text)
    if not m:
        raise ValueError("no front matter")
    meta = yaml.safe_load(m.group(1))
    return meta, text[m.end():].strip()


def create_concepts(client, space, drafts_dir, manifest_path, collection_id,
                    *, pause=1.1, review_days=90, dry=False, tag_map=None):
    man = json.loads(pathlib.Path(manifest_path).read_text(encoding="utf-8"))
    man = {k.replace("\\", "/"): v for k, v in man.items()}
    out, missing = [], []
    for p in sorted(pathlib.Path(drafts_dir).glob("*.md")):
        meta, body = parse(p)
        ids, lost = [], []
        for s in meta.get("sources") or []:
            key = str(s).replace("\\", "/")
            if key in man:
                ids.append(man[key]["id"])
            else:
                lost.append(key)
        if lost:
            missing.append((p.name, lost))
        tag = (tag_map or {}).get(p.stem) or (meta.get("tags") or [None])[0]
        props = {"tags": [tag] if tag else [], "wiki_state": "成型",
                 "复查日期": (dt.date.today() + dt.timedelta(days=review_days)).isoformat()}
        if ids:
            props["来源"] = ids
        if dry:
            out.append({"file": p.name, "title": meta["title"], "sources": ids, "lost": lost})
            continue
        obj = client._req("POST", f"/v2/spaces/{space}/objects",
                          json_body={"type": "gai_nian", "name": meta["title"],
                                     "markdown": body, "properties": props},
                          params={"create_missing_options": "true"})
        time.sleep(pause)
        if collection_id:
            client.add_items(space, collection_id, [obj["id"]])
            time.sleep(pause)
        out.append({"id": obj["id"], "title": meta["title"], "sources": len(ids),
                    "blocks": None, "lost": lost})
    return out, missing
