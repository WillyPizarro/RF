#!/usr/bin/env bash
set -euo pipefail

if [[ $# -gt 1 || ( $# == 1 && $1 != --mostrar-claves ) ]]; then
    echo 'Uso: usuarios.sh [--mostrar-claves]' >&2
    exit 1
fi

cd "$(dirname -- "${BASH_SOURCE[0]}")/../.."
while :; do
    read -r -s -p 'Clave de administración de Auth (sb_secret_ o service_role): ' AUTH_ADMIN_CLAVE
    printf '\n'
    if [[ $AUTH_ADMIN_CLAVE =~ ^sb_secret_[A-Za-z0-9_-]+$ ||
        $AUTH_ADMIN_CLAVE =~ ^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$ ]]; then
        break
    fi
done
export AUTH_ADMIN_CLAVE
bash scripts/vps/c.sh --profile herramientas run --rm -T herramientas cargar-usuarios </dev/null
unset AUTH_ADMIN_CLAVE

if [[ ${1:-} == --mostrar-claves ]]; then
    sed -n '/^CLAVE_USUARIOS_PRUEBA=/p; /^DESCARGA_APK_USUARIO=/p; /^DESCARGA_APK_CLAVE=/p' infra/.env
fi
