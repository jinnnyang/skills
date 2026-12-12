# Local, tailnet, and public access

## Current state (2026-12-12)

- Local API: `http://127.0.0.1:19828/api/v1` — works.
- Tailnet API: `http://100.96.2.49:19828/api/v1` — works from the tailnet; token required.
- Nginx entry: `http://jinyangmac-mini.hs.local/llm-wiki/api/v1` — nginx-proxy on the Mac mini (port 80) proxies to `host.docker.internal:19828`; tested health and search. This is a tailnet/LAN entry, not a public internet entry.
- LAN API: `192.168.236.26:19828` — blocked (`000`); keep it that way.
- noVNC: `tailscale serve --http=8080 6080`, tailnet only.
- Tailscale Funnel: **not available yet** — `tailscale funnel --bg --https=443 19828` returns
  `Funnel not available; HTTPS must be enabled.` `tailscale cert` returns
  `your Tailscale account does not support getting TLS certs`.

## Config

The `local`, `tailnet`, and `nginx` profiles use plain HTTP because the traffic stays on loopback or inside WireGuard; public profiles must use HTTPS.

`~/.config/llm-wiki/config.json` (0600) holds profiles:

```json
{
  "default_profile": "local",
  "profiles": {
    "local": {
      "base_url": "http://127.0.0.1:19828",
      "project": "math-reference"
    },
    "tailnet": {
      "base_url": "http://100.96.2.49:19828",
      "project": "math-reference",
      "token_env": "LLM_WIKI_API_TOKEN"
    },
    "nginx": {
      "base_url": "http://jinyangmac-mini.hs.local/llm-wiki",
      "project": "math-reference",
      "token_env": "LLM_WIKI_API_TOKEN"
    },
    "remote": {
      "base_url": "https://wiki.example.com",
      "project": "math-reference",
      "token_file": "~/.config/llm-wiki/remote.token",
      "verify_tls": true,
      "timeout": 120
    }
  }
}
```

The `remote.token` file must be mode 0600. A profile may also use an inline `"token"` field, but `token_file` is preferred; the config itself must stay 0600. `LLM_WIKI_API_BASE_URL` overrides the base URL; `LLM_WIKI_PROFILE` selects a profile. A global `LLM_WIKI_API_TOKEN` is only a local-profile convenience and is not sent to a remote profile.


### Nginx on a VPS (true public)

If nginx runs on a public VPS and reaches the Mac mini over Tailscale, keep the same prefix on the VPS and proxy to the tailnet IP:

```nginx
location /llm-wiki/ {
    proxy_pass http://100.96.2.49:19828/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
    proxy_set_header Connection "";
    proxy_buffering off;
    proxy_read_timeout 3600s;
}
```

Terminate TLS on the VPS and use the `remote` profile (`https://your.domain/llm-wiki`) with a 0600 token file. Restrict admin routes at the proxy if the endpoint is public.

## Option A — Tailscale Funnel (recommended, no third party)

Requires HTTPS certificates enabled for the tailnet:

1. Open the Tailscale admin console → DNS → enable **HTTPS Certificates**.
2. Expose only the API, never the desktop:

```bash
# macOS app install: /Applications/Tailscale.app/Contents/MacOS/Tailscale
tailscale funnel --bg --https=443 19828
tailscale funnel status
```

3. Public URL is typically `https://jinyangmac-mini.<tailnet>.ts.net`.
4. Test with the token:

```bash
curl -s https://jinyangmac-mini.<tailnet>.ts.net/api/v1/health
llm-wiki --profile remote status
```

Do **not** funnel `6080` (noVNC is full desktop control).

## Option B — Cloudflare Tunnel (own domain)

Use a named tunnel and a hostname such as `wiki.example.com`; enable Cloudflare Access
if the endpoint should require SSO in addition to the API token. Quick tunnels
(`trycloudflare.com`) are ephemeral and should not be used for a stable skill config.

## Option C — VPS reverse proxy

Caddy/nginx on a VPS with TLS, proxying to the tailnet or via a WireGuard/Tailscale link.
Add rate limiting and a path/method allowlist.

## Security invariants for public access

1. **HTTPS only.** Never send the API token over plain public HTTP.
2. **The API token is unscoped.** It can read, write pages, embed, rescan, and resolve reviews.
   A public endpoint should sit behind a reverse proxy that allowlists read/search/chat and blocks
   admin routes (`/pages/write`, `/pages/embed`, `/sources/rescan`, `/reviews/*`).
3. **Chat is powerful.** The chat agent can call wiki/source/workspace tools. If the endpoint is
   truly public, consider blocking `/chat` or putting Cloudflare Access in front.
4. **Rate limit and log** the public endpoint; rotate the token if it leaks.
5. **Never expose noVNC publicly.** It is a full remote desktop.
6. **Keep a tailnet-only profile** for trusted agents; use the public profile only for read-only clients.
