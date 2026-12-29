#!/bin/sh
set -e

python manage.py migrate --noinput
python manage.py init_storage
if [ "$SEED_DEMO_DATA" = "true" ]; then
  python manage.py seed_demo
fi

exec "$@"
