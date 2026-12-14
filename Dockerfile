FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY pyproject.toml ./
COPY rag ./rag
COPY migrations ./migrations
RUN pip install ".[anthropic]" && useradd --create-home --uid 10001 app

USER app
EXPOSE 8000
# The same image runs the API (default) or the sync worker (`rag run`).
CMD ["uvicorn", "rag.api:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
