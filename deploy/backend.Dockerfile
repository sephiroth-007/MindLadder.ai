FROM python:3.13-slim AS base

RUN groupadd -r cardapp && useradd -r -g cardapp -d /app -s /sbin/nologin cardapp

WORKDIR /app

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY content/ ./content/

ENV CONTENT_DIR=/app/content
ENV PYTHONUNBUFFERED=1

RUN chown -R cardapp:cardapp /app
USER cardapp

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]

