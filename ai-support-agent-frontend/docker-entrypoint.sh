#!/bin/sh
set -e

# Write a fresh runtime config from actual container env vars every time
# the container starts. This means the same built image can point at
# different backends / passwords in different environments (staging,
# prod, a client's server) without ever rebuilding the image.
cat <<EOF > /usr/share/nginx/html/config.js
window.__APP_CONFIG__ = {
  API_BASE: "${API_BASE:-/api}",
  ADMIN_USERNAME: "${ADMIN_USERNAME:-admin}",
  ADMIN_PASSWORD: "${ADMIN_PASSWORD:-admin123}"
};
EOF

exec nginx -g 'daemon off;'
