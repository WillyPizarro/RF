# CONTRATO — API-JAVA Reescritura de la API en Java 21 con Spring Boot 4.1.x

**Tipo:** Refactor. La API hace lo mismo que hoy, con el mismo contrato HTTP; cambian el lenguaje, el framework y la herramienta de migraciones.
**Versión:** v1.12
**Estado:** **Aprobado** (humano vía PM, 2026-12-02), con las 7 decisiones propuestas · **v1.12 (2026-12-15): el corte se hace en `hu-09-java`, junto con HU-09: una suite, dos veredictos y un solo PR; `datos-bd-java` queda como base y el log de diagnóstico se quita. Humano vía PM (§7.1)** · **v1.11 (2026-12-09): V27, margen de 5 s en `iat`/`nbf` solo en Java, con `exp` sin cambio, y la prueba N10. Aprobada por el humano vía PM (opción A)** · **v1.10 (2026-12-02): interfaz `VerificadorCredenciales`, aprobada por el humano (P5 de KEYCLOAK.md)** · v1.9 (2026-12-02): precisiones del arnés (conteo 375, búsqueda de la marca que ve los `tmpfs`, suites de motor y simuladores) · **v1.8 (2026-12-02): el arnés se adelanta, aprobado por el humano vía PM (§9)** · v1.7 (2026-12-02): V26 **aprobada por el humano** (`%XX` inválido o `%00` dentro de un parámetro de ruta) · v1.6 (2026-12-02): V25 **aprobada por el humano** (versión de HTTP desconocida) y el orden de `Allow` · v1.5 (2026-12-02): pedido HTTP mal formado (V24) · **v1.4 aprobada (humano vía PM, 2026-12-02): rostro y revisión se portan ya, desde `hu-05` `89c7808` (opción B)** · v1.3 (2026-12-02): dos 500 raros de la bitácora que se conservan · v1.2 (2026-12-02): hallazgos de DEV-B contra Python (V18, orden del 1.9, HEAD de `/openapi.json`) · v1.1 (2026-12-02): precisiones del LEAD que aplican la regla de la §1 (la referencia es Python), sin decisiones nuevas; se informan al humano
**Origen:** encargo PM → LEAD (2026-12-02); PRD PA #37 (`7fa61e1`, adenda `e0cc4f3`); ADR-0021 **Aceptado** (rama `arch-api-java`, `01dba10`), con las decisiones D1 a D4 del humano; evaluación `docs/arch/evaluaciones/PA-37-api-java-reestimacion.md` (`01dba10`), §1, §2, §3, §4.4 y §5
**Rama de trabajo:** **desde la v1.12, `hu-09-java`** (worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09java`; §7.1). Antes: `api-java`, desde `hu-05` `e0cc4f3`. Worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-java`. Sin push ni merge. Cuando `hu-05` se mergee a `main`, el LEAD la rebasa sobre `main` (§9)
**Quién trabaja:** **DEV-B** (segundo DEV, solo Java), **DEV-A** (el DEV de siempre: bloque, HU-09 en la app, VPS) y **el TESTER**. Las rutas de cada uno están en la §10
**Plazo:** el plan con fechas está en `ENCARGO-API-JAVA.md` §Plan. Base: evaluación §4.4. La meta es la entrega del 30-dic; el 2-ene es **solo reserva** (adenda del humano, 2-dic)
**Pasa por UX:** no. Nada visible cambia en la app; si algo cambiara, es un rojo (§1)

---

## Paquete de contexto

| Fuente | Por qué entra |
|---|---|
| ADR-0021 (`01dba10`) | Toda la decisión: Spring Boot 4.1.x, contrato sin cambios, Spring Security con el token propio, Flyway V1 a V4, borrado a las 24 h, regla 7, logs y `no-store`, corte, motor sin cambios |
| Evaluación PA #37, §2 | Qué partes del arnés no sirven con Java (7 puntos) y lo que la suite no cubre (5 puntos) |
| Evaluación PA #37, §4.4 y §5 | Plan con R3 (DEV-A y DEV-B) y cambios en la imagen, el compose y DESPLIEGUE-01 |
| ADR-0003, ADR-0007, ADR-0008, ADR-0012 (reglas de fondo), ADR-0014, ADR-0019 punto 5 | Sesión y rol desde el servidor; contrato *contract-first*; borrado de la captura; SQL explícito y bitácora blindada; ningún error es un negativo; recalibrar solo si cambia el preprocesamiento |
| `contratos/api/openapi.json` (último cambio `96e07e7`) | **La interfaz observable.** 16 operaciones (§2) |
| `services/api/app/` en `e0cc4f3` (Python, 2.817 líneas) | **La referencia ejecutable** del comportamiento que no cambia. Las líneas citadas en este contrato son de ese commit |
| `services/api/tests/` en `e0cc4f3` (375 pruebas recogidas, último cambio `791c15f`; v1.9) | **El criterio de equivalencia** (§4) |
| CONTRATO-HU-01 a HU-08, HU-05 v1.8, HU-06 v1.2 | Los comportamientos que la suite comprueba. **Ninguno cambia de versión** por esta reescritura |
| CONTRATO-DESPLIEGUE-01 v2.1 | Lo que cambia en el VPS va en una versión nueva de ese contrato, después del corte (§8) |

## Alcance

| Entra | No entra (no se toca) |
|---|---|
| La API completa en Java 21 con Spring Boot 4.1.x, en `services/api-java/` hasta el corte y en `services/api/` desde el corte | La app (`apps/movil/`), el motor (`services/motor/`), los simuladores, NGINX, Supabase Auth |
| Las migraciones V1 a V4 en Flyway, traducidas 1 a 1 desde `services/api/alembic/versions/0001` a `0004`. Única diferencia: el `GRANT`/`REVOKE` de `0003` sobre `alembic_version` va sobre `flyway_schema_history` (v1.1, N7) | `contratos/api/openapi.json`, `contratos/motor/`, `contratos/fuentes/` (**sin cambios**; el *endpoint* de HU-09 lo cambia su propio contrato) |
| Los comandos `migrar` y `cargar-usuarios` de la imagen nueva (§3.6) | Los umbrales (0,363 / 0,28, opción A), los modelos, la galería, `version_modelo` y `version_umbral` |
| El *override* de compose para correr la suite contra Java (§5) | Nuevas funciones. El *endpoint* de HU-09 lo construye DEV-B, pero con el contrato de HU-09, no con este |
| La adaptación del arnés del TESTER (§4.2) y sus pruebas nuevas (§4.3) | El VPS (fase B de DESPLIEGUE-01), que hace DEV-A con su contrato |
| El corte (§7) | Keycloak (ADR-0020): solo documentado |

## Interfaz observable

1. **HTTP:** las 16 operaciones de `contratos/api/openapi.json`, más `GET /openapi.json`, por NGINX y por la red `interna` (`http://api:8000`).
2. **La base:** el esquema que dejan las migraciones, los permisos de `api_app` y lo que se escribe en `bitacora`, `consulta`, `candidato`, `revision`, `sesion` y `captura_pendiente`.
3. **El contenedor `api`:** variables de entorno, comandos, logs (stdout), sistema de archivos (que no quede ninguna captura) y lo que hay instalado en la imagen.
4. **Lo que recibe el motor:** los bytes de la captura.

## Comportamiento

### 1. Lo que no cambia (refactor)

Regla general: **todo lo que hoy se observa por las cuatro interfaces de arriba se conserva**, incluso lo que parece raro. Si el TESTER encuentra una diferencia entre Python y Java que este contrato no menciona, **la referencia es Python en `e0cc4f3`** (o el commit con veredicto de HU-05/06, §9), y el caso se agrega a este contrato en una versión nueva.

| # | Qué | Se conserva | Origen |
|---|---|---|---|
| 1.1 | Rutas, métodos, cuerpos, códigos de estado y códigos de error de las 16 operaciones | Idénticos | ADR-0021 punto 2; `openapi.json` |
| 1.2 | `GET /openapi.json` | Devuelve **el archivo publicado `contratos/api/openapi.json` tal cual** (byte a byte en su contenido JSON). Sin springdoc en la API en marcha | ADR-0021 punto 2; `test_contrato_openapi.py` |
| 1.3 | Formato de error | `{"codigo", "mensaje", "id_traza"}` (más `bloqueado_hasta` en el 423). Mismos códigos y mensajes | `errores.py:16-32`, `:37-55` |
| 1.4 | Errores genéricos por estado | 404 `NO_ENCONTRADO`; 405 `METODO_NO_PERMITIDO` **con la cabecera `Allow`** (cuentan los métodos, **no su orden**, que en Python cambia de un proceso a otro; v1.6); 422 `SOLICITUD_INVALIDA`; 500 `ERROR_INTERNO`. **Cualquier otro estado que genere el framework se responde como 500 `ERROR_INTERNO`** (se conserva aunque sea raro) | `errores.py:27-32`, `:57-62`, `:75-80` |
| 1.5 | 401 | Lleva `WWW-Authenticate: Bearer` | `errores.py:69-73` |
| 1.6 | Excepción no controlada | 500 `ERROR_INTERNO` con el formato de error, nunca HTML ni la traza de la pila; una línea de log `error_no_controlado` sin datos | `traza.py` (bloque `except Exception`) |
| 1.7 | Cabeceras | **Toda** respuesta (2xx, 4xx, 5xx, las de seguridad, la imagen de la revisión, `/openapi.json`) lleva `X-Id-Traza` (UUID) y `Cache-Control: no-store`, y una sola vez | `traza.py`; CONTRATO-HU-04 v4 |
| 1.8 | Logs | Una línea JSON por pedido (`solicitud`, con `metodo`, `ruta`, `estado`, `duracion_ms`, `id_traza`). Sin cuerpos, sin `Authorization`, sin claves, tokens, URL de la base ni `CAPTURA_LLAVE`. Sin registro de acceso de Tomcat. Al arrancar no se imprime la configuración | `traza.py`; `test_logs.py`; ADR-0021 punto 7 |
| 1.9 | Orden de los controles | Primero sesión y rol (401/403), después la validación de los campos (422). Un pedido sin token con campos inválidos da **401**. **Excepciones de Python que se conservan (v1.2):** con `Content-Type` JSON, un cuerpo que no es JSON válido da 422 **antes** de mirar la sesión; un cuerpo con bytes que no se pueden decodificar da 500 `ERROR_INTERNO` antes de la sesión | FastAPI resuelve `requiere_rol` antes del cuerpo; TESTER lo confirma (§1.11) |
| 1.10 | Sesión (HU-01, HU-02) | Login contra Supabase Auth con `password` y cierre inmediato de esa sesión; token propio HS256 con `JWT_SECRETO`, emisor `movil-buscador-api`, sin el rol; renovación aleatoria guardada como sha256; inactividad, bloqueo, `SESION_VENCIDA` registrada una vez, rol desde `usuario_perfil` | ADR-0003; ADR-0021 punto 3; `sesion.py`, `auth.py` |
| 1.11 | Reglas de validación | La **tabla de la §3.1**. Es la parte de mayor riesgo | ADR-0021, consecuencias; evaluación §2.3 |
| 1.12 | Captura (HU-05) | La tabla de la §3.2 y el formato de cifrado de la §3.3 | `rostro.py`, `captura.py` |
| 1.13 | Purga a las 24 h | Cada `CAPTURA_PURGA_CADA_S`, en una transacción: revisiones pendientes vencidas (`FOR UPDATE SKIP LOCKED`, de a 100) → borra la captura, revisión y consulta a `vencida`, `CAPTURA_ELIMINADA` y `REVISION_VENCIDA`; además borra capturas vencidas huérfanas. Si falla: log `purga_fallida` sin datos y reintento en el ciclo siguiente | `captura.py:54-110`; ADR-0008 |
| 1.14 | Regla 7 | Ningún error del motor, de una fuente, de Auth o de la base se convierte en "Sin coincidencia" ni en "sin requisitoria". La respuesta del motor y la de las fuentes se validan de forma estricta (§3.4); lo que no calza es error controlado | ADR-0014; `cliente_motor.py:28-29`; `fuente_placas.py:30-31` |
| 1.15 | Sin registro no hay resultado | Si no se puede escribir la bitácora, la operación responde 503 `SERVICIO_NO_DISPONIBLE` y no devuelve resultado | `placas.py` (`consulta_no_registrada`); ADR-0005 §2 |
| 1.16 | Variables de entorno | Mismos nombres, mismos valores por defecto y mismo formato (los 26 campos de `config.py`, más `MIGRACION_DATABASE_URL`, `API_APP_CLAVE`, `CLAVE_USUARIOS_PRUEBA` y `AUTH_ADMIN_CLAVE`, que lee la carga de usuarios en `supabase_auth.py:102` y que en el VPS solo recibe la carga (v1.1)). `DATABASE_URL` y `MIGRACION_DATABASE_URL` siguen siendo `postgresql://…` | `config.py`; ADR-0021 punto 4 |
| 1.17 | `GET /v1/salud` | Misma forma; `version` en semver. **Decisión propuesta 6:** la versión de la imagen Java es `0.2.0` | `salud.py`; `test_salud.py` |
| 1.18 | La palabra prohibida | No aparece en ninguna respuesta, log, código ni mensaje de la API (regla de negocio 1) | AGENTS.md regla 1 |

### 2. Operaciones

Las 16 de `openapi.json`: `GET /v1/salud`, `POST /v1/auth/login`, `POST /v1/auth/refresh`, `POST /v1/auth/logout`, `GET /v1/me`, `GET /v1/motivos`, `POST /v1/consultas/placa`, `POST /v1/consultas/rostro`, `GET /v1/revisiones`, `GET /v1/revisiones/{id}`, `GET /v1/revisiones/{id}/captura`, `GET /v1/revisiones/{id}/referencia/{orden}`, `POST /v1/revisiones/{id}/decision`, `GET /v1/consultas`, `GET /v1/consultas/{id}`, `GET /v1/bitacora`. No se agrega ni se quita ninguna (salvo HU-09, con su propio contrato).

### 3. Detalles que la suite no fija por completo

#### 3.1 Reglas de validación (Pydantic → Java)

Valores de Python en `e0cc4f3`. **El TESTER fotografía cada fila contra Python antes de la reescritura** (§4.3). Si una fila no coincide con lo que hace Python, se corrige el contrato, no el código Python.

| # | Dónde | Regla de hoy | Respuesta | Origen |
|---|---|---|---|---|
| V1 | Cualquier cuerpo JSON que no es JSON válido (o con basura al final) | Se rechaza | 422 `SOLICITUD_INVALIDA` | FastAPI; `errores.py:82-83` |
| V2 | `login`: `usuario`, `clave` | Tipo texto **estricto** (un número o un booleano no se convierte), largo ≥ 1 y al menos un carácter que no sea espacio | 422 `SOLICITUD_INVALIDA` | `auth.py:29-35` |
| V3 | `refresh`: `token_renovacion` | Igual que V2 | 422 `SOLICITUD_INVALIDA` | `auth.py:42-43` |
| V4 | `consultas/placa`: `placa` | Texto estricto y obligatorio; `motivo_codigo` y `motivo_texto` texto estricto u omitidos | 422 `SOLICITUD_INVALIDA` | `placas.py:57-62` |
| V5 | `consultas/placa`: orden | Motivo primero (`MOTIVO_REQUERIDO`), formato después (`PLACA_FORMATO_INVALIDO`, con la descripción configurada en el mensaje). La placa se compara después de `strip()` y mayúsculas, con `fullmatch` | 422 con su código | `placas.py:117-145`, `:167-168` |
| V6 | Motivo `otro` | `motivo_texto` con `strip()` de 10 caracteres o más | 422 `MOTIVO_REQUERIDO` ("Describa el motivo (mínimo 10 caracteres)") | `placas.py:129-134` |
| V7 | Campos de más en un cuerpo JSON | **Se ignoran** (no se rechazan) | Como si no estuvieran | Pydantic por defecto (`extra="ignore"`) |
| V8 | Claves repetidas en un cuerpo JSON | **Gana la última** | Como si solo estuviera la última | `json` de Python; el TESTER lo confirma |
| V9 | `decision`: cuerpo que no es JSON o no es un objeto | Se trata como `{}` | 422 **`DECISION_REQUERIDA`** (no `SOLICITUD_INVALIDA`; se conserva aunque sea raro) | `revisiones.py:366-371` |
| V10 | `decision`: `decision` | Una de `confirmar`, `descartar`, `no_concluyente` | 422 `DECISION_REQUERIDA` | `revisiones.py:39`, `:373-374` |
| V11 | `decision`: `motivo` | Texto; si no es texto cuenta como vacío; `strip()` de 10 o más | 422 `MOTIVO_REQUERIDO` | `revisiones.py:40`, `:375-377` |
| V12 | `bitacora`: `limite` | Entero de 1 a 100; 50 por defecto | 422 `SOLICITUD_INVALIDA` | `consulta_bitacora.py:36-37`, `:127` |
| V13 | `bitacora`: `desde`, `hasta` | Fecha y hora que acepte Pydantic (ISO 8601; **el TESTER fotografía si acepta números como segundos epoch**) | 422 si no se puede leer | `consulta_bitacora.py:123-124` |
| V14 | `bitacora`: `tipo` | Uno de los tipos de evento del contrato | 422 | `consulta_bitacora.py:125` |
| V15 | Parámetro `{id}` que no es UUID | 404 con el código propio del recurso (`REVISION_NO_ENCONTRADA`, `CONSULTA_NO_ENCONTRADA`). **Se aceptan las mismas formas de UUID que acepta `uuid.UUID` de Python** (sin guiones, con llaves, `urn:uuid:`, mayúsculas), con el mismo resultado (v1.1) | La de Python | `revisiones.py`, `consultas.py`; ESTADO DEV-B 2-dic (g) |
| V16 | `HEAD` y `OPTIONS` sobre rutas que solo tienen `GET` | 405 `METODO_NO_PERMITIDO` con `Allow` (no 200). **Excepción:** `HEAD /openapi.json` da 200, como en Python (v1.2) | La de Python | Starlette; ESTADO DEV-B 2-dic (a) (v1.1) |
| V17 | Ruta con barra final (por ejemplo `/v1/salud/`) | La de Python (Starlette redirige con 307 a la ruta sin barra); el TESTER fotografía el código, la cabecera `Location` y si lleva `X-Id-Traza` y `no-store` | La de Python | Starlette; (b) (v1.1) |
| V18 | `login`, `refresh` y `placa` con `Content-Type` que no es JSON (o sin `Content-Type`) | La de Python: 422 `SOLICITUD_INVALIDA`, **después** de mirar la sesión. El cuerpo **no** se lee como JSON (FastAPI 0.165, `strict_content_type`; v1.2 corrige la v1.1). **Nunca 415 ni 500** | La de Python | FastAPI; (c) (v1.1) |
| V19 | Parámetro de *query* repetido | **Gana el último** (no se juntan con coma) | La de Python | FastAPI; (d) (v1.1) |
| V20 | Rutas que existen en Python sin estar en `openapi.json` (por ejemplo `/v1/bitacora/{x}`) | Las mismas respuestas que Python (`GET` 404 `NO_ENCONTRADO` sin pedir sesión; otros métodos 405 con `Allow: GET`) | La de Python | (e) (v1.1) |
| V22 | `bitacora`: `desde` o `hasta` con zona horaria que, al pasar a UTC, cae fuera de los años 1 a 9999 (por ejemplo `0001-01-01T00:00:00+05:00`) | **500 `ERROR_INTERNO`** con el formato de error, como en Python (excepción no atrapada). **Se conserva aunque sea raro**: corregirlo a 422 es un cambio de comportamiento y queda como deuda para después del corte (v1.3) | La de Python | ESTADO DEV-B bloque 2, `92f6b50` |
| V23 | `bitacora`: `cursor` con fecha válida e `id` que no es texto ni `null` | **500 `ERROR_INTERNO`**, como en Python. Se conserva; misma deuda (v1.3) | La de Python | ESTADO DEV-B bloque 2 |
| V24 | Pedido HTTP mal formado, que el servidor rechaza antes de la app (línea de pedido o cabeceras que no son HTTP válido) | Python: 400 en texto plano (uvicorn). Java: **el mismo estado 400**, con el cuerpo en el **formato de error del contrato** (`SOLICITUD_INVALIDA`), `X-Id-Traza` y `no-store`. Nunca HTML ni traza de la pila. **La única diferencia admitida es el cuerpo**, porque el ADR-0021 punto 6 (aceptado) exige el formato del contrato en lo que Tomcat rechaza. Si Tomcat no permite el 400, se escala (v1.5) | La de Python en el estado; ADR-0021 punto 6 en el cuerpo | ESTADO DEV-B bloque 3, `721285c` |
| V25 | Versión de HTTP desconocida en la línea de pedido (por ejemplo `GET /v1/salud HTTP/9.9`) | Python (uvicorn) la sirve como si fuera HTTP/1.1. Tomcat la corta con 505 antes de la app. **Aprobada (humano vía PM, 2-dic):** se admite la diferencia y Java responde 500 `ERROR_INTERNO` con el formato del contrato (§1.4), nunca HTML. **Por qué:** por el camino real no se puede dar, porque NGINX siempre le habla a la API en HTTP/1.1 (`infra/nginx/templates/default.conf.template:73`), y la app no manda otra versión | Diferencia admitida (humano, 2-dic) | ESTADO DEV-B `ce4faf0` (v1.6) |
| V26 | `%00` o `%XX` inválido dentro del parámetro de una ruta (por ejemplo `/v1/revisiones/%ZZ/captura`) | Python enruta y responde según la sesión (401 sin token). Tomcat lo rechaza antes de la app y no deja recibirlo. **Aprobada (humano vía PM, 2-dic):** se admite la diferencia y Java responde el 400 `SOLICITUD_INVALIDA` de V24, en el formato del contrato. **Por qué:** no llega a ningún *handler*, es más estricto que Python (rechaza más, no menos) y Tomcat no permite otra cosa | Diferencia admitida (humano, 2-dic) | ESTADO DEV-B `b09eed3` (v1.7) |
| V27 | Token de acceso con `iat` o `nbf` hasta 5 s en el futuro respecto del reloj de la API | Python (PyJWT 2.15.1, `leeway = 0`) responde 401 `NO_AUTENTICADO` en cuanto `iat > ahora`. Si el reloj retrocede (por ejemplo, la VM de Docker Desktop salta de 0,1 a 0,65 s atrás cada ~29 s), un token recién emitido puede rechazarse. **Aprobada (humano vía PM, 9-dic, opción A):** Java admite un **margen de 5 s solo en `iat` y `nbf`**. Rechaza con 401 `iat > ahora + 5 s` y `nbf > ahora + 5 s`. **`exp` sin cambio**: sin margen, 401 si `exp <= ahora`. Python de `main` no se toca; su riesgo queda anotado para el veredicto del corte. **Por qué:** sin el secreto nadie puede fabricar un token con `iat` futuro, así que desde afuera la diferencia solo se ve cuando el reloj retrocede | Diferencia admitida (humano, 9-dic) | ENCARGO M-12 a M-15; DEV-B `e963ad8`/`4e3541b`; TESTER `1defda0` (v1.11) |
| V21 | JSON con `NaN`, `Infinity` o `-Infinity` | La de Python (el `json` de Python los acepta); el TESTER fotografía qué responde cada operación | La de Python | (f) (v1.1) |

#### 3.2 `POST /v1/consultas/rostro` (multipart propio, en memoria)

| # | Caso | Respuesta | Origen |
|---|---|---|---|
| R1 | `Content-Length` mayor que 4 × `CAPTURA_MAX_BYTES`, o cuerpo leído que lo supera | 413 `CAPTURA_DEMASIADO_GRANDE`, sin leer el resto | `rostro.py:45`, `:126-136`, `:182` |
| R2 | `Content-Type` que no es `multipart/form-data` o sin `boundary` | Se trata como sin partes → falla primero el motivo | `rostro.py:90-96`, `:185` |
| R3 | Orden | Motivo (V5/V6) → captura vacía o ausente (422 `SOLICITUD_INVALIDA`) → captura de más de `CAPTURA_MAX_BYTES` (413) → no empieza con `FF D8 FF` (422 `SOLICITUD_INVALIDA`) → motor | `rostro.py:182-196` |
| R4 | Parte repetida con el mismo nombre | **Gana la primera** | `rostro.py:110` (`setdefault`) |
| R5 | Nombre de archivo y tipo declarado de la parte | No se miran: se mira el contenido | `rostro.py` (`startswith(b"ÿØÿ")`) |
| R6 | Nada a disco | La captura **nunca** se escribe en disco, tampoco como temporal de *multipart* | ADR-0008; ADR-0021 punto 5; `test_no_candidato_no_deja_nada` |
| R7 | Bytes al motor | El motor recibe **exactamente** los bytes de la parte `captura`, sin decodificar, recodificar, reescalar ni quitar metadatos | ADR-0021 punto 5; ADR-0019 punto 5 |

#### 3.3 Formato del cifrado de la captura (compatibilidad Python ↔ Java)

- AES-256-GCM. Llave: `CAPTURA_LLAVE`, base64 estándar con validación estricta, **32 bytes** al decodificar; si falta o no cumple, no se guarda la captura del candidato y la API responde 503 (como hoy).
- *Nonce* de 12 bytes aleatorios, en la columna `nonce`.
- `imagen_cifrada` = texto cifrado seguido de la etiqueta de 16 bytes (el formato de `cryptography` `AESGCM.encrypt`, el mismo que da `Cipher` `AES/GCM/NoPadding` con etiqueta de 128 bits).
- Dato asociado (AAD): el `consulta_id` como texto UTF-8, en la forma canónica del UUID en minúsculas con guiones.
- **Compatibilidad exigida:** una fila escrita por la API en Python se lee con la API en Java (`GET /v1/revisiones/{id}/captura` devuelve los mismos bytes), y al revés.

Origen: `captura.py:33-50`; ADR-0021 punto 5.

#### 3.4 Validación de las respuestas del motor y de las fuentes

- **Motor:** estricta, sin conversión de tipos y **rechazando campos de más** (`extra="forbid"`): `score` y `score_max` entre −1 y 1, a lo sumo 3 candidatos. Lo que no calza con `contratos/motor/` es error controlado (502/503 según el contrato de HU-05), nunca una banda. Origen: `cliente_motor.py:28-64`.
- **Fuente de placas:** estricta sin conversión de tipos; **los campos de más se ignoran** (no tiene `extra="forbid"`; se conserva). Timeout `FUENTE_TIMEOUT_S` y un reintento solo en lecturas. Origen: `fuente_placas.py:30-105`.
- Motor: timeout `MOTOR_TIMEOUT_S`, **sin reintento**. Origen: `config.py` (decisión 5 de HU-05).

#### 3.5 Lo que cambia por dentro y se ve desde afuera

| # | Qué | Antes (Python) | Después (Java) | Origen |
|---|---|---|---|---|
| C1 | Imagen de `api` | `python:3.12-slim` | Temurin 21 JRE con versión fijada (sin `latest`), usuario sin privilegios UID 10001, **sin `python` instalado**, sin código fuente ni pruebas | ADR-0021; evaluación §5.1 |
| C2 | *Healthcheck* | `python -c urllib…` | Sin `python`, con `start_period` suficiente para la JVM | evaluación §5.1 |
| C3 | Memoria | — | Tope de la JVM de unos 512 MB por `JAVA_TOOL_OPTIONS` | ADR-0021, consecuencias |
| C4 | Directorio temporal | — | En `tmpfs` | ADR-0021 punto 5 |
| C5 | Montaje `../services/api/tests:/app/tests:ro` en `api` | Sí | **No** (en el *override* de Java y, desde el corte, en el compose base) | evaluación §2.1 punto 7 |
| C6 | Migraciones | Alembic, tabla `alembic_version` | Flyway, tabla `flyway_schema_history` | ADR-0021 punto 4 (D2) |
| C7 | Spring | — | Sin Actuator expuesto, sin banner, sin página de error por defecto, `include-stacktrace` e `include-message` en `never` | ADR-0021 puntos 3 y 7 |

#### 3.6 Comandos de la imagen (DECISIÓN PROPUESTA 2)

| Hoy | Java | Qué hace (sin cambios) |
|---|---|---|
| `python -m app.migrar` (al arrancar) | `migrar` | Flyway V1 a V4 como el dueño (`MIGRACION_DATABASE_URL`, o `DATABASE_URL` si falta), y después la clave de `api_app` como parámetro, sin que aparezca en una sentencia ni en un log. Imprime `api_app: clave fijada` si hay `API_APP_CLAVE` |
| `python -m app.cargar_usuarios` | `cargar-usuarios` | Carga idempotente de los usuarios de prueba, sin imprimir la clave |
| `alembic upgrade head` (prueba de HU-07) | `migrar` | — |

Uso: `docker compose … run --rm api migrar` y `docker compose … run --rm api cargar-usuarios`. Sin argumento, la imagen migra y después sirve (como hoy). Lo mismo con `herramientas` en el VPS.

## 4. Criterio de equivalencia

### 4.1 La suite es el criterio

Java es equivalente cuando **la misma suite, en el mismo commit de pruebas**, da el mismo resultado contra Python y contra Java:

```text
# desde el anfitrión, con el venv de pruebas (C:\Willy\Trabajo\MININTER\venv-pruebas), en segundo plano (~10 min)
pytest services/api/tests --integracion              # contra la API en Python (compose base)
pytest services/api/tests --integracion --api-java   # contra la API en Java (compose base + override, §5)
```

Lo mismo para `services/motor/tests` y `services/simuladores/tests`, que no deben cambiar de resultado.

### 4.2 Primero el arnés, probado contra Python

El TESTER adapta el arnés antes de que cuente ningún rojo de Java (evaluación §2.1, puntos 1 a 7):

- Nada del arnés corre `python` dentro del contenedor `api`: los pedidos desde la red interna salen de un contenedor de pruebas propio en la red `interna`; el entorno se lee con `docker inspect`. **La búsqueda de la marca del JPEG tiene que ver todo lo que ve un proceso de `api`, incluidos los `tmpfs` y los volúmenes** (N2: `/tmp` y el directorio de *multipart*). Por eso se hace desde un contenedor auxiliar de pruebas que comparte el espacio de procesos de `api` (`--pid=container:<api>`, con `CAP_SYS_PTRACE` solo en ese auxiliar) y recorre `/proc/<pid de api>/root`, con las mismas exclusiones de hoy. `docker export` y `docker cp` no alcanzan: no ven los `tmpfs` (v1.9). El mismo mecanismo corre contra Python y contra Java.
- Lo mismo vale para `services/motor/tests/` y `services/simuladores/tests/` (§4.1): sus `conftest` dejan de correr `python` en `api` y aceptan `--api-java` (v1.9).
- Las pruebas de HU-01 (`cargar_usuarios`) y HU-07 (`alembic upgrade head`) usan los comandos de la §3.6 cuando corren contra Java, y los de hoy contra Python.
- La opción `--api-java` agrega el *override* de la §5. Sin la opción, el arnés corre contra Python como hoy.
- **Ninguna aserción se quita ni se afloja.** El veredicto lo comprueba con `git diff` de las pruebas.
- **Gate:** el arnés adaptado da contra Python el mismo resultado que el arnés de hoy (las mismas pruebas recogidas, 375 en `services/api/tests/` más las de motor y simuladores, con los mismos verdes y las mismas omitidas; v1.9). El TESTER lo informa con el commit del arnés. Hasta ese gate, un rojo de Java no se arbitra.

### 4.3 Pruebas nuevas (riesgos propios de Java)

El TESTER las escribe y **las corre primero contra Python**: lo que Python hace es lo esperado.

| # | Qué comprueba | Origen |
|---|---|---|
| N1 | Cada fila V1 a V26 y R1 a R5 (V27 la cubre N10) (la fotografía de §3.1 y §3.2) | ADR-0021, consecuencias |
| N2 | Después de una consulta de rostro sin candidato y con candidato, ningún archivo del contenedor `api` (incluidos `/tmp` y el directorio de *multipart*) tiene la marca del JPEG | R6 |
| N3 | El motor recibe los mismos bytes que se mandaron (el `motor-doble` devuelve o registra el sha256 de lo que recibe) | R7 |
| N4 | 401 y 403 de seguridad con el formato de error, `WWW-Authenticate`, `X-Id-Traza` y `no-store`; ninguna respuesta con HTML ni traza de la pila (URL mal codificada, cabecera inválida, `/error`) | §1.4 a 1.7 |
| N5 | Nada de Actuator expuesto (`/actuator`, `/actuator/health` → 404 con el formato de error) | C7 |
| N6 | Captura cifrada por Python se lee con Java y al revés (§3.3) | §3.3 |
| N7 | El esquema que deja Flyway es igual al que deja Alembic: `pg_dump --schema-only` de las dos bases, normalizado, difiere **solo** en `alembic_version` / `flyway_schema_history`, **incluido su `GRANT SELECT … TO api_app`** (la V3 de Flyway lo da sobre `flyway_schema_history`, porque `alembic_version` no existe; v1.1). Mismos `GRANT`/`REVOKE`, trigger y roles | ADR-0021 punto 4 |
| N8 | La imagen de `api` no tiene `python` ni `python3` | C1 |
| N9 | Purga concurrente con una decisión en curso: la revisión termina `decidida` o `vencida`, nunca las dos ni ninguna, y la bitácora es coherente | evaluación §2.3 punto 5 |
| N10 | **Solo con `--api-java`** (contra Python se omite, porque es la diferencia V27). Con tokens firmados por la prueba con el secreto que ya lee el arnés, sin imprimirlo, y una sesión válida: `iat` = ahora + 3 s → 200; `iat` = ahora + 10 s → 401 `NO_AUTENTICADO`; `nbf` = ahora + 3 s → 200; `nbf` = ahora + 10 s → 401; `exp` = ahora − 1 s → 401 (sin margen) | V27 (v1.11) |

### 4.4 Mejora medible (lo que el refactor tiene que lograr)

| Qué se mide | Hoy | Esperado | Cómo se comprueba |
|---|---|---|---|
| Lenguaje de la API | Python | Ningún `.py` en `services/api/` fuera de `tests/` después del corte | `git ls-files services/api ':!services/api/tests' \| grep -c '\.py$'` → 0 |
| Suite contra Java | — | El mismo resultado que contra Python en el mismo commit de pruebas (375 + nuevas, más motor y simuladores) | §4.1 |
| Esquema | Alembic | Igual al de Alembic | N7 |
| Desempeño (B2) | Python `934124b`: p95 placa 71 ms, rostro 140 ms, login 190 ms; 1.093 pedidos 200 | **Se informa** con el mismo guion. **Decisión propuesta 5:** si algún p95 pasa del doble del de Python, o la memoria de `api` pasa de 768 MB, se escala | `pruebas/carga/`, `docker stats` |
| Umbrales | 0,363 / 0,28 | Sin cambios, sin recalibrar (si R7 se cumple) | ADR-0021 punto 9 |

## 5. Cómo se corre Java antes del corte

- **Hasta el corte, el compose base construye `api` desde `services/api/` (Python)**, como hoy (ADR-0021 punto 8).
- DEV-B crea **`services/api-java/docker-compose.java.yml`**, un *override* que solo cambia el servicio `api` (`build:` a `services/api-java/`, sin el montaje de las pruebas, `tmpfs`, `JAVA_TOOL_OPTIONS`, *healthcheck*). Se usa así: `docker compose -f infra/docker-compose.yml -f services/api-java/docker-compose.java.yml …` (DECISIÓN PROPUESTA 3).
- **El compose del proyecto es uno solo y lo usa uno a la vez** (DECISIÓN PROPUESTA 4). El turno lo da el LEAD en una M-n del encargo. Mientras DEV-A, el TESTER o el humano usan el compose (preparación del 3-dic y sesión del bloque del 4-dic, suite de HU-05/06, sesiones en el S23), **DEV-B no lo levanta, no lo recrea y no toca sus volúmenes ni sus puertos**. Para probar por su cuenta usa contenedores propios con otro nombre de proyecto, sin puertos publicados que choquen y con sus propios volúmenes.
- **El volumen `datos-bd` del proyecto no lo migra Flyway antes del corte:** la base de Python guarda la evidencia del bloque (H10/K2, ventanas de carga). Java corre con su propia base hasta el corte (cómo, lo decide DEV-B dentro del *override*).

## 6. Cómo se reparten DEV-A y DEV-B

| | DEV-A | DEV-B |
|---|---|---|
| Qué | Bloque HU-05/06 en Python (preparación el 3-dic, sesión el 4-dic) y sus arreglos; HU-09 en la app; VPS (fase B de DESPLIEGUE-01); en el corte, `infra/`, `scripts/` y `docs/despliegue/` | La API en Java en `services/api-java/`; el *endpoint* de HU-09 en Java (con el contrato de HU-09); en el corte, el paso de `services/api-java/` a `services/api/` |
| Rutas | Las del DEV en `AGENTS.md`, **salvo** `services/api-java/` | Solo `services/api-java/` e `informes/DEV-B-*.md` (y, en la ventana de corte, `services/api/` salvo `tests/`) |
| `services/api/` (Python) | **Congelado** desde el veredicto de HU-05/06: solo cambios que pida una M-n del LEAD | No la toca antes del corte; la lee como referencia |
| Arreglos de Python después del veredicto | Los hace DEV-A con M-n del LEAD | **Los porta a Java**: el LEAD los lista en una M-n con el commit de Python |
| Commits | `[DEV]` (o `[DEV-A]`) | `[DEV-B]` |
| Compose | El base (`infra/`) | Solo su *override* (§5) |

**Rostro y revisión (HU-05, HU-06) se portan ya (v1.4, opción B del humano, 2-dic)**, desde la base **`hu-05` `89c7808`**. En esa base, `services/api/` (sin `tests/`) es idéntico a `e0cc4f3`, la base de `api-java` (`git diff --name-only e0cc4f3 89c7808 -- services/api ':!services/api/tests'` → vacío), así que la referencia en Python es la copia de esta rama. **Después del veredicto de HU-05/06**, el LEAD lista en una M-n el diff de `services/api/` (sin `tests/`) entre `89c7808` y el commit con veredicto, y DEV-B lo porta. Si el diff está vacío, no hay nada que portar.

## 7. El corte

1. **Condición:** DEV-B entregó (`ENTREGA DEV-B`) con la suite en verde contra Java con el *override*, y el TESTER confirmó el gate del arnés (§4.2).
2. **Etiqueta:** el LEAD pone `api-python-referencia` en el último commit con la API en Python (local; se sube solo con el OK del humano).
3. **Ventana de corte** (una M-n del LEAD; DEV-A y DEV-B no tocan los archivos del otro durante la ventana):
   - DEV-B: el código Java pasa de `services/api-java/` a `services/api/` (salvo `tests/`, que no se toca). El Python de `services/api/` y `services/api-java/` se borran. El *override* desaparece.
   - DEV-A: el compose base (`api` y `herramientas`, sin el montaje de las pruebas, con lo de C1 a C5), los comandos de `herramientas`, `scripts/desplegar.ps1` (líneas 68 a 77) y `docs/despliegue/MANUAL-DESPLIEGUE.md` (líneas 179 a 181). El servicio sigue llamándose `api`, en el puerto 8000, con las mismas redes y variables.
   - El LEAD saca de `AGENTS.md` la fila temporal de DEV-B.
4. **Una sola suite completa**, con la orden expresa del LEAD, sobre el commit de corte (ya sin `--api-java`), más la carga B2 con Java → veredicto → PR. El corte vive en la rama `api-java`: **`main` sigue con Python hasta que el humano mergee el PR**, así que Python es la referencia hasta el veredicto (ADR-0021 punto 8).
5. **La ruta final es `services/api/`** (por defecto del ADR-0021 punto 8; no se conserva `services/api-java/`).
6. Después del merge: DEV-A vuelve a desplegar en el VPS solo `api` y `herramientas`, sin tocar el motor ni la galería (K3 sigue valiendo). **La demo al MININTER va con la API en Java, después del veredicto de Java y del VPS** (adenda del humano, 2-dic).

### 7.1 v1.12 (2026-12-15): corte conjunto con HU-09 (humano vía PM)

**Reemplaza** lo que se oponga en §5, §7 y §9.

1. **Dónde:** el corte se hace en **`hu-09-java`**, que contiene `api-java` `1e30504` completa y HU-09. `api-java` queda **intacta** en `1e30504`: es la vuelta atrás si hubiera que separar las dos unidades.
2. **Cómo se juzga:** **una** suite completa sobre el commit de corte, **dos** veredictos (`VEREDICTO-API-JAVA.md` y la adenda de `VEREDICTO-HU-09.md`) y **un solo PR**. HU-09 se juzga con su propio contrato, no con este.
3. **Etiqueta:** `api-python-referencia`, local, en el último commit de `hu-09-java` antes de que se mueva o se borre algo.
4. **El corte no cambia comportamiento.** Traslada la carpeta, quita el log de diagnóstico y ajusta compose, scripts, documentación y arnés. El traslado va en un commit propio, sin editar el código Java en él.
5. **Log de diagnóstico:** se quita del código (`Diagnostico401`, sus llamadas y el logger de `logback.xml`). Los 401 responden igual.
6. **Base:** el servicio `db` del compose base monta **`datos-bd-java`**. **`datos-bd`** deja de estar en el compose base y **no se borra, no se migra y no se monta**: es la evidencia del bloque. Los respaldos también quedan. El corte no prueba que Flyway pueda adoptar `datos-bd`; si alguien lo necesita, es otro trabajo.
7. **`services/api-java/diferencial/` no pasa a `services/api/`**: compara contra el Python que se borra y tiene archivos `.py` (§4.4). Queda en la etiqueta. Las pruebas unitarias y sus datos (`src/test/`) sí pasan.
8. **Arnés:** Java pasa a ser la única API. La opción `--api-java` y el *override* desaparecen; N10 y las pruebas de HU-09 dejan de depender de ella y **corren siempre**. Ninguna aserción se quita ni se afloja.
9. **Criterio:** **prueba por prueba**, el mismo resultado que la suite de `2060596` (M-18 de `ENCARGO-HU-09.md`): API 416 (393/0/23), simuladores 147 (136/0/11), motor 13/13, Flutter 264/264 y `analyze` limpio. Toda diferencia se explica o es un rojo.
10. **DEV-B** corre en Claude solo para este corte; DEV-A y el TESTER, en Codex.
11. **Sin push** de ramas ni de la etiqueta hasta el OK del humano.

## 8. Lo que este contrato deja para otros

- **DESPLIEGUE-01 v3** (LEAD, después del corte): §1, §3 (Flyway por el *Session pooler*, `sslmode`, `JWT_SECRETO` ≥ 32 bytes), §4 y §6 (evaluación §5.3).
- **HU-09:** su contrato (LEAD) define el *endpoint*; lo construye DEV-B en Java y DEV-A la app.
- **B4 y TECH-DESIGN:** los actualiza el ARCH (evaluación §5.4 y §5.5).

## Nombres que no se negocian

`services/api-java/` · `services/api-java/docker-compose.java.yml` · `--api-java` · comandos `migrar` y `cargar-usuarios` · etiqueta `api-python-referencia` · rama `api-java` · `ENTREGA DEV-B` · prefijo `[DEV-B]` · `informes/DEV-B-API-JAVA.md` · `informes/TESTER-API-JAVA.md` · `informes/VEREDICTO-API-JAVA.md`. Y todos los nombres de `openapi.json`, de las variables de entorno y de la bitácora, que no cambian.

## 9. Ramas y rebase

> **v1.12:** el corte y el PR salen de `hu-09-java` (§7.1). Lo que sigue es la historia de `api-java`, que no recibe más commits.

- `api-java` sale de `hu-05` `e0cc4f3`. DEV-B trabaja ahí desde el 3-dic (base, migraciones, sesión, placa, bitácora).
- Cuando `hu-05` tenga veredicto y el humano la mergee a `main`, el LEAD rebasa `api-java` sobre `main` y avisa a DEV-B y al TESTER. Desde ese commit, el Python de referencia es el del veredicto.
- El TESTER adapta el arnés en `api-java` **desde ya** (v1.8, adelanto aprobado por el humano vía PM el 2-dic). Hoy `services/api/tests/` es idéntico en `e0cc4f3` y en `hu-05` `89c7808`, así que el arnés de hoy es la base del gate. **La corrida del gate usa el compose del proyecto** (el nombre de proyecto `movil-buscador` es fijo): va solo con un turno del LEAD en una M-n, **después de la sesión del bloque del viernes 4-dic**, nunca antes ni durante. Después del rebase sobre `main`, el TESTER integra lo que el veredicto de HU-05/06 haya cambiado en `services/api/tests/` y **repite el gate contra Python** sobre el commit rebasado; ese segundo gate es el que vale para arbitrar rojos de Java.

## 10. Rutas de cada rol

| Rol | Rutas | Origen |
|---|---|---|
| TESTER | Las de `AGENTS.md` (`services/api/tests/`, `pruebas/carga/`, `pruebas/datos/`, `informes/TESTER-*.md`, …). El contenedor de pruebas del arnés y su compose van en `services/api/tests/` | AGENTS.md; DECISIÓN PROPUESTA 1 |
| DEV-B | `services/api-java/` e `informes/DEV-B-*.md`. En la ventana de corte, además, `services/api/` (salvo `tests/`) | ADR-0021 D4; DECISIÓN PROPUESTA 1 |
| DEV-A | Las del DEV en `AGENTS.md`, salvo `services/api-java/` | AGENTS.md |
| LEAD | `docs/contratos/`, `AGENTS.md`, `informes/VEREDICTO-*.md` | AGENTS.md |

**No hay pruebas dentro de `services/api-java/`** como criterio. Si DEV-B escribe pruebas unitarias propias (JUnit, en `services/api-java/src/test/`), son suyas y no cuentan para el veredicto (DECISIÓN PROPUESTA 1).

## Decisiones propuestas (no venían en la tarea)

| # | Decisión | Por qué hace falta | Estado |
|---|---|---|---|
| 1 | Rutas: DEV-B = `services/api-java/` (incluido `src/test/`, solo para sus pruebas unitarias) + `informes/DEV-B-*.md`; las pruebas que cuentan siguen en `services/api/tests/` (TESTER) | D4 fija la carpeta, no quién es dueño de las pruebas ni del informe | Aprobada (humano vía PM, 2-dic) |
| 2 | Comandos `migrar` y `cargar-usuarios` como argumento de la imagen (§3.6) | Las pruebas de HU-01 y HU-07 y `herramientas` los llaman por nombre | Aprobada (humano vía PM, 2-dic) |
| 3 | El *override* vive en `services/api-java/docker-compose.java.yml` (ruta de DEV-B) y no en `infra/` | Así DEV-B no toca `infra/`, que es de DEV-A (evaluación §4.4) | Aprobada (humano vía PM, 2-dic) |
| 4 | Un solo compose a la vez, con turno que da el LEAD; DEV-B no migra `datos-bd` antes del corte | Los dos DEV y el TESTER comparten la máquina y el nombre del proyecto de compose; la base guarda la evidencia del bloque | Aprobada (humano vía PM, 2-dic) |
| 5 | B2 con Java: se informa; se escala si un p95 pasa del doble de Python o la memoria de `api` pasa de 768 MB | La tarea pide volver a medir, no fija un límite | Aprobada (humano vía PM, 2-dic) |
| 6 | `version` de la API en Java = `0.2.0` | `test_salud.py` exige semver; distingue en `/v1/salud` qué API responde | Aprobada (humano vía PM, 2-dic) |
| 7 | El corte vive en la rama `api-java` antes de la suite final; `main` sigue en Python hasta el merge | El playbook pide una sola suite sobre el commit definitivo, y el ADR pide que Python sea referencia hasta el veredicto: así se cumplen las dos | Aprobada (humano vía PM, 2-dic) |

## Fuera del contrato (decide DEV-B)

**No se agrega** la comprobación de la versión del esquema en la API en marcha que menciona el ADR-0021 punto 4: la API en Python no la hace hoy (no hay lectura de `alembic_version` en `services/api/app/`), y este refactor no agrega comportamiento (v1.1). El ARCH lo precisa en el ADR.


**Interfaz `VerificadorCredenciales` (v1.10, humano, P5 de `docs/arch/viabilidad/KEYCLOAK.md`, rama `arch-viabilidad` `5b7c6eb`, patrón 1):** la verificación de la clave del login pasa por una interfaz `VerificadorCredenciales` (por ejemplo `claveValida(usuario, clave)`), con **una sola** implementación, la de Supabase de hoy. `AuthControlador` deja de crear `SupabaseAuth` directamente. **Sin** implementación de Keycloak y **sin** variables de entorno nuevas. Es un cambio interno: el comportamiento observable, la suite y el diferencial no cambian (incluido el orden del bloqueo por intentos, `control_acceso`, antes de verificar la clave).

La estructura de paquetes y clases, `JdbcTemplate` o `JdbcClient`, cómo se convierte la URL `postgresql://` a JDBC, la herramienta del *healthcheck*, Maven (versiones fijas sin rangos, tomadas del BOM de Spring Boot 4.1.x, anotadas en su informe, incluida la de Flyway), cómo arma su base de desarrollo aislada. Todo respetando el ADR-0021: sin JPA, sin WebFlux, sin springdoc en marcha, SQL explícito, `STATELESS`, sin CSRF.

## Preguntas abiertas para el humano

1. ~~¿Aprueba las decisiones propuestas 1 a 7?~~ Aprobadas (2-dic).
2. **Hallazgo (al ARCH):** el ADR-0021 punto 4 dice que la API en marcha comprueba la versión del esquema en el VPS; la API en Python no lo hace (v1.1).
3. **Hallazgo:** la purga de Python **ya** usa `FOR UPDATE SKIP LOCKED` (`captura.py:54-62`); el ADR-0021 punto 5 lo da como brecha "si alguna vez hay dos instancias". El contrato lo conserva (§1.13). Va al ARCH como precisión, sin acción del humano.

## Changelog

| Versión | Fecha | Cambio | Motivo | Aprobado por |
|---|---|---|---|---|
| v1 | 2026-12-02 | Versión inicial | Encargo PM (PA #37, ADR-0021 aceptado `01dba10`) | Humano vía PM (2026-12-02), con las decisiones 1 a 7 |
| v1.12 | 2026-12-15 | §7.1: corte en `hu-09-java` con HU-09, una suite, dos veredictos, un PR; `datos-bd-java` como base y `datos-bd` intacta; se quita el log de diagnóstico; `diferencial/` no se traslada; el arnés queda sin `--api-java`. Cabecera: la versión decía v1.10 y ya era v1.11 | Cortar en `api-java` obligaba a reintegrar HU-09 y a repetir la suite. `diferencial/` y el arnés aplican §4.4 y §7 punto 4 | Corte, base y log: humano vía PM (2026-12-15). `diferencial/` y arnés: LEAD, se informa |
| v1.11 | 2026-12-09 | V27: margen de 5 s solo en `iat`/`nbf` en Java, con `exp` sin cambio; prueba N10, solo con `--api-java`; Python de `main` sin cambios | Tres 401 intermitentes en T2 (ENCARGO M-11 a M-15). Causa NO VERIFICADA tras dos vueltas, la más probable el salto atrás del reloj de la VM. El contrato no fijaba tolerancia de reloj | Humano vía PM (2026-12-09), opción A |
| v1.10 | 2026-12-02 | Interfaz `VerificadorCredenciales` con la implementación de Supabase, sin cambio observable | P5 de la ENTREGA ARCH Keycloak (`5b7c6eb`): el ADR-0020 punto 2 pedía la interfaz cuando una HU tocara el login | Humano vía PM (2026-12-02) |
| v1.9 | 2026-12-02 | Conteo del gate: 375, no 204. §4.2: la búsqueda de la marca ve los `tmpfs` y los volúmenes (auxiliar con `--pid=container:<api>` sobre `/proc/<pid>/root`), porque `docker export` y `docker cp` no los ven. Los `conftest` de motor y simuladores se adaptan igual | Dudas del TESTER 1, 2 y 4 (`9786608`). El 204 era un dato errado del contrato. Con `docker export`, N2 daría verde contra Java aunque quedara una marca en el `tmpfs`, y eso contradice N2. La §4.1 ya pedía que motor y simuladores corran igual | LEAD (mecanismo de prueba, más estricto, sin cambio de lo observable); se informa al humano vía PM |
| v1.8 | 2026-12-02 | §9: el arnés se adapta desde ya, sin esperar el rebase; la corrida del gate va con turno del compose después de la sesión del 4-dic, y se repite contra Python después del rebase | El humano autorizó adelantar trabajo que no depende del S23, del VPS ni de él (PM, 2-dic). `services/api/tests/` no cambió entre `e0cc4f3` y `89c7808` | Humano vía PM (2026-12-02) |
| v1.7 | 2026-12-02 | V26 (`%XX` inválido en un parámetro de ruta: 400 como V24). Precisión de §1: **ningún pedido llega en Java a un *handler* distinto del que alcanza en Python** (por ejemplo, `POST …/placa;x` da 405 como en Python, no la consulta) | Hallazgos de DEV-B (`b09eed3`). V26 se aparta de Python y por eso va al humano; lo de `;x` es un apartamiento del código frente a la §1 y se corrige sin cambiar el contrato (`79c93bf`) | V26: humano vía PM (2026-12-02) |
| v1.6 | 2026-12-02 | V25 (HTTP/9.9: diferencia admitida, 500 en el formato del contrato). Orden de `Allow` fuera del contrato | Hallazgos de DEV-B (`ce4faf0`). V25 se aparta de Python, así que va al humano | V25: humano vía PM (2026-12-02). `Allow`: LEAD (Python no es determinista) |
| v1.5 | 2026-12-02 | V24: pedido HTTP mal formado, con el estado 400 de Python y el cuerpo en el formato del contrato | Hallazgo de DEV-B (diferencial de rutas, `721285c`). El cuerpo lo fija el ADR-0021 punto 6, ya aceptado: sin decisión nueva | LEAD; se informa al humano vía PM |
| v1.4 | 2026-12-02 | §6: rostro y revisión se portan desde `hu-05` `89c7808` y no después del veredicto; el diff hasta el commit con veredicto se porta con una M-n | DEV-B iba adelantado y quedaba parado; la API en Python no cambió desde `e0cc4f3` | Humano vía PM (2026-12-02), opción B |
| v1.3 | 2026-12-02 | V22 y V23: dos casos de la bitácora en que Python da 500; se conservan y quedan como deuda | Hallazgo de DEV-B (bloque 2, `92f6b50`). Regla de la §1 (refactor: no se arregla lo observable) | LEAD; se informa al humano vía PM |
| v1.2 | 2026-12-02 | 1.9 con las dos excepciones de orden de Python; V18 corregida (sin `Content-Type` JSON el cuerpo no se lee como JSON); V16 con la excepción de `HEAD /openapi.json` | Hallazgos de DEV-B contra Python (ESTADO DEV-B bloque 1, `84a19b9`). Aplican la regla de la §1: sin decisión nueva | LEAD; se informa al humano vía PM |
| v1.1 | 2026-12-02 | `AUTH_ADMIN_CLAVE` en 1.16; `GRANT` de V3 sobre `flyway_schema_history` (alcance y N7); V15 precisada y V16 a V21 nuevas (HEAD/OPTIONS, barra final, `Content-Type` no JSON, *query* repetida, rutas fuera de `openapi.json`, `NaN`); sin comprobación de versión del esquema | Dudas de DEV-B (ESTADO DEV-B, 2-dic). Todas aplican la regla de la §1 (la referencia es Python): sin decisión nueva | LEAD; se informa al humano vía PM |
