
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install project metadata and application source.
COPY pyproject.toml README.md ./
COPY app/ ./app/

# Install the application and its production dependencies.
RUN pip install .

# Copy runtime resources.
COPY alembic.ini ./
COPY migrations/ ./migrations/
COPY knowledge_base/ ./knowledge_base/
COPY scripts/ ./scripts/

# Run as a non-root user.
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/storage \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
