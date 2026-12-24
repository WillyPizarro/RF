#!/usr/bin/env bash
# Ejecuta como dueño el SQL recibido por stdin.
set -euo pipefail

cd "$(dirname -- "${BASH_SOURCE[0]}")/../.."
url=$(sed -n 's/^MIGRACION_DATABASE_URL=//p' infra/.env)
formato='^postgresql\+asyncpg://(postgres\.[a-z0-9]+):([a-zA-Z0-9]+)@([a-zA-Z0-9.-]+):5432/postgres\?sslmode=require$'
if [[ ! $url =~ $formato ]]; then
    echo 'Revise MIGRACION_DATABASE_URL en infra/.env (Session pooler con TLS).' >&2
    exit 1
fi
usuario=${BASH_REMATCH[1]}
export PGPASSWORD=${BASH_REMATCH[2]}
host=${BASH_REMATCH[3]}

exec docker run --rm -i -e PGPASSWORD -e PGCONNECT_TIMEOUT=15 postgres:17-alpine \
    psql "host=$host port=5432 dbname=postgres user=$usuario sslmode=require" -X -v ON_ERROR_STOP=1 -At -F ' | '
