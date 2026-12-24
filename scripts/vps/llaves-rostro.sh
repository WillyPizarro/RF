#!/usr/bin/env bash
set -euo pipefail
umask 077

if [[ $# != 1 || ! -f ${1:-} || -L ${1:-} ]]; then
    echo 'Uso: llaves-rostro.sh <ruta del .env>' >&2
    exit 1
fi

archivo=$1
if command -v flock >/dev/null 2>&1; then
    # El directorio conserva su identidad durante el reemplazo atómico del archivo.
    exec 9<"$(dirname -- "$archivo")"
    flock -x 9
fi
temporal=$(mktemp -- "$archivo.XXXXXX")
trap 'rm -f -- "$temporal"' EXIT

declare -A presentes=()
asignacion='^([[:blank:]]*(export[[:blank:]]+)?(SIM_FOTOS_LLAVE|CAPTURA_LLAVE)[[:blank:]]*=[[:blank:]]*)(.*)$'
vacio="^(''|\"\")?([[:blank:]]+#.*)?$"
separador=''

while :; do
    # Conserva los terminadores de línea y el contenido de las demás variables.
    final=$'\n'
    if ! IFS= read -r linea; then
        [[ -n $linea ]] || break
        final=''
    fi
    if [[ -n $final && $linea == *$'\r' ]]; then
        linea=${linea%$'\r'}
        final=$'\r\n'
    fi
    if [[ $linea =~ $asignacion ]]; then
        prefijo=${BASH_REMATCH[1]}
        nombre=${BASH_REMATCH[3]}
        valor=${BASH_REMATCH[4]}
        presentes[$nombre]=1
        if [[ $valor =~ $vacio || ( $valor == \#* && $prefijo == *[[:blank:]] ) ]]; then
            sufijo=''
            if [[ $valor == *\#* ]]; then
                sufijo=" #${valor#*#}"
            fi
            llave=$(openssl rand -base64 32)
            linea="$prefijo$llave$sufijo"
        fi
    fi
    printf '%s%s' "$linea" "$final"
    if [[ -z $final ]]; then
        separador=$'\n'
    fi
done < "$archivo" > "$temporal"

for nombre in SIM_FOTOS_LLAVE CAPTURA_LLAVE; do
    if [[ ! ${presentes[$nombre]+x} ]]; then
        llave=$(openssl rand -base64 32)
        printf '%s%s=%s\n' "$separador" "$nombre" "$llave" >> "$temporal"
        separador=''
    fi
done

if ! cmp -s -- "$archivo" "$temporal"; then
    mv -f -- "$temporal" "$archivo"
fi
