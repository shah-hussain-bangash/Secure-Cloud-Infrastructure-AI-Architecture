# Local reference image. Update the base digest deliberately after validation.
FROM python:3.12-slim@sha256:a0f57064cbdcd6285fa45f51237ab0b35ea8ebaed06a1f5973e89e19dfb86704
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY packaging/requirements-linux-amd64-py312.lock /tmp/requirements.lock
RUN pip --isolated install --index-url https://pypi.org/simple --no-cache-dir --only-binary=:all: --require-hashes -r /tmp/requirements.lock \
    && pip check \
    && rm /tmp/requirements.lock
# .dockerignore admits selected source plus two explicit dependency records.
# Scripts, architecture records and tests are runtime dependencies of this reference.
COPY . .
RUN groupadd --gid 10001 securecloud \
    && useradd --uid 10001 --gid 10001 --no-create-home securecloud \
    && mkdir /app/.local \
    && chown 10001:10001 /app/.local
USER 10001:10001
EXPOSE 8915
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8915/api/health', timeout=2).close()"]
CMD ["uvicorn","securecloud.app:create_app","--factory","--host","0.0.0.0","--port","8915"]
