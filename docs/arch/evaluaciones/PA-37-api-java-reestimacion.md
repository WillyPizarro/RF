# Evaluación: API en Java 21 con Spring Boot. Reestimación, equivalencia, cronograma e impacto en el despliegue (PA #37)

**Rol / fecha:** ARCH, 2026-12-02. Encargo del PM del 2026-12-02. Es solo documental: no cambia el PRD, los contratos ni el código.
**ADR:** [ADR-0021](../adrs/0021-api-java-spring-boot.md) (**aceptado el 2026-12-02** con las decisiones D1 a D4, §6), que reemplaza al ADR-0019 en lo que toca a la API y al ADR-0012.
**Estimados:** son días de trabajo de un agente, contados como días corridos, igual que en la [evaluación del stack del 24-nov](PA-37-39-stack-mininter.md). Son del ARCH y **los valida el LEAD**.
**Fuentes:** rama `hu-05` en `ea52661`, medida con `wc -l` el 2026-12-02. Las líneas de código citadas son de `services/api/`.

## 0. Resumen

| Tema | Resultado |
|---|---|
| Tamaño de la API | 2.817 líneas en `app/` más 335 de migraciones (en el ADR-0019, el 24-nov, eran unas 2.570 líneas de API y simuladores juntos) |
| Reestimación | **DEV: 14 días (de 12 a 17). TESTER: de 3,5 a 5. LEAD: unos 3.** Aparte, HU-09: DEV 2,5, TESTER 1,5 a 2, LEAD 1,5 |
| ¿Las pruebas sirven sin cambios? | **No todas.** Las aserciones sí, pero el arnés ejecuta `python` dentro del contenedor `api` en 5 lugares, y 3 pruebas llaman a comandos de Python. Ver §2 |
| Supuesto del PM (cerrar HU-05 y HU-06 en Python y después reescribir) | **Se confirma**, con un ajuste: el arnés de pruebas se adapta antes, y se verifica con la API en Python, para que la equivalencia se mida bien (§3) |
| ¿Entra al 30-dic? | **Con un DEV, la estimación central llega justo, sin margen, y sin contar el trabajo del VPS. La pesimista no llega.** Opciones de recorte con días en §4. **El humano eligió R3 y R4** (segundo DEV solo para Java; el 2-ene queda solo como reserva y el plan apunta al 30-dic; HU-09 sigue): plan en §4.4 |
| Despliegue y B4 | Cambian la imagen y el *healthcheck* de `api`, los comandos de `herramientas`, `desplegar.ps1`, el manual, la carga B2 y varias filas del B4 (§5) |

## 1. Reestimación

### 1.1 Por bloque (DEV)

La medida es Python de hoy. Spring necesita más líneas por la misma función (clases de datos, configuración, manejo de errores). Por eso el estimado se escala desde los días por línea del ADR-0019, con una reserva para los casos borde de equivalencia.

| Bloque | Módulos de Python (líneas) | Qué tiene de delicado | DEV (días) |
|---|---|---|---|
| Base | `main` 56, `config` 98, `errores` 105, `traza` 46, `salud` 57, `bd` 33, `registro` 32, `simuladores` 13 (440) | Formato de error idéntico también en 404, 405, 415 y 422, y en los pedidos que Tomcat rechaza. `X-Id-Traza` y `no-store` en toda respuesta. Logs JSON. `/openapi.json` servido desde el archivo publicado. Las URL de la base, convertidas a JDBC | 2 |
| Migraciones | `migrar` 60, más las 4 revisiones de Alembic (335) | Traducir V1 a V4 a SQL de Flyway, la clave de `api_app` como parámetro y la comprobación de la versión del esquema en el VPS | 1 |
| Sesión y acceso (HU-01, HU-02) | `auth` 206, `sesion` 207, `supabase_auth` 128, `perfil` 14, `cargar_usuarios` 66, `bitacora` 61 (682) | Spring Security con el token propio, filtro de la sesión en la base, bloqueo, inactividad, la bitácora de la sesión y la carga idempotente de usuarios | 2,5 |
| Placa y bitácora (HU-03, HU-07) | `placas` 221, `fuente_placas` 111, `consultas` 122, `consulta_bitacora` 201 (655) | Motivo obligatorio, formato de placa configurable, *timeout* y un reintento, filtros y orden de la bitácora | 2 |
| Rostro (HU-05) | `rostro` 295, `cliente_motor` 154, `captura` 111 (560) | *Multipart* en memoria (que nada vaya a disco), validación estricta de la respuesta del motor, regla 7, AES-GCM con el mismo formato, purga programada y los bytes sin tocar | 2,5 |
| Revisión (HU-06) | `revisiones` 420 | Concurrencia (dos revisores a la vez; la prueba `en_paralelo`), que un agente no revise su propia consulta (ADR-0003), la imagen con `no-store` y el vencimiento | 2 |
| Cierre | — | Pasar la suite completa a verde, revisar las diferencias de validación con Pydantic, el compose, `herramientas`, `desplegar.ps1`, el informe del DEV | 2 |
| **Total** | **2.817 + 335** | | **14 (de 12 a 17)** |

El rango está abierto hacia arriba por tres motivos:

- la equivalencia exacta de los errores y de la validación;
- la concurrencia de HU-06;
- que el DEV no conozca todavía el arnés con Java. Cada corrida completa de la suite tarda unos 10 minutos (va en segundo plano).

### 1.2 TESTER y LEAD

| Rol | Trabajo | Días |
|---|---|---|
| TESTER | Adaptar el arnés (§2): pedidos desde la red interna sin el Python de `api`, el entorno leído con `docker inspect`, la búsqueda del JPEG sin Python en `api`, los comandos de migración y de carga | 1,5 |
| TESTER | **Correr el arnés adaptado contra la API en Python** y mostrar que da el mismo resultado: así queda probado que el cambio del arnés no altera nada | 0,5 |
| TESTER | Pruebas nuevas de los riesgos propios de Java: nada en `/tmp` ni en el directorio de *multipart* después de una consulta; validación de casos borde (claves duplicadas, números como texto, campos de más); errores sin traza de la pila ni HTML; nada de Actuator expuesto | 1 |
| TESTER | Corridas completas con Java y clasificación de los rojos junto con el LEAD | 0,5 a 1 |
| TESTER | Volver a medir la carga B2 con Java (mismo guion que `934124b`) | 0,5 |
| **TESTER, total** | | **de 3,5 a 5** |
| LEAD | Contrato de la reescritura: equivalencia (la suite es el criterio), tabla de reglas de validación, formato de AES-GCM, comandos nuevos de `herramientas`, decisiones D1, D2 y D4 del ADR-0021 | 1 |
| LEAD | Arbitrar los rojos durante la reescritura | 0,5 a 1 |
| LEAD | Veredicto | 1 |
| **LEAD, total** | | **unos 3** |
| ARCH | Revisar el contrato de la reescritura contra el ADR-0021 y actualizar TECH-DESIGN, los diagramas y el B4 cuando se acepte | 0,5 |

### 1.3 HU-09 (aviso simulado al 105), sin cambios de alcance

Tiene una parte en la API: un *endpoint* que solo registra `AVISO_105_SIMULADO` y rechaza un segundo aviso para la misma consulta (ADR-0016, punto 5). **Ese *endpoint* se construye directamente en Java**, para no hacerlo dos veces. La app en Flutter no depende del lenguaje de la API.

| Rol | Días |
|---|---|
| DEV | 2,5 (app, *endpoint* y la prueba en el S23 con GPS adentro y afuera) |
| TESTER | de 1,5 a 2 |
| LEAD | 1,5 (contrato y veredicto) |

## 2. ¿Las pruebas de `services/api/tests/` sirven sin cambios para medir la equivalencia?

**Las aserciones, sí. El arnés, no del todo.**

Las pruebas hablan con la API por HTTP (`conftest.py`, líneas 1 a 4) y leen la base con `psql` en el contenedor `db`. Eso no depende del lenguaje. Pero el arnés **usa el intérprete de Python que hoy está dentro del contenedor `api`**, y una imagen de Java no lo tiene.

### 2.1 Lo que no sirve tal como está

| # | Dónde | Qué hace hoy | Por qué falla con Java | Cambio propuesto (lo decide el TESTER) |
|---|---|---|---|---|
| 1 | `red_interna.py` líneas 142 (`lote`) y 169 (`asegurar_config_base`) | Corre los pedidos HTTP con `docker compose exec -T api python -c …` y lee el entorno del contenedor con `python` | No hay `python` en `api`. **Afecta a casi todas las pruebas de integración de HU-01, 02, 03, 05, 06 y 07** | Correr el mismo "trabajador" en un contenedor de Python dentro de la red `interna` (un servicio de pruebas en un *override* fuera del repositorio, como ya se hace con `motor-doble`) y leer el entorno con `docker inspect` |
| 2 | `test_hu06_revision.py` línea 121 (`en_paralelo`) | El mismo trabajador, en hilos, dentro de `api` | El mismo motivo | El mismo cambio |
| 3 | `conftest.py` línea 266 (`get_en_red`, `desde="api"`), que usa `test_contrato_openapi.py` | GET a `http://api:8000/openapi.json` desde `api` | El mismo motivo | Hacer el GET desde el contenedor de pruebas |
| 4 | `test_hu05_rostro.py` líneas 503 a 543 (`_BUSCAR`, `test_no_candidato_no_deja_nada`) | Recorre todo el sistema de archivos de `api` con Python, buscando la marca del JPEG | El mismo motivo. **Y la prueba es más importante con Java**: Tomcat escribe el *multipart* a disco por defecto | `docker export` (o `docker cp`) del contenedor `api` y búsqueda de la marca en el anfitrión. La aserción no cambia |
| 5 | `test_hu01_bitacora_config.py` línea 148 | `run --rm api python -m app.cargar_usuarios` | El comando no existe en Java | El comando nuevo que fije el contrato (por ejemplo `cargar-usuarios`). La aserción (idempotente, sin imprimir la clave) no cambia |
| 6 | `test_hu07_bitacora_db.py` líneas 118 y 119 | `run --rm api alembic upgrade head` con `MIGRACION_DATABASE_URL` | Con Flyway, el comando cambia | El comando `migrar` nuevo. Las aserciones (tabla, columnas, permisos, trigger, sin imprimir la clave) no cambian. Con la decisión D2-B (mantener Alembic) cambia el servicio, no el comando |
| 7 | `infra/docker-compose.yml`: `../services/api/tests:/app/tests:ro` en `api`, y `fuera = (…, "/app/tests")` en `_BUSCAR` | La API tiene montadas las pruebas | En Java no hace falta. Si el montaje se quita, la exclusión queda sin efecto | El montaje se quita del servicio `api` (DEV) y la exclusión sigue siendo inofensiva |

### 2.2 Lo que sirve sin cambios, siempre que Java cumpla el contrato

- **`test_contrato_openapi.py`:** solo si la API sirve el archivo publicado tal cual (ADR-0021, punto 2). Con un OpenAPI generado por springdoc fallaría.
- **`test_logs.py`:** la prueba ya ignora las líneas que no son JSON (como el arranque de la JVM). Exige `id_traza` en una línea JSON y que no aparezca ningún secreto.
- **`test_salud.py`:** `version` tiene que ser semver.
- **`test_dependencias.py`:** el 503 con la misma forma.
- **`test_errores.py`**, **`test_hu04_sin_cache.py`** (`no-store` en toda respuesta), **`test_proxy_nginx.py`**, **`test_compose_vps.py`** y **`test_despliegue_vps.py`**: este último corre contra el VPS.
- **`test_hu05_motor_doble.py`** y el doble del motor: son Python, pero viven fuera de `api`.

### 2.3 Lo que la suite no cubre y la reescritura puede romper sin que se vea

Va como pruebas nuevas (§1.2) o como reglas en el contrato de la reescritura:

1. Casos borde de validación (Pydantic `strict` frente a Jackson): claves duplicadas, `"5"` frente a `5`, campos de más, texto con solo espacios (`pattern=r"\S"`), JSON con basura al final.
2. Archivos temporales de *multipart* y de Tomcat.
3. Que la API mande al motor **los mismos bytes** que recibió. Esto es la condición para no recalibrar: el `motor-doble` puede devolver el hash de lo que le llega y la prueba compararlo.
4. Los errores de Spring Security (401 y 403) con el formato del contrato.
5. La concurrencia de la purga con una decisión de revisión en curso.

## 3. Supuesto del PM: primero se cierran HU-05 y HU-06 en Python

**Se confirma**, por tres razones:

1. La sesión del bloque del 5-dic (H1 a H10, K2) y su veredicto tienen que probar **el código que el DEV entregó**. Reescribir antes mezclaría dos cambios y la evidencia del S23 no valdría para ninguno.
2. La versión en Python con el veredicto pasa a ser **la referencia ejecutable** de la equivalencia. Si el bloque produce arreglos, se hacen una sola vez en Python y después se portan.
3. Con un solo DEV, empezar Java antes no ahorra casi nada: el 4-dic es de preparación y el 5-dic de la sesión.

**Con un ajuste:** el TESTER adapta el arnés (§2.1) **antes** de que empiece la reescritura, en cuanto termine el informe del bloque, y lo corre contra la API en Python. Si no, el primer rojo con Java no dirá si falló la API o el arnés.

**Matiz (opción R3, §4):** con un segundo DEV, la base, las migraciones y HU-01, 02, 03 y 07, que ya tienen veredicto y no cambian en el bloque, sí podrían empezar el 3-dic sin riesgo para la evidencia de HU-05 y HU-06.

## 4. Cronograma hasta el 30-dic

### 4.1 Restricciones

- Sesión del bloque el 5-dic en Python, en el S23. Preparación el 4-dic.
- VPS, K3 y demo **sin fecha**: dependen de que el humano contrate el VPS, el dominio y Supabase (el tope era el 2-dic).
- HU-09 está en el MVP (con su parte de API). Keycloak va solo documentado.
- Hitos del cliente: 21-dic, 28-dic y entrega el 30-dic. Plazo máximo, 2-ene (PA #13).
- Fases de la evaluación del 24-nov: pruebas del 16 al 26-dic; despliegue y aceptación del 24 al 28-dic.
- Un DEV y un TESTER en paralelo, más el LEAD. Días corridos.

### 4.2 Plan base (un DEV, estimación central)

| Fechas | DEV | TESTER | LEAD |
|---|---|---|---|
| 2 y 3-dic | — | — | El humano decide D1, D2, D4 y la opción de §4.3. El LEAD escribe el contrato de la reescritura (1 día) |
| 4-dic | Preparación del bloque | Guion del bloque | Revisa la preparación |
| 5-dic | **Sesión del bloque en el S23 (Python)** | Sesión | Sesión |
| 6 y 7-dic | Arreglos del bloque en Python, si hay (0,5 a 1) | Informe del bloque y suite completa en Python | **Veredicto de HU-05 y HU-06** y PR (merge con el OK del humano) |
| 8 al 10-dic | Java: base, migraciones y sesión | **Arnés adaptado, corrido contra Python** (2 días) | Contrato de HU-09 (1 día) |
| 11 al 21-dic | Java: placa y bitácora, rostro, revisión y cierre | Pruebas nuevas de Java y de HU-09; corridas con Java | Arbitra los rojos |
| **21-dic** | **Fin de la reescritura (14 días, del 8 al 21)** | Corrida completa | — |
| 22-dic | HU-09 | Carga B2 con Java | **Veredicto de la API en Java** |
| 22 al 24-dic | HU-09 (2,5 días: *endpoint* en Java y app) | Pruebas de HU-09 | — |
| 25-dic | — | — | Veredicto de HU-09 |
| 25 al 28-dic | DESPLIEGUE-01 fase B con la imagen de Java, K3, evaluación biométrica y aceptación (**solo si el VPS existe**) | | |
| 29 y 30-dic | Documentos de entrega, Keycloak documentado, borrado y acta | | |

**Lectura del plan:**

- En la estimación central entra **sin un solo día de margen**. Y deja fuera el trabajo del VPS (fase B de DESPLIEGUE-01, de 1 a 1,5 días del DEV), que aparece cuando el humano contrate el VPS y compite con la reescritura.
- **Con la estimación pesimista (17 días), Java termina el 24-dic y HU-09 el 27-dic. No entra.**
- La demo al MININTER, si es antes del 22-dic, se haría con la API en Python. Funcionalmente es igual, pero el MININTER pidió Java "sin excepción". **Cerrado por la adenda del PM (2026-12-02): la demo se hace con la API en Java.**

### 4.3 Opciones (el ARCH no eligió; **decisión del humano D3, 2026-12-02: R3 y R4**)

| # | Opción | Qué libera o agrega | Consecuencia |
|---|---|---|---|
| R1 | **HU-09 fuera de la construcción del MVP**: queda definida y aprobada, y documentada | DEV 2,5, TESTER 1,5 a 2, LEAD 1,5. Unos **3 días de calendario** de margen | Se pierde una función que el humano agregó al MVP (decisión del 24-nov). Vuelve a quedar como en el escenario 1 original |
| R2 | **HU-09 solo en el celular, sin registro en la API** | DEV unos 1, TESTER 0,5, LEAD 0,5. Unos **1 a 1,5 días** | Cambia la regla del PRD ("el envío … queda en la bitácora") y el punto 5 del ADR-0016. Lo cambian el PM, el BA y el ARCH si el humano lo elige. El aviso deja de ser trazable |
| R3 | **Un segundo DEV (agente) solo para Java**, desde el 3-dic, con base, migraciones y HU-01, 02, 03 y 07. El primero sigue con el bloque, los arreglos, HU-09 y el VPS | Adelanta Java unos **4 a 5 días** (termina hacia el 16 o 17-dic). Cuesta +1 día del LEAD (dos encargos y coordinación) | Riesgo de choques en `services/api/` (depende de D4). El TESTER no gana nada: el arnés sigue esperando el informe del bloque. Más tokens |
| R4 | **Usar el plazo máximo, 2-ene** (PA #13) | **+3 días de calendario** | La entrega pasa del 30-dic al 2-ene. Hay que revisar si el cliente lo acepta sin otra gestión |
| R5 | **Pasar la evaluación biométrica K3 a después de la entrega**, documentada como pendiente | Unos 0,5 a 1 día de TESTER y DEV al final | Depende igual del VPS. La demo queda sin la verificación K3 en el S26 (decisión M-29) |

Las opciones se pueden combinar. Por ejemplo, R3 con R4 deja margen aunque la estimación sea la pesimista.

**Decisión del humano (2026-12-02, PRD PA #37 `7fa61e1`):** R3 y R4. HU-09 sigue en el MVP. No se eligieron R1, R2 ni R5. **Adenda del PM (2026-12-02):** R4 es solo reserva; el plan apunta al 30-dic.

### 4.4 Plan con R3 y R4 (decisión del humano)

Supuestos:

- **DEV-B** (segundo DEV, solo Java, en `services/api-java/`) empieza cuando el humano apruebe el contrato de la reescritura.
- **DEV-A** sigue con el bloque, los arreglos de HU-05 y HU-06 en Python, la app de HU-09 y el VPS.
- Mismos días por bloque que en §1.1. Son estimados del ARCH y los valida el LEAD.

| Fechas | DEV-A | DEV-B (Java) | TESTER | LEAD |
|---|---|---|---|---|
| 3-dic | — | — | — | Contrato de la reescritura y encargo de DEV-B; cambio de `AGENTS.md` (`services/api-java/`) |
| 4 y 5-dic | Preparación y **sesión del bloque (Python)** | Base y migraciones (Flyway V1 a V4) | Guion y sesión del bloque | Sesión del bloque |
| 6 y 7-dic | Arreglos del bloque en Python, si hay | Sesión y acceso (HU-01, HU-02) | Informe del bloque; suite en Python | **Veredicto de HU-05 y HU-06** y PR |
| 8 al 11-dic | HU-09 en la app (Flutter) | Placa y bitácora (HU-03, HU-07) | **Arnés adaptado, corrido contra Python** | Contrato de HU-09 (el *endpoint* va en Java) |
| 12 al 16-dic | VPS, fase B de DESPLIEGUE-01, cuando exista (en Python) | Rostro y revisión (HU-05, HU-06), portados desde la versión con veredicto | Pruebas nuevas de Java y de HU-09; corridas con Java | Arbitra los rojos |
| 17 y 18-dic | Apoyo y arreglos | *Endpoint* de HU-09 (0,5) y cierre: suite en verde (2) | Corrida completa; carga B2 con Java | — |
| **19 y 20-dic** | — | — | — | **Veredicto de la API en Java**; luego el de HU-09 |
| 21 al 28-dic | Corte: `api` en Java en el VPS (solo se vuelven a desplegar `api` y `herramientas`). **La demo va con la API en Java, después del corte.** K3, evaluación biométrica y aceptación (cuando exista el VPS) | Arreglos | Pruebas de aceptación | Cierre |
| 29 y 30-dic | Documentos de entrega, Keycloak documentado, borrado y acta. **Entrega el 30-dic**; del 31-dic al 2-ene solo como reserva (R4) | | | |

**Margen:**

- Con la estimación central, Java termina hacia el 18-dic y quedan unos 3 días antes de la fase de despliegue y aceptación. La entrega es el 30-dic; R4 (hasta el 2027-01-02) queda como reserva y no se usa en el plan.
- Con la pesimista (+3 días en DEV-B), Java termina hacia el 21-dic. El margen antes del 30-dic se consume, y R4 es la reserva para no recortar alcance.

**Riesgos propios de R3:**

- **Dos DEV en paralelo:** no se pisan, porque DEV-B trabaja solo en `services/api-java/` y DEV-A en `services/api/`, `apps/movil/` e `infra/`.
- **Cambios en el compose:** los toca solo DEV-A. DEV-B usa un *override* fuera del compose base hasta el corte.
- **Arreglos del bloque:** cada arreglo en Python que llegue después del 7-dic, DEV-B lo porta a Java. El LEAD los lista en el veredicto.
- **Costo del LEAD:** +1 día por los dos encargos y la coordinación (§4.3).

**Se descartan** por chocar con "sin excepción" o con la decisión del humano:

- una fachada en Java que reenvía a Python;
- dejar HU-05 o HU-06 en Python;
- dejar la reescritura fuera del MVP.

## 5. Qué cambia en DESPLIEGUE-01, el compose, la imagen y el B4

### 5.1 Imagen de `api` (DEV)

- **Dockerfile en dos etapas:**
  - *Build* con Maven y Temurin 21 JDK.
  - Ejecución con Temurin 21 JRE fijado por versión. Hoy el último parche es 21.0.13.1+2, sin `latest`.
  - Usuario sin privilegios, con el mismo UID 10001 de hoy.
  - Sin el código fuente ni las pruebas en la imagen.
- ***Healthcheck* sin `python`** (hoy usa `python -c urllib…`):
  - Con una herramienta que ya traiga la imagen (NO VERIFICADO si `curl` o `wget` vienen en el JRE elegido) o con una clase Java mínima.
  - `start_period` mayor por el arranque de la JVM.
- **Memoria:** `JAVA_TOOL_OPTIONS` con un tope (`-XX:MaxRAMPercentage` o `-Xmx`, unos 512 MB).
- **Directorio temporal en `tmpfs`** (ADR-0021, punto 5).
- **Al construir en el VPS** (`up --build`), la imagen descarga dependencias de Maven Central. Se suma a lo que ya baja desde PyPI para el motor y los simuladores, y a Docker Hub. Esto va al PA #42 (i), salida a internet del servidor.

### 5.2 Compose (`infra/docker-compose.yml` y `docker-compose.vps.yml`; DEV)

- **`api`:**
  - Durante la reescritura, el código Java vive en `services/api-java/` (D4). El compose base sigue construyendo `api` desde `services/api/` (Python) hasta el corte. Para correr la suite contra Java se usa un *override* con `build: ../services/api-java`. En el corte, el código Java pasa a `services/api/` (ADR-0021, punto 8).
  - Se quita el montaje `../services/api/tests:/app/tests:ro`.
  - **Las variables de entorno no cambian de nombre ni de formato**, incluidas `DATABASE_URL` y `MIGRACION_DATABASE_URL`, que siguen como `postgresql://…`.
  - Se agregan `JAVA_TOOL_OPTIONS` y el `tmpfs`.
  - La lista `FUERA_DE_LA_API` del VPS sigue igual.
- **`herramientas`:**
  - La misma imagen de Java.
  - Los comandos `python -m app.migrar` y `python -m app.cargar_usuarios` pasan a ser los que fije el contrato (por ejemplo, `migrar` y `cargar-usuarios`).
  - La comprobación de `test_herramientas_solo_con_su_perfil` no cambia.
- **El motor, los simuladores, NGINX, el certbot y la base no cambian.**

### 5.3 DESPLIEGUE-01 (contrato del LEAD; nueva versión)

- **§1, servicios:** la imagen de `api` es Java. El nombre del servicio, el puerto 8000 y las redes siguen iguales.
- **§3, base y Auth en Supabase:**
  - La migración con Flyway va por el *Session pooler*.
  - El `sslmode` de JDBC se deriva de la URL.
  - `JWT_SECRETO` tiene que tener al menos 32 bytes (ADR-0021, punto 3).
- **§4, secretos:** son los mismos. Se agrega la regla de que la JVM no imprime la configuración ni las URL.
- **§6, volver a desplegar:** cambian los comandos de `scripts/desplegar.ps1` (líneas 68 a 77) y de `docs/despliegue/MANUAL-DESPLIEGUE.md` (líneas 179 a 181).
- **§8, borrado al cierre:** no cambia.
- **Nada cambia para la app ni para la guía de probadores.**
- **Orden:** si el VPS llega antes del veredicto de Java, se despliega en Python. Después se vuelve a desplegar solo `api` y `herramientas`, sin tocar el motor ni la galería, para que K3 siga valiendo.

### 5.4 Informe de viabilidad B4 (rama `arch-viabilidad`, `66ee0db`)

No se toca en esta rama, porque vive en otra. Se aplica cuando el humano acepte el ADR-0021, junto con la §5 (biometría) después del 4-dic:

| Sección | Cambio |
|---|---|
| §0, fila "Stack" | Pasa de `PENDIENTE` (Python o Java) a: API en Java 21 con Spring Boot (ADR-0021), y motor y simuladores en Python |
| §4.2 | Se reemplaza "sujeto a que el MININTER acepte Python" y "si exige Java, de 8 a 10 días" por lo hecho en el MVP. Se mantiene la pregunta de si el MININTER acepta el motor y los simuladores en Python. El motor es la pieza que se reemplaza por un motor certificado (ADR-0019, punto 3) |
| §4.6, desempeño | Va con la medida B2 hecha con Java (§1.2) |
| §6, costos | Se quita la fila "API en Java (si no se acepta Python), 8 a 10 días de DEV". La reescritura pasa a ser un costo ya pagado en el MVP |
| §7, riesgos | Se agregan dos *runtimes* en operación (JVM y Python) y el riesgo de equivalencia de la validación |
| §9, decisiones del MININTER | No se pide la aceptación escrita del motor y los simuladores en Python (adenda del PM, 2026-12-02) |

### 5.5 Otros documentos del ARCH que cambian cuando se acepte

- **TECH-DESIGN:** el diagrama y la tabla de componentes ("API (FastAPI)"), la fila del ADR-0012 y la del 0019, y el riesgo del stack.
- **ADR-0001 y ADR-0009:** dicen "FastAPI" en el diagrama y en la lista de servicios. Se precisan con una nota que remite al ADR-0021, no se reescriben.
- **Diagramas de archify y SVG de `diagramas/osigp/`:** en esta rama, la etiqueta de la API se actualiza en los formatos FR-03 y FR-04 v0.4 (adenda del PM).

## 6. Decisiones del humano (2026-12-02, vía PM; PRD PA #37 `7fa61e1`)

| # | Pregunta | Decisión |
|---|---|---|
| D1 | Línea de Spring Boot | 4.1.x (hoy 4.1.3) |
| D2 | Migraciones | Flyway (V1 a V4 traducidas 1 a 1) |
| D3 | Opción de cronograma o recorte | R3 (segundo DEV solo para Java) y R4 como **reserva** (plazo máximo del 2027-01-02); el plan apunta al 30-dic. HU-09 sigue en el MVP |
| D4 | Dónde vive el código Java durante la reescritura | `services/api-java/`; el LEAD cambia `AGENTS.md`. En el corte reemplaza a `services/api/` |

**Adenda del PM (2026-12-02), que cierra las dos preguntas abiertas:**

| Tema | Decisión |
|---|---|
| R4 | Solo reserva. El plan apunta a la entrega del 30-dic |
| Demo | **Con la API en Java.** El corte va antes de la demo (§4.4) |
| Aceptación escrita del MININTER del motor y los simuladores en Python | No se pide |
