# Revisión ARCH — PA #42: qué pedir si el MININTER exige instalar en su ambiente

- **Rol / fecha:** ARCH, 2026-12-01. Encargo del PM aprobado por el humano.
- **Base:** PRD `f4c9a16`, PA #42 (y #8); `infra/docker-compose.yml`, `infra/docker-compose.vps.yml`, `services/*/Dockerfile`, `scripts/desplegar.ps1`, `docs/despliegue/MANUAL-DESPLIEGUE.md`; ADR-0008, 0009, 0018, 0019, 0020; ENCARGO-HU-05 M-29.
- **Estado:** propuesta para el PM. Los cambios al PRD los hace el PM si el humano los aprueba.
- **Actualización 2026-12-02:** al final, la sección "Cambios por la API en Java" ([ADR-0021](../adrs/0021-api-java-spring-boot.md) aceptado). Lo de arriba queda como se aprobó el 2026-12-01.

## Resumen

La lista del PA #42 está bien orientada y **no sobra ningún punto**. **Faltan cuatro cosas que pueden bloquear la instalación** (1 a 4) y cuatro precisiones (5 a 8). El supuesto del PA #42 ("la instalación es posible sin Supabase en la nube, pero no sin Docker") es correcto en lo técnico, con una precisión: hoy **no existe** un compose para ese caso (punto 5).

## Lo que falta (puede bloquear)

1. **Salida a internet durante la construcción.** Hoy todo se construye **en el servidor** y necesita salir a internet:
   - Docker Hub, para las imágenes base: `python:3.12-slim`, `postgres:17`, `supabase/gotrue`, `nginx` y `certbot` (`infra/docker-compose*.yml`, `services/*/Dockerfile`);
   - PyPI, para el `pip install` de las tres imágenes de Python;
   - GitHub, para los modelos de opencv_zoo que el `Dockerfile` del motor descarga y verifica por SHA-256;
   - GitHub, para el código: `scripts/desplegar.ps1` hace `git fetch` desde `origin`.

   Muchos ambientes del Estado **no tienen salida** o la tienen por un proxy. **Hay que preguntar:** ¿el servidor sale a internet (directo o por proxy, y a qué dominios)? ¿Tienen un registro de imágenes interno (Harbor, Nexus) o un espejo de PyPI? Si no hay salida, la alternativa es **llevar las imágenes ya construidas** (`docker save` / `docker load`, con su SHA-256) y el código en un paquete. Eso cambia el manual y el script; es trabajo del DEV que hoy no está en el plan.

2. **Docker Engine, y no un equivalente.** El punto (a) pide "Docker y docker compose permitidos". Hay que pedir además **la versión** y confirmar que es **Docker Engine con el plugin compose v2**. En ambientes RHEL es común que solo permitan **Podman**: con `podman compose` el compose actual **NO ESTÁ VERIFICADO** (perfiles, `depends_on` con `condition`, healthchecks).

3. **Copias de respaldo y snapshots de la máquina virtual.** En su ambiente, la galería de la demo tendría **fotos reales de 2 personas** (datos biométricos, ADR-0008): para K3 el motor del servidor carga la galería con SIM-P-0019 y SIM-P-0020 (M-29). Si la plataforma del MININTER saca **snapshots o copias automáticas** de la máquina, esas fotos quedan fuera del borrado con acta. **Hay que pedir:** qué copias saca su plataforma, si se pueden excluir el volumen o la máquina, y cómo se destruyen al cierre.

4. **Borrado al cierre y acta de eliminación en su ambiente.** El MVP termina con un acta de eliminación del ambiente y de las fotos (ADR-0008; `MANUAL-DESPLIEGUE.md` §9). En una máquina del MININTER **el proveedor no controla el borrado**. **Hay que pedir:** quién ejecuta el borrado, quién firma el acta, en qué fecha, y si el ambiente queda vivo después del 30-dic (y bajo la responsabilidad de quién, PA #10).

## Precisiones a lo que ya está

5. **(b) Base y autenticación.** El compose sí trae `db` (Postgres 17) y `auth` (GoTrue), pero **marcados como "SOLO para desarrollo y pruebas"** (`infra/docker-compose.yml`), y el overlay del VPS los **quita** y usa Supabase. Para su ambiente hace falta un **overlay nuevo** (base y Auth locales, certificado de su CA en lugar de certbot, sin Let's Encrypt), más un apartado del manual y una prueba de punta a punta. Estimado del ARCH, a validar por el LEAD: unos 1 a 1,5 días de DEV y 0,5 de TESTER. Si además exigen **su Keycloak**, ya no es una pregunta sino construcción: unos 3 días (ADR-0020, evaluación PA-37-39), y no cabe sin recortar alcance.

6. **(a) Recursos.** Las 2 vCPU, 4 GB y 40 GB salen del VPS, que **no** corre la base ni Auth. Con `db`, `auth`, `api`, `motor` (OpenCV), `simuladores` y `proxy` en la misma máquina, 4 GB puede quedar justo. Propuesta: **pedir 4 vCPU y 8 GB** y aceptar 2 y 4 como mínimo. El consumo real **NO ESTÁ VERIFICADO**: el DEV puede medirlo con `docker stats` en el compose local durante la prueba de carga del 3-dic (M-31 B2).

7. **(c) Red de los teléfonos.** Agregar: si la red de los teléfonos bloquea los dominios de Google, la telemetría de ML Kit (`firebaselogging.googleapis.com`) no sale. El OCR y la calidad facial siguen funcionando, porque los modelos van empaquetados (ADR-0017); lo de "funciona con la red presente y Google bloqueado" sigue sin verificar (brecha 10). No hay que pedirles nada; es un dato para la conversación del PA #31.

8. **(g) Datos.** Agregar que el **consentimiento firmado de las 2 personas** (ADR-0008 §2) tiene que cubrir que sus fotos se guarden en el ambiente del MININTER, no solo en el del proveedor. Hay que revisar el texto firmado antes de cargar la galería allí; si no lo cubre, se pide una ampliación firmada. Esto lo revisa el humano, no el MININTER.

## Lo que no sobra, pero se puede acortar

- **(e) "si aceptan imágenes de Python (PA #37)"** repite el PA #37. Se puede dejar como referencia a ese punto, sin preguntarlo dos veces. *(Redacción reemplazada el 2026-12-02: ver el punto 3 de "Cambios por la API en Java".)*
- **(h) plazo de 10 días:** es razonable si la salida a internet y Docker están (puntos 1 y 2). Sin salida a internet, sumar el trabajo de llevar las imágenes construidas.

## Texto sugerido para agregar al PA #42

> (i) **Salida a internet del servidor** (Docker Hub, PyPI, GitHub), directa o por proxy, o un registro de imágenes interno; si no hay salida, se llevan las imágenes construidas. (j) **Docker Engine con compose v2** (versión), no Podman. (k) **Copias y snapshots** de la máquina: si existen, cómo se excluyen o destruyen, porque la galería de prueba tiene fotos de 2 personas. (l) **Cierre:** quién borra el ambiente y firma el acta de eliminación, en qué fecha, y si el ambiente sigue después del 2026-12-30.

## Cambios por la API en Java (2026-12-02, [ADR-0021](../adrs/0021-api-java-spring-boot.md) aceptado)

Base: [evaluación PA #37](../evaluaciones/PA-37-api-java-reestimacion.md), §5.1 y §5.2. El compose, el *Dockerfile* y el manual cambian recién con el contrato del LEAD y el trabajo del DEV. Esto dice qué cambia **en lo que hay que pedirle al MININTER**.

1. **Punto 1 y texto (i), salida a internet.** La imagen de Python **ya no es la de la API**:
   - `api` y `herramientas` pasan a una imagen de Java: se construye con Maven y Temurin 21 JDK y corre con Temurin 21 JRE, con la versión fijada.
   - `python:3.12-slim` queda solo para el **motor y los simuladores**. PyPI se usa para esas **dos** imágenes, no para tres.
   - Se suma **Maven Central**, porque la imagen de la API baja sus dependencias al construir en el servidor.
   - Docker Hub, GitHub (modelos del motor y código) y la alternativa sin salida (`docker save` / `docker load`) no cambian.
   - **Texto sugerido para (i):** "(Docker Hub, PyPI, **Maven Central**, GitHub)". Si hay registro interno, que sea también **espejo de Maven** (Nexus y Artifactory lo son), además de PyPI.
2. **Punto 6, recursos.** La JVM usa más memoria que la API en Python. El tope previsto es de unos 512 MB (`JAVA_TOOL_OPTIONS`). Sigue la propuesta de **4 vCPU y 8 GB**. Con el mínimo de 2 vCPU y 4 GB, con `db`, `auth`, la JVM y el motor en la misma máquina, el margen es menor: **NO VERIFICADO**. La corrida medida de B2 (`934124b`) fue con Python y no midió la memoria. Propuesta: medirla con `docker stats` cuando se repita B2 con Java. Hasta entonces, **no bajar el mínimo** del PA #42 (a).
3. **Punto (e), "si aceptan imágenes de Python (PA #37)".** Ya no corresponde como pregunta de stack. La API es Java, y la adenda del PM (2026-12-02) dice que **no se pide** la aceptación escrita del motor y los simuladores en Python. Pero en su servidor van a correr **las dos** clases de imagen: Temurin para la API y Python para el motor y los simuladores. Si su política de endurecimiento solo permite imágenes base aprobadas, eso bloquea igual. **Decisión del humano (2026-12-02, vía PM): opción (a).** El PRD (`hu-05` `4707fbd`) dice ahora en (e): "qué imágenes base de contenedor permiten: la API usa Temurin 21 (Java) y el motor y los simuladores, Python 3.12". Las opciones eran:
   - **(a)** cambiar el final de (e) por "y qué imágenes base permiten (la instalación usa Eclipse Temurin 21 para la API y Python 3.12 para el motor y los simuladores)". Es un dato de instalación, no un pedido de aceptación del stack. **Recomendada; elegida.**
   - **(b)** quitar la referencia y no mencionar las imágenes. El riesgo es enterarse en la instalación.
4. **Punto (e), escaneo de vulnerabilidades.** Si el MININTER escanea dependencias, ahora hay **dos ecosistemas**: Maven (`pom.xml` con versiones fijas) y PyPI (motor y simuladores). No cambia lo que se pide; cambia el trabajo si el escaneo encuentra algo.
5. **Punto 5, overlay con base y Auth locales.** No cambia: es configuración del compose, y la API en Java lee las mismas variables (`DATABASE_URL` y `MIGRACION_DATABASE_URL` siguen como `postgresql://…`). Una precisión: el overlay se escribe **después del corte**, contra la API en Java, para no hacerlo dos veces. El estimado de 1 a 1,5 días no se reestimó. Con su Keycloak, el cambio en la API es configurar Spring Security con su JWK Set (ADR-0021, punto 3). Los 3 días del PA-37-39 se estimaron para Python y **no se reestimaron**.
6. **Puntos 2, 3, 4, 7 y 8, y (h) plazo.** No cambian. Para (h): si el ambiente del MININTER llega antes del veredicto de Java, se instala con Python y después se reemplazan solo `api` y `herramientas`, como en el VPS ([evaluación PA #37](../evaluaciones/PA-37-api-java-reestimacion.md), §5.3, orden).

**Lo que el PM llevaría al PRD, si el humano lo aprueba:** "Maven Central" en (i); la opción (a) o (b) para el final de (e); y la nota de que el mínimo de 2 vCPU y 4 GB queda sin verificar con la JVM. **Estado (2026-12-02):** (e) ya está en el PRD con la opción (a) (`4707fbd`). "Maven Central" en (i) y la nota sobre el mínimo de 2 vCPU y 4 GB (sin verificar con la JVM; lo confirma el LEAD con la imagen de Java) se aplicaron con la aprobación del humano (`hu-05` `89c7808`). **Los tres puntos están aplicados en el PRD.**
