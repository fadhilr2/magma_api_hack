# One image: the operator console build + the backend that serves it
# (backend/docs/backend_architecture.md §17; deployed on Railway, see backend/plans/phase-10-deploy.md).

# --- 1. Console build (frontend/dist) ---
FROM node:24-slim AS console
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# --- 2. Backend ---
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.13 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    UV_PYTHON_DOWNLOADS=never \
    FORWARDED_ALLOW_IPS="*" \
    PATH="/app/backend/.venv/bin:$PATH" \
    DATABASE_PATH=/data/app.db \
    FRONTEND_DIST=/app/frontend/dist
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock backend/.python-version ./
RUN uv sync --frozen --no-dev
COPY backend/app ./app
COPY --from=console /app/frontend/dist /app/frontend/dist

# SQLite and the stored MAGMA token live here: mount a volume at /data.
# Runs as root because Railway mounts volumes owned by root.
RUN mkdir -p /data
EXPOSE 8000

# One worker: the watcher runs inside this process (§1). Proxy headers so login
# lockout and the receipt rate limit see the visitor's IP, not the proxy's
# (trusted proxies come from FORWARDED_ALLOW_IPS above).
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --proxy-headers"]
