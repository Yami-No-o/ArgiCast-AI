FROM node:22-alpine AS frontend-builder

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./

ARG NEXT_PUBLIC_API_BASE_URL=""
ENV NEXT_PUBLIC_API_BASE_URL=$NEXT_PUBLIC_API_BASE_URL
ENV NEXT_TELEMETRY_DISABLED=1

RUN npm run build

FROM node:22-slim AS node-runtime

FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1

# OpenMP runtime required by XGBoost + nginx reverse proxy
RUN apt-get update && \
    apt-get install -y --no-install-recommends libgomp1 nginx && \
    rm -rf /var/lib/apt/lists/*

# Node.js binary for Next.js runtime
COPY --from=node-runtime /usr/local/bin/node /usr/local/bin/node

COPY backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

COPY backend ./backend
COPY models ./models
COPY datasets/processed ./datasets/processed

COPY --from=frontend-builder /frontend/package.json ./frontend/package.json
COPY --from=frontend-builder /frontend/node_modules ./frontend/node_modules
COPY --from=frontend-builder /frontend/.next ./frontend/.next
COPY --from=frontend-builder /frontend/next.config.ts ./frontend/next.config.ts

COPY docker/nginx.conf.template ./docker/nginx.conf.template
COPY docker/start.sh ./docker/start.sh
RUN sed -i 's/\r$//' ./docker/start.sh ./docker/nginx.conf.template && \
    chmod +x ./docker/start.sh

EXPOSE 3000

CMD ["/app/docker/start.sh"]
