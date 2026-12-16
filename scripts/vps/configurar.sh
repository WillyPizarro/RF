#!/usr/bin/env bash
set -euo pipefail
umask 077

cd "$(dirname -- "${BASH_SOURCE[0]}")/../.."
archivo=infra/.env
if [[ -e $archivo || -L $archivo ]]; then
    echo 'Ya existe infra/.env. Para habilitar rostro, use scripts/vps/llaves-rostro.sh.' >&2
    exit 1
fi

while :; do
    read -r -p 'Dominio del VPS (sin esquema ni puerto): ' dominio
    [[ $dominio =~ ^[A-Za-z0-9]([A-Za-z0-9.-]*[A-Za-z0-9])?$ ]] && break
done

formato='^postgres(ql)?://postgres\.([a-z0-9]+):\[YOUR-PASSWORD\]@([a-z0-9.-]+\.pooler\.supabase\.com):5432/postgres(\?sslmode=require)?$'
while :; do
    read -r -p 'Cadena del Session pooler con [YOUR-PASSWORD]: ' cadena
    if [[ $cadena =~ $formato ]]; then
        referencia=${BASH_REMATCH[2]}
        host=${BASH_REMATCH[3]}
        break
    fi
    echo 'Use la cadena del Session pooler de Supabase en el puerto 5432.'
done

while :; do
    read -r -s -p 'Clave pública de Supabase (sb_publishable_): ' publica
    printf '\n'
    [[ $publica =~ ^sb_publishable_[A-Za-z0-9_-]+$ ]] && break
done

while :; do
    read -r -s -p 'Clave de la base (solo letras y números): ' clave_bd
    printf '\n'
    [[ $clave_bd =~ ^[A-Za-z0-9]+$ ]] && break
done

if ! PGPASSWORD=$clave_bd docker run --rm -e PGPASSWORD -e PGCONNECT_TIMEOUT=15 postgres:17-alpine \
    psql "host=$host port=5432 dbname=postgres user=postgres.$referencia sslmode=require" \
    -X -Atqc 'select 1' >/dev/null 2>&1; then
    echo 'No se pudo conectar a la base. Revise el Session pooler y la clave.' >&2
    exit 1
fi

clave_api=$(openssl rand -hex 24)
jwt=$(openssl rand -hex 32)
clave_usuarios=$(openssl rand -hex 24)
clave_descarga=$(openssl rand -hex 24)
temporal=$(mktemp -- "$archivo.XXXXXX")
trap 'rm -f -- "$temporal"' EXIT
cat > "$temporal" <<EOF
DOMINIO=$dominio
CERTBOT_EMAIL=
DATABASE_URL=postgresql+asyncpg://api_app.$referencia:$clave_api@$host:5432/postgres?sslmode=require
MIGRACION_DATABASE_URL=postgresql+asyncpg://postgres.$referencia:$clave_bd@$host:5432/postgres?sslmode=require
API_APP_CLAVE=$clave_api
AUTH_URL=https://$referencia.supabase.co/auth/v1
AUTH_APIKEY=$publica
JWT_SECRETO=$jwt
CLAVE_USUARIOS_PRUEBA=$clave_usuarios
DESCARGA_APK_USUARIO=probador
DESCARGA_APK_CLAVE=$clave_descarga
DESCARGA_APK_DIR=/opt/movil-buscador-descargas
EOF
bash scripts/vps/llaves-rostro.sh "$temporal"
# Publica la configuración completa únicamente si todavía no existe.
ln -T -- "$temporal" "$archivo"
echo 'Configuración guardada en infra/.env.'
