#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname -- "${BASH_SOURCE[0]}")/../.."
exec docker compose -f infra/docker-compose.yml -f infra/docker-compose.vps.yml --env-file infra/.env "$@"
