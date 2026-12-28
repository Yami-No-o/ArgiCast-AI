#!/bin/sh
set -e

PORT="${PORT:-3000}"

if [ -f /proc/net/if_inet6 ]; then
    IPV6_LISTEN="listen [::]:${PORT};"
else
    IPV6_LISTEN=""
fi

sed -e "s/__PORT__/${PORT}/g" -e "s/__IPV6_LISTEN__/${IPV6_LISTEN}/g" \
    /app/docker/nginx.conf.template > /etc/nginx/sites-available/default
rm -f /etc/nginx/sites-enabled/default
ln -s /etc/nginx/sites-available/default /etc/nginx/sites-enabled/default

nginx -t
echo "Starting nginx reverse proxy on port ${PORT} (IPv6: ${IPV6_LISTEN:-disabled})..."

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
