# Deploying the live page

The page is one container: FastAPI + SSE, HTTP Basic auth on every route except `GET /healthz` (answers `ok`, nothing else).
Replay runs need no API keys. Live runs need `ANTHROPIC_API_KEY` and `HILMA_API_KEY`.

**Budgets that matter**
- A live run has a **90 s** budget: the page offers the recorded backup after 90 s. Expect roughly 30 to 90 s (web search, page fetches, Claude extraction, Hilma).
- The stream is quiet for tens of seconds during `find` and `read`. The server therefore sends an SSE comment (`: keep-alive`) every 15 s (`SSE_HEARTBEAT`), so idle-timeout proxies (typically 30 to 100 s) do not cut it.
- Do **not** put the page behind a proxy that buffers responses or caps response time below about 120 s. Nginx needs `proxy_buffering off; proxy_read_timeout 180s;` (the app already sends `X-Accel-Buffering: no`). Caddy needs nothing beyond `flush_interval -1` (below). Cloudflare's proxy cuts at 100 s without data; the heartbeat covers it, but a plain DNS-only record is safer.
- Basic auth over plain HTTP sends the password in clear: always serve over HTTPS.

Pick a long random password, e.g. `openssl rand -base64 18`.

## A. Any Linux VPS with Docker (+ Caddy for HTTPS)

Needs a DNS A record `live.example.com` -> the server's IP, and ports 80 and 443 open.

```bash
# 1. get the code and build (repo root)
git clone <repo-url> pretender && cd pretender
docker build -f live/Dockerfile -t pretender-live .

# 2. secrets in a file only root can read (never commit it)
cat > /etc/pretender.env <<'EOF'
LIVE_USER=judge
LIVE_PASSWORD=CHANGE-ME-long-random
ANTHROPIC_API_KEY=sk-ant-...
HILMA_API_KEY=...
EOF
chmod 600 /etc/pretender.env

# 3. run: restarts on crash and on reboot, listens on localhost only (Caddy is the public face)
docker volume create pretender-data
docker run -d --name pretender --restart unless-stopped \
  --env-file /etc/pretender.env -p 127.0.0.1:8080:8080 -v pretender-data:/data pretender-live

# 4. HTTPS reverse proxy: Caddy fetches and renews the certificate by itself
apt-get update && apt-get install -y caddy
cat > /etc/caddy/Caddyfile <<'EOF'
live.example.com {
    reverse_proxy 127.0.0.1:8080 {
        flush_interval -1          # stream SSE events as they arrive
    }
}
EOF
systemctl reload caddy

# 5. check it (from your laptop, repo checked out)
python live/smoke.py --url https://live.example.com --user judge --password 'CHANGE-ME-long-random' --live
```

Without keys in the env file the page still works in replay mode (the UI says why live is off).

Update: `git pull && docker build -f live/Dockerfile -t pretender-live . && docker rm -f pretender && docker run -d ...` (same `docker run` as step 3).
Logs: `docker logs -f pretender`. Health: `curl https://live.example.com/healthz` prints `ok`; Docker's own HEALTHCHECK uses the same route.

## B. Managed host: Fly.io (config: `live/fly.toml`)

Chosen because its proxy streams responses and imposes no short request cap, it runs the Dockerfile as is, and a 512 MB
shared machine costs a few dollars a month (check current pricing; there is no guaranteed free tier). Render's free tier
sleeps when idle (a cold start in front of the judges), so a paid always-on instance would be needed there too.

```bash
curl -L https://fly.io/install.sh | sh && fly auth login
# repo root. Pick a unique app name and put it in `app = ` of live/fly.toml first.
fly apps create <your-app-name>
fly secrets set --app <your-app-name> LIVE_USER=judge LIVE_PASSWORD='CHANGE-ME-long-random' \
  ANTHROPIC_API_KEY=sk-ant-... HILMA_API_KEY=...
fly deploy --app <your-app-name> --config live/fly.toml --dockerfile live/Dockerfile --remote-only
python live/smoke.py --url https://<your-app-name>.fly.dev --user judge --password 'CHANGE-ME-long-random' --live
```

HTTPS is automatic (`force_https`). Health checks hit `/healthz`. `min_machines_running = 1` and `auto_stop_machines = "off"`
keep one machine warm. Logs: `fly logs`. Rotate a secret: `fly secrets set ...` (redeploys).

## Smoke test

`python live/smoke.py --url URL --user U --password P [--live] [--budget 90]` (Python 3 standard library only). It checks:
`/healthz` open and `ok`; page, status and run refuse missing or wrong credentials; a replay streams find, read, check, predict, decide in order
and ends with a `result` (window, light, verified quotes); with `--live`, one real run on Valkean ruusun koulun laajennus / Ikaalisten kaupunki
inside the budget. Exit 0 = pass, 1 = a named check failed. `--live` costs one real Claude run.
