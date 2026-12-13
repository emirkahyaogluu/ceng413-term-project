FROM python:3.14.11-alpine3.25 AS builder

WORKDIR /app

RUN python -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt && pip check && python -m pip uninstall -y pip

FROM python:3.14.11-alpine3.25

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

# Apply Alpine updates and keep Python package installers out of the runtime.
RUN apk upgrade --no-cache \
    && /usr/local/bin/python -m pip uninstall -y pip \
    && /usr/local/bin/python -c "import ensurepip, pathlib, shutil; shutil.rmtree(pathlib.Path(ensurepip.__file__).parent)"

RUN addgroup -S -g 65532 tracker \
    && adduser -S -D -H -u 65532 -G tracker tracker

COPY --from=builder /opt/venv /opt/venv
COPY tracker/ ./tracker/

USER 65532:65532

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8080') + '/healthz', timeout=3)" || exit 1

CMD ["sh", "-c", "python -m flask --app tracker init-db && exec gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 2 --graceful-timeout 20 --access-logfile - --error-logfile - 'tracker:create_app()'"]
