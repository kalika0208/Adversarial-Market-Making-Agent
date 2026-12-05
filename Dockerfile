# Reproducible build: pinned interpreter line + pinned requirements (== only).
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/src
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src
COPY tests ./tests
COPY pytest.ini Makefile ./

# Default: run the test suite (invariants), then the sample tournament.
CMD ["sh", "-c", "python -m pytest -q && python -m mm.cli run --profile sample --out /tmp/results"]
