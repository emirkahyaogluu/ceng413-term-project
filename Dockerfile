FROM python:3.14.11-slim-bookworm AS builder

WORKDIR /app

RUN python -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt && pip check && python -m pip uninstall -y pip

FROM python:3.14.11-slim-bookworm

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

WORKDIR /app

# Apply Debian security updates and keep package installers out of the runtime.
RUN apt-get update \
    && apt-get install -y --no-install-recommends --only-upgrade \
       bsdutils libblkid1 libmount1 libpam-modules libpam-modules-bin \
       libpam-runtime libpam0g libsmartcols1 libuuid1 mount util-linux util-linux-extra \
    && rm -rf /var/lib/apt/lists/* \
    && /usr/local/bin/python -m pip uninstall -y pip \
    && /usr/local/bin/python -c "import ensurepip, pathlib, shutil; shutil.rmtree(pathlib.Path(ensurepip.__file__).parent)"

RUN groupadd --gid 65532 tracker \
    && useradd --uid 65532 --gid 65532 --no-create-home tracker

COPY --from=builder /opt/venv /opt/venv
COPY tracker/ ./tracker/

USER 65532:65532

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('PORT', '8080') + '/healthz', timeout=3)" || exit 1

CMD ["sh", "-c", "python -m flask --app tracker init-db && exec gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 2 --graceful-timeout 20 --access-logfile - --error-logfile - 'tracker:create_app()'"]