# Informe TESTER — Prueba de carga chica (M-31 B2)

Encargo: `docs/contratos/ENCARGO-HU-05.md`, M-31 B2 (`8d2a96c`). Rama `hu-05`. Código en `pruebas/carga/`.

**Estado (1-dic):** el script está escrito y las caras preparadas. **La corrida medida no se hizo.** Va el miércoles 3-dic, **después** de entregar la sanidad, con el aviso del LEAD de que el motor está libre. La corrida de humo también espera el OK del LEAD.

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

## Filas que deja la carga (para excluirlas en H10 del 5-dic)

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

## Resultados

Pendientes. La corrida medida es el miércoles 3-dic.
