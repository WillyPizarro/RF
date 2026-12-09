# Informe TESTER — Prueba de carga chica (M-31 B2)

Encargo: `docs/contratos/ENCARGO-HU-05.md`, M-31 B2 (`8d2a96c`). Rama `hu-05`. Código en `pruebas/carga/`.

**Estado:** la corrida medida se hizo el **2026-12-02 de 04:08:25 a 04:14:27 UTC**, después de la sanidad y con el aviso del LEAD (M-32 adenda 2, `307a24d`). Los resultados están al final.

## Supuestos (PA #4: no hay umbrales aprobados)

| Supuesto | Valor | Fuente |
|---|---|---|
| **SUPUESTO (PA #4)** Usuarios concurrentes | Rampa de 1 a 10 agentes en 5 min (+1 cada 30 s), luego 1 min de meseta con 10. Cada agente espera entre 1 y 3 s entre operaciones | Propuesta de la M-31 B2.3 |
| **SUPUESTO (PA #4)** p95 objetivo | Placa ≤ 2 s · rostro ≤ 5 s. El login no tiene objetivo propuesto: se informa sin juicio | Propuesta de la M-31 B2.3 |
| Mezcla de operaciones (decisión del TESTER, no está en el encargo) | Por cada agente: placa 3, rostro 2 y login 1 (pesos de Locust) | — |
| Tiempo máximo por pedido | 15 s, el de la app (`ok_http`, CONTRATO-HU-05 ROS-08) | Contrato |

## Qué se mide y cómo

- **Entrada:** la misma que usa la app: el proxy NGINX por HTTPS (`https://localhost:<PROXY_PUERTO_HTTPS>` de `infra/.env`, hoy 8443). La CA es propia, así que el certificado no se verifica.
- **Operaciones:** `POST /v1/auth/login`, `POST /v1/consultas/placa` (JSON) y `POST /v1/consultas/rostro` (multipart con `captura` y `motivo_codigo`). Los nombres salen de `contratos/api/openapi.json`.
- **Herramienta:** Locust 2.47.0 en `venv-pruebas` (`pruebas/carga/requirements.txt`).
- **Se reporta por operación:** p50, p95, p99, máximo, rendimiento (pedidos por segundo) y errores por código HTTP. Salen del CSV de Locust y del resumen JSON del script.

### Datos (solo sintéticos)

| Dato | Cuáles |
|---|---|
| Agentes | `agente1` y `agente2`, las cuentas sintéticas que ya existen; los agentes de Locust se las reparten por turno. No se crean ni se cambian usuarios. `revisor1` solo cuenta la cola en `estado_carga.py`; **nunca decide** |
| Placas | `ZZA-101` (con requisitoria según `contratos/fuentes/placas.yaml`), `ZZB-201` (sin requisitoria) y `ZZZ-999` (el contrato no la menciona). El resultado esperado de cada una se toma **en calma**, con una consulta antes de la rampa |
| Rostros | 30 recortes en `PRUEBAS_ROSTROS_DIR\carga\rostros\`, fuera del repositorio. Los arma `preparar_rostros_carga.py`: SFHQ de `dispositivo\` (r2_no_concluyente y r2_sin_coincidencia) y de `sanidad\sfhq\`, con el recorte de la app. Se descartaron las que en la PC daban un máximo ≥ 0,33 contra la galería de 20 (42 de 72). Después se verificaron una por una con el motor real (`POST motor:8002/comparar` por la red interna, que no deja consulta ni bitácora): **0 candidatos**, 17 `no_concluyente` y 13 `sin_coincidencia`. Esa banda es el resultado esperado. **Nunca P1 ni P2:** el script se niega a leer de `consentidas\` |

### Regla 7 (AGENTS.md) bajo carga

Cada respuesta se compara con su resultado esperado:
- **Violación:** una respuesta que no es 200 y trae `resultado`, o un 200 con un resultado negativo (`sin_requisitoria`, `placa_no_registrada` o `sin_coincidencia`) distinto del esperado.
- **Discrepancia:** un 200 con otro resultado distinto del esperado que no es negativo (por ejemplo, `captura_rechazada`).
- **Candidato:** si aparece uno, se cuenta y se reporta con su `consulta_id`. **No se decide por la API**: se deja vencer. Esa cara sale del juego.
- **Timeouts y errores de conexión:** se cuentan como errores (código 0). No se convierten en ningún resultado.

### Protecciones

- Si un login responde 401 o 423, **no se reintenta**: la corrida se detiene (bloqueo por intentos de HU-01).
- No se toca la galería, `version_umbral`, `infra/.env` ni la configuración del compose. Nada de config de prueba.
- Antes y después de la corrida, `estado_carga.py` lee:
  - `motor/salud` contra la línea base (20 personas, `g-99503df178596f0b`, `opencv-5.1.0.95+yunet-2026may+sface-2021dec` y `demo-nocal-2026-11-26`);
  - `/v1/salud`;
  - las revisiones pendientes;
  - el instante de creación de cada contenedor, para ver que ninguno se recreó.

## Cómo se corre (desde la raíz, con `venv-pruebas`)

```
python -I pruebas/carga/estado_carga.py                                   # antes
locust -f pruebas/carga/locustfile.py --headless --host https://localhost:8443 \
  --csv <PRUEBAS_ROSTROS_DIR>/carga/resultados/carga --html <PRUEBAS_ROSTROS_DIR>/carga/resultados/carga.html \
  --resumen <PRUEBAS_ROSTROS_DIR>/carga/resultados/resumen.json
python -I pruebas/carga/estado_carga.py                                   # después
```

Para la corrida de humo se agrega `--humo` (2 agentes durante 30 s, sin rampa). Las caras se preparan una sola vez con `python -I pruebas/carga/preparar_rostros_carga.py --motor`; eso ya se hizo el 1-dic. La clave sale de `infra/.env` y no se imprime.

## Filas que deja la carga (para excluirlas en H10 del viernes 4-dic)

Las filas de bitácora y de consulta **no se borran**. Se identifican por agente (`agente1` y `agente2`) y por la ventana `inicio_utc`–`fin_utc` del resumen JSON. La ventana incluye las 3 consultas de placa en calma del principio. Todavía no hay ventana: se completa con la corrida.

## Corrida de humo (M-31 adenda 3, 1-dic). NO es resultado de B2

Solo ensayo: sus números no van como resultado de B2. Se corrió `--humo` (2 agentes, 30 s) con el freno de la adenda 3: un 401 o un 423, un candidato o una violación de la regla 7 detienen la corrida sin reintentar.

**Ventana de la carga para excluirla en H10:** **2026-12-02 03:46:17 a 03:46:50 UTC** (1-dic, 22:46:17 a 22:46:50, hora de Lima). Va de `inicio_utc` 03:46:18,77 a `fin_utc` 03:46:49,02, con un margen de 1 s antes para el login en calma, que esta versión hacía antes de anotar el inicio; ya está corregido para el 3-dic. Agentes: `agente1` y `agente2`.

| Qué dejó en la base | Cantidad |
|---|---|
| `LOGIN_OK` de `agente1`/`agente2` | 6 (1 en calma y 5 en la carga) |
| Consultas de placa | 19 (3 en calma: ZZA-101, ZZB-201 y ZZZ-999; 16 en la carga) |
| Consultas de rostro | 9 |
| **Total de consultas** | **28** |
| `LOGIN_OK` de `revisor1` (de `estado_carga.py`, justo antes y justo después de la ventana; solo leyó la cola) | 2 |

**Comprobaciones:**
- Los 30 pedidos de la carga dieron 200 (login 5, placa 16, rostro 9) y 0 errores.
- **Regla 7: 0 violaciones y 0 discrepancias.** Placas: 4 `con_requisitoria`, 7 `sin_requisitoria` y 5 `placa_no_registrada`, cada una igual a la que dio en calma. Rostros: 5 `no_concluyente` y 4 `sin_coincidencia`, cada uno igual al esperado.
- **0 candidatos** y 0 logins fallidos. La corrida no se detuvo: terminó por tiempo.
- **`estado_carga.py`, antes y después:** `motor/salud` igual a la línea base (20 personas, `g-99503df178596f0b`, la misma `version_modelo` y la misma `version_umbral`); `/v1/salud` 200; **0 revisiones pendientes antes y 0 después**. Ningún contenedor se recreó: los instantes de creación son los mismos.
- Los tiempos (todos por debajo de 0,2 s) son de un ensayo con 2 agentes y **no se informan como resultado**.

Los CSV, el HTML y el resumen JSON están en `PRUEBAS_ROSTROS_DIR\carga\humo-2026-12-01\`, fuera del repositorio.

## Resultados de la corrida medida (M-32 adenda 2; 2026-12-02 de 04:08:25 a 04:14:27 UTC)

Se usó el perfil declarado arriba: rampa de 1 a 10 agentes en 5 minutos, 1 minuto de meseta y entre 1 y 3 s de espera. **La corrida terminó por tiempo y el freno no se activó.** Los CSV, el HTML y el resumen JSON están en `PRUEBAS_ROSTROS_DIR\carga\medida-2026-12-02\`, fuera del repositorio.

**Entorno:** el compose local de `-hu05` en la PC de pruebas (Docker Desktop en Windows 11). Locust corre en la misma PC, contra `https://localhost:8443`. **No mide** la red móvil, el VPS ni el teléfono. Los tiempos son del servidor visto desde la misma máquina.

### Tiempos por operación (Locust; ms)

| Operación | Pedidos | Errores | p50 | p95 | p99 | Máx | Rendimiento (pedidos/s) | **SUPUESTO (PA #4)** p95 objetivo | ¿Cumple el supuesto? |
|---|---|---|---|---|---|---|---|---|---|
| Consulta de placa | 546 | 0 | 35 | 71 | 76 | 87 | 1,52 | ≤ 2 000 | Sí |
| Consulta de rostro | 357 | 0 | 93 | 140 | 160 | 188 | 0,99 | ≤ 5 000 | Sí |
| Login | 190 | 0 | 160 | 190 | 230 | 260 | 0,53 | (sin objetivo) | — |
| **Total** | **1 093** | **0** | 72 | 180 | 190 | 260 | **3,04** | | |

### Errores por código HTTP

**Todos los pedidos dieron 200** (login, placa y rostro). No hubo 4xx, 5xx, tiempos agotados ni errores de conexión. El resumen del script cuenta login 191, placa 547 y rostro 358: un pedido más por operación que Locust, porque contó las respuestas que llegaron mientras se apagaba la carga.

### Regla 7 bajo carga

- **0 violaciones:** ninguna respuesta de error trajo `resultado`, y ningún resultado negativo apareció donde no se esperaba.
- **0 candidatos**, 0 logins fallidos, y ningún 401 ni 423.
- **Placas** (cada una igual a la que dio en calma): `con_requisitoria` 167, `sin_requisitoria` 194 y `placa_no_registrada` 186.
- **Rostros:** `no_concluyente` 191, `sin_coincidencia` 158 y `captura_rechazada` 9.
- **9 discrepancias, todas con la misma cara: `carga_026`** (SFHQ_pt1_00079860), que dio `captura_rechazada` donde se esperaba `sin_coincidencia`. **No vienen de la carga:**
  - el `POST /calidad` del motor la rechaza siempre por `exposicion` (comprobado después de la corrida, sin la API);
  - la API llama a `/calidad` antes de comparar (CONTRATO-HU-05 §2), así que `captura_rechazada` es la respuesta correcta;
  - la preparación de las caras solo había consultado `/comparar`. El rechazo no es un resultado negativo y la regla 7 se cumple.
  - **Corrección:** `preparar_rostros_carga.py` ahora consulta `/calidad` y descarta las caras que no pasan. Las otras 29 caras pasan `/calidad`. La corrida no se repitió.

### Estado del compose (`estado_carga.py`, 04:08:23 antes y 04:14:26 después)

- `motor/salud`, antes y después: 20 personas, `g-99503df178596f0b`, `opencv-5.1.0.95+yunet-2026may+sface-2021dec` y `demo-nocal-2026-11-26`, **iguales a la línea base**. Estado `listo`.
- `/v1/salud`: 200.
- **Revisiones pendientes: 0 antes y 0 después.**
- **Ningún contenedor se recreó:** los instantes de creación no cambiaron.
- No se tocó `infra/.env`, la galería ni la configuración. **El compose quedó limpio.**

### Filas que dejó la corrida medida (para excluirlas en H10 del viernes 4-dic)

**Ventana: 2026-12-02 de 04:08:23 a 04:14:28 UTC** (1-dic, de 23:08:23 a 23:14:28, hora de Lima). Los agentes de la carga son `agente1` y `agente2`; además entran 2 logins de `revisor1` de `estado_carga.py`, en los bordes de la ventana.

| Qué dejó en la base | Cantidad |
|---|---|
| `LOGIN_OK` de `agente1`/`agente2` | 192 (1 en calma y 191 en la carga) |
| Consultas de placa | 550 (3 en calma y 547 en la carga) |
| Consultas de rostro | 358, entre ellas 9 `captura_rechazada` (bitácora `CAPTURA_RECHAZADA`) |
| **Total de consultas** | **908** |
| `LOGIN_OK` de `revisor1` (solo leyó la cola) | 2 |

**Lectura (dato, no un veredicto):** con 10 agentes simultáneos en la PC, los p95 quedan muy por debajo de los supuestos (placa 0,07 s contra 2 s; rostro 0,14 s contra 5 s). Esto **no** dice nada del VPS, de la red ni de más agentes. PA #4 sigue abierta.

## Corrida con la API en Java (ENCARGO-API-JAVA M-11 T3, M-13 y su adenda; 2026-12-09 de 21:47:15 a 21:53:17 UTC)

**Es una medición previa, no la carga del corte** (contrato API-JAVA §7 punto 4, que se corre después). Mismo perfil que la corrida medida del 2-dic: rampa de 1 a 10 agentes en 5 min, 1 min de meseta, de 1 a 3 s entre operaciones. **Terminó por tiempo y el freno no se activó.**

**Entorno:** compose del proyecto `movil-buscador` levantado por el LEAD desde `-java`, con base + fotos + `services/api-java/docker-compose.java.yml` (api en Java, imagen de `b5030b2`; base en `datos-bd-java`). Sin otros compose en la máquina: el `devb` de DEV-B se bajó antes (`4e3541b`), por la contención de CPU. Locust en la misma PC contra `https://localhost:8443`. CSV, HTML, resumen JSON, `docker stats` y el estado de antes y de después en `PRUEBAS_ROSTROS_DIR\carga\medida-java-2026-12-09\`, fuera del repositorio.

**Freno:** con `--tolerar-401-consulta` (adenda M-13, `b6e2e77`): un 401 en una consulta se cuenta con su hora y la carga sigue; un 401 o 423 en el login, un 423 en cualquier lado o más del 5 % de 401 en consultas frenan.

### Tiempos por operación (Locust; ms)

| Operación | Pedidos | Errores | p50 | p95 | p99 | Máx | Pedidos/s | p95 del 2-dic (Python) |
|---|---|---|---|---|---|---|---|---|
| Consulta de placa | 569 | 0 | 52 | 58 | 60 | 67 | 1,58 | 71 |
| Consulta de rostro | 356 | 0 | 73 | 120 | 130 | 147 | 0,99 | 140 |
| Login | 173 | 0 | 160 | 180 | 240 | 302 | 0,48 | 190 |
| **Total** | **1 098** | **0** | 58 | 170 | 180 | 302 | **3,05** | 180 |

Los p95 quedan muy por debajo de los supuestos de PA #4 (placa 2 s, rostro 5 s). La comparación con el 2-dic es solo un dato: es otro día, con otra base y la misma PC.

### Errores, 401 y regla 7

- **Todos los pedidos dieron 200** (resumen del script: login 174, placa 571 y rostro 356). No hubo 4xx, 5xx, tiempos agotados ni errores de conexión.
- **401 en consultas: 0 de 927 (tasa 0,0 %).** No hay horas que reportar. Ningún login fallido.
- **Regla 7: 0 violaciones y 0 candidatos.** Placas: `con_requisitoria` 163, `sin_requisitoria` 220 y `placa_no_registrada` 188, cada una igual a la de calma. Rostros: `no_concluyente` 205, `sin_coincidencia` 134 y `captura_rechazada` 17.
- **17 discrepancias, todas de `carga_026`** (`captura_rechazada` donde el manifiesto espera `sin_coincidencia`). Es la misma cara del 2-dic: el motor la rechaza por `exposicion` en `/calidad`. La corrección de `preparar_rostros_carga.py` está hecha, pero las caras no se volvieron a preparar, así que `carga_026` sigue en el manifiesto. No es un resultado negativo y la regla 7 se cumple.

### Memoria (`docker stats --no-stream` de los 6 servicios, 29 muestras cada ~10 s, de 21:47:15 a 21:53:05 UTC)

| Servicio | Al empezar (21:47:15) | **Pico de la suma (21:52:52, meseta con 10 agentes)** |
|---|---|---|
| api (Java) | 354,9 MiB | 373,2 MiB |
| motor | 173,3 MiB | 198,0 MiB |
| simuladores | 57,6 MiB | 68,6 MiB |
| db | 54,1 MiB | 56,1 MiB |
| proxy | 21,4 MiB | 21,7 MiB |
| auth | 15,7 MiB | 16,9 MiB |
| **Suma** | **677,0 MiB** | **734,5 MiB** |

El pico está muy por debajo del aviso de ~3 GB de la M-11. El límite que muestra `docker stats` (29,78 GiB) es el de la VM de Docker Desktop: ningún servicio tiene tope propio de memoria. El tope de la JVM (`JAVA_TOOL_OPTIONS`) está en el informe de DEV-B (T1).

### Estado del compose (antes 21:47:02 y después 21:53:31 UTC)

- `motor/salud` igual a la línea base antes y después: 20 personas, `g-99503df178596f0b`, `opencv-5.1.0.95+yunet-2026may+sface-2021dec` y `demo-nocal-2026-11-26`; estado `listo`.
- `/v1/salud`: 200.
- **Revisiones pendientes: 6 antes y 6 después.** Las dejaron las suites del turno; la carga no agregó ninguna.
- Ningún contenedor se recreó: los instantes de creación no cambiaron.

**Hallazgo (anotado por orden del LEAD, no se toca ahora):** `pruebas/carga/estado_carga.py` lee `motor/salud` con `docker exec api python`, y la api en Java no tiene `python` (ni `curl` ni `wget`). Para este turno se usó una copia en el scratchpad que hace la misma lectura desde el contenedor del motor (`http://localhost:8002/salud`); el resto es igual. **Hay que adaptarlo antes del corte.**

### Filas que dejó la corrida (ventana para excluirla)

**Ventana: 2026-12-09 de 21:47:02 a 21:53:31 UTC**, en `datos-bd-java`. Agentes `agente1` y `agente2`; además, 2 `LOGIN_OK` de `revisor1` (de la lectura del estado, en los bordes; solo leyó la cola). Consultas: placa 574 (3 en calma y 571 en la carga) y rostro 356, entre ellas 17 `captura_rechazada`.
