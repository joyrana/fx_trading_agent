# Small, non-root image. Point OLLAMA_HOST at your Ollama server.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    OLLAMA_HOST=http://host.docker.internal:11434

WORKDIR /app
COPY pyproject.toml README.md ./
COPY *.py ./
RUN pip install --no-cache-dir . && useradd --create-home --uid 10001 agent
USER agent

HEALTHCHECK --interval=30s --timeout=10s --retries=3 CMD ["fx-agent", "--check"]
ENTRYPOINT ["fx-agent"]
