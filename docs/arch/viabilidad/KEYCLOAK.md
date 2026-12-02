# Keycloak: cómo reemplazar a Supabase Auth (documento, sin construir)

**Autor:** ARCH · **Fecha:** 2026-12-02 · **Encargo:** PM, autorizado por el humano (2-dic) · **Estado:** PROPUESTA para revisión del humano

Este documento es lo que el [ADR-0020](../adrs/0020-keycloak-al-final.md) (punto 3) promete entregar: cómo se cambia Supabase Auth por Keycloak, con las **dos variantes** (Keycloak del MININTER o propio) **sin elegir ninguna** (PRD PA #38). Ya tiene en cuenta la API en Java ([ADR-0021](../adrs/0021-api-java-spring-boot.md), rama `arch-api-java`, que se mergea antes que esta).

- **No hay código, compose ni configuración.** Ningún paso se probó: todo lo que dice "se hace así" es **NO VERIFICADO** hasta que alguien lo ejecute (ADR-0020, Consecuencias).
- Las versiones de Keycloak no se fijan acá. Se fijan al construir, con la línea vigente de ese momento, y el DEV las anota.

## 1. Cómo funciona hoy (evidencia)

Fuente: la API en Java, rama `api-java` `c6eef77` (worktree `Movil_Buscador-java`), carpeta `services/api-java/src/main/java/pe/prototipo/movilbuscador/api/`.

| Pieza | Qué hace | Dónde |
|---|---|---|
| Verificar la clave | `POST {AUTH_URL}/token?grant_type=password` a Supabase Auth (GoTrue) con el correo `usuario@usuarios.movil-buscador.test`; si es 200, cierra en seguida esa sesión con `POST /logout`. 400/401/403/422 = clave incorrecta; cualquier otra cosa = `SERVICIO_NO_DISPONIBLE` (regla 7) | `auth/SupabaseAuth.java:62-108` |
| Formato del usuario | `^[a-z0-9][a-z0-9._-]{0,63}$`, después de pasar a minúsculas y quitar espacios. Si no calza, ni se consulta a Supabase | `auth/SupabaseAuth.java:33`, `:63` |
| Bloqueo por intentos | Tabla propia `control_acceso`, dentro de la transacción del login, antes de verificar la clave | `auth/AuthControlador.java:116-150` |
| Perfil y rol | `usuario_perfil` (`id` uuid, `usuario`, `nombre`, `rol` en `agente`/`revisor`/`supervisor`, `activo`). El `id` es el id del usuario en Supabase Auth, que escribe el comando de carga | `db/migration/V2__sesion_bitacora.sql:10-17`; `comandos/CargarUsuarios.java:50-55` |
| Token de la app | Propio: JWT HS256 con `JWT_SECRETO`, emisor `movil-buscador-api`, **sin el rol**. Spring Security lo valida con `NimbusJwtDecoder` y llave simétrica | `seguridad/Tokens.java:39-48`, `:104-131` |
| Sesión y rol en cada pedido | Consulta `sesion` + `usuario_perfil` en la base: inactividad, estado, `SESION_VENCIDA`, rol | `seguridad/Acceso.java:28-150` |
| Alta de usuarios | Comando `cargar-usuarios`: API de administración de GoTrue (`/admin/users`) con `AUTH_ADMIN_CLAVE`, y *upsert* de `usuario_perfil` | `comandos/CargarUsuarios.java:30-37`, `:149-193` |

**Conclusión:** Supabase Auth hace **solo dos cosas**: verificar la clave y guardar las cuentas (alta y clave). La sesión, el bloqueo, el rol y la bitácora ya son de la API. Eso es lo que reemplaza Keycloak. **Postgres sigue igual:** Keycloak no reemplaza la base de Supabase.

**Hallazgo:** el ADR-0020 (punto 2) pedía dejar la verificación de la clave detrás de una interfaz (`VerificadorCredenciales`) cuando una HU tocara el login. La reescritura en Java toca el login, pero `AuthControlador` crea `new SupabaseAuth(config)` directamente (`auth/AuthControlador.java:53`) y no hay interfaz. No es un error: hoy no cambia nada. Ver la §8, pregunta P5.

## 2. Dos patrones, y qué cambia en cada uno

Antes de las variantes hay que separar **cómo inicia sesión la app**, porque eso decide casi todo el costo.

| | **Patrón 1: la API verifica la clave contra Keycloak** (el del ADR-0020, punto 3) | **Patrón 2: login OIDC desde la app** (alternativa A del ADR-0020; lo recomendado para producción, brecha 4) |
|---|---|---|
| Cómo | La app manda usuario y clave a `POST /v1/auth/login` como hoy. La API los verifica contra el endpoint de token del *realm* con *Direct Access Grants* (el *grant* `password`) y cierra esa sesión de Keycloak | La app abre la pantalla de login de Keycloak en el navegador del sistema (Authorization Code con PKCE, `flutter_appauth`) y recibe tokens de Keycloak. La API los valida en cada pedido |
| Qué reemplaza de Supabase Auth | `SupabaseAuth.claveValida` y el comando de carga | Todo el login de la API: `POST /v1/auth/login`, la renovación y el cierre pasan a Keycloak |
| Token que valida la API | **El mismo de hoy** (HS256 propio). Spring Security **no cambia** | El de Keycloak (RS256), con el JWK Set del *realm* |
| App | **No cambia** (salvo el formato del usuario, §5) | Cambia: AUTH-01, el flujo de login, el guardado de tokens, el cierre de sesión |
| Contrato (`openapi.json`) | No cambia | Cambia: sale `/v1/auth/*` |
| Bitácora de HU-01 (intento fallido, bloqueo) | Sigue en la API, un solo lugar (ADR-0003) | La API no ve los intentos fallidos: hay que leer los eventos de Keycloak, o se pierde HU-01 E2 |
| Bloqueo por intentos | Sigue en la API | Pasa a Keycloak (detección de fuerza bruta). Cambia el ADR-0003 |
| Inactividad (PA #18) | Sigue en la API | Hay que decidir: la de la sesión de Keycloak (*SSO Session Idle*) o una sesión propia de la API además del token |
| MFA | **No se puede** con el *grant* `password` (§6, R1) | Sí, en la pantalla de Keycloak |
| Seguridad | La clave pasa por la API (como hoy). El *grant* `password` está desaconsejado (OAuth 2.1) | Es lo estándar; la API nunca ve la clave |

**Precisión sobre el ADR-0021 (punto 3):** dice que "cambiar a Keycloak es configurar el *resource server* con el JWK Set de Keycloak en vez de la llave simétrica". Eso **solo vale para el patrón 2**. En el patrón 1, que es el que eligió el ADR-0020, Spring Security sigue validando el token propio y lo que cambia es la verificación de la clave. El informe de viabilidad (§4.1) repetía la misma frase; quedó corregido en este commit. El ADR-0021 está en la rama `arch-api-java` y no lo toco desde acá (ver la §8, pregunta P6).

## 3. Patrón 1 en detalle (lo que el ADR-0020 dejó documentado)

### 3.1 Qué se configura en Keycloak

- Un *realm* (el del MININTER o uno propio, ver la §4).
- Un **cliente confidencial** para la API, por ejemplo `movil-buscador-api`:
  - *Client authentication* encendido (tiene secreto).
  - **Solo** *Direct Access Grants* habilitado. Sin *Standard flow*, sin *Implicit*, sin *Service accounts* (salvo en la variante propia, para el alta de usuarios, §4.2).
  - Sin URL de redirección (no hay navegador).
- La **detección de fuerza bruta** de Keycloak, apagada en el *realm* propio, o con un umbral mayor que el de la API (hoy, el del ADR-0011), para que no bloquee antes con otra regla (ADR-0020, punto 3). En el del MININTER no la controlamos (§6, R2).

### 3.2 Qué cambia en la API en Java

1. **Una interfaz** `VerificadorCredenciales` con `claveValida(usuario, clave)`, y dos implementaciones: la de Supabase de hoy y una de Keycloak. Se elige por una variable de entorno (por ejemplo `AUTH_PROVEEDOR=supabase|keycloak`). Así el cambio se puede volver atrás sin tocar código.
2. **La implementación de Keycloak**, con el mismo `RestClient`, el mismo `TIMEOUT_AUTH_S` y las mismas reglas de error que `SupabaseAuth`:
   - `POST {KEYCLOAK_URL}/realms/{realm}/protocol/openid-connect/token` con `grant_type=password`, `client_id`, `client_secret`, `username`, `password` y `scope=openid`, en `application/x-www-form-urlencoded`.
   - 200 → clave válida. Enseguida cierra esa sesión de Keycloak: `POST …/protocol/openid-connect/logout` con el `refresh_token` y las credenciales del cliente. Si el cierre falla, deja un log sin datos (como hoy `auth_logout_fallido`).
   - 401 con `invalid_grant` → clave incorrecta (o usuario deshabilitado o bloqueado en Keycloak: ver R2).
   - 400 con otro error (por ejemplo `unauthorized_client`, o una acción requerida pendiente como cambiar la clave o configurar el OTP) → **no** es clave incorrecta: es un error de configuración y va como `SERVICIO_NO_DISPONIBLE` (regla 7), con un log del código de error de Keycloak, nunca del cuerpo.
   - Timeout, 5xx o red → `SERVICIO_NO_DISPONIBLE` (regla 7).
   - Los tokens de Keycloak **no se guardan, no se devuelven y no se escriben en logs**. Solo se usan para el cierre.
3. **El usuario:** hoy se traduce a un correo (`usuario@usuarios.movil-buscador.test`) porque GoTrue entra por correo. Keycloak entra por `username`, así que se manda el usuario tal cual. Ver §5 sobre el formato.
4. **`usuario_perfil.id`:** hoy es el id del usuario en Supabase. Con Keycloak pasa a ser el id del usuario en Keycloak (el `sub`, que es un UUID). Las filas de `bitacora`, `sesion` y `consulta` apuntan a ese id por clave foránea (`V2`, `V3`, `V4`). **En una base nueva no importa**; si hubiera que conservar una base con usuarios de Supabase, hace falta una migración de ids (no es el caso del MVP: no hay base que conservar, ADR-0021 punto 4).
5. **Variables nuevas** (en el `.env`, nunca en el repositorio, regla 8): `KEYCLOAK_URL`, `KEYCLOAK_REALM`, `KEYCLOAK_CLIENT_ID`, `KEYCLOAK_CLIENT_SECRET`. Las de Supabase Auth (`AUTH_URL`, `AUTH_APIKEY`, `AUTH_ADMIN_CLAVE`) dejan de usarse con `AUTH_PROVEEDOR=keycloak`.
6. **TLS:** si el Keycloak tiene un certificado de una CA institucional, la JVM tiene que confiar en esa CA (un *truststore* propio montado en el contenedor, o la CA agregada a la imagen). Nunca desactivar la verificación del certificado.
7. **Spring Security, el token de la app, `Acceso`, la sesión, el bloqueo, la bitácora y el contrato: no cambian.**

### 3.3 Cómo se mapean los roles (PA #38b, sin elegir)

Hoy el rol vive en `usuario_perfil.rol` y la API lo lee en cada pedido. El rol nunca sale del token de la app.

| | **R-a: los roles siguen en la base de la API** | **R-b: los roles se definen en Keycloak** |
|---|---|---|
| Dónde | `usuario_perfil.rol`, como hoy | **Roles del cliente** `movil-buscador-api`: `agente`, `revisor`, `supervisor`. Se recomiendan roles del cliente y no del *realm*, para no chocar con los roles institucionales del MININTER |
| Cómo llega a la API | Sin cambios | En el login, la API lee el rol del *access token* de Keycloak (`resource_access.movil-buscador-api.roles`), **validando antes su firma** con el JWK Set del *realm* (no basta con decodificarlo), y lo copia a `usuario_perfil` |
| Regla de un solo rol (ADR-0003) | Ya la garantiza el `CHECK` de la tabla | Si el usuario tiene **0 o más de 1** de los tres roles, el login se rechaza. Hace falta un código de error en el contrato de HU-01 (LEAD) |
| Cambio de rol | Volver a correr el script (ADR-0003) | Desde la consola de Keycloak. Rige en el **próximo login**: una sesión abierta conserva el rol que tenía. Eso no queda en nuestra bitácora |
| Quién administra | El proveedor, por script | Quien administre el *realm* |
| Costo extra sobre R-a | — | Unos 0,5 días de DEV más y pruebas de 0, 1 y 2 roles |

En el patrón 2, con R-b, la API leería el rol del token de Keycloak en **cada pedido** y ya no de la base, y cambiaría el ADR-0003 (punto 4).

### 3.4 Alta de usuarios

- **R-a o R-b, variante propia:** el comando `cargar-usuarios` crea los usuarios por la **API de administración de Keycloak** (`/admin/realms/{realm}/users`) en lugar de `/admin/users` de GoTrue, con una cuenta de servicio del *realm* que solo pueda administrar usuarios, y les pone la clave de `CLAVE_USUARIOS_PRUEBA`. La alternativa es importar un *realm* exportado **sin claves** y poner las claves por el comando. Nada con secretos en el repositorio (regla 8).
- **Variante del MININTER:** los usuarios los da el MININTER. El comando solo escribe `usuario_perfil` (con el `sub` que corresponda) o no hace nada, según R-a o R-b.

## 4. Las dos variantes

### 4.1 Keycloak del MININTER

- **Qué hace falta de ellos:** que el ambiente llegue a su Keycloak por la red (HTTPS); un cliente confidencial registrado con solo *Direct Access Grants*; su CA si es institucional; y **usuarios de prueba que no sean personas reales** (regla 8), con nombres que calcen con el formato del usuario (§5).
- **Qué se gana:** altas, bajas y la política de claves son del MININTER, y la brecha 4 (TECH-DESIGN) se cierra en buena parte. No hay un contenedor más que operar.
- **Qué no controlamos:** la detección de fuerza bruta, la política de MFA, las acciones requeridas y la disponibilidad de su Keycloak (R1, R2, R3).
- **Esfuerzo:** no se puede estimar sin las respuestas de la §8. Una vez que hay acceso y cliente, el código es el mismo de la variante propia sin el contenedor: unos **1 a 1,5 días de DEV**, **1 del TESTER** y **0,5 del LEAD** (supuesto del ARCH; no lo reestimó el DEV). Más el tiempo de espera del MININTER, que no depende de nosotros.

### 4.2 Keycloak propio en el ambiente del demo

- **Qué es:** el contenedor oficial de Keycloak en el compose, en la red interna y **sin puerto público** (la API es su único cliente). Su base: una base o esquema aparte en el mismo Postgres, con su propio usuario, sin permisos sobre las tablas de la API (ADR-0012). La consola de administración, solo por túnel o por la red interna, nunca publicada en NGINX.
- **Configuración reproducible:** el *realm* se importa al arrancar desde un JSON versionado **sin secretos** (sin claves de usuarios ni secreto del cliente); el secreto del cliente y la clave del administrador vienen de variables de entorno.
- **Recursos:** unos **512 MB a 1 GB** más de RAM (ADR-0020). Con la API en Java son **dos JVM** en el servidor. En el VPS de 4 vCPU y 8 GB alcanza; en el mínimo de 2 vCPU y 4 GB del PA #42, junto con la JVM de la API (~512 MB) y el motor, **no lo veo viable** sin medir (NO VERIFICADO; la carga B2 con Java da el dato, INFORME-VIABILIDAD §4.6).
- **PA #3:** sigue como hoy, usuarios por script, sin pantalla de administración. La consola de Keycloak sirve para operar, y lo que se haga ahí **no queda en nuestra bitácora**.
- **Esfuerzo:** unos **2 a 3 días de DEV** (contenedor, *realm*, comando de carga e implementación), **1 a 1,5 del TESTER** y **0,5 del LEAD**. Es el número del ADR-0020, que se hizo para Python. Con Java no veo motivo para que cambie (el código que se toca es el mismo en tamaño: `SupabaseAuth.java` tiene 152 líneas y `CargarUsuarios.java` es la otra pieza), pero **no está reestimado** por el DEV.

### 4.3 El patrón 2 sobre cualquiera de las dos

Suma **unos 3 a 4 días** (ADR-0020, alternativa A): `flutter_appauth`, la pantalla AUTH-01, los contratos de HU-01 y HU-02, la bitácora con los eventos de Keycloak y Spring Security como *resource server* con `issuer-uri`. En la API:

- `spring.security.oauth2.resourceserver.jwt.issuer-uri` (o `jwk-set-uri`) del *realm*, con algoritmo RS256.
- Validar emisor, vencimiento y **audiencia** (que el token sea para esta API; en Keycloak hace falta un *audience mapper*).
- El `AuthenticationEntryPoint` y el `AccessDeniedHandler` siguen devolviendo el formato de error del contrato (ADR-0021, punto 3).
- La app necesita llegar a Keycloak por la red (hoy solo llega a NGINX), y la regla del `network_security_config` (ADR-0017, regla 4) se extiende a ese dominio.

## 5. Qué cambia en la app

- **Patrón 1:** nada en el código ni en el contrato. **Salvo una condición:** hoy la API rechaza sin consultar cualquier usuario que no calce con `^[a-z0-9][a-z0-9._-]{0,63}$` (`SupabaseAuth.java:33`). Si el MININTER usa usuarios con `@` (correos), mayúsculas significativas u otros caracteres, hay que cambiar esa regla en la API, en el contrato de HU-01 y, si la app valida el formato antes de enviar, en la app. Con usuarios del estilo `agente1`, un DNI o un CIP, no cambia nada.
- **Patrón 2:** cambia el login completo (§4.3).

## 6. Riesgos

| # | Riesgo | Variante | Qué se hace |
|---|---|---|---|
| R1 | **El *grant* `password` no funciona con MFA.** Si el *realm* del MININTER exige OTP o WebAuthn a todos, el patrón 1 no sirve y hay que ir al patrón 2 (+3 a 4 días) | MININTER | Preguntarlo antes (P2). Es lo que más cambia el costo |
| R2 | **El bloqueo del MININTER se dispara con nuestros intentos.** Si su detección de fuerza bruta está encendida, los intentos fallidos en la app bloquean la **cuenta institucional** del usuario en todos sus sistemas, y Keycloak responde `invalid_grant` igual que con una clave incorrecta: nuestra API no sabe que está bloqueada en Keycloak | MININTER | Preguntarlo (P3). Que el umbral de nuestra API sea menor que el suyo, para que bloqueemos nosotros primero |
| R3 | **Su Keycloak no está disponible** (red, mantenimiento): nadie entra a la app. La API responde `SERVICIO_NO_DISPONIBLE`, nunca un resultado (regla 7) | MININTER | Documentarlo; no hay plan de contingencia en el MVP |
| R4 | **Datos personales en la bitácora.** Con usuarios reales del MININTER, el `usuario` que se registra en la bitácora deja de ser sintético | MININTER | Usuarios de prueba que no sean personas (regla 8, ADR-0020) |
| R5 | **Dos JVM en el servidor mínimo** (2 vCPU, 4 GB) | Propia | Medir con la carga B2 en Java antes de prometerlo |
| R6 | **El *grant* `password` está desaconsejado** (OAuth 2.1) y Keycloak podría dejar de ofrecerlo en una versión futura (NO VERIFICADO) | Las dos | Es la razón para recomendar el patrón 2 en producción (brecha 4) |
| R7 | **El cierre de la sesión de Keycloak falla** y quedan sesiones abiertas en Keycloak (inofensivas para la app, pero ocupan memoria y aparecen en su consola) | Las dos | Log sin datos, como hoy con Supabase; vencen solas por la política del *realm* |
| R8 | **Un cambio de rol en Keycloak (R-b) no queda en nuestra bitácora** | Las dos, con R-b | Registrar en la bitácora el rol copiado en cada login (el evento de login ya lleva `rol`) |
| R9 | **Nada de esto está probado.** Las rutas de los endpoints y los códigos de error de Keycloak salen de su documentación, no de una corrida | Las dos | NO VERIFICADO hasta construirlo |

## 7. Lo que no cambia en ninguna variante

- Los tres roles y la separación entre quien consulta y quien revisa (ADR-0003).
- Postgres, el esquema de la API y la bitácora blindada (ADR-0012, ADR-0021).
- El motor, los simuladores y los umbrales.
- En el patrón 1: el contrato, la app, el token de la app y Spring Security.

## 8. Preguntas abiertas (para el MININTER, vía PM; y para el humano)

| # | Pregunta | Para quién | Qué decide |
|---|---|---|---|
| P1 | ¿Keycloak del MININTER o propio? (PA #38a) | MININTER | La variante |
| P2 | ¿Su *realm* exige MFA? ¿Permite un cliente con *Direct Access Grants*? | MININTER | Patrón 1 o 2 (R1) |
| P3 | ¿Su detección de fuerza bruta está encendida y con qué umbral? | MININTER | R2 |
| P4 | ¿Los roles se definen en Keycloak? (PA #38b) ¿Qué forma tienen los nombres de usuario? | MININTER | R-a o R-b; la regla del usuario (§5) |
| P5 | ¿Se deja ya la interfaz `VerificadorCredenciales` en la API en Java (ADR-0020, punto 2)? Es un cambio interno y chico, pero el contrato de la reescritura no lo pide | Humano, vía PM y LEAD | **Decidido: sí** (humano vía PM, 2026-12-02). El LEAD se la encarga a DEV-B |
| P6 | ¿Agrego en el ADR-0021 (rama `arch-api-java`) la precisión de la §2 (la frase del JWK Set vale solo para el patrón 2)? | Humano, vía PM | **Decidido: sí** (2026-12-02). Hecho en `arch-api-java` `74d6d2a` |

## Registro de cambios

| Versión | Fecha | Cambio |
|---|---|---|
| v1 | 2026-12-02 | Documento inicial (encargo del PM) |
| v1.1 | 2026-12-02 | P5 y P6 decididas por el humano (sí y sí) |
