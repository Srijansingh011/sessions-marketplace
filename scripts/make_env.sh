#!/bin/sh
# Write a .env for a public server, with fresh random secrets. Usage: sh scripts/make_env.sh DOMAIN
set -eu
domain=${1:?Usage: sh scripts/make_env.sh your-domain.example}
cd "$(dirname "$0")/.."
if [ -e .env ]; then
  echo ".env already exists, so nothing was changed." >&2
  exit 1
fi
random() { openssl rand -hex 32; }
umask 077
sed \
  -e "s|^PUBLIC_URL=.*|PUBLIC_URL=https://$domain|" \
  -e "s|^DJANGO_ALLOWED_HOSTS=.*|DJANGO_ALLOWED_HOSTS=$domain,localhost,127.0.0.1|" \
  -e "s|^DJANGO_SECRET_KEY=.*|DJANGO_SECRET_KEY=$(random)|" \
  -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=$(random)|" \
  -e "s|^S3_SECRET_KEY=.*|S3_SECRET_KEY=$(random)|" \
  .env.example > .env
cat >> .env <<EOF

# --- Public server: HTTPS through docker-compose.prod.yml, in every docker compose command ---
DOMAIN=$domain
COMPOSE_PATH_SEPARATOR=:
COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml
EOF
echo "Wrote .env for https://$domain. Add your Google, GitHub and Razorpay keys to it."
