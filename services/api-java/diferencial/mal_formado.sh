#!/bin/bash
# V24: pedidos HTTP mal formados, a mano por TCP.
for h in apipy api; do
  for pedido in 'GET /v1/salud HTTP/1.1\r\nHost: x\r\nContent-Length: abc\r\nConnection: close\r\n\r\n' \
                'GET /v1/salud HTTP/1.1\r\nHost: x\r\nMala cabecera\r\nConnection: close\r\n\r\n' \
                'GET /v1/salud HTTP/9.9\r\nHost: x\r\nConnection: close\r\n\r\n' \
                'POST /v1/auth/login HTTP/1.1\r\nHost: x\r\nContent-Length: 5\r\nContent-Length: 6\r\nConnection: close\r\n\r\nhola!'; do
    r=$(printf "$pedido" | timeout 5 bash -c "exec 3<>/dev/tcp/$h/8000; cat >&3; cat <&3" 2>/dev/null | tr -d '\r')
    echo "$h | $(echo "$r" | head -1) | $(echo "$r" | grep -i '^content-type\|^x-id-traza\|^cache-control' | cut -c1-30 | tr '\n' ' ') | $(echo "$r" | tail -1 | cut -c1-60)"
  done
done
