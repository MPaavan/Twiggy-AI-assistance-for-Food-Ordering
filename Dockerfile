FROM node:24-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt backend/
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend backend
COPY scripts scripts
COPY data data
COPY --from=web /web/dist frontend/dist
WORKDIR /app/backend
CMD ["sh", "-c", "python -m alembic upgrade head && python ../scripts/seed.py && python -m uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
