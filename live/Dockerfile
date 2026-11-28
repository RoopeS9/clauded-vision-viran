# Build from the repo root:  docker build -f live/Dockerfile -t pretender-live .
FROM python:3.12-slim
WORKDIR /app
COPY live/requirements.txt live/requirements.txt
RUN pip install --no-cache-dir -r live/requirements.txt
# the pipeline reuses these repo files; replay needs only live/cache, live needs the schema + the three modules
COPY extract_evidence.py verify.py buying_route.py ./
COPY schema ./schema
COPY live ./live
ENV LIVE_DATA_DIR=/data
VOLUME /data
EXPOSE 8080
# LIVE_USER and LIVE_PASSWORD are required; ANTHROPIC_API_KEY and HILMA_API_KEY switch on live mode
CMD ["uvicorn", "app:app", "--app-dir", "live", "--host", "0.0.0.0", "--port", "8080"]
