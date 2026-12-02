# DEV-B — API en Java 21 + Spring Boot 4.1.x (avance)

Contrato: `docs/contratos/CONTRATO-API-JAVA.md` v1.2 (api-java 97175f6). Encargo: `ENCARGO-API-JAVA.md` (M-2 c68f05a, M-3 fe4950d).
Rama `api-java`, solo `services/api-java/` y este informe. Sin push.

## Bloque 1 (M-2): base, Flyway V1 a V4 y sesión

### Versiones fijas

| Pieza | Versión |
|---|---|
| Spring Boot (parent y BOM) | 4.1.3 |
| Spring Framework / Spring Security | 7.0.11 / 7.1.3 |
| Tomcat embebido | 11.0.27 |
| Flyway (core + database-postgresql) | 12.4.0 |
| PostgreSQL JDBC | 42.7.14 |
| HikariCP | 7.0.2 |
| Nimbus JOSE + JWT | 10.9.1 |
| Jackson | 3 (BOM 3.1.8) |
| Imagen de build | `maven:3.10.2-eclipse-temurin-21-noble` |
| Imagen de ejecución | `eclipse-temurin:21.0.13.1_2-jre-noble` |

Todas salen del BOM de Spring Boot 4.1.3, sin rangos.

### Qué hay

- Configuración por entorno con los mismos nombres, valores por defecto y forma de leerlos que `app/config.py` (1.16). `toString` oculto.
- Comandos de la imagen (§3.6): `migrar`, `cargar-usuarios`, y sin argumento migra y después sirve en el 8000.
- Flyway V1 a V4, uno a uno con Alembic 0001 a 0004. V3 otorga y revoca sobre `flyway_schema_history` (decisión 1). El comando migrar también fija la clave de `api_app` sin imprimirla.
- Formato de error del contrato en todos los caminos de salida: controlador, `@RestControllerAdvice`, `ErrorController`, válvula de Tomcat y filtro de traza. Nunca HTML ni la pila. Todas las respuestas llevan `X-Id-Traza` y `Cache-Control: no-store`.
- Logs JSON con las mismas claves que la API en Python (`ts`, `nivel`, `logger`, `mensaje`, `id_traza`…).
- `GET /v1/salud` (versión "0.2.0") y `GET /openapi.json`, que sirve tal cual el `contratos/api/openapi.json` copiado al jar en el build.
- Sesión HU-01/HU-02:
  - `POST /v1/auth/login`, `/refresh` y `/logout`, y `GET /v1/me`.
  - Control de intentos y bloqueo con `FOR UPDATE`.
  - SESION_VENCIDA se registra una sola vez.
  - `requiere_rol` con ACCESO_DENEGADO y 403 (se usa desde el bloque de placa).
- V15 a V21 de la parte común:
  - tabla de rutas en el orden de Python;
  - HEAD/OPTIONS dan 405 con Allow;
  - redirección 307 por la barra final;
  - nunca 415;
  - `/v1/bitacora/{x}` da 404 con GET y 405 `Allow: GET` con otros métodos;
  - un lector JSON equivalente a `json.loads` (NaN/Infinity, claves repetidas, codificaciones utf-8/16/32).

### Diseño de Spring Security (ADR-0021 punto 3)

- Cadena STATELESS, sin CSRF, formulario, basic, logout ni cabeceras por defecto. Todo es `permitAll` en la cadena, y un `UserDetailsService` vacío evita que Spring Boot genere una clave.
- El token se valida con `NimbusJwtDecoder.withSecretKey` (HS256) y un validador propio con las reglas de PyJWT 2.15:
  - claims requeridos no nulos;
  - `iat` y `nbf` no futuros, `exp` vencido si es `<= ahora`;
  - `iss`, `sub` y `jti` deben ser texto;
  - sin margen de reloj.
- La sesión y el rol los resuelve `Acceso` al principio de cada ruta, después de que Spring la resuelve. Así se conserva el orden de respuestas de Python: 404/405 antes que 401, y 401/403 antes que 422. Si se validara en un filtro de la cadena, un camino inexistente sin token daría 401 en vez de 404. El rol sale siempre de `usuario_perfil`, nunca del token.
- El cortafuegos de Spring Security está relajado, para que los caminos raros lleguen al enrutador y reciban el 404/405 del contrato.

### Diferencias de lectura del cuerpo frente a V18 (para el LEAD)

FastAPI 0.165 tiene `strict_content_type=True`, y lo copié tal cual:

- **Sin Content-Type, o con uno que no es JSON:** el cuerpo no se lee como JSON y queda como bytes. Da 422, pero después de la sesión. V18 dice que "se lee como JSON"; el código de estado no cambia, cambia en qué momento se decide.
- **JSON mal formado con Content-Type JSON:** 422 antes de la sesión, aun sin token.
- **Bytes que no se pueden decodificar (por ejemplo, UTF-8 inválido):** 500 antes de la sesión. FastAPI responde 400, y el formato de error lo convierte en 500.

Si la foto del TESTER muestra otra cosa, sigo la foto.

### Comprobación del bloque

Entorno propio y aislado:

- Proyecto de compose `devb` en el scratchpad, red `internal`, sin puertos publicados y volúmenes propios.
- Servicios: `postgres:17`, `supabase/gotrue:v2.198.0`, la imagen local de simuladores y esta API.
- Secretos generados al azar, sin imprimirlos.
- Ni el compose del proyecto ni sus volúmenes. El entorno quedó bajado al terminar.

Resultados:

- Las migraciones V1 a V4 se aplican (`flyway_schema_history` 1 a 4, todas con éxito). `cargar-usuarios` crea los 5 usuarios.
- El arranque tarda unos 2 s y el healthcheck queda en `healthy`.
- Humo propio (no son las pruebas del TESTER):
  - salud 200 y 503 (este con simuladores caídos);
  - login, me, refresh y logout;
  - 401 con `WWW-Authenticate: Bearer`;
  - credenciales inválidas, usuario inactivo, bloqueo al 5.º intento (423 con `bloqueado_hasta` en `Z`) y bloqueada con la clave buena;
  - SESION_VENCIDA por inactividad, registrada una vez;
  - token alterado;
  - 404 y 405 con Allow;
  - HEAD/OPTIONS (V16), barra final (V17) y V20.
  - Los eventos en `bitacora` son los esperados: LOGIN_OK, LOGIN_FALLIDO con su código, CUENTA_BLOQUEADA con `bloqueado_hasta` en `+00:00`, y LOGOUT.

`JWT_SECRETO` del `infra/.env` del proyecto mide 64 bytes (64 caracteres). No se imprimió el valor.

### C1 a C7 (estado al bloque 1)

| Criterio | Cómo |
|---|---|
| C1 versiones fijas | Parent 4.1.3 y BOM, imágenes por etiqueta exacta |
| C2 sin python en la imagen | JRE Temurin; healthcheck con `curl` de la imagen base |
| C3 tope de memoria | `JAVA_TOOL_OPTIONS=-Xmx512m -XX:+ExitOnOutOfMemoryError` en el override |
| C4 temporal en memoria | `tmpfs: /tmp` en el override y `-Djava.io.tmpdir=/tmp` |
| C5 sin montajes de pruebas | `volumes: !reset []` en el override |
| C6 usuario sin privilegios | UID 10001 (`api`) |
| C7 sin secretos en logs ni imagen | `Config.toString` oculto, `.dockerignore` excluye `.env`, la clave de api_app no se imprime, Flyway sin telemetría (`REDGATE_DISABLE_TELEMETRY`) |

La versión final de C1 a C7 queda para la ENTREGA, con la imagen completa.

### Desvío de proceso que declaro

Antes de escribir código leí sin querer las líneas 1 a 60 de `services/api/tests/conftest.py`, y unas líneas sueltas por grep, al buscar cómo se arma el entorno. Son archivos del TESTER y el playbook pide no leerlos. No usé nada de eso en el código.

## Bloque 2: placa y bitácora (HU-03, HU-07)

### Qué hay

- `GET /v1/motivos` y `POST /v1/consultas/placa`, como `app/placas.py`:
  - orden motivo → formato → fuente;
  - los 422 no consultan la fuente ni dejan evento;
  - la consulta y su evento (CONSULTA_PLACA o ERROR_FUENTE) van en una sola transacción;
  - si falla el registro, 503.
- Adaptador de la fuente de placas, como `app/fuente_placas.py`:
  - un reintento tras unos 200 ms ante 5xx, timeout o caída;
  - sin reintento si la respuesta está fuera de contrato (502);
  - nunca convierte un error en "sin requisitoria".
- La respuesta de la fuente se valida con las reglas de pydantic 2.14 en modo estricto:
  - JSON leído como jiter: solo UTF-8, sin BOM, sin surrogados sueltos;
  - `es_sintetico` acepta `true`, `1` y `1.0`, igual que `Literal[True]`;
  - `fecha_emision` se valida como `date.fromisoformat` de Python 3.12.
- `GET /v1/bitacora`, como `app/consulta_bitacora.py`:
  - filtros, orden y cursor keyset;
  - CONSULTA_BITACORA con los filtros, en la misma transacción y después de leer;
  - `score` siempre null.
- La query se lee como Starlette (`parse_qsl`, gana el último, V19). Cada parámetro se valida como FastAPI con pydantic en modo laxo:
  - `datetime` de speedate (fecha sola, instantes Unix en segundos o milisegundos, zonas hasta ±23:59);
  - `int` con espacios, `+`, guiones bajos y `.0`;
  - `Literal` para `tipo`.
- El cursor se lee como Python: `urlsafe_b64decode` no estricto, `json.loads`, desempaque de 2 elementos y `datetime.fromisoformat` de Python 3.12 (C).
- `GET /v1/bitacora/{x}` da 404 sin sesión; otros métodos dan 405 `Allow: GET` (V20).
- Los números con decimales se escriben en las respuestas como `repr(float)` de Python. Hoy solo afecta a valores dentro de `parametros`.

### Casos de Python que copié a propósito

| Caso | Python | Java |
|---|---|---|
| `desde`/`hasta` con zona que, pasada a UTC, sale del año 1..9999 (p. ej. `0001-01-01T00:00:00+05:00`) | OverflowError sin atrapar: 500 | 500 |
| Cursor válido en fecha pero con id que no es texto ni null (p. ej. `["2026-12-02", 123]`) | AttributeError sin atrapar: 500 | 500 |
| Cursor con id null, fecha inválida, base64 roto o JSON roto | 422 | 422 |
| Error en la query y además sin token | 401 primero (la sesión se resuelve antes que la query) | 401 |

Los dos 500 son defectos menores de Python; los copio porque el contrato manda copiar Python. Si prefieres 422 ahí, es un cambio de una línea en cada lado.

### Comprobación del bloque

- **Prueba diferencial propia** (`src/test/.../DiferencialPythonTest.java`, no cuenta para el veredicto). Los esperados se generaron corriendo Python 3.12.16 + pydantic 2.14.4 + FastAPI 0.165.0 dentro de la imagen de la API en Python, en un contenedor sin red:
  - **3.975 entradas** de utilidades, fijas y aleatorias: `datetime` de pydantic, `fromisoformat` + `_utc`, base64 de Python, `int` de pydantic, `repr(float)` y el cursor completo;
  - **286 respuestas de fuente**, juzgadas con la propia `app.fuente_placas._interpretar`: tipos, faltantes, JSON raro, códigos HTTP.
  - Resultado: **0 diferencias**.
- **Humo en el entorno aislado `devb`** (ya bajado):
  - motivos con agente (200) y con supervisor (403 con ACCESO_DENEGADO);
  - placa: 401 sin token; 422 de JSON roto antes de la sesión; los tres MOTIVO_REQUERIDO; PLACA_FORMATO_INVALIDO; placa numérica (422); supervisor (403);
  - placa normalizada (` abc-123 ` → `ABC-123`) y resultados con, sin y no registrada;
  - fuente malformada → 502 y fuente con 500 → 503, con los dos intentos en el log y ERROR_FUENTE en la bitácora;
  - bitácora: 403 para agente; paginación con cursor; filtros, incluido un parámetro repetido; `desde`/`hasta`; los 422 de la query y el cursor; `limite=5.0` (200); el desborde (500); 405 en PUT/DELETE; 404 en GET `/v1/bitacora/x`.

### Pendiente

- Las consultas del agente (`GET /v1/consultas` y `/v1/consultas/{id}`) son de HU-06: van con rostro y revisión.
- Rostro y revisión, solo con una M-n del LEAD.
