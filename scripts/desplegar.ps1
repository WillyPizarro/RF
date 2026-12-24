<#
.SYNOPSIS
  Despliega una rama o un commit de Movil Buscador en el VPS (DESPLIEGUE-01 §6, decision 4).

.DESCRIPTION
  Entra al VPS por SSH con la llave dedicada y, alla:
    1. trae el codigo desde origin (git fetch) y deja la carpeta en esa rama o commit;
    2. construye las imagenes;
    3. aplica las migraciones con el servicio "herramientas" (rol dueño de Supabase);
    4. levanta api, simuladores, motor, proxy (NGINX) y certbot (up -d --build);
    5. la primera vez, pide el certificado de Let's Encrypt con certbot (webroot por el puerto 80)
       y recarga NGINX; despues certbot lo renueva solo (DESPLIEGUE-01 v2 §2);
    6. espera a que https://<DOMINIO>/v1/salud responda 200.
  Con -CargarUsuarios, ademas corre cargar-usuarios (pide la credencial de administracion de
  Auth en el VPS si no esta en su .env; no queda guardada).

  No copia ningun secreto: usa el infra/.env que ya esta en el VPS. Se puede correr dos veces
  seguidas: git checkout, las migraciones y la carga de usuarios son idempotentes.

.EXAMPLE
  .\scripts\desplegar.ps1 main
  .\scripts\desplegar.ps1 despliegue-01 -CargarUsuarios
  .\scripts\desplegar.ps1 3367787 -Servidor deploy@203.0.113.10 -Llave $HOME\.ssh\movil_vps
#>
param(
    [Parameter(Mandatory = $true, Position = 0)]
    [string]$Referencia,
    # usuario@ip del VPS. Por defecto, la variable de entorno MOVIL_VPS.
    [string]$Servidor = $env:MOVIL_VPS,
    # Llave SSH dedicada. Por defecto, MOVIL_VPS_LLAVE o ~/.ssh/movil_vps.
    [string]$Llave = $(if ($env:MOVIL_VPS_LLAVE) { $env:MOVIL_VPS_LLAVE } else { Join-Path $HOME '.ssh\movil_vps' }),
    # Carpeta del repositorio en el VPS.
    [string]$Carpeta = '/opt/movil-buscador',
    [switch]$CargarUsuarios
)

$ErrorActionPreference = 'Stop'

if (-not $Servidor) { throw 'Falta el servidor: use -Servidor usuario@ip o defina MOVIL_VPS.' }
if (-not (Test-Path $Llave)) { throw "No existe la llave SSH: $Llave" }
if ($Referencia -notmatch '^[A-Za-z0-9._/-]+$') { throw "Referencia no valida: $Referencia" }
if ($Carpeta -notmatch '^/[A-Za-z0-9._/-]+$') { throw "Carpeta no valida: $Carpeta" }

# Script que corre en el VPS (bash). Recibe referencia, carpeta, carga y marca de fin.
$remoto = @'
set -euo pipefail
REF="$1"; CARPETA="$2"; CARGAR="$3"; MARCA_FIN="$4"
cd "$CARPETA"
C="docker compose -f infra/docker-compose.yml -f infra/docker-compose.vps.yml --env-file infra/.env"

leer_env() {
  sed -n "s/^[[:blank:]]*$1[[:blank:]]*=//p" infra/.env | tail -n 1 |
    sed -e 's/[[:space:]]\+$//' -e 's/^[[:blank:]]\+//' -e "s/^\(['\"]\)\(.*\)\1$/\2/"
}

test -f infra/.env || { echo "Falta $CARPETA/infra/.env (ver docs/despliegue/MANUAL-DESPLIEGUE.md)"; exit 1; }
DOMINIO="$(leer_env DOMINIO)"
test -n "$DOMINIO" || { echo "Falta DOMINIO en infra/.env"; exit 1; }

echo "== 1. Codigo: $REF"
git fetch --prune origin
if git rev-parse --verify -q "origin/$REF" >/dev/null; then
  git checkout --force --detach "origin/$REF"
else
  git checkout --force --detach "$REF"
fi
git log --oneline -1

echo "== 2. Imagenes"
$C --profile herramientas build api herramientas simuladores proxy

echo "== 3. Migraciones (rol dueño, servicio herramientas)"
$C --profile herramientas run --rm -T herramientas migrar </dev/null

if [ "$CARGAR" = "si" ]; then
  echo "== 3b. Usuarios de prueba"
  if [ -z "$(leer_env AUTH_ADMIN_CLAVE)" ]; then
    echo "Credencial de administracion de Auth (no se muestra ni se guarda):"
    read -r -s AUTH_ADMIN_CLAVE
    echo
    export AUTH_ADMIN_CLAVE
  fi
  $C --profile herramientas run --rm -T herramientas cargar-usuarios </dev/null
  unset AUTH_ADMIN_CLAVE
fi

echo "== 4. Servicios"
$C up -d --build --remove-orphans

echo "== 5. Certificado de Let's Encrypt para $DOMINIO"
for i in $(seq 1 30); do $C exec -T proxy true </dev/null 2>/dev/null && break; sleep 2; done
if $C exec -T proxy test -s "/etc/letsencrypt/live/$DOMINIO/fullchain.pem" </dev/null; then
  echo "Ya existe; certbot lo renueva solo (servicio certbot)."
else
  CORREO="$(leer_env CERTBOT_EMAIL)"
  if [ -n "$CORREO" ]; then
    OPC_CORREO=(--email "$CORREO" --no-eff-email)
  else
    OPC_CORREO=(--register-unsafely-without-email)
  fi
  # NGINX ya sirve /.well-known/acme-challenge/ por el puerto 80 con un certificado provisional.
  $C run --rm -T --entrypoint certbot certbot certonly --webroot -w /var/www/certbot \
    -d "$DOMINIO" "${OPC_CORREO[@]}" --agree-tos --non-interactive </dev/null
  $C exec -T proxy /usr/local/bin/movil-certificado-activo.sh --recargar </dev/null
fi

echo "== 6. Salud: https://$DOMINIO/v1/salud"
for i in $(seq 1 60); do
  codigo="$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "https://$DOMINIO/v1/salud" || true)"
  if [ "$codigo" = "200" ]; then
    echo "OK: /v1/salud responde 200"
    $C ps
    printf '%s\n' "$MARCA_FIN"
    exit 0
  fi
  sleep 5
done
echo "ERROR: /v1/salud no respondio 200 en 5 minutos (ultimo codigo: $codigo)"
$C ps
$C logs --tail 50 api proxy
exit 1
'@

$cargar = if ($CargarUsuarios) { 'si' } else { 'no' }
# Se ejecuta desde un archivo remoto único. La entrada queda disponible para pedir la credencial.
$b64 = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes(($remoto -replace "`r`n", "`n")))
$marcaFin = "MOVIL_DESPLIEGUE_OK_$([Guid]::NewGuid().ToString('N'))"
$orden = @'
temporal=$(mktemp /tmp/movil-desplegar.XXXXXXXX) || exit 1
trap 'rm -f -- $temporal' EXIT
printf '%s' '{0}' | base64 -d > $temporal && bash $temporal '{1}' '{2}' '{3}' '{4}'
'@
$orden = ($orden -replace "`r`n", "`n") -f $b64, $Referencia, $Carpeta, $cargar, $marcaFin

Write-Host "Desplegando '$Referencia' en $Servidor ($Carpeta)..."
$opciones = @('-i', $Llave, '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=no')
if ($CargarUsuarios) {
    $opciones += '-t'
}
$llegoAlFinal = $false
& ssh @opciones $Servidor $orden | ForEach-Object {
    if ($_.TrimEnd("`r") -ceq $marcaFin) {
        $llegoAlFinal = $true
    } else {
        Write-Host $_
    }
}
if ($LASTEXITCODE -ne 0) { throw "El despliegue fallo (codigo $LASTEXITCODE)." }
if (-not $llegoAlFinal) { throw 'El despliegue remoto no llego al final.' }
Write-Host 'Despliegue terminado.'
