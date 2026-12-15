FROM python:3.11.18-slim-bookworm

COPY --from=ghcr.io/astral-sh/uv:0.12.7 /uv /usr/local/bin/uv

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV PATH="/app/.venv/bin:${PATH}"

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --no-cache

COPY backend/src ./backend/src
COPY backend/templates ./backend/templates
COPY backend/static ./backend/static
COPY alembic.ini ./
COPY migrations ./migrations

CMD ["python", "-m", "uvicorn", "backend.src.main:app", "--host", "0.0.0.0"]
