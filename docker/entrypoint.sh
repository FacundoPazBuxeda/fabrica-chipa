#!/bin/sh
set -e

python manage.py migrate --noinput

if [ "${SEED_ON_START:-false}" = "true" ]; then
    python manage.py seed
fi

exec "$@"
