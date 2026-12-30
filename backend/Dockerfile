FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    fonts-liberation \
    libreoffice-writer-nogui \
    && rm -rf /var/lib/apt/lists/*

# Pinned versions keep every image build identical; requirements.txt holds the loose ranges.
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
COPY scripts ./scripts

RUN groupadd --system appuser && useradd --system --gid appuser --create-home appuser \
    && mkdir -p /tmp/staj_docs /app/storage/templates && chown -R appuser:appuser /app /tmp/staj_docs /app/storage/templates

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
