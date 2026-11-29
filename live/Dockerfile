# Build from the repo root:  docker build -f live/Dockerfile -t pretender-live .
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 LIVE_DATA_DIR=/data
WORKDIR /app
COPY live/requirements.txt live/requirements.txt
RUN pip install -r live/requirements.txt
# the pipeline reuses these repo files; replay needs live/cache + industries, live mode also needs the schema + the modules below
COPY extract_evidence.py verify.py buying_route.py ./
COPY schema ./schema
COPY industries ./industries
# coverage check + re-tender window on the live page: the frozen eval_v3 rules and the Hilma retry/cache helper
COPY eval_v3/__init__.py eval_v3/pipeline.py eval_v3/coverage.py eval_v3/rules.py eval_v3/retender_rules.py ./eval_v3/
COPY forecasts/__init__.py forecasts/club_terms.py ./forecasts/
COPY route_test/hilma_cache.py ./route_test/
COPY live ./live
RUN useradd --system --uid 10001 app && mkdir -p /data /app/route_test/.cache /app/eval_v3/.cache \
 && chown app /data /app/route_test/.cache /app/eval_v3/.cache
USER app
VOLUME /data
EXPOSE 8080
# /healthz needs no auth and answers "ok"; PORT is honoured when a platform sets it
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('PORT','8080'), timeout=2)"
# LIVE_USER and LIVE_PASSWORD are required; ANTHROPIC_API_KEY and HILMA_API_KEY switch on live mode.
# --proxy-headers: behind Caddy/Fly/Render; --timeout-keep-alive is for idle HTTP connections, SSE is not affected.
CMD ["sh", "-c", "exec uvicorn app:app --app-dir live --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips='*'"]
