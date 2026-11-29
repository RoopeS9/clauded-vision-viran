# Live prediction page

One input (project, optional buyer, optional URL) -> a streamed run of **find, read, check, predict, decide** -> a result card:
window on a timeline, traffic light, verbatim-checked quotes, buying route. English, HTTP Basic auth.

All decisions reuse the repo: `extract_evidence.py` (read), `verify.py` C16 quote check / C14 light rule / registry windows (check, predict, decide),
`buying_route.py` (Hilma), `schema/signal_types.yaml` and `schema/supplier_profile.fi_furniture.yaml`. ST02 (completion-anchored; Finnish buyers 8..17 months before completion via the registry `lag.by_country.FI` override, default 0..9)
is used when a dated completion/opening is found, else ST01 (construction + 13..29 months). ST09 caps the light at yellow if the buyer has its own framework/DPS.

## Environment variables
| Var | Needed | Meaning |
|---|---|---|
| `LIVE_USER`, `LIVE_PASSWORD` | always | Basic auth; the app refuses to start without them |
| `ANTHROPIC_API_KEY`, `HILMA_API_KEY` | live mode only | Claude web search + extraction (`claude-opus-5-5`), Hilma. Without them the UI offers replay only and says why |
| `PARALLEL_API_KEY` | optional | Adds a Parallel Search finder next to Claude's web search (both run at once; picks interleaved; every source still goes through the same read and quote check). Unset: Claude's search only |
| `LIVE_DATA_DIR` | no | where live runs save page snapshots (default `live/data`; `/data` in Docker) |
| `SSE_HEARTBEAT` | no | seconds between keep-alive comments in live streams (default 15) |
| `REPLAY_SPEED` | no | multiplier for replay delays (default 1, `0` = instant) |

## Run
```bash
# local
pip install -r live/requirements.txt
LIVE_USER=judge LIVE_PASSWORD=secret uvicorn app:app --app-dir live --port 8080

# docker (build from the repo root)
docker build -f live/Dockerfile -t pretender-live .
docker run -p 8080:8080 -e LIVE_USER=judge -e LIVE_PASSWORD=secret \
  -e ANTHROPIC_API_KEY=... -e HILMA_API_KEY=... -v pretender-data:/data pretender-live

# tests (mocked Claude)
python -m pytest -q live/tests

# first live test on the server (needs both keys); the project is the Ikaalinen example, URL is the Peab press release
curl -N -u judge:secret "http://localhost:8080/api/run?mode=live&project=Valkean%20ruusun%20koulun%20laajennus&buyer=Ikaalisten%20kaupunki"
```
`GET /healthz` answers `ok` without auth (platform health checks); every other route needs the password.

**Deploy:** see [DEPLOY.md](DEPLOY.md) (Docker + Caddy on any VPS, or Fly.io with `fly.toml`). **Smoke test** a running instance:
```bash
python live/smoke.py --url https://HOST --user judge --password secret          # auth + replay end to end
python live/smoke.py --url https://HOST --user judge --password secret --live   # plus one real run, 90 s budget
ANTHROPIC_API_KEY=... HILMA_API_KEY=... python -m pytest -q live/tests/test_live_smoke.py -s   # same, in-process; skipped without both keys
```
In live mode the server sends an SSE comment every 15 s (`SSE_HEARTBEAT`) so proxies do not cut a quiet stream. A run past 90 s makes the UI offer the cached backup.

## SSE contract
`GET /api/run?project=&buyer=&url=&mode=live|replay`, `text/event-stream`. Events:
- `step`: `{step: find|read|check|predict|decide, status: running|done|error, title, detail, data, sources:[{url,title,published_at,date_basis?}], mode}`
- `result` (last): `{project, buyer, made_as_of, signals, window:{earliest,latest,basis}, light: green|yellow|red, light_reason, buying_route:{route,evidence,action,as_of}, supplier_action, quotes:[{text,text_en,url,title,published_at,verified}], quote_check:{verified,total}, caveats, profile, hindsight?, mode}`
- `error`: `{message}` (ends the stream; also sent for missing keys, bad URL, no sources)

Replay: `project` matches a cached run by id or name (`noodi`, `mankala`, `ikaalinen`). `GET /api/status` lists them and says whether live is available.

## Cached runs
`live/cache/*.json` are recorded by running the real pipeline offline: evidence JSON (the saved Claude extraction) + page snapshots in `cases/sources/` +
a saved `buying_route.py --json` result. Nothing is hand-written. To add one:
```bash
python live/build_cache.py --id kauramaki --title "Kauramäki, Jyväskylä (as of ...)" --project "..." --buyer "Jyväskylän kaupunki" \
  --as-of 2026-11-28 --evidence "cases/evidence/ev_kau_*.json" --route cases/evidence/route_jyvaskyla.json \
  [--case cases/x.json --prediction pre_x]   # optional: show the later outcome as hindsight
```
Pages published after `--as-of` are dropped (C06). Commit `live/cache/<id>.json`; the page lists it automatically.

## Known limits
- The Noodi and Mankala route files were fetched later than their `as_of` for Noodi (2026-08-31 vs 2024-05-07); the card says so in its caveats.
- The user's URL is fetched server-side: only public http(s) hosts are allowed.
- Live mode has not been run against real Claude/Hilma in the build environment (no key).
