#!/bin/sh
set -e

python manage.py prepare

# Hosts without a separate worker (render.yaml) run the background jobs beside the API.
if [ "$RUN_WORKER" = "true" ]; then
  (
    sleep 30  # let the API answer first: free hosts have very little CPU
    while true; do
      celery -A config worker --beat --schedule /tmp/beat --pool threads --concurrency 2 \
        --without-gossip --without-mingle --loglevel WARNING || true
      sleep 5
    done
  ) &
fi

exec "$@"
