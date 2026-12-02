# ADR 0021: API en Java 21 con Spring Boot; el motor biométrico y los simuladores siguen en Python

## Estado

**Aceptado (2026-12-02)** por el humano, vía PM (PRD PA #37, `7fa61e1`), con las decisiones D1 a D4 de la sección final. El ARCH lo propuso el mismo día a pedido del PM (PRD PA #37, `ea52661`).

- **Reemplaza al [ADR-0019](0019-servicios-python-motor-aislado.md) en lo que toca a la API** (punto 1 de su Decisión: "la API … sigue en Python"). Del ADR-0019 **siguen vigentes** el motor como servicio interno aislado y reemplazable (punto 2), el reemplazo del motor (punto 3) y la **regla de recalibración (punto 5)**. También siguen vigentes los simuladores en Python.
- **Reemplaza al [ADR-0012](0012-acceso-datos-migraciones.md)** (SQLAlchemy 2 async y Alembic), porque es la capa de datos de la API. Sus reglas de fondo siguen: el SQL explícito, el rol `api_app` con permisos mínimos, la bitácora blindada con trigger y `REVOKE`, y no tocar el esquema `auth` de Supabase.
- Es la **alternativa A** del ADR-0019.
- El impacto, la reestimación, el cronograma y las opciones de recorte están en la [evaluación](../evaluaciones/PA-37-api-java-reestimacion.md).

## Contexto

- **PA #37 (PRD, 2026-12-02):** en la reunión, el MININTER exigió la API en Java con Spring Boot, sin excepción. El humano decidió:
  1. Java 21 con Spring Boot.
  2. El motor biométrico y los simuladores siguen en Python.
  3. La API en Java entra en el MVP.
  4. La entrega final sigue siendo el 2026-12-30 (PA #13).
- **La API de hoy** (rama `hu-05`, `ea52661`): **2.817 líneas** de Python en `services/api/app/` (23 módulos, con HU-01, 02, 03, 05, 06 y 07) y **335 líneas** de migraciones Alembic (4 revisiones, casi todo SQL en `op.execute`). Fuente: `cat services/api/app/*.py | wc -l` y `cat services/api/alembic/versions/*.py | wc -l`, 2026-12-02.
- **Las pruebas del TESTER** en `services/api/tests/` son 204 funciones de prueba (unas 5.500 líneas). Hablan con la API por HTTP. Pero **no todas son de caja negra pura**: varias ejecutan `python` dentro del contenedor `api` para hacer pedidos desde la red interna o para inspeccionarlo. El detalle está en la evaluación, §2.
- **Cómo funciona la autenticación hoy** (ADR-0003; `services/api/app/sesion.py` líneas 1 a 9, `supabase_auth.py` líneas 1 a 5):
  - La API verifica la clave contra Supabase Auth (GoTrue) con el *grant* `password` y cierra de inmediato esa sesión de Supabase.
  - Después **emite su propio token**: un JWT HS256 firmado con `JWT_SECRETO`, con emisor `movil-buscador-api`, vencimiento y sesión, y sin el rol.
  - La inactividad, el bloqueo y el rol se resuelven en el servidor, contra la base.
  - **La app nunca recibe ni envía un JWT de Supabase.** El encargo hablaba de "JWT de Supabase con Spring Security"; lo que Spring Security valida es el token propio de la API.
- **Borrado de la captura (ADR-0008):**
  - La captura de un candidato se guarda cifrada con AES-GCM en `captura_pendiente`.
  - Un proceso periódico (cada `CAPTURA_PURGA_CADA_S`) la borra al vencer `CAPTURA_RETENCION_S` (86.400 s), pasa la revisión y la consulta a `vencida`, y registra `CAPTURA_ELIMINADA` y `REVISION_VENCIDA` (`services/api/app/captura.py` líneas 1 a 7 y 77 a 110).
  - Si no hay candidato, la imagen no se escribe en ningún lado. La prueba `test_no_candidato_no_deja_nada` lo comprueba buscando la marca del JPEG en todo el sistema de archivos del contenedor `api`.
- **Versión de Spring Boot (verificada el 2026-12-02, no supuesta):**
  - Todas las líneas vigentes funcionan con Java 21. Spring Boot 4.0 a 4.2 aceptan desde Java 17; la 4.1 llega hasta Java 26 y la 4.2 hasta Java 27.
  - Spring Boot 4.2 pide Tomcat 11 (Servlet 6.1), Maven 3.6.3 o posterior y Spring Framework 7.1 o posterior.
  - Soporte libre (OSS) de cada línea:

    | Línea | Último parche | Soporte OSS hasta | Estado |
    |---|---|---|---|
    | 4.2 | 4.2.0, recién publicada (noviembre de 2026) | 2027-12-31 | Vigente |
    | 4.1 | 4.1.3 (2026-11-19) | 2027-07-31 | Vigente |
    | 4.0 | 4.0.10 | 2026-12-31 | Vence al día siguiente de la entrega |
    | 3.5 | 3.5.16 | 2026-06-30 | Ya vencido |

  - Java 21 (Eclipse Temurin): último parche 21.0.13.1+2 (2026-11-18), con soporte hasta 2031-09-30.
  - Fuentes: `docs.spring.io/spring-boot/system-requirements.html`, `endoflife.date/spring-boot` (actualizada el 2026-12-01) y `endoflife.date/eclipse-temurin` (actualizada el 2026-11-28).
  - La tabla de soporte de `spring.io/projects/spring-boot` no se pudo leer. Las fechas vienen de endoflife.date.
- **Flyway:**
  - Soporta PostgreSQL 17 desde la versión 10.20.0 (*changelog* de Flyway). Desde la 10, el soporte de PostgreSQL es un módulo aparte, `flyway-database-postgresql`.
  - **NO VERIFICADO:** la versión de Flyway que gestiona cada línea de Spring Boot. Para la 4.2.0 sería la 12.11.0, pero solo según un resumen; para la 4.1, la 12.4.0, según una fuente secundaria. El DEV la toma del BOM de Spring Boot al construir y la anota.
  - Hay un problema reportado de Flyway 11.15 con Spring Boot 4 y JDK 25 (issue 4165 de flyway/flyway). No usamos JDK 25, pero se revisa al fijar la versión.

## Decisión

1. **La API se reescribe en Java 21 con Spring Boot, dentro del MVP.** Hace lo mismo que hoy, con el mismo contrato:
   - **Spring Boot 4.1.x** (decisión D1 del humano), que hoy es la 4.1.3, con Java 21 LTS (Temurin 21). Es la más madura de las vigentes y tiene soporte OSS hasta julio de 2027. La 4.2 tiene soporte más largo (diciembre de 2027), pero recién salió su primera versión. La 4.0 y la 3.5 se descartan por soporte.
   - El DEV fija las versiones exactas en el `pom.xml` (sin rangos), igual que en Python.
   - Tomcat embebido, Spring MVC (servlet), Spring Security, JDBC (`JdbcTemplate` o `JdbcClient` con el SQL explícito de hoy, sin JPA) y el driver de PostgreSQL que gestiona el BOM.
   - Se descartan JPA/Hibernate y WebFlux: agregan una capa que no hace falta para el mismo SQL.
2. **El contrato no cambia** (ADR-0007):
   - Las rutas, los cuerpos, los códigos de estado, el formato de error, los nombres de las variables de entorno y los formatos que ya existen se mantienen.
   - La API sirve en `/openapi.json` **el archivo publicado `contratos/api/openapi.json` tal cual** (*contract-first*): `test_contrato_openapi.py` exige que sean idénticos, y un OpenAPI generado por springdoc no lo sería. `springdoc` no se usa en la API en marcha.
   - La app, NGINX, `contratos/` y el motor no cambian.
3. **Autenticación con Spring Security, con el mismo modelo del ADR-0003:**
   - **Login:** la API verifica la clave contra Supabase Auth con un cliente HTTP (`RestClient`), con `TIMEOUT_AUTH_S`, y cierra esa sesión de Supabase como hoy.
   - **Token de acceso:** sigue siendo propio, HS256 con `JWT_SECRETO` y el emisor `movil-buscador-api`. Spring Security lo valida como *resource server* con una llave simétrica (`NimbusJwtDecoder.withSecretKey`). Se comprueban el emisor y el vencimiento.
   - **Después de validar la firma**, un filtro propio consulta la sesión en la base: inactividad, estado, `SESION_VENCIDA` (registrada una vez) y rol desde `usuario_perfil`. El rol nunca sale del token.
   - **Token de renovación:** sigue siendo aleatorio, y en la base se guarda solo su sha256.
   - **Respuestas de error de Spring Security:** el `AuthenticationEntryPoint` y el `AccessDeniedHandler` devuelven el **formato de error del contrato**, con `X-Id-Traza` y `Cache-Control: no-store`. Nunca el 401 vacío ni la página de error por defecto de Spring.
   - **Sin sesión HTTP** (`STATELESS`), sin CSRF (no hay cookies), sin formulario de login, y con `spring.main.banner-mode=off`.
   - **Requisito:** `JWT_SECRETO` debe tener al menos 32 bytes, porque Nimbus rechaza llaves HS256 de menos de 256 bits. El DEV comprueba la longitud en el `.env` local y en el del VPS **sin imprimir el valor**. Si es más corta, se rota antes del corte, y eso cierra las sesiones abiertas.
   - **Keycloak** (ADR-0020) sigue solo documentado; no se construye. **Precisión (2026-12-02, P6 aprobada por el humano vía PM):** lo que cambia depende de cómo se inicie sesión ([KEYCLOAK.md](../viabilidad/KEYCLOAK.md) §2, rama `arch-viabilidad` `5b7c6eb`):
     - **Patrón 1** (el del ADR-0020, punto 3): la API verifica la clave contra Keycloak con el *grant* `password` y sigue emitiendo su token propio. Spring Security, la llave simétrica, el token de la app, la app y el contrato **no cambian**. Cambian la verificación de la clave y el alta de usuarios.
     - **Patrón 2** (login OIDC desde la app, recomendado para producción): recién ahí se configura el *resource server* con el JWK Set de Keycloak (RS256, emisor y audiencia) en vez de la llave simétrica. Cambian la app y el contrato de HU-01.
     - La redacción anterior de este punto ("cambiar a Keycloak es configurar el *resource server* con el JWK Set") valía solo para el patrón 2.
   - **Decisión del humano (2026-12-02, P5, vía PM):** la verificación de la clave queda detrás de una interfaz `VerificadorCredenciales` en la API en Java, con Supabase como única implementación (la preparación del ADR-0020, punto 2). El LEAD se la encarga a DEV-B. Es un cambio interno, sin cambio de contrato.
4. **Migraciones con Flyway (decisión D2 del humano):**
   - Las 4 revisiones de Alembic se traducen **1 a 1** a `V1__…sql` hasta `V4__…sql`, con el mismo SQL: tablas, roles, `GRANT`/`REVOKE`, el trigger de la bitácora y `captura_pendiente`. Se usa el módulo `flyway-database-postgresql` con la versión del BOM.
   - Corre **como el rol dueño** (`MIGRACION_DATABASE_URL`), nunca como `api_app`.
   - **Local:** al arrancar, como hoy `app.migrar`, y después fija la clave de `api_app` como parámetro, sin que aparezca en ninguna sentencia ni log.
   - **VPS:** las migraciones corren con `herramientas` (DESPLIEGUE-01 §3, sin cambios de fondo). La API en marcha **no comprueba la versión del esquema**: la de Python no lee `alembic_version`, y la de Java tampoco lee `flyway_schema_history`, porque la referencia es Python (CONTRATO-API-JAVA v1.1). Precisión del LEAD, 2026-12-02.
   - **Brecha documentada, no se pide en el MVP:** si la API arranca contra un esquema más viejo, falla recién en la primera consulta que toque lo que falta, con un error 5xx y nunca como resultado negativo (regla 7). Lo que lo mitiga es el orden de DESPLIEGUE-01: primero se migra y después se levanta `api`. En producción, la API debería negarse a arrancar si la versión del esquema no es la esperada.
   - **No hay base que conservar**: el VPS todavía no existe y las bases locales se recrean. Por eso no hace falta `baseline`: la base nueva se crea con V1 a V4.
   - **Supabase:** la migración va por el *Session pooler*, no por el *Transaction pooler*, porque Flyway usa un bloqueo de sesión.
   - **Las URL de la base no cambian de formato:** `DATABASE_URL` y `MIGRACION_DATABASE_URL` siguen siendo `postgresql://…` y la API las convierte a JDBC (usuario, clave, host, base y `sslmode`). Así no cambian el `.env`, el compose ni `test_hu07_bitacora_db.py`, que arma su URL a partir de esa variable.
5. **Borrado a las 24 h (ADR-0008), sin cambios de regla:**
   - **La captura se queda en memoria.** Se configura `spring.servlet.multipart.file-size-threshold` por encima de `CAPTURA_MAX_BYTES`, para que Tomcat no escriba la captura en un archivo temporal. **El valor por defecto (0 B) la escribe a disco.** Además, el directorio temporal del contenedor va en `tmpfs`. Lo comprueba `test_no_candidato_no_deja_nada`.
   - **Cifrado:** la captura de un candidato se cifra con AES-GCM (`javax.crypto`), con `CAPTURA_LLAVE`, en el **mismo formato** que hoy. Así una fila escrita por la API en Python se lee igual. El DEV documenta el formato en el contrato de la reescritura.
   - **Purga:** una tarea programada (`@Scheduled` con `fixedDelay = CAPTURA_PURGA_CADA_S`) hace lo mismo que `purgar_vencidas()`: en una transacción, borra la fila, pasa la revisión y la consulta a `vencida` y registra `CAPTURA_ELIMINADA` y `REVISION_VENCIDA`. Si la purga falla, deja un log sin datos y reintenta en el ciclo siguiente.
   - **El bloqueo se porta tal cual.** La purga de Python ya toma las revisiones vencidas con `SELECT … FOR UPDATE SKIP LOCKED`, en lotes de 100 ordenados por `vence_en` (`services/api/app/captura.py`, líneas 54 a 62; precisión del LEAD, 2026-12-02). La versión en Java usa la misma sentencia dentro de la transacción de la tarea programada.
   - Así, una purga no choca con una decisión de revisión en curso ni con otra purga, aunque hubiera dos instancias de la API. No hace falta otro bloqueo distribuido.
   - También se porta el borrado de las capturas vencidas que ya no tienen una revisión pendiente (`_HUERFANAS`, líneas 66 a 74).
   - **Bytes sin tocar:** la API manda al motor **los mismos bytes** que recibió. No decodifica, no recodifica, no reescala y no quita metadatos con una biblioteca de imágenes de Java. Si lo hiciera, cambiaría el preprocesamiento y, por la regla de recalibración del ADR-0019 (punto 5), habría que recalibrar.
6. **Regla 7, ningún error se convierte en un resultado negativo (ADR-0014):**
   - Un `@RestControllerAdvice` convierte **toda** excepción al formato de error del contrato, con el 503 o el 500 que corresponda. Nunca a "Sin coincidencia" ni a "sin requisitoria".
   - Los clientes del motor y de las fuentes tienen *timeout* (`MOTOR_TIMEOUT_S`, `FUENTE_TIMEOUT_S`) y un reintento solo en lecturas, como hoy.
   - **La respuesta del motor se valida de forma estricta**, igual que los modelos Pydantic `strict` con `extra="forbid"` (`cliente_motor.py` línea 29): Jackson con `FAIL_ON_UNKNOWN_PROPERTIES` y sin coerción de tipos. Si algo no calza con `contratos/motor/`, es un error controlado, nunca una banda.
   - **Los pedidos que Tomcat rechaza antes de llegar a Spring** (URL mal codificada, cabeceras inválidas) y la ruta `/error` también responden con el formato del contrato, nunca con HTML ni con la traza de la pila.
7. **Logs sin secretos y `no-store`:**
   - **Logs:** son una línea JSON por evento, con `id_traza` (logging estructurado de Spring Boot más MDC). Nunca incluyen cuerpos, la cabecera `Authorization`, claves, tokens, `DATABASE_URL` ni la llave de la captura. Tampoco el registro de acceso de Tomcat, que va desactivado.
   - **Actuator** no se incluye; si se incluye, va sin exponer nada por HTTP.
   - Al arrancar no se imprime la configuración. `server.error.include-stacktrace` e `include-message` quedan en `never`.
   - **Cabeceras:** un filtro propio, primero en la cadena, pone `X-Id-Traza` y `Cache-Control: no-store` en **toda** respuesta: 2xx, 4xx, 5xx, las de Spring Security y la imagen de la revisión. Las cabeceras por defecto de Spring Security no se apilan con un `Cache-Control` distinto.
8. **Corte:**
   - La API en Python sigue siendo la de referencia hasta que el LEAD dé el veredicto de la versión en Java contra la misma suite.
   - En el corte cambia **solo el servicio `api`** del compose. El nombre, el puerto 8000, la red y las variables siguen iguales.
   - La versión en Python queda en el historial (y en una etiqueta), no en `main` en paralelo.
   - **Dónde vive el código Java (decisión D4 del humano):** mientras dura la reescritura, en `services/api-java/`, que es del DEV. El LEAD agrega esa ruta en `AGENTS.md`.
   - Las pruebas del TESTER siguen en `services/api/tests/` y se corren contra el servicio `api`, sea cual sea su `build:`.
   - Hasta el corte, el compose base sigue construyendo `api` desde `services/api/` (Python). Para correr la suite contra Java se usa un *override* que apunta `build:` a `services/api-java/`.
   - **En el corte**, el código Java reemplaza al de Python en `services/api/`: así la ruta final coincide con la propiedad de rutas vigente. La carpeta temporal se quita y la versión en Python queda en el historial y en una etiqueta. Si el LEAD prefiere conservar `services/api-java/` como ruta final, lo fija en el contrato de la reescritura.
9. **El motor y los simuladores no cambian:**
   - No cambian el lenguaje (Python), los contratos (`contratos/motor/`, `contratos/fuentes/`), los modelos ni los umbrales (0,363/0,28 no calibrados, opción A del 2026-12-01).
   - **Como no cambian el motor, el modelo, el preprocesamiento (si se cumple el punto 5), la cámara ni las fotos de referencia, los umbrales no se recalibran** (ADR-0019, punto 5).
   - `version_modelo` y `version_umbral` se siguen escribiendo en la bitácora tal como llegan del motor.

## Alternativas consideradas

- **A1. Spring Boot 4.2.0 (la más nueva).** Da cinco meses más de soporte OSS (hasta 2027-12-31). Se propone 4.1.x porque la 4.2 recién salió y es su primera versión; en un plazo de 4 semanas pesa más la estabilidad. Si el humano prefiere el soporte más largo, se cambia sin costo de diseño (D1).
- **A2. Spring Boot 4.0.x o 3.5.x.** Se descartan: el soporte OSS de la 4.0 termina el 2026-12-31 y el de la 3.5 ya terminó (2026-06-30).
- **B. Mantener Alembic** en una imagen de Python aparte, solo para migrar con `herramientas`. Cuesta unos 0,5 a 1 día menos de DEV. Se descartó: el MININTER pidió Java "sin excepción" y el esquema es parte de lo que recibe. Con Alembic, su equipo tendría que operar Python también para migrar la base de la API. El humano eligió Flyway (D2).
- **C. springdoc para generar el OpenAPI.** Mantiene el contrato pegado al código, pero el documento generado no sería idéntico al publicado, y la app y `test_contrato_openapi.py` dependen de ese archivo. Se descarta en la API en marcha. El DEV puede usarlo solo como chequeo en el *build* (comparar lo generado con lo publicado).
- **D. JPA/Hibernate.** Es lo habitual en Spring, pero cambia el SQL explícito que el ADR-0012 exige para los permisos y la bitácora, y agrega días. Se descarta.
- **E. Validar en Spring Security los JWT de Supabase** que la app obtenga directamente. Cambia el contrato y el flujo del ADR-0003: el bloqueo, la inactividad y la bitácora de la sesión dejarían de estar en la API. Se descarta; no es lo que pidió el MININTER.
- **F. Fachada en Java que reenvía a la API en Python.** Es barata, pero no cumple "sin excepción". Se descarta.
- **G. Reescribir antes de cerrar HU-05 y HU-06 en Python.** Se descarta: la sesión del bloque del 5-dic y su veredicto tienen que probar el mismo código que se entregó. Ver la evaluación, §3.

## Consecuencias

- **Costo:** unos 14 días de DEV (de 12 a 17), entre 3,5 y 5 del TESTER y unos 3 del LEAD (evaluación §1). Es más de lo que estimó el ADR-0019 (8 a 10), porque hoy la API tiene HU-05 y HU-06 y es más grande.
- **Cronograma:** con un solo DEV, la estimación central llegaba al 30-dic sin margen y la pesimista no llegaba. **El humano eligió R3 y R4 (D3):** un segundo DEV solo para Java, y el plazo máximo del 2027-01-02 solo como reserva. **El plan apunta al 30-dic.** HU-09 sigue en el MVP (evaluación §4.4).
- **Ganancia:** la parte del stack que el MININTER opera y revisa (la API, su seguridad y su acceso a datos) queda en su estándar. Spring Security acerca la integración con Keycloak (ADR-0020).
- **Costo de operación:** el sistema queda con **dos runtimes**, la JVM en la API y Python en el motor y los simuladores. La JVM usa más memoria. Se limita con `-XX:MaxRAMPercentage` o `-Xmx` (unos 512 MB) y alcanza en el VPS de 4 vCPU y 8 GB. En el mínimo de 2 vCPU y 4 GB (PA #42), con el motor, queda justo (NO VERIFICADO).
- **Costo:** el arranque de la JVM es más lento. El *healthcheck* necesita un `start_period` mayor y una herramienta que no sea `python`.
- **Riesgo de equivalencia:** la validación de Jackson y Bean Validation no es la de Pydantic (`strict`, `pattern=r"\S"`, coerciones, claves duplicadas, números como texto, campos de más). Donde la suite no cubre un caso borde, la API en Java puede responder distinto sin que nadie lo vea. Se mitiga con una tabla de reglas de validación en el contrato de la reescritura (LEAD) y con pruebas nuevas del TESTER para esos casos.
- **Riesgo:** la suite actual tiene partes que dependen de Python dentro del contenedor `api` (evaluación §2). Hay que adaptarlas **antes** de la reescritura y demostrar con la API en Python que siguen en verde. Si no, un rojo no dice si falló la API o el arnés.
- **Desempeño:** la carga B2 (TESTER `934124b`) se midió con Python y se vuelve a medir con Java antes del informe B4.
- **Cerrado (adenda del PM, 2026-12-02):** no se pide la aceptación escrita del MININTER de que el motor y los simuladores sigan en Python.

## Decisiones del humano (2026-12-02, vía PM; PRD PA #37 `7fa61e1`)

| # | Pregunta | Decisión |
|---|---|---|
| D1 | Línea de Spring Boot | **4.1.x** (hoy 4.1.3) |
| D2 | Migraciones | **Flyway**, con V1 a V4 traducidas 1 a 1 desde Alembic |
| D3 | Opción de cronograma o recorte | **R3 y R4:** un segundo DEV solo para Java; el plazo máximo del 2027-01-02 queda **solo como reserva** y el plan apunta al 30-dic. HU-09 sigue en el MVP |
| D4 | Dónde vive el código Java durante la reescritura | **`services/api-java/`**. El LEAD cambia `AGENTS.md`. En el corte reemplaza a `services/api/` (punto 8) |

**Adenda del PM (2026-12-02), que cierra las dos preguntas abiertas:**

- **La demo se hace con la API en Java.** Por eso el corte va antes de la demo.
- **No se pide la aceptación escrita** del MININTER de que el motor y los simuladores sigan en Python.
