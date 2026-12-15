# DEV-B — API en Java 21 + Spring Boot 4.1.x (ENTREGA DEV-B, M-11)

Contrato: `docs/contratos/CONTRATO-API-JAVA.md` **v1.10**. Encargo: `ENCARGO-API-JAVA.md`, M-2 a M-11 (la entrega está en la última sección, "ENTREGA DEV-B (M-11)").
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

### C1 a C7

En el bloque 1 numeré C1 a C7 de memoria y C6 y C7 no coincidían con el contrato. Esta tabla sigue el contrato v1.4 §3 y se comprobó sobre la imagen construida y sobre el compose del proyecto con el override aplicado. El compose solo se renderizó con `config` y valores ficticios: no se levantó nada ni se expandió ningún secreto.

| Criterio | Cómo se cumple | Comprobación |
|---|---|---|
| C1 imagen | `eclipse-temurin:21.0.13.1_2-jre-noble` (etiqueta fija); usuario `api` UID 10001; en `/app` solo `api.jar` (sin fuentes ni pruebas); build en otra etapa | `id` → `uid=10001(api)`; `which python python3` → nada (N8). Los únicos `.py` de la imagen son scripts de gdb/gcc de la base Ubuntu, sin intérprete |
| C2 healthcheck | `curl -fsS` a `/openapi.json`; `start_period` 60 s | `docker image inspect`; el contenedor queda `healthy` |
| C3 memoria | `JAVA_TOOL_OPTIONS=-Xmx512m -XX:+ExitOnOutOfMemoryError` en el override | `compose config` con el override; log `Picked up JAVA_TOOL_OPTIONS` |
| C4 temporal | `tmpfs: /tmp` en el override y `-Djava.io.tmpdir=/tmp` en el ENTRYPOINT | `compose config` |
| C5 sin montaje de pruebas | `volumes: !reset []` en el override | `compose config` → `volumes: None` |
| C6 migraciones | Flyway V1 a V4, tabla `flyway_schema_history`; comandos `migrar` y `cargar-usuarios` | Historial 1 a 4 con éxito; `cargar-usuarios` crea los 5 usuarios |
| C7 Spring | Sin dependencia de Actuator; `banner-mode=off`; whitelabel apagado; `include-stacktrace` e `include-message` en `never`; problem details apagados; errores de Tomcat por `ValvulaErrores` en JSON | `/actuator`, `/actuator/health`, `/actuator/env` y `/error` → 404 `NO_ENCONTRADO` (N5); sin banner en el log |

Además, sin secretos: `Config.toString` oculto, `.dockerignore` excluye `.env`, la clave de `api_app` no se imprime, Flyway sin telemetría (`REDGATE_DISABLE_TELEMETRY=true`).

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

Los dos 500 se conservan por decisión del LEAD: son V22 y V23 del contrato v1.3, deuda para después del corte. No se cambian ni en Java ni en Python.

### Comprobación del bloque

- **Prueba diferencial propia** (`src/test/.../DiferencialPythonTest.java`, no cuenta para el veredicto). Los comandos para regenerar los esperados están en `services/api-java/diferencial/README.md`. La prueba se corre así, desde la raíz del worktree (Git Bash):

      MSYS_NO_PATHCONV=1 docker run --rm -v devb-m2:/root/.m2 -v "$(pwd -W):/build" \
        -w /build/services/api-java maven:3.10.2-eclipse-temurin-21-noble mvn -B test

  Los esperados se generaron corriendo Python 3.12.16 + pydantic 2.14.4 + FastAPI 0.165.0 dentro de la imagen de la API en Python, en un contenedor sin red:
  - **3.975 entradas** de utilidades, fijas y aleatorias: `datetime` de pydantic, `fromisoformat` + `_utc`, base64 de Python, `int` de pydantic, `repr(float)` y el cursor completo;
  - **286 respuestas de fuente**, juzgadas con la propia `app.fuente_placas._interpretar`: tipos, faltantes, JSON raro, códigos HTTP.
  - Resultado: **0 diferencias**.
- **Humo en el entorno aislado `devb`** (ya bajado):
  - motivos con agente (200) y con supervisor (403 con ACCESO_DENEGADO);
  - placa: 401 sin token; 422 de JSON roto antes de la sesión; los tres MOTIVO_REQUERIDO; PLACA_FORMATO_INVALIDO; placa numérica (422); supervisor (403);
  - placa normalizada (` abc-123 ` → `ABC-123`) y resultados con, sin y no registrada;
  - fuente malformada → 502 y fuente con 500 → 503, con los dos intentos en el log y ERROR_FUENTE en la bitácora;
  - bitácora: 403 para agente; paginación con cursor; filtros, incluido un parámetro repetido; `desde`/`hasta`; los 422 de la query y el cursor; `limite=5.0` (200); el desborde (500); 405 en PUT/DELETE; 404 en GET `/v1/bitacora/x`.

## Bloque 3: C1 a C7 y enrutamiento como Starlette

### Diferencial de enrutamiento

`services/api-java/diferencial/rutas.sh` manda 44 pedidos raros a la API en Python (uvicorn de la imagen `movil-buscador-api:latest`, sin migrar) y a la Java, en la red interna del entorno aislado, con `curl --path-as-is`. Compara estado, código, Allow, Location y Content-Type.

Antes de este bloque había 12 diferencias de 44. Las corregí:

| Pedido | Python | Java antes | Arreglo |
|---|---|---|---|
| `/v1/./salud`, `/v1/me/../salud`, `/v1/salud;x` | 404 | 500 (cortafuegos de Spring Security) o 503 (Tomcat normaliza) | `Desvio`: si el camino como lo ve Starlette difiere del que normalizó Tomcat y no es una ruta, 307 por la barra final o 404, antes de la cadena |
| `/v1%2Fsalud` | 503 (uvicorn decodifica `%2F` y la ruta existe) | 500 | `encodedSolidusHandling=decode` y, para Spring, la URI con la barra decodificada |
| `/v1/bitacora/%2F`, `/v1/bitacora/a%2Fb` | 307 / 404 | 500 | Lo mismo |
| `/v1/%ZZ`, `/v1/m%E9`, `/v1/%00`, `/v1/me\x` | 404 | 500 | La válvula de Tomcat decide con el camino de Starlette (404 o 307); la barra invertida ya no se rechaza (`allowBackslash` y `\\` en `relaxed-path-chars`) |
| `TRACE /v1/me` | 405 `Allow: GET` | 405 con el Allow de Tomcat | `allowTrace` en el conector y `spring.mvc.dispatch-trace-request` |
| Errores de Tomcat | `application/json` | `application/json;charset=UTF-8` | La válvula escribe bytes, sin charset |

Ahora van **42 de 44 iguales**. Las dos diferencias que quedan (`GET /v1/revisiones/x/referencia/1` y `GET /v1/consultas/placa`, que en Python dan 401) son rutas de HU-05/06 que todavía no existen en Java y llegan con la M-5. `Rutas.completa` ya prefiere, como Starlette, una ruta que coincide en camino y método antes que el 405 de una coincidencia parcial anterior.

**V24 (contrato v1.5): pedido HTTP mal formado.** `diferencial/mal_formado.sh` lo prueba por TCP. Con `Content-Length: abc`, con una cabecera sin `:` o con dos `Content-Length` distintos, uvicorn da 400 en texto plano. Java da ahora el mismo 400, con `SOLICITUD_INVALIDA`, `X-Id-Traza` y `no-store`. Antes daba 500. Lo resuelve `ValvulaErrores`: un 400 de Tomcat sobre un camino que existe queda en 400.

**Un caso para escalar:** `GET /v1/salud HTTP/9.9`. uvicorn (h11) lo sirve como un pedido normal (503 de salud en el entorno aislado). Tomcat lo rechaza con 505 antes de la app, y la válvula lo deja en 500 `ERROR_INTERNO`. No lo forcé, como pidió el LEAD.

**Orden del `Allow` en `/openapi.json`:** Starlette arma el `Allow` desde un `set`, así que con la aleatorización del hash de Python sale `GET, HEAD` o `HEAD, GET` según el proceso. Java siempre da `GET, HEAD`. Por eso el diferencial a veces da 40/44 y no 42/44 (V16 no fija el orden).

Los humos de los bloques 1 y 2 se repitieron sin regresiones.

## Bloque 4 (M-5): rostro y revisión (HU-05, HU-06 y `GET /v1/consultas`)

Base: hu-05 89c7808. Su `services/api/` sin `tests/` es igual a la copia de mi rama, y de ahí porté. Contrato v1.6: 3.2 a 3.4, 1.12, 1.13 y N2, N3, N6 y N9.

### Qué hay

| Archivo | Qué hace |
|---|---|
| `rostro/RostroControlador.java` | `POST /v1/consultas/rostro`. Orden de Python: rol, cuerpo (413 por `Content-Length` o por los bytes leídos), multipart, motivo, controles de la captura, motor y transacción. |
| `rostro/Multipart.java` | `_partes` de `app/rostro.py`. Lee el multipart en memoria, nunca con el del servlet, así nada de la captura toca el disco. Si un nombre se repite, gana la primera parte. El nombre se decodifica UTF-8 con reemplazo como CPython. |
| `rostro/ClienteMotor.java` | Cliente del motor con un plazo total y las mismas cabeceras (`image/jpeg`, `Accept`, `X-Id-Traza`). Valida `calidad`, `comparacion` y los errores en modo estricto, como pydantic. Excepciones: rechazada, no válida, no disponible y respuesta inválida. Un `DecodingError` de httpx en Python no se atrapa (500), y aquí tampoco. |
| `rostro/Captura.java` | AES-GCM con etiqueta de 128 bits y la AAD `consulta_id`, como en Python. Una llave válida es exactamente `[A-Za-z0-9+/]{43}=` (`b64decode(validate=True)` de 3.12). N6 cruzado: cada API lee la captura que cifró la otra. |
| `rostro/Purga.java` | Purga a las 24 h (1.13). Corre al arrancar y luego cada `max(1, CAPTURA_PURGA_CADA_S)` s, con el mismo SQL que Python. |
| `revision/RevisionControlador.java` | Cola, detalle, captura (`CAPTURA_VISTA`, 410), referencia (`isdigit` e `int()` de Python, 404 `CANDIDATO_NO_ENCONTRADO`, 503 con `ERROR_FUENTE`) y decisión (`DECISION_REQUERIDA`, `MOTIVO_REQUERIDO`, 403 si es su propia consulta, 409, `CAPTURA_ELIMINADA`). |
| `revision/FuentePersonas.java` | Foto de referencia. Escapa el camino y la consulta como httpx 0.28.1 y aplica `normalize_path`. Decodifica el cuerpo y llama a `raise_for_status`. Solo acepta `image/jpeg` o `image/png`. |
| `revision/ConsultasControlador.java` | `GET /v1/consultas?tipo=rostro` (422 si el tipo es otro) y `GET /v1/consultas/{id}` (404 `CONSULTA_NO_ENCONTRADA`). |
| `util/HttpxCuerpo.java` | `Content-Encoding` como httpx: gzip y deflate en orden inverso, y los demás valores se ignoran (la imagen no trae brotli ni zstd). Se comporta como zlib en flujo: un cuerpo truncado no es error. |
| `util/PyTexto.java` | `str.isdigit`, `int()` (con el tope de 4300 dígitos) y `str`/`repr` de valores JSON como Python. Lo usa la referencia. |
| `util/Py.java` | `utf8Reemplazo` (subpartes máximas de Unicode, como `decode("utf-8", "replace")`) y `comoAsyncpg`, que rechaza un surrogado suelto como asyncpg. |

### Casos de Python que medí y copié

- **Surrogado suelto en un texto que va a la base** (motivo, decisión): asyncpg no lo puede codificar y Python da 503. El driver JDBC guardaría `?` sin avisar, así que `Py.comoAsyncpg` falla antes. Esto también corrige placa: `PlacaControlador` ya lo usa.
- **JSON:**
  - Un entero de más de 4300 dígitos da `ValueError` en `json.loads`: 500 en el cuerpo de FastAPI y `{}` en la decisión, que usa `request.json()`.
  - `-0.0` se conserva. Antes se perdía en `BigDecimal`, y lo corregí también para placa.
  - Anidamiento: medí el límite real dentro de uvicorn por búsqueda binaria (`diferencial/profundidad.py`), en login y en decisión, con listas y con objetos. Python acepta 9986 y con 9987 da 500. Java quedó igual (`LIMITE_PROFUNDIDAD = 9986`). Para no desbordar la pila, lo muy anidado se analiza en un hilo con pila de 64 MB.
- **`/v1/revisiones/{id}/referencia/{orden}`:** `str.isdigit` acepta 20 rangos de dígitos que no son decimales (`²`, `①`…). Con ellos `int()` falla y Python da 500. Java da lo mismo.
- **UTF-8 con reemplazo:** `ED A0 80` da tres U+FFFD en Python y uno en Java. `Py.utf8Reemplazo` lo hace como CPython, y lo usan `unquote`, el motivo multipart y el nombre de la parte.
- **Cuerpos comprimidos de la fuente o del motor:** `diferencial-cuerpos.tsv` tiene 668 casos sacados de los decodificadores de httpx: válidos, truncados en cada largo, con un bit cambiado, con cola y basura. Los 668 dan igual. Un solo byte con `gzip` da contenido vacío y luego 502 `MOTOR_RESPUESTA_INVALIDA`, no 500.
- **Escape de la URL de la fuente:** se escapa como httpx. Un carácter de control da `InvalidURL`, que no es `HTTPError` (500). Un surrogado da `UnicodeEncodeError` (503).

### Cambios en lo ya entregado

- **`ConfigSeguridad`:** quité el `StrictHttpFirewall` (el detalle está en la sección que sigue). Rechaza siempre una URI no normalizada (`/v1/revisiones/../captura`) y eso no se puede apagar. Python la enruta tal cual (`{id}` = `..`) y da 401. Ya no se necesita: el camino lo decide `Desvio` como Starlette, no hay recursos estáticos y no hay reglas de autorización por patrón de URL que un camino raro pudiera saltarse, porque la sesión y el rol se controlan en cada ruta.
- **`Desvio`:** responde 404 o 307 a todo camino que no es ruta, antes de Spring.
- **`ConfigWeb`:** el conector usa `URIEncoding=ISO-8859-1`, así Tomcat nunca rechaza bytes que no son UTF-8 (`%E9`, `%FF%FE`). El camino lo decodifica `FiltroTraza` como Starlette.
- **`docker-compose.java.yml`:** `db` usa el volumen `datos-bd-java`, así Flyway nunca migra `datos-bd` (§5). Lo comprobé solo con `docker compose config` y valores ficticios, sin levantar nada: con el override, `db` usa `datos-bd-java`; sin él, `datos-bd`.

### Sin `StrictHttpFirewall`: qué rechazaba y cómo lo cubre el enrutamiento

Pedido del LEAD para el veredicto y para N4. La regla: un camino raro nunca puede llegar a un handler distinto del que alcanzaría en Python.

**Qué rechazaba el cortafuegos con la configuración del bloque 3.** Desde el bloque 1 tenía permitido casi todo, para no responder distinto que Python: `;`, `%2F`, `%2F%2F`, `%2E`, `%25`, barra invertida, `%00`, `%0D`, `%0A`, U+2028, U+2029, cualquier método, y cualquier cabecera, parámetro o host. Quedaban dos rechazos que **no se pueden apagar**:

1. **URI no normalizada:** `//`, `/./`, `/../` o un final en `/.` o `/..`, en `requestURI`, `contextPath`, `servletPath` o `pathInfo`.
2. **Caracteres ASCII no imprimibles** en la URI cruda.

Los dos respondían 500 (`RequestRejectedException`).

**Por qué no hace falta para la seguridad.** La cadena de Spring Security no tiene reglas por patrón de URL (`anyRequest().permitAll()`). La sesión y el rol los controla `Acceso` dentro de cada handler, así que un camino raro no puede saltarse una regla de URL que no existe. No hay recursos estáticos ni `forward` a archivos.

**Cómo se decide el handler.** Cada pieza usa una de dos vistas del camino. Ninguna usa la vista normalizada de Tomcat: ningún archivo llama a `getServletPath()` ni a `getPathInfo()`.

| Pieza | Qué camino mira |
|---|---|
| `FiltroTraza.camino` | `getRequestURI()` (crudo, sin normalizar) decodificado con `Py.unquote`. Es el `request.url.path` de Starlette. |
| `Desvio` (filtro con precedencia máxima, antes de Spring Security y de Spring MVC) | Si ese camino no coincide con ninguna ruta de `Rutas` (la tabla de `app/main.py`, con `[^/]+` por parámetro, como Starlette), responde 307 por la barra final o 404 y el pedido no sigue. |
| Spring MVC (`PathPattern`) | La URI cruda, por segmentos. Cada segmento se decodifica y se le quitan los `;parámetros`. |
| `Desvio`, segunda regla (tras el hallazgo 1) | Si el camino es una ruta pero no con ese método, 405 con el `Allow` de Starlette, antes de Spring. |
| `InterceptorMetodos` (tras el hallazgo 1) | El patrón que eligió Spring tiene que ser la plantilla de la ruta que elige Starlette. Si no, 500 y el handler no corre. |
| Handlers de HU-05/06 | Los parámetros (`{id}`, `{orden}`) salen de `FiltroTraza.camino`, no de `@PathVariable`. No hay `@PathVariable` ni `@MatrixVariable` en el código. |
| `ValvulaErrores` | Si Tomcat rechaza con 400 antes de la app: 307 o 404 cuando el camino de Starlette no es ruta, y si no, el 400 de V24. |

**Caso por caso** (los pedidos entre comillas están en `rutas.sh`, medidos 65/65 en el bloque 4):

| Caso | Python (Starlette) | Tomcat | Java |
|---|---|---|---|
| `../` y `./` crudos | No normaliza: `..` es un segmento más | Normaliza solo `servletPath`; `getRequestURI()` queda crudo | Si no es ruta, `Desvio` responde: `/v1/me/../salud` y `/v1/./salud` dan 404. Si es ruta, `PathPattern` ve el segmento `..` igual que Starlette: `/v1/revisiones/../captura` va al handler de captura con `id = ".."` y da 401. Esto era lo que el cortafuegos daba como 500 |
| `%2E%2E` | Se decodifica a `..` y queda como segmento | Igual que el anterior | Igual: `/v1/%2e%2e/salud` da 404 y `/v1/revisiones/%2e%2e/captura` da 401 |
| `%2F` | uvicorn lo decodifica a `/` antes de enrutar | `encodedSolidusHandling=decode` | `camino` lo decodifica igual. Si el resultado no es ruta: 404 (`/v1/bitacora/a%2Fb`, `/v1/revisiones/a%2Fb`, `/v1/revisiones/a%2Fb/captura`). Si es ruta, `conBarraDecodificada` le pasa a Spring la URI con `/`, y así ve los mismos segmentos que Starlette: `/v1%2Fsalud` va a salud |
| `;` | Literal, parte del segmento | Quita `;…` solo del `servletPath` | Si no es ruta: 404 (`/v1/salud;x`). Si es ruta pero no con ese método: 405 en `Desvio` (hallazgo 1, corregido). Si coincide completa, Spring quita `;…` del segmento, pero el interceptor exige el mismo patrón que Starlette, y el `id` sale de `camino` con el `;` incluido: `/v1/revisiones/x;y/captura` va a captura con `id = "x;y"` |
| Barra invertida (`\` o `%5C`) | Literal | `allowBackslash` y `relaxed-path-chars`; la toma como `/` solo en la vista normalizada | `camino` y `PathPattern` la ven literal dentro del segmento: `/v1/me\x` da 404, y dentro de un `{id}` llega al mismo handler |
| `%00` y `%XX` inválido | `%00` se decodifica a NUL; `%ZZ` queda tal cual. Los dos son parte del segmento | Rechaza con 400 antes de cualquier filtro | Si no es ruta: `ValvulaErrores` responde 404 (`/v1/%00`, `/v1/%ZZ`). **Si es ruta, no llega a ningún handler y da 400: hallazgo 2, abajo** |
| Bytes que no son UTF-8 (`%E9`, `%FF%FE`) | Se reemplazan por U+FFFD | `URIEncoding=ISO-8859-1`, no rechaza | `Py.unquote` hace el mismo reemplazo: `/v1/revisiones/%E9`, `/v1/consultas/%E9` y `/v1/revisiones/%FF%FE/referencia/1` dan lo mismo que en Python |
| `%0D`, `%0A`, U+2028 y U+2029 codificados | Parte del segmento | No los rechaza (a diferencia de `%00`) | Dentro de un `{id}` llegan al mismo handler. **Sin medir.** |
| ASCII no imprimible crudo en la línea de pedido | Lo decide h11 | Lo rechaza el analizador de Tomcat con 400, antes de la app | No llega a ningún handler: 404 por la válvula, o el 400 de V24. **Sin medir contra uvicorn.** El cortafuegos tampoco lo dejaba pasar: daba 500 |

**Hallazgo 1, CORREGIDO y medido.** El LEAD lo calificó como apartamiento del código respecto del contrato §1 y aprobó el arreglo.
- **El caso:** `POST /v1/consultas/placa;x` y `POST /v1/consultas/rostro;x`, con cualquier `;…` en ese segmento. En Python ese camino solo coincide con `/v1/consultas/{id}`, que es GET, así que la respuesta es 405 con `Allow: GET`.
- **Qué pasaba antes:** `PathPattern` quitaba `;x` y llevaba el pedido al handler de placa o de rostro. **Medido con la imagen 84335f2** (`diferencial/escritura.py`, con sesión y cuerpo válido):
  - las 5 variantes de `placa;…` daban **200 y hacían la consulta**, con su fila en la base;
  - las de `rostro;…` llegaban al handler (422);
  - en total, 11 diferencias de 109.
- **Arreglo, en dos capas:**
  1. `Desvio`, antes de Spring: si el camino coincide con una ruta pero no con ese método (`Rutas.completa` es falso), responde 405 con el `Allow` de la primera ruta que coincide, como Starlette. Ahora cubre todos los métodos, no solo HEAD y OPTIONS.
  2. `InterceptorMetodos`, garantía general: compara el patrón que eligió Spring (`BEST_MATCHING_PATTERN_ATTRIBUTE`) con la plantilla de la ruta que elige Starlette (`Rutas.plantilla`, la primera que coincide completa). Si no son iguales, lanza una excepción, el handler nunca corre y se responde 500 `ERROR_INTERNO`. En todas las corridas no se disparó ni una vez.
- **Después del arreglo:**
  - `escritura.py`: **109 iguales, 0 distintos**. Cubre las rutas de escritura (placa, rostro, decisión, login, refresh y logout) con `;`, `;x`, `;x=1`, `;x;y`, `%3B`, `%3Bx`, `%3bx=1`, `;%3B` y `%3B;x`, en el último segmento y en uno del medio, y además GET y PUT. Ninguna variante escribió en la base: consultas, revisiones decididas y bitácora quedan iguales.
  - `rutas.sh`: 31 casos nuevos sin sesión, **96 de 96 iguales**.
  - `rostro.py`: sigue en 139/139.
  - Humos de los bloques 1 y 2: sin regresiones.
- **Origen:** no venía de quitar el cortafuegos. `;` ya estaba permitido desde el bloque 1, y el cortafuegos tampoco lo frenaba.

**Hallazgo 2. Es diferencia de respuesta, no de handler. Cerrado como V26.** `%00` o `%XX` inválido dentro del parámetro de una ruta, por ejemplo `/v1/revisiones/%ZZ/captura` o `/v1/consultas/%00`.
- Python enruta (401, o 404 con sesión, porque el `id` no es un UUID).
- Tomcat rechaza con 400 antes de la app, y Java da el 400 `SOLICITUD_INVALIDA` de V24. No llega a ningún handler, así que la regla del LEAD se cumple, pero el estado es distinto.

Tomcat no deja recibirlo: lo rechaza en el decodificador de la URI, antes de válvulas y filtros. **V26 APROBADA por el humano (CONTRATO-API-JAVA v1.7, api-java dd5b859):** con `%ZZ` o `%00` en el id de una ruta, 400 `SOLICITUD_INVALIDA` en el formato del contrato, como V24. Es lo que ya hace Java: no cambié nada. **No lo medí con un `{id}`.** Lo deduzco de la rama de `ValvulaErrores` y de los casos `/v1/%00` y `/v1/%ZZ`, que sí medí en el bloque 3.

### Comprobación del bloque

Todo en el entorno aislado `devb` (compose propio, sin puertos publicados). La API en Python corre con el mismo entorno que la Java, y un doble (`diferencial/doble/doble.py`) hace de motor y de fuente de personas; cada caso se elige con `CASO=x;` en el motivo.

| Prueba | Resultado |
|---|---|
| JUnit (utilidades, fuente de placas, referencia: 1533 casos de `isdigit`/`int`/`repr`; cuerpos: 668 casos) | verde |
| `diferencial/rostro.py`: HU-05 y HU-06 en vivo contra las dos API (estado, cuerpo normalizado, cabeceras y filas de la base) | **139 iguales, 0 distintos** |
| N3: el motor recibe los mismos bytes (sha256 en el doble) | igual en las dos |
| N6: captura cifrada por una API y leída por la otra | 200 en los dos sentidos |
| N2: archivos con la marca `CASO=` en el contenedor Java, fuera de `/proc`, `/sys` y `/dev`, después de toda la corrida | 0 |
| 1.13: purga al arrancar (`diferencial/purga.py`): revisión vencida y captura huérfana vencida | filas y bitácora iguales en Python y en Java (`CAPTURA_ELIMINADA` + `REVISION_VENCIDA`, consulta y revisión `vencida`) |
| N9: purga cada 1 s en carrera con 40 decisiones (`diferencial/carrera.py`) | Java 15 decididas y 25 vencidas; Python 14 y 26. En las dos, 0 incoherentes: cada una quedó decidida (200) o vencida (409), sin captura y con un solo `CAPTURA_ELIMINADA` |
| `rutas.sh` (ahora 65 pedidos, con 21 nuevos de HU-05/06: `%E9`, `%2F`, `..`, `;`, `²`, métodos) | **65 de 65 iguales**. Las dos diferencias del bloque 3 se cerraron |
| Humos de los bloques 1 y 2 | sin regresiones |

V22 y V23 quedan como están, sin cambios ni en Java ni en Python.

### Pendiente

- El diff de HU-05/06 que mande el LEAD después del veredicto.

## M-9: interfaz `VerificadorCredenciales` (contrato v1.10)

### Qué hay

- `auth/VerificadorCredenciales.java`: interfaz con un solo método, `claveValida(usuario, clave)`. Si el proveedor falla, lanza SERVICIO_NO_DISPONIBLE y no responde "clave incorrecta" (regla 7).
- `auth/SupabaseAuth.java`: es la **única** implementación (`@Component`, `implements VerificadorCredenciales`). El cuerpo de `claveValida` no cambió. `normalizarUsuario` y `correoDe` siguen siendo estáticos (los usan `AuthControlador` y `cargar-usuarios`).
- `auth/AuthControlador.java`: ya no hace `new SupabaseAuth(config)`; recibe la interfaz por el constructor. El orden del login no cambió: dentro de la misma transacción va primero `control_acceso` (insertar, `FOR UPDATE`, bloqueada → 423 sin verificar la clave) y después `verificador.claveValida`.
- No hay implementación de Keycloak ni variables de entorno nuevas. El arnés del TESTER no se desactualiza: no cambia nada observable.

### Comprobación (compose aislado `devb`, nunca el del proyecto)

"Antes" es la imagen construida desde `git archive` de HEAD `925b817` (`87b8fb8a9339`); "después" es la del cambio (`36d2047ca7c7`). La base y las cuentas de prueba fueron las mismas, y `control_acceso` se vació antes de cada corrida.

| Comprobación | Antes | Después |
|---|---|---|
| `diferencial/escritura.py` | 109 iguales, 0 distintos | 109 iguales, 0 distintos |
| `diferencial/rostro.py` | 139 iguales, 0 distintos | 139 iguales, 0 distintos |
| `diferencial/rutas.sh` | 96 iguales, 0 distintos | 96 iguales, 0 distintos |
| Humo HU-01 (Java y Python): 20 respuestas, `control_acceso` y bitácora | Java = Python | Java = Python, y Java después = Java antes |
| JUnit propio (`mvn test`) | — | verde |

En el humo de HU-01, la comparación se hace sin `id_traza` ni la hora de `bloqueado_hasta`. Casos que cubre:

- login correcto (`Agente1 ` con espacio) → 200;
- clave incorrecta → 401 CREDENCIALES_INVALIDAS;
- bloqueo: 5 claves malas dan 401 ×4 y después 423; ya bloqueada, la clave buena y la mala dan 423, sin alargar el bloqueo;
- cuenta desconocida → 401, y se bloquea igual que una real (401 ×4, después 423), sin `usuario_id`;
- usuario con forma inválida → 401;
- cuenta inactiva con la clave buena → 401;
- clave buena después de una mala → 200, con los intentos de nuevo en 0.

Las filas de `control_acceso` y de `bitacora` (tipo, código, usuario, rol y parámetros) son las mismas en Java y en Python, antes y después.

## ENTREGA DEV-B (M-11, 9-dic)

Base: `api-java` `412d875`. Todo se comprobó en el compose aislado `devb` (`diferencial/README.md` §3), nunca en el del proyecto. Al terminar quedó bajado (`down` sin `-v`). El compose del proyecto no se tocó: siguió detenido toda la sesión.

### Punto 1: diff vacío

`git diff --name-only 89c7808 5a03648 -- services/api infra services/motor services/simuladores` no da ningún archivo. No hay nada que portar desde HU-05/06.

### Punto 2: comprobación de cierre

Imagen Java construida desde HEAD (`devb-api-java:dev` `3e5e34ffa338`). Referencia Python: `movil-buscador-api:latest` `084ed37db2b0`, la del `main` `5a03648` que el LEAD reconstruyó el 6-dic. `control_acceso` se vació antes de cada corrida.

| Comprobación | Resultado |
|---|---|
| `mvn test` (JUnit propio: utilidades, fuente, referencia y cuerpos) | 5 corridas, 0 fallas, 0 errores, **BUILD SUCCESS** |
| `diferencial/escritura.py` | **109 iguales, 0 distintos** |
| `diferencial/rostro.py` | **139 iguales, 0 distintos** |
| `diferencial/rutas.sh` | **96 iguales, 0 distintos** |
| Humo HU-01 (los 10 casos de la M-9), Java contra Python | Respuestas, `control_acceso` y bitácora iguales. La comparación se hace sin `id_traza` ni la hora de `bloqueado_hasta` |

Lo mismo que en la M-9: el código no cambió desde `897571f`, que es el `0d76531` rebasado.

### *Override* `docker-compose.java.yml`, listo para el turno

El único cambio de esta entrega es el **healthcheck explícito** en el *override*. Es el mismo `curl` del `HEALTHCHECK` del Dockerfile, con `start_period` de 60 s. Lo pide la §5, y el `proxy` espera a `api` con `service_healthy`. Así no depende de lo que diga el compose base.

Se renderizó con `docker compose config`, los tres archivos del turno (base, fotos y Java) y un `.env` con valores ficticios. No se levantó nada ni se expandió ningún secreto:

| Servicio y clave | Valor |
|---|---|
| `api.build.context` | `services/api-java` |
| `api.environment.JAVA_TOOL_OPTIONS` (C3) | `-Xmx512m -XX:+ExitOnOutOfMemoryError` |
| `api.tmpfs` (C4) | `['/tmp']` |
| `api.volumes` (C5) | ninguno |
| `api.healthcheck` | `curl -fsS … http://127.0.0.1:8000/openapi.json`, cada 10 s, 3 s de plazo, 3 reintentos, `start_period` 1 min |
| `db.volumes` | `datos-bd-java` (Flyway nunca toca `datos-bd`, §5) |
| `proxy.depends_on.api` | `service_healthy` |

**Para el turno (LEAD).** Con el *override*, `db` usa `movil-buscador_datos-bd-java`, que todavía no existe en el proyecto `movil-buscador`. Hoy solo están `datos-bd`, `fotos-galeria` y `proxy-certs`.
- En el primer `up`, `auth-preparar` y GoTrue la preparan, y la API en Java la migra (Flyway V1 a V4).
- **Faltan los usuarios de prueba.** Hay que cargarlos una vez con `docker compose <los tres -f> --env-file infra/.env run --rm api cargar-usuarios`, que equivale a `python -m app.cargar_usuarios` (§3.6). Usa `CLAVE_USUARIOS_PRUEBA` y `AUTH_JWT_SECRETO` del entorno y no imprime claves.
- `datos-bd` (la base de Python, con la evidencia del bloque) no se monta en ningún servicio durante el turno. El respaldo del 9-dic queda como precaución.

### C1 a C7 sobre la imagen nueva

Medido en `devb` con `3e5e34ffa338`:

| Criterio | Resultado |
|---|---|
| C1 imagen | `uid=10001(api)`; sin `python` ni `python3`; en `/app` solo `api.jar` |
| C2 healthcheck | `healthy` con `curl` (de la imagen y del *override*) |
| C3 memoria | `JAVA_TOOL_OPTIONS=-Xmx512m -XX:+ExitOnOutOfMemoryError`; el log dice `Picked up JAVA_TOOL_OPTIONS` |
| C4 temporal | `/tmp` es `tmpfs` (`df` y `HostConfig.Tmpfs`); `-Djava.io.tmpdir=/tmp` |
| C5 sin montaje de pruebas | 0 montajes en el contenedor; `volumes: None` en el *override* |
| C6 migraciones | Flyway V1 a V4 (sin cambios desde el bloque 1); `cargar-usuarios` crea los 5 usuarios |
| C7 Spring | `/actuator`, `/actuator/health`, `/actuator/env` y `/error` dan 404; sin banner en el log |

### Versiones

Sin cambios desde el bloque 1: la tabla "Versiones fijas" de arriba sigue vigente. Spring Boot 4.1.3, Flyway 12.4.0, PostgreSQL JDBC 42.7.14, `eclipse-temurin:21.0.13.1_2-jre-noble`, todas sin rangos.

### `JWT_SECRETO`

- El del `infra/.env` del proyecto medía **64 bytes**, según la medición del 2-dic. Hoy no lo leí: la M-11 reserva ese archivo al LEAD y a las pruebas.
- El del `.env` de `devb` mide 54 bytes, dentro del contenedor y sin imprimir el valor.

### Diferencias frente a Python y V22 a V26

| Punto | Estado |
|---|---|
| V18 (Content-Type no JSON) | Se copió el `strict_content_type` de FastAPI 0.165 (bloque 1, contrato v1.2) |
| V22 y V23 (dos 500 de la bitácora) | Se conservan, en Java y en Python. Son deuda para después del corte |
| V24 (HTTP mal formado) | 400 `SOLICITUD_INVALIDA`, como uvicorn |
| V25 (`HTTP/9.9`) | 500 `ERROR_INTERNO`. Tomcat lo rechaza con 505 antes de la app. Aprobada así |
| V26 (`%00` o `%XX` inválido en un parámetro) | 400 `SOLICITUD_INVALIDA`. Aprobada |
| Orden de `Allow` en `/openapi.json` | Java siempre da `GET, HEAD`; Python cambia según el proceso. Queda fuera del contrato |
| Hallazgo 1 (`placa;x`, `rostro;x`) | Corregido en `9cb533d` y medido (escritura 109/109) |

No apareció ninguna diferencia nueva en esta entrega.

### Arnés del TESTER

Esta entrega no lo desactualiza. Lo único que cambia es el healthcheck explícito del *override*, que es el mismo de la imagen, y no hay ningún cambio observable de la API. No leí ni corrí las pruebas del TESTER.

### Pendiente

- **T1 (M-11 punto 3):** `docker stats` en reposo y después de un humo corto por HTTPS. Solo con el aviso del LEAD de que el compose está arriba.

## T1 (M-11 punto 3, M-4): memoria del sistema completo con la API en Java (9-dic)

Turno del LEAD: compose del proyecto `movil-buscador` desde `-java`, con base, fotos y el *override* de Java. `db` está en `datos-bd-java` y el motor tiene la galería de 20. No corrí ningún comando `compose`: solo `docker stats`, `docker inspect`, `docker logs` y HTTPS. Las imágenes son `api` `dfbfd932ceb5` (Java), `motor` `1d2a43c80e6c`, `simuladores` `de44d4c8d434`, `db` `b60e90042aa6`, `auth` `ba8c0c82c574` y `proxy` `cd3ad16e6d8d`.

**Tope de la JVM:** `JAVA_TOOL_OPTIONS=-Xmx512m -XX:+ExitOnOutOfMemoryError`. El log de `api` dice `Picked up JAVA_TOOL_OPTIONS`. Ningún contenedor tiene límite de memoria propio (`HostConfig.Memory = 0`). El límite que muestra `docker stats` (29,78 GiB) es la VM de Docker Desktop, no un tope.

**Humo por HTTPS** (`https://localhost:8443`, pasando por el proxy, con `--cacert` de la CA local y `--ssl-no-revoke`, porque Schannel no puede consultar la revocación de una CA local):
- `agente1`: login 200, motivos 200;
- placa `ABC-123` y `XYZ-999`: 200 `placa_no_registrada` (40 y 29 ms);
- rostro con una foto sintética de la galería (`SIM-P-0001__1.jpg`): 200 `candidato` (168 ms).

En total, 3 logins y 3 consultas, de las que una es de rostro. La clave salió solo de `CLAVE_USUARIOS_PRUEBA`, sin imprimirla, como pide la adenda. No se leyó ninguna otra variable de `infra/.env`. Los tokens no se imprimieron. La foto se copió al scratchpad y se borró al terminar.

**`docker stats --no-stream`:**

| Servicio | Reposo (20:57:23Z) | Después del humo (20:58:00Z) |
|---|---|---|
| `api` (Java) | 288,4 MiB | 294,4 MiB |
| `motor` (20 personas) | 173,4 MiB | 183,8 MiB |
| `db` | 55,0 MiB | 55,7 MiB |
| `simuladores` | 36,6 MiB | 36,6 MiB |
| `proxy` | 17,8 MiB | 19,9 MiB |
| `auth` | 11,8 MiB | 11,7 MiB |
| **Suma** | **583,0 MiB (0,57 GiB)** | **602,1 MiB (0,59 GiB)** |

**Lectura:**
- Con un humo corto, el sistema completo usa unos 0,6 GiB, muy por debajo de los ~3 GB de aviso y de los 4 GB del VPS mínimo.
- La `api` en Java es el servicio más grande, unos 290 MiB, pero no se acerca a su tope: el *heap* puede crecer hasta 512 MiB. A eso se suma la memoria fuera del *heap* (metaspace, hilos, caché de código). Con carga, la `api` puede llegar a unos 0,7 GiB.
- Esto no es la carga. El pico lo mide el TESTER en T3 (carga B2, `informes/TESTER-CARGA.md`).

**Efectos del humo** (solo datos sintéticos): en `datos-bd-java` quedan 2 consultas de placa y 1 de rostro con candidato y revisión pendiente. La captura cifrada se purga sola a las 24 h (1.13). En la bitácora quedan sus eventos y 3 `LOGIN_OK`.

**Para el LEAD (dato, no es de T1):** el `up --build` con el *override* reetiquetó `movil-buscador-api:latest` con la imagen de Java. La imagen de Python anterior (`084ed37db2b0`) ya no existe. Mi `apipy` del entorno aislado usa ese nombre: antes de otra comparación con Python hay que reconstruirla. La restauración desde `-hu05` con `--build` la vuelve a crear.

## M-12: diagnóstico de los 3 rojos de T2 (401 con un token recién emitido)

Se hizo sin cambiar código ni compose. Las consultas a `datos-bd-java` fueron de solo lectura (`docker exec` en `db`, con `SET default_transaction_read_only=on`). La medición del reloj corrió en un contenedor descartable sin red, fuera del compose.

### Causa (vuelta 1)

**El reloj de la VM de Docker Desktop retrocede a saltos, y un token emitido justo antes de un salto queda con `iat` en el "futuro" del pedido siguiente.** `Tokens.ComoPyJwt` rechaza `iat > ahora` sin margen, y responde 401 `NO_AUTENTICADO` antes de llegar a la base.

**No es un apartamiento de Java respecto de Python.** PyJWT 2.15.1 tiene la misma regla y el mismo margen cero (`if iat > (now + leeway)`, con `leeway = 0` y `now = datetime.now(utc).timestamp()`, medido en la imagen `movil-buscador-api:hu05`). La API en Python es igual de vulnerable. Que el gate del 6-dic diera verde contra Python no prueba que esté a salvo: no se puede saber si ese día el reloj saltaba (abajo, "Lo que no pude probar").

### Evidencia

1. **Sesiones de los dos `sid`** (`agente1`, `f0051e15…`):

   | sid | estado | creada_en | ultima_actividad |
   |---|---|---|---|
   | `5231a366…` | activa | 21:01:39.044866 | igual a `creada_en` |
   | `a1c8ee7f…` | activa | 21:05:00.186995 | igual a `creada_en` |

   Si el pedido hubiera llegado a `controlarSesion` con ese `sid`, habría pasado una de tres cosas: actualizar `ultima_actividad`, cerrar la sesión (usuario inactivo) o vencerla con `SESION_VENCIDA`. No pasó ninguna. Nada cerró ni venció esas sesiones, y `agente1` siguió `activo`. En toda la corrida hay solo 4 sesiones no activas: 2 cerradas a las 21:00, de pruebas de usuario inactivo o de logout, y 2 vencidas a las 21:15, de pruebas de vencimiento.
2. **Bitácora:** no hay ningún evento con el `id_traza` `973421a5…`, porque un 401 no se registra. Alrededor de cada rojo se ve `LOGIN_OK` de `agente1`, ningún evento del pedido y, ~1,2 s después, el `LOGIN_OK` de la prueba siguiente.
3. **Qué puede dar ese 401 sin tocar la base.** En Java, `NO_AUTENTICADO` sale solo de cinco lugares (`Acceso.java` líneas 89, 104, 115, 117 y 132). Por el punto 1 se descartan la sesión cerrada (104) y la diferencia de `sub` (132), porque las dos pasan por la sesión. Que la sesión no se vea (89) no es posible: el login confirma la transacción (`TransactionTemplate.execute`) antes de armar la respuesta, y los pedidos van en conexiones distintas en READ COMMITTED. Quedan la falta de `Bearer` (115), que el arnés siempre manda, y **`Tokens.validar` vacío (117)**. Con la misma llave y el mismo token, lo único que no es determinista en `validar` es el reloj.
4. **El reloj retrocede.** Lo medí durante 180 s, con 7478 muestras, en un contenedor `eclipse-temurin` sin red, que usa el mismo kernel y el mismo reloj que `api` y `db`:
   - hubo **12 retrocesos**: dos cada ~28,8 s, de 492 a 648 ms (21:22:15, 21:22:44, 21:23:13, 21:23:41, 21:24:10 y 21:24:39);
   - el desfase frente al anfitrión fue de −411 a +752 ms.
5. **Los rojos caen en fase con los saltos.** Entre los dos `sid` pasan 201,14 s, es decir 6,98 períodos. Con un período de 28,75 s, los dos rojos y los saltos medidos 20 minutos después caen en el mismo punto del ciclo (resto 0,996 y 0,99 a 1,00).
6. **Tasa esperada.** Con dos saltos de ~0,55 s cada 28,8 s y ~0,3 s entre emitir y validar, falla cerca del 1 % de los pares login → pedido. La corrida tuvo 289 `LOGIN_OK`, así que lo esperable es ~3 rojos, y salieron 3. El tercer rojo, `GET /v1/motivos` después de recrear la `api`, no dejó rastro en la base (`motivos` no registra eventos). Es compatible con lo mismo, pero no lo pude comprobar.

### Pistas descartadas

- **Revocación por marca de tiempo (pista del PM):** no existe ni en Java ni en Python. Ninguna de las dos guarda un instante de cierre o vencimiento para rechazar tokens anteriores. La sesión solo tiene `estado`, `creada_en` y `ultima_actividad`, y el token se valida solo con `iat` y `exp` frente al reloj del propio proceso.
- **Precisión de segundos frente a milisegundos:** el `iat` truncado a segundos y el "ahora" con fracción es igual en las dos APIs. Con un reloj que avanza siempre, es seguro: `floor(t) <= t`. Solo falla si el reloj retrocede.
- **Reloj de la API frente al de la base:** no entra. El token se emite y se valida con el reloj de la JVM, y la inactividad usa solo `now()` de la base. Además, todos los contenedores comparten el reloj del kernel de la VM.
- **Visibilidad de la transacción del login, y caché:** no hay caché de sesiones ni de tokens. Solo se cachea el decodificador, que es inmutable.
- **Orden por `xmin` como evidencia de reloj:** lo probé y no sirve. El xid se asigna en la primera escritura y `now()` es el inicio de la transacción, así que el orden no sigue el reloj.

### Arreglo propuesto (SIN aplicar; lo arbitra el LEAD y, si cambia el contrato, el humano)

1. **Margen solo para `iat` y `nbf`**, de unos 5 s, igual en Java y en Python, sin tocar `exp`:
   - En Java, `ComoPyJwt` pasa a usar `iat > ahora + MARGEN`, y lo mismo para `nbf`.
   - En Python, `jwt.decode(..., leeway=...)` también relajaría `exp`. Por eso, para no cambiar el vencimiento, hay que hacerlo con `options={"verify_iat": False}` más un control propio de `iat` con margen, o con un validador equivalente.

   Es un cambio observable mínimo: se aceptaría un token con `iat` hasta 5 s en el futuro. Contradice "sin margen de reloj", la regla copiada de PyJWT, así que toca el contrato y va al humano. Lo propongo en las dos APIs para que el diferencial siga 0 distinto.
2. **Mitigar el entorno, aparte del código:** el reloj a saltos es de Docker Desktop sobre WSL2. En el VPS, con NTP que ajusta gradualmente (chrony), no debería pasar, pero conviene comprobarlo allá.
3. **Sin cambio de código, solo para el arnés (no lo recomiendo):** esperar 1 s después del login. Esconde el problema y la app real lo seguiría viendo.

**Relación con el riesgo de HU-05 NO VERIFICADO ("un cierre de sesión por 401 pisa un login nuevo"):** este mecanismo daría justamente un 401 espurio con un login recién hecho, en la app y en cualquier API, mientras el reloj salte.

### Lo que no pude probar y cómo reproducirlo (lo corre el TESTER)

- Los logs de `api` de la corrida se perdieron, así que no hay una línea que diga "iat en el futuro". `ComoPyJwt` no registra por qué rechaza un token, y Python tampoco.
- No sé si el 6-dic, durante el gate contra Python, el reloj saltaba.
- **Reproducción propuesta:**
  - Un bucle de unos 2000 pares `login → GET /v1/me`, con el mismo arnés, primero contra Java y después contra Python, en la misma sesión de Docker Desktop.
  - En paralelo, el medidor de saltos: `docker run --rm --network none --entrypoint bash eclipse-temurin:21.0.13.1_2-jre-noble`, con un bucle de `date +%s%N` cada 20 ms que avisa si el valor baja.
  - Si la causa es esta, los dos dan 401 a una tasa cercana al 1 %, y cada 401 cae dentro del ~0,6 s siguiente a un salto.
  - Con el reloj estable no debería salir ninguno.

## M-14: log de diagnóstico del motivo del 401 (vuelta 2)

### Qué hay

- **`seguridad/Diagnostico401.java`:** una línea `rechazo_401` en el logger `api.diagnostico`, con nivel DEBUG. Lleva **solo** `motivo` (código fijo) y, cuando sirve, `iat_ms`, `nbf_ms` y `ahora_ms`. El `id_traza` lo agrega el formato JSON desde el MDC, como en todo log de la API. **Sin `sid`** (adenda M-14), y nunca el token, la firma, la clave, un secreto ni datos personales.
- **Códigos fijos:**

  | Origen | Código | Valores |
  |---|---|---|
  | `Acceso.usuarioActual` | `sin_bearer` | — |
  | Nimbus, antes del validador (`Tokens.validar`) | `token_malformado` | — |
  |  | `firma` | — |
  |  | `claims_nimbus` | — |
  | `Tokens.ComoPyJwt` | `claim_faltante` | — |
  |  | `claim_invalido` | — |
  |  | `iat_futuro` | `iat_ms`, `ahora_ms` |
  |  | `nbf_futuro` | `iat_ms`, `nbf_ms`, `ahora_ms` |
  |  | `exp` | `iat_ms`, `ahora_ms` |
  | `Tokens.validar` | `sid_invalido` | — |
  | `Acceso.controlarSesion` | `sesion_no_encontrada` | `iat_ms`, `ahora_ms`, cuando viene de `usuarioActual` |
  |  | `sesion_cerrada` | ídem |
  |  | `sesion_vencida` | ídem |
  |  | `sesion_inactiva` | ídem |
  |  | `usuario_inactivo` | ídem |
  | `Acceso.usuarioActual` | `sub_distinto` | `iat_ms`, `ahora_ms` |

  Son los de la M-14 más cinco que separan casos que la lista juntaba: `token_malformado`, `claims_nimbus`, `claim_invalido`, `sid_invalido` y `sesion_inactiva`. La renovación (`/v1/auth/refresh`) pasa por la misma `controlarSesion` y registra el mismo motivo, sin instantes.
- **APAGADO por defecto:** `<logger name="api.diagnostico" level="OFF"/>` en `logback.xml`. **Se enciende con la variable de entorno `LOGGING_LEVEL_API_DIAGNOSTICO=DEBUG`**, el nivel de logger de Spring Boot. No es una variable propia ni pasa por `Config`. Va en el `environment` de `api` de un *override* sin versionar. Antes del corte se quita, o queda en OFF.
- **Nada cambia en la respuesta HTTP ni en la bitácora:** las condiciones son las mismas, y solo se separó cada `||` en ramas con el mismo resultado. Ningún secreto llega al log.

### Punto 2: ¿el login puede responder antes del commit de la sesión? No.

`AuthControlador.login` llama a `transacciones.execute(...)`. Ahí van el `INSERT` de la `sesion` y el `LOGIN_OK` en la bitácora, y `TransactionTemplate` confirma antes de volver. Recién después se arman la respuesta y el token: `respuestaSesion` → `crearAcceso`. No hay `@Transactional` en controladores, ni respuesta en flujo, ni escritura anticipada. Así que el `iat` siempre es posterior al commit, y el pedido siguiente, en otra conexión con READ COMMITTED, ve la sesión.

### Comprobación (compose aislado `devb`, nunca el del proyecto)

- `mvn test`: verde (5/0/0).
- **Referencia Python:** `movil-buscador-api:latest` hoy es la imagen de Java del turno. Por eso construí `devb-api-py:ref` desde `services/api`, que es igual a `main` `5a03648` porque el diff está vacío. La usé con un *override* del scratchpad. El tag del proyecto no se tocó.
- **Con el log APAGADO**, imagen `c9c83c250740`:
  - rostro 139/139; humo HU-01 Java = Python;
  - rutas 94/96: las 2 distintas son el orden de `Allow` en `/openapi.json` (`HEAD, GET` en Python contra `GET, HEAD` en Java), conocido desde el bloque 3 y fuera del contrato;
  - **escritura 100/109: 9 distintos.** Los 9 `GET /v1/consultas/placa;…` con el token de `agente1` dieron 401 `NO_AUTENTICADO` en Java y 404 en Python. Es justo el síntoma de T2. Hubo 0 líneas `rechazo_401`, lo que confirma que el log quedó apagado.
- **Con el log ENCENDIDO** (*override* propio): escritura 109/109. Después, 125 corridas más de escritura, 25 y luego 100, todas 109/109 y sin ningún 401 inesperado en el log. **No se volvió a reproducir.**
- **Control positivo del log** (`/v1/me`): válido 200, sin registro; sin `Bearer` → `sin_bearer`; `abc.def` → `token_malformado`; firma alterada → `firma`; después de un logout → `sesion_cerrada` con `iat_ms` y `ahora_ms`. Hubo 0 líneas con `eyJ`, el comienzo de un token.

### Lo que dejó la corrida con 9 distintos (evidencia para el arbitraje)

En `devb`, `api` y `apipy` comparten la base. En `escritura.py`, cada API pide su token de `agente1` una sola vez. Lo usa primero en `nueva_revision` y después, al final de cada bloque de variantes, en el `GET`. Corren primero todos los casos de Python y después todos los de Java, en una ráfaga de ~0,3 s.

| Sesión | API | creada_en | ultima_actividad |
|---|---|---|---|
| `54bff515…` | Python | 21:37:10.748773 | **21:37:10.720660**, 28 ms **antes** de crearse |
| `1dd43a53…` | Java | 21:37:10.960250 | 21:37:11.125945, un solo uso: `nueva_revision` |

- **La sesión de Python** tiene una última actividad anterior a su creación. Un pedido posterior a un login solo puede llevar un `now()` menor si **el reloj retrocedió** entre medio.
- **La sesión de Java** no volvió a registrar actividad después de `nueva_revision`. Los 9 GET con ese mismo token no llegaron a la sesión: el 401 salió antes, en `Tokens.validar`, igual que en T2. La sesión siguió `activa`, y no hubo `LOGOUT` ni `SESION_VENCIDA` en la bitácora.
- **Lectura:** el token de Java se emitió justo antes de un salto del reloj hacia atrás. Su `iat` quedó por delante del "ahora" de toda la ráfaga de Java. Los pedidos de Python, en ese mismo lapso, tenían un `iat` del segundo anterior, por eso no fallaron. Es lo que predice la hipótesis de la M-12.
- **Límite de la evidencia:** el log estaba apagado en esa corrida, así que no hay una línea `iat_futuro` que lo confirme. Lo que sostiene la hipótesis es la base (la `ultima_actividad` < `creada_en` de Python) y el patrón de los 9 GET.

**Medidor en paralelo con las 100 corridas** (contenedor sin red, 360 s): 10 retrocesos, ahora de a uno, cada ~29,5 s y de 386 a 512 ms. Varios cruzan un segundo entero, por ejemplo de `…466124` a `…465631` ms. Un token emitido en ese segundo, en los ~0,12 s anteriores al salto y usado justo después, da `iat_futuro`. La ventana es angosta: por eso sale poco y no salió en 125 corridas.

### Para la corrida con logs (TESTER, con el aviso del LEAD)

- **Encender:** `LOGGING_LEVEL_API_DIAGNOSTICO: DEBUG` en el `environment` de `api` (*override* sin versionar).
- **Buscar** `"mensaje":"rechazo_401"` y cruzar por `id_traza` con el 401 inesperado de la prueba. Si el motivo es `iat_futuro`, `iat_ms - ahora_ms` da cuánto quedó el reloj por detrás, y la hora cae junto a un retroceso del medidor.
- **No reconstruí el compose del proyecto.** Los logs de `devb` y las salidas quedaron en mi scratchpad, fuera del repo.

## M-16: V27, margen de 5 s en `iat` y `nbf` (CONTRATO-API-JAVA v1.11, opción A del humano)

### Qué cambió

- **`Tokens.ComoPyJwt`:** constante `MARGEN_S = 5`, que no es configurable. Rechaza `iat > ahora + 5 s` y `nbf > ahora + 5 s`.
- **`exp` sin cambio:** `exp <= ahora` → 401, sin margen.
- Lo demás sigue igual: claims requeridos, tipos de `iss`, `sub` y `jti`, y la firma.
- **Log de diagnóstico de la M-14:** sigue apagado por defecto (`api.diagnostico` en OFF). Registra `iat_futuro` y `nbf_futuro` solo cuando se pasa el margen.
- **Python de `main`:** no se toca. Su riesgo queda para el veredicto del corte (V27).

### Prueba unitaria propia (`seguridad/MargenRelojTest`, no cuenta para el veredicto; la del contrato es N10)

Los tokens van firmados con HS256 y un secreto sintético de la prueba, y pasan por `Tokens.validar` completo: decodificador de Nimbus, firma y `ComoPyJwt`.

| Caso | Resultado |
|---|---|
| `MARGEN_S` | 5 |
| `iat` = ahora | válido |
| `iat` = ahora + 3 s | válido |
| `iat` = ahora + 10 s | rechazado |
| `nbf` = ahora + 3 s | válido |
| `nbf` = ahora + 10 s | rechazado |
| `exp` = ahora − 1 s | rechazado (sin margen) |
| `exp` = ahora | rechazado (`exp <= ahora`) |

### Comprobación (compose aislado `devb`; el del proyecto estaba detenido y no se tocó)

| Prueba | Resultado |
|---|---|
| `mvn test` | 13 pruebas, 0 fallas: las 5 de antes y las 8 de V27 |
| `diferencial/escritura.py` | 109 iguales, 0 distintos |
| `diferencial/rostro.py` | 139 iguales, 0 distintos |
| `diferencial/rutas.sh` | 94 de 96; las 2 distintas son el orden de `Allow` en `/openapi.json`, ya conocido |
| Humo HU-01, Java contra Python | igual |
| Log de diagnóstico con la configuración por defecto | 0 líneas (apagado) |

Imagen Java de `devb`: `01e508bc79e2`. Referencia Python: `devb-api-py:ref`, construida desde `services/api` de `main`. Al terminar, `devb` quedó bajado.

V27 no se ve en los diferenciales. Sin el secreto nadie fabrica un token con `iat` futuro, y los tokens que emite la API no lo tienen, salvo que el reloj retroceda.

## M-18 paso 1: corte en `hu-09-java` (CONTRATO-API-JAVA v1.12 §7.1)

La API en Python queda en la etiqueta local `api-python-referencia` (`eae3be2`).

| Commit | Qué | `mvn test` |
|---|---|---|
| (antes) `eae3be2` | base | 18/0 |
| a) `b39c24b` | Sale el log de diagnóstico: `Diagnostico401`, sus llamadas, el `iat` de `Tokens.Datos` y de `controlarSesion`, y el logger de `logback.xml`. Ningún 401 cambia; el margen de V27 sigue igual | 18/0 |
| b) `c525ef0` | Traslado puro a `services/api/`, comprobado archivo por archivo (mismos blobs). Sale el Python; `tests/` intacto. No pasan `diferencial/` ni `docker-compose.java.yml` | no se corre: el `Dockerfile` aún tiene la ruta vieja |
| c) el de este informe | Rutas del `Dockerfile`, `.dockerignore` (`tests/`, `target/`) y comentarios que citaban archivos que ya no están | 18/0 |

- **§4.4:** `git ls-files services/api ':!services/api/tests' | grep -c '\.py$'` → **0**.
- **Imagen:** construida con `docker build --build-context contratos=contratos/api services/api`, etiqueta `devb-api-corte:m18`. Corre con UID 10001, sin `python`, y `/app` solo tiene `api.jar`. Un comando desconocido muestra el uso y sale con 2.
- Sin variables de entorno nuevas y sin migraciones nuevas. La suite del TESTER no se corrió.

### Arranque en el VPS: `api_app` y sin `MIGRACION_DATABASE_URL`

`migrar` usa `DATABASE_URL`, es decir, entra como `api_app`. Se probó con la imagen del corte en un proyecto aislado (`devb-m18`, sin puertos, volumen y claves propios):

| Caso | Resultado |
|---|---|
| Esquema al día | `migrar` sale con 0, la API arranca y `/openapi.json` da 200. El historial de Flyway no cambia y la clave de `api_app` no se toca |
| Falta una migración (V4 borrada del historial) | `migracion_fallida: FlywayMigrateException`, se deshace, sale con 1 y la API **no sirve** |
| Base sin migrar (`api_app` sin login) | `migracion_fallida`, sale con 1 y la API **no sirve** |

**Consecuencia para el despliegue:** `herramientas … migrar`, con el dueño, va siempre **antes** de levantar `api`.

Límites: en el segundo caso las tablas de V4 ya existían, así que la prueba no distingue si falló por permisos o por tabla repetida. `/v1/salud` dio 503 porque el entorno no tenía simuladores (`bd` en `ok`).

### Para los otros roles

- **TESTER:** con el Python salió `services/api/pyproject.toml`, que tenía `[tool.pytest.ini_options] testpaths = ["tests"]`. Puede cambiar el `rootdir` de pytest y, con él, los identificadores que se comparan con `2060596`.
- **DEV-A:** el `build` de `api` y de `herramientas` necesita el contexto adicional `contratos` (`../contratos/api`).

Quedan en la máquina, detenidos: el proyecto `devb-m18`, su volumen `devb-m18_datos` y la imagen `devb-api-corte:m18`.
