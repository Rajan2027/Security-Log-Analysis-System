FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Run as an unprivileged user (SR-CFG-05).
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /data/uploads && chown app:app /data/uploads && chmod 700 /data/uploads
ENV SLA_UPLOAD_DIR=/data/uploads
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=app:app . .
USER app

EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2", "--access-logfile", "-"]
