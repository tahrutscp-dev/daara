FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN useradd --create-home --uid 10001 appuser

COPY --chown=appuser:appuser starfish ./starfish
COPY --chown=appuser:appuser backtests/results.json ./backtests/results.json

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn starfish.web:app --host 0.0.0.0 --port ${PORT:-8000}"]
