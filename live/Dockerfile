# Build from the repo root:  docker build -f live/Dockerfile -t pretender-live .
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PIP_NO_CACHE_DIR=1 LIVE_DATA_DIR=/data
WORKDIR /app
COPY live/requirements.txt live/requirements.txt
RUN pip install -r live/requirements.txt
# the pipeline reuses these repo files; replay needs only live/cache, live mode also needs the schema + the three modules
COPY extract_evidence.py verify.py buying_route.py ./
COPY schema ./schema
COPY live ./live
RUN useradd --system --uid 10001 app && mkdir /data && chown app /data
USER app
VOLUME /data
EXPOSE 8080
# /healthz needs no auth and answers "ok"; PORT is honoured when a platform sets it
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
  CMD python -c "import os,urllib.request as u; u.urlopen('http://127.0.0.1:%s/healthz' % os.environ.get('PORT','8080'), timeout=2)"
# LIVE_USER and LIVE_PASSWORD are required; ANTHROPIC_API_KEY and HILMA_API_KEY switch on live mode.
# --proxy-headers: behind Caddy/Fly/Render; --timeout-keep-alive is for idle HTTP connections, SSE is not affected.
CMD ["sh", "-c", "exec uvicorn app:app --app-dir live --host 0.0.0.0 --port ${PORT:-8080} --proxy-headers --forwarded-allow-ips='*'"]
