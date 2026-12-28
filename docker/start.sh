#!/bin/sh
set -e

PORT="${PORT:-3000}"
# Ensure Next.js internal port does not collide with nginx if PORT=3000
sed "s/__PORT__/${PORT}/g" /app/docker/nginx.conf.template > /etc/nginx/sites-available/default
rm -f /etc/nginx/sites-enabled/default
ln -s /etc/nginx/sites-available/default /etc/nginx/sites-enabled/default

uvicorn backend.main:app --host 127.0.0.1 --port 8000 &
BACKEND_PID=$!

(cd /app/frontend && node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3001) &
FRONTEND_PID=$!

nginx -g "daemon off;" &
NGINX_PID=$!

cleanup() {
    kill "$BACKEND_PID" "$FRONTEND_PID" "$NGINX_PID" 2>/dev/null || true
}
trap cleanup INT TERM

while kill -0 "$BACKEND_PID" 2>/dev/null && kill -0 "$FRONTEND_PID" 2>/dev/null && kill -0 "$NGINX_PID" 2>/dev/null; do
    sleep 2
done

cleanup
exit 1
