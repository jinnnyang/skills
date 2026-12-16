# Operations

## Container

```bash
cd ~/Docker/llm-wiki
docker compose ps
docker compose logs --tail 100 llm-wiki
docker compose restart llm-wiki
```

The container also runs `llm-wiki-proxy` (OpenCode Go proxy) and publishes:

- `19828` — LLM Wiki HTTP API
- `19827` — clip server
- `127.0.0.1:6080` — noVNC (host loopback)

## Outbound LLM connectivity

If ingest fails with `LLM request failed after 3 retries: error sending request for url (https://aptapi.dev/...)`, the container cannot reach the LLM endpoint. The container does not inherit the host system proxy.

- Check from inside: `docker compose exec llm-wiki curl -sS -o /dev/null -w '%{http_code}' https://aptapi.dev/v1/models`; `000` means no route, `401` means reachable.
- Fix: inject `HTTP_PROXY` / `HTTPS_PROXY` / `NO_PROXY` into the `llm-wiki` service, and enable the same address in `app-state.json` `proxyConfig`.
- Use an IP, not a single-label hostname (e.g. `http://100.96.1.198:7897`), then `docker compose up -d`.
- The current project is `WIKI_PROJECT` in `.env`; the entrypoint rewrites `lastProject` on every start. Edit `.env` and restart to switch projects.

## Queue stuck in processing

Symptom: `llm-wiki-admin --project <name> queue` shows 3 tasks in `processing`, `wiki/sources` stops growing, and the queue file mtime does not change for several minutes. Cause: the app's in-flight generation stalls or loses its provider connection; the tasks never move on.

```bash
llm-wiki-admin --project <name> queue reset-processing --dry-run
llm-wiki-admin --project <name> queue reset-processing --yes --restart
```

This stops the container, backs up `ingest-queue.json`, resets every `processing` task to `pending`, and starts the container again. Check again after a few minutes; if the same tasks stall repeatedly, inspect their raw sources and the provider error instead of resetting in a loop.

## Stalled ingest: resume checkpoint never confirms

Symptom: one queue task keeps failing with `Generation resume returned no complete wiki file and did not confirm completion.` even after `retryCount` 3–5; other tasks finish, and `wiki/sources` already contains the page.

Cause: the app wrote `.llm-wiki/ingest-generation/<slug>-<fingerprint>.json` with `completedPaths`, but on resume the model did not return exactly `---RESUME COMPLETE---`. The generated files exist; the task cannot clear.

Check before repairing:

- Open the checkpoint and confirm every `completedPaths` entry exists under the project root.
- Confirm `sha256(raw source)` equals the hash you would write to `ingest-cache.json`.

Repair only when all checkpoint paths exist:

1. `docker compose stop llm-wiki`
2. Back up `.llm-wiki/ingest-queue.json`, `ingest-cache.json`, and the checkpoint.
3. Remove the failed task from `ingest-queue.json`.
4. Add an `ingest-cache.json` entry keyed by the source path: `{hash: sha256(raw), timestamp: <ms>, filesWritten: <checkpoint paths + wiki/index.md + wiki/overview.md>}`.
5. Delete the checkpoint.
6. `docker compose start llm-wiki`
7. Run `wiki verify`; embed the source page if its vectors are missing.

Do not retry blindly: each retry re-enters the same resume branch and fails the same way.

## Health

```bash
llm-wiki-admin ops health
llm-wiki status
```

`/health` is unauthenticated. Other endpoints require `X-LLM-Wiki-Token` or `Authorization: Bearer`.

## Backup

```bash
llm-wiki-admin ops backup
```

Copies to `~/Backups/llm-wiki-admin-<timestamp>/`:

- `app-state.json`
- `ingest-queue.json`
- `review.json`
- `purpose.md`, `schema.md`

It does not copy the full `wiki/` tree. For a full backup, snapshot `~/Docker/llm-wiki/data/wiki/math-reference` separately.

`app-state.json` contains provider API keys. The source file should be mode 0600; the backup directory is 0700 and files are 0600. Treat backups as secrets.

## Token and MCP

- Token: `LLM_WIKI_API_TOKEN` in `~/Docker/llm-wiki/.env` (0600).
- MCP is enabled in Settings → API + MCP (`apiConfig.mcpEnabled=true`).
- MCP wrapper: `~/.local/bin/llm-wiki-mcp`; pins `math-reference`, reads the token from `.env`, and exits if the token is missing.
  It does **not** force MCP on. If MCP tools report “MCP access is disabled” after a container restart, re-enable Settings → API + MCP → Enable MCP access.
  `LLM_WIKI_MCP_FORCE=1` exists as an explicit opt-in for local debugging only; it bypasses the app toggle and exposes the write tools.
- Do not put the token in MCP client JSON or shell history.


## Nginx entry

The Mac mini `nginx-proxy` container is the single port-80 entry. Each app has its own vhost file; llm-wiki uses `~/Docker/nginx/conf.d/llm-wiki.conf`:

```nginx
server {
    listen 80;
    server_name llm-wiki.jinyangmac-mini.hs.local
                llm-wiki.jinyangmac-mini;

    resolver 127.0.0.11 valid=10s ipv6=off;
    set $llm_wiki_upstream http://host.docker.internal:19828;

    client_max_body_size 32m;

    location / {
        proxy_pass $llm_wiki_upstream;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header Connection "";
        proxy_buffering off;
        proxy_cache off;
        proxy_read_timeout 3600s;
        proxy_send_timeout 3600s;
    }
}
```

MagicDNS only resolves the node name, so clients need a hosts entry:

```text
100.96.2.49 llm-wiki.jinyangmac-mini.hs.local llm-wiki.jinyangmac-mini
```

On the Mac mini itself use `127.0.0.1` instead of `100.96.2.49`. The same pattern is used by `fireflyiii.*` and `anytype.*`.

Test and reload:

```bash
docker exec nginx-proxy nginx -t
docker exec nginx-proxy nginx -s reload
curl -s -H 'Host: llm-wiki.jinyangmac-mini.hs.local' http://127.0.0.1/health
```

The matching skill profile is `nginx`:

```bash
llm-wiki --profile nginx status
llm-wiki --profile nginx search "费马小定理"
```

This is a tailnet/LAN entry, not a public internet entry. For true public access, put nginx on a public VPS or use Tailscale Funnel/Cloudflare Tunnel, and keep the token/path allowlist rules.

## Remote access

- Tailnet API: `http://100.96.2.49:19828/api/v1` (token required).
- The app setting `allowLanAccess` is `true`, but the host firewall/LAN test currently returns `000` for `192.168.236.26:19828`; do not rely on LAN exposure. Keep the API tailnet-only.
- noVNC: `http://jinyangmac-mini.hs.local:8080/vnc.html?autoconnect=1&resize=scale`.
