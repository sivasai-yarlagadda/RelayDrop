FROM python:3.12-slim

WORKDIR /app

ENV RELAYDROP_IN_DOCKER=1

# Copy application code (zero pip dependencies required)
COPY server.py mdns.py config.json adminconfig.json ./
COPY static/ ./static/
COPY tests/ ./tests/

# Create runtime directories
RUN mkdir -p /app/uploads

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/info', timeout=3)" || exit 1

ENTRYPOINT ["python3", "server.py", "--no-browser", "--port", "8000"]
