#!/bin/bash
# Mismos pedidos a la API en Python (apipy) y en Java (api). Solo estado, codigo, Allow y Location.
casos=(
"GET /v1/salud" "GET /v1//salud" "GET /v1/./salud" "GET /v1/me/../salud" "GET /v1/%2e%2e/salud" "GET /v1%2Fsalud" "GET /v1/salud;x"
"GET /v1/salud/" "GET /v1/salud//" "GET /v1/me/?a=1" "GET /v1/%ZZ" "GET /v1/sal%75d" "GET /V1/salud" "GET /v1/salud%20"
"GET //v1/salud" "GET /v1/bitacora/%2F" "GET /v1/bitacora/a%2Fb" "DELETE /v1/bitacora/x" "POST /v1/bitacora" "PATCH /v1/motivos"
"HEAD /v1/salud" "OPTIONS /v1/me" "HEAD /openapi.json" "OPTIONS /openapi.json" "POST /openapi.json" "GET /openapi.json/"
"FOO /v1/me" "GET /v1/revisiones/x/referencia/1" "PUT /v1/revisiones/x/decision" "GET /v1/consultas/placa" "GET /docs" "GET /redoc"
"GET /" "GET /v1" "GET /v1/" "GET /v1/me/x" "GET /v1/bitacora/" "TRACE /v1/me" "GET /v1/me#x" "GET /v1/m%C3%A9"
"GET /v1/m%E9" "GET /v1/%00" "GET /v1/salud?%ZZ=1" "GET /v1/me\x"
"GET /v1/revisiones/%E9" "GET /v1/consultas/%E9" "GET /v1/revisiones/a%2Fb" "GET /v1/revisiones/a%2Fb/captura"
"GET /v1/revisiones/../captura" "GET /v1/revisiones/%2e%2e/captura" "GET /v1/revisiones/x;y/captura"
"GET /v1/revisiones/x/referencia/%C2%B2" "POST /v1/revisiones/x/captura" "GET /v1/revisiones/x/decision"
"GET /v1/revisiones//captura" "GET /v1/revisiones/x/referencia/" "GET /v1/consultas/" "POST /v1/consultas"
"DELETE /v1/consultas/x" "GET /v1/consultas/rostro" "PUT /v1/consultas/rostro" "HEAD /v1/revisiones/x"
"GET /v1/revisiones/%FF%FE/referencia/1" "GET /v1/revisiones/x/referencia/1/" "GET /v1/consultas/x%3Fy"
"POST /v1/consultas/placa;" "POST /v1/consultas/placa;x" "POST /v1/consultas/placa;x=1" "POST /v1/consultas/placa%3B"
"POST /v1/consultas/placa%3Bx" "POST /v1/consultas/rostro;" "POST /v1/consultas/rostro;x" "POST /v1/consultas/rostro;x=1"
"POST /v1/consultas/rostro%3B" "POST /v1/consultas/rostro%3Bx" "POST /v1/consultas;x/placa" "POST /v1;x/consultas/rostro"
"POST /v1/revisiones/x/decision;" "POST /v1/revisiones/x/decision;x" "POST /v1/revisiones/x/decision;x=1"
"POST /v1/revisiones/x/decision%3B" "POST /v1/revisiones/x;y/decision" "POST /v1/revisiones;x/y/decision"
"POST /v1/auth/login;" "POST /v1/auth/login;x" "POST /v1/auth/login;x=1" "POST /v1/auth/login%3B" "POST /v1/auth;x/login"
"POST /v1/auth/refresh;x" "POST /v1/auth/logout;x" "POST /v1/auth/logout%3Bx" "GET /v1/consultas/placa;x"
"PUT /v1/consultas/rostro;x" "GET /v1/revisiones;x" "GET /v1/bitacora;x" "TRACE /v1/consultas/placa;x"
)
for c in "${casos[@]}"; do
  m=${c%% *}; p=${c#* }
  for h in apipy api; do
    if [ "$m" = HEAD ]; then o="-I"; else o="-X $m"; fi
    code=$(curl -s --path-as-is $o -o /tmp/c -D /tmp/h -w '%{http_code}' "http://$h:8000$p")
    cod=$(grep -o '"codigo":"[^"]*"' /tmp/c | head -1)
    al=$(grep -i '^allow:' /tmp/h | tr -d '\r' | cut -c8-)
    lo=$(grep -i '^location:' /tmp/h | tr -d '\r' | sed "s/$h/HOST/" | cut -c11-)
    ct=$(grep -i '^content-type:' /tmp/h | tr -d '\r' | cut -c15-)
    eval "r_$h=\"$code $cod allow=[$al] loc=[$lo] ct=[$ct]\""
  done
  if [ "$r_apipy" = "$r_api" ]; then echo "IGUAL  $c -> $r_api"; else echo "DISTINTO  $c"; echo "   py:   $r_apipy"; echo "   java: $r_api"; fi
done
