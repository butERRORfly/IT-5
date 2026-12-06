FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /backend

COPY backend/pyproject.toml ./
COPY backend/src ./src
RUN pip install --no-cache-dir . \
    && useradd --create-home appuser

USER appuser
EXPOSE 8000

CMD ["uvicorn", "src.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
