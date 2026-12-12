# Page write, embed, and slug rules

## Write a page

```bash
llm-wiki-admin page write wiki/concepts/example.md --file /tmp/example.md --yes
llm-wiki-admin page write wiki/concepts/example.md --file - --allow-overwrite --yes
```

Rules:

- Path must start with `wiki/`.
- Empty content is rejected.
- `--allow-overwrite` is required to replace an existing page.
- The API verifies byte-for-byte persistence before returning success.
- Keep the project schema: frontmatter fields (`type`, `title`, `aliases`, `tags`, `related`, `sources`), kebab-case filename, wikilinks.
- Cite source pages under `wiki/sources/` and state limitations; do not invent facts.

## Embed a page

```bash
llm-wiki-admin page embed wiki/concepts/example.md --yes
llm-wiki-admin page embed wiki/concepts/example.md --force --yes
```

Embedding builds/replaces the vector index for one page. Use it after an external write or a meaningful edit. Embedding can fail if the embedding provider is not configured or rate-limited.

## Slug audit

```bash
llm-wiki-admin slug audit --limit 50
```

Flags source page stems that:

- start with a digit (numeric filenames from bulk import)
- contain `--` (path-prefix slug)
- contain `_`
- are longer than 70 chars

Audit only. Renaming a page requires updating wikilinks, `wiki/index.md`, and any `sources` references; do not rename in bulk without a separate plan and backup.
