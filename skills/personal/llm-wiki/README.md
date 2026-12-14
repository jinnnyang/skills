# llm-wiki

`llm-wiki-admin` 的兼容别名技能。查询、导入、队列、页面、运维都使用 `llm-wiki-admin`；本技能只保留旧命令名和 `import llm_wiki` 入口。

## 来源

本机自研（2026-12-12 从 `~/.prime/agent/skills` 收编；2026-12-14 合并为别名）。无上游仓库。原目录与安装副本：`~/.prime/agent/skills/llm-wiki`。仓库副本与安装副本需手工同步。

## 触发

当旧脚本、旧文档或旧习惯仍调用 `llm-wiki ...`，或 Python 侧 `import llm_wiki` 时使用。新任务直接使用 `llm-wiki-admin`，不要为同一功能维护第二份实现。

## 用法

```bash
llm-wiki status
llm-wiki search "费马小定理" --top-k 5
llm-wiki read wiki/sources/fermat-little-theorem.md
```

这些命令在内部加载 `llm-wiki-admin/scripts/llm_wiki.py`。写入、导入、队列和运维命令见 `llm-wiki-admin` 的 `SKILL.md` 与 `references/ingest.md`。

## 文件

```
SKILL.md      # 指向 llm-wiki-admin 的说明
llm_wiki.py   # 兼容 shim，转发到 admin 的实现
```

## 限制

- 不包含独立实现；`llm-wiki-admin` 不在同一安装目录时 import 会失败。
- 新功能只加到 `llm-wiki-admin`，本技能保持薄。
