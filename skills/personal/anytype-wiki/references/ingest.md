# Ingest 操作手册（模式一的完整代码）

> `SKILL.md` 的模式一只给步骤；这里是可直接复制的代码与模板。第一次 Ingest 前通读一遍。
> `<SKILL DIR>` = 包含 SKILL.md 的目录；`raw_dir` 默认 `<SKILL DIR>/raw`。
> 开始前先过 `SKILL.md` 的「写入前硬清单」（空间章程 → 模式 → 类型 key → 去重 → 蓝图确认 → 自检）。
> 所有 `c.*` 的参数以 `SKILL.md` 的「常用调用速查」为准；`sid` 来自 `c.space_id(空间名)`。

## -0. 选空间（写入前第一件；按 SKILL.md「选哪个空间」判定序列）

用户已指定空间名就直接 `sid = c.space_id(名)`。否则逐个空间找章程（对象名含「章程」；有 `wiki_memory` 类型时优先查该类型；若该空间章程另有命名，以章程/约定为准），把空间名 + 章程摘要/类型清单拿给用户确认，**不要只看 `default_space_id`**：

```python
def charter_of(space_id, c):
    tmap = {x["name"]: (x.get("key") or x.get("id")) for x in c.types(space_id)}
    k = tmap.get("wiki_memory")
    if k:
        hits = [x for x in c.search(space_id, query="章程", type=k)["data"] if "章程" in (x.get("name") or "")]
        if hits:
            return c.read(space_id, hits[0]["id"])
    for x in c.search(space_id, query="章程")["data"]:
        if "章程" in (x.get("name") or ""):
            return c.read(space_id, x["id"])
    return None

for sp in c.spaces():
    ch = charter_of(sp["id"], c)
    print(sp["name"], sp["id"], "有章程" if ch else "无章程", (anytype_wiki.object_text(ch)[:120] if ch else ""))
# 唯一匹配 → sid = 对应空间 id，并在回复里说明所选空间与依据；否则问用户
```

## 0. 先赋值（后面所有代码都用这些变量）

```python
import datetime, hashlib, json, pathlib

raw_dir = pathlib.Path(c.cfg.get("raw_dir") or (c.skill_dir or pathlib.Path.cwd()) / "raw")
path = raw_dir / "原文.md"        # 落盘后的原文；URL 资料先转成 md 再赋值
标题 = "…"
url = "…"                         # 没有链接就留空串
摘要 = "…"
概念与目标页列表 = ["Docker"]     # 蓝图里的概念/实体/目标页名称
一句话动作 = "…"                  # 写进日志的一行摘要
today = datetime.date.today().isoformat()

# 日志对象 id：LOG_NAME 换成章程里写明的日志对象名
LOG_NAME = "Wiki 日志"
_found = c.search(sid, query=LOG_NAME)["data"]
if not _found:
    raise RuntimeError("没有日志对象：先建一个并写进章程（SKILL.md 模式一步7）")
log_id = _found[0]["id"]
# 空间还没有日志对象：先按 SKILL.md 模式一步7 建一个并写进章程，再回来取 id
```

## 1. 去重（落原文后立刻做）

缓存放在 `raw_dir/.ingest_cache.json`，不入 Anytype。结构：`{sha256: {oid, title, at}}`。

```python
CACHE = raw_dir / ".ingest_cache.json"

def sha256_file(p):
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()

def cache_load():
    return json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {}

def cache_save(cache):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

def already_ingested(path, space_id, c):
    """返回 True 表示跳过；对象已删则清掉缓存条目继续。缓存键带空间 id，避免同一资料合法进多个空间时误 skip。"""
    h = f"{space_id}:{sha256_file(path)}"
    cache = cache_load()
    hit = cache.get(h)
    if not hit:
        return False, h, cache
    try:
        c.read(space_id, hit["oid"])
        return True, h, cache
    except RuntimeError:
        cache.pop(h, None)
        cache_save(cache)
        return False, h, cache

skip, h, cache = already_ingested(path, sid, c)
# skip 为 True：本篇结束（REPL 里就别往下跑；有日志对象的话补一条 skip 条目）
```

规则：
- 命中且对象还在 → 日志记 `skip`，本篇结束。
- 命中但对象已删 → 删条目，按新资料处理。
- 处理成功后再写缓存（见 §5），失败不写。

## 2. Pass 1：蓝图（只读，不写 Anytype）

读原文后按下面模板逐项填，**整份发给用户确认**。填不出的写「无」，不要跳过。

```markdown
### 提取蓝图：<标题>
- 空间：<名称>（依据：章程目的/类型匹配）
- 一句话摘要：
- 核心论点与关键数据：
- 实体（人名/产品/组织/数据集）：
- 概念与模式（架构/方法/协议）：
- 与已有内容的矛盾或共识变化：
- 要挂的已有页（写页面名，注明概念/实体/对比）：
- 候选概念（第一次出现，本次不建页）：
```

确认前不要调用任何写接口。

## 3. Pass 2：建来源页

```python
tmap = {x["name"]: (x.get("key") or x.get("id")) for x in c.types(sid)}
pmap = {x["name"]: (x.get("key") or x.get("id")) for x in c.properties(sid)}
K_source, K_concept = tmap["来源"], tmap["概念"]
# 缺属性先建（只建章程里已列出的）：c.create_property(sid, "候选概念", "text")

props = {pmap["链接"]: url}
if pmap.get("标签"):
    props[pmap["标签"]] = ["已存在的选项"]   # 没有该选项就删掉这行
src = c.create(sid, K_source, f"{today} {标题}", markdown=摘要, properties=props)
src_id = src["id"]
```

- 类型或属性 key 缺失 → 回模式 0，不要临时硬造。
- `标签` 是 multi_select：**只能写已存在的选项**（先 `c.properties(sid)` 看 options）。新标签客户端铸不了（会 400），要么请用户在 UI 加，要么这次不写 `标签`。
- 响应不回显自定义属性，写完 `c.read(sid, src_id)` 确认 `链接`、`标签` 已落。
- 正文里引用已有页用 link block（写对象 id），不要用 `[[...]]`。

## 4. Pass 2：自下而上挂来源 / 登记候选

对蓝图里的每个实体、概念、目标页：

```python
def attach_or_candidate(name, kind_key, src_id, c, sid, pmap):
    hit = c.search(sid, query=name, type=kind_key)["data"]
    if hit:
        c.set_properties(sid, hit[0]["id"], add={pmap["来源"]: [src_id]})
        return "linked"
    # 未立页：只登记候选（文本属性，逗号分隔）
    cur = c.read(sid, src_id).get("properties", {}).get(pmap["候选概念"], "") or ""
    names = [x.strip() for x in str(cur).split(",") if x.strip()]
    if name not in names:
        names.append(name)
        c.set_properties(sid, src_id, set={pmap["候选概念"]: ",".join(names)})
    return "candidate"

linked = [attach_or_candidate(n, K_concept, src_id, c, sid, pmap)
          for n in 概念与目标页列表]
```

候选是唯一「待立」标记：不要用 `标签`（multi_select 新选项客户端铸不了），不要只写在正文里（搜不到）。
属性关系（概念页 `来源` → 来源页）在 Anytype 里双向可见，算已互惠；正文 link block 才需要检查回链。

## 5. 立页判定（每次 Ingest 收尾跑一次）

```python
概念名 = "Docker"        # 本次要判定是否立页的概念
正文 = "…"               # 达到 2 篇时新建概念页的正文
K_cand = pmap["候选概念"]

rows, seen = [], 0
while True:                                  # c.list 单页上限 1000，必须翻页
    page = c.list(sid, limit=1000, offset=seen)
    rows.extend(page["data"])
    seen += len(page["data"])
    if not page.get("has_more") or not page["data"]:
        break

hits = []
for r in rows:
    if r.get("type") != K_source:            # type 字段第一次打印一行确认
        continue
    props = c.read(sid, r["id"]).get("properties", {})
    names = [x.strip() for x in str(props.get(K_cand, "")).split(",")]
    if 概念名 in names:                       # 精确比对，避免 "Docker" 命中 "Docker Compose"
        hits.append(r["id"])

if len(hits) >= 2:
    c.create(sid, K_concept, 概念名, markdown=正文, properties={pmap["来源"]: hits})
    # 立页后从各来源页的候选里移除，避免下轮重复命中
    for rid in hits:
        props = c.read(sid, rid).get("properties", {})
        names = [x.strip() for x in str(props.get(K_cand, "")).split(",") if x.strip()]
        if 概念名 in names:
            names.remove(概念名)
            c.set_properties(sid, rid, set={K_cand: ",".join(names)})
```

- `概念名`、`正文` 在需要立页时赋值（来自蓝图）。
- `状态` 若是 select 且选项没建，不要传这个键（会 400）；选项只能用户在 UI 加。

## 6. 日志、自检、写缓存

```python
entry = f"- [{today}] ingest | {标题} | {一句话动作}"
outline = c.read(sid, log_id, outline=True)
blocks = outline.get("blocks", [])
last = blocks[-1]["id"] if blocks else None     # 字段名第一次打印确认
if last:
    c.insert_markdown(sid, log_id, entry, after=last)
else:
    c.insert_markdown(sid, log_id, entry)

# 自检三问
assert c.search(sid, query=标题)["data"], "搜索找不到新页"
assert 标题 in str(c.read(sid, log_id)), "日志没有新条目"
if 概念与目标页列表:
    assert linked, "来源关系没挂：既没挂到已有页，也没登记候选"

# 写缓存
cache[h] = {"oid": src_id, "title": 标题, "at": today}
cache_save(cache)
```

## 7. 互惠链接检查

1. 属性关系（概念页的 `来源` → 来源页）在 Anytype 里双向可见，不需要额外回链。
2. 正文 link block 指向 B 时，B 要能回指 A：优先加属性，没有合适属性就在 B 正文加回链。
3. 两者都做不到，说明这次引用不该存在，删掉 A 里的链接。

Lint 的 `dead_ends` 只抓「零出链」；单向 link block 靠这条人工规则，代码不查。
