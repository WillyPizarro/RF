# DEV-B — Traspaso a Codex (10-dic)

Por decisión del humano, el rol DEV-B (la reescritura de la API en Java) pasa de Claude a Codex. Este archivo resume todo lo necesario; no hace falta la memoria de Claude.

Sin secretos: aquí no hay claves, tokens, JWT, valores de `.env` ni códigos de sanidad.

## 1. Qué queda a medias

**Nada.** No hay cambios sin commitear de DEV-B en ningún worktree, y el entorno aislado `devb` está bajado.

En `-hu09java` hay un cambio sin commitear en `apps/movil/test/hu09_test.dart`. No es de DEV-B y no se toca.

## 2. Ramas y worktrees

| Worktree | Rama | Uso | HEAD al traspaso |
|---|---|---|---|
| `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09java` | `hu-09-java` | HU-09 en Java (actual). Es `hu-09` más el merge local de `api-java` | `9c2b8df` (LEAD) |
| `C:\Willy\Trabajo\MININTER\Movil_Buscador-java` | `api-java` | la reescritura de la API (CONTRATO-API-JAVA v1.11) | `1e30504` (LEAD), sin cambios pendientes |

- Sin push ni merge: los decide el humano.
- Commits con el prefijo `[DEV-B]`, con los archivos explícitos (`git add <archivos>` y `git commit -m "..." -- <archivos>`) y sin `Co-Authored-By`.
- Nunca `git add` de una carpeta entera: los worktrees se comparten con otros roles.
- **Rutas de DEV-B** (AGENTS.md): `services/api-java/` (incluido `src/test/`) e `informes/DEV-B-*.md`.
- **Rutas que DEV-B no toca:** `infra/`, `services/api/`, `contratos/api/openapi.json` (es de DEV-A; Java lo sirve tal cual) y `docs/contratos/` (es del LEAD).
- **Rutas que DEV-B no lee:** `apps/movil/` y `services/api/tests/` (regla del ENCARGO-HU-09 M-10).

## 3. Últimos commits y qué aceptó el LEAD

| Commit | Rama | Qué | Estado |
|---|---|---|---|
| `ba1fb25` | hu-09-java | HU-09 M-10: `GET`/`POST /v1/consultas/{id}/aviso-105`, **sin V5** | **ACEPTADO**. La suite del TESTER contra Java dio 35/35 en `test_hu09_aviso_105.py` (turno del 9-dic, ENCARGO-HU-09 adenda 5 M-10) |
| `f2cee1c` | api-java | M-16: V27, margen de 5 s solo en iat/nbf (`Tokens.ComoPyJwt.MARGEN_S`), exp sin cambio | ACEPTADO. Suite `--api-java` 358/0/23 |
| `4e3541b` | api-java | M-14: log de diagnóstico de los 401 (logger `api.diagnostico`, **OFF** por defecto) | ACEPTADO |
| `e963ad8` | api-java | M-12: diagnóstico de los 401 intermitentes (salto hacia atrás del reloj de la VM de Docker Desktop) | ACEPTADO como hipótesis (ver §4) |
| `6d99e93` | api-java | M-11 T1: memoria del sistema completo (583 MiB en reposo, 602 MiB tras humo; api ~290 MiB con `-Xmx512m`) | ACEPTADO |
| `b5030b2` | api-java | M-11: healthcheck explícito en `docker-compose.java.yml` | ACEPTADO |

Informes: `informes/DEV-B-API-JAVA.md` (api-java) e `informes/DEV-B-HU-09.md` (hu-09-java).

### Diseño de HU-09 (ba1fb25), por si hay que arbitrar en la sesión

- **El aviso es el evento de bitácora.**
  - "Hay aviso" significa que existe un `AVISO_105_SIMULADO` con ese `consulta_id`.
  - `registrado_en` es el `ocurrido_en` del evento.
- **Un aviso por consulta:** el POST bloquea la fila con `SELECT … FOR UPDATE` sobre `consulta`. Luego mira si ya hay aviso, después si la consulta está habilitada, y al final inserta el evento.
- **Habilitada:**
  - placa: `con_requisitoria` y `completada`;
  - rostro: revisión `decidida` con `confirmar`.
- **Fuente de personas:** el GET de rostro la consulta (no lo hace el detalle de la consulta ni el POST).
  - Falla, tiempo agotado o un estado que no es 2xx → 503 `FUENTE_NO_DISPONIBLE`.
  - 2xx fuera de esquema → 502 `FUENTE_RESPUESTA_INVALIDA`.
- **Orden de validación del POST:** el mismo que placa y FastAPI.
  1. JSON roto → 422;
  2. sesión y rol → 401/403;
  3. forma del cuerpo → 422;
  4. `{id}` → 404;
  5. 409.

  El LEAD lo dejó para que lo arbitre la suite del TESTER, que dio 35/35.
- **Métodos:** son dos rutas en `web/Rutas.java`. Un PUT da 405 con `Allow: GET`.

## 4. Lo que quedó abierto (NO VERIFICADO)

- **Causa de los 401 intermitentes (M-12 a M-15).** Que el reloj de la VM salte hacia atrás es la causa más probable, pero **NO está verificada**.
  - Con el log encendido no se reprodujo: 352/0/23 y 0 `iat_futuro`.
  - V27 (el margen de 5 s) la neutraliza en Java. Python sigue sin margen.
- **Log de diagnóstico de los 401** (`seguridad/Diagnostico401.java`, logger `api.diagnostico`): antes del corte de la API Java **se quita o queda OFF**, por condición del PM.
  - Está OFF en `logback.xml`.
  - Se enciende solo con `LOGGING_LEVEL_API_DIAGNOSTICO=DEBUG`.
  - Registra solo un código fijo y iat/nbf/ahora en ms. Nunca el sid ni el token.
- **Diferencial de rutas: 94/96.** Las 2 distintas son el orden del `Allow` de `/openapi.json` (en Python es un set). Es una diferencia conocida y admitida; a veces sale 96/96.

## 5. Rutas fuera del repo (no copiar nada de ahí)

- **Material del entorno aislado `devb`:** `C:\Users\Willy\AppData\Local\Temp\claude\s\522461968269\scratchpad\devb\`. Es el scratchpad de la sesión de Claude y puede desaparecer.
  - **`.env`** propio con valores aleatorios. Tiene secretos sintéticos: no se lee ni se copia. Si falta, se genera uno nuevo según `services/api-java/diferencial/README.md` §2 (lista de variables; valores aleatorios que no se imprimen).
  - **`py-ref.yml`:** override que pone `apipy` y `doble` sobre la imagen `devb-api-py:ref`.
  - **`corrida-hu09.sh`:** build, up y luego `aviso.py`, `aviso.py e8`, escritura, rostro y rutas.
  - Las corridas viejas (`corrida-m*.sh`, `humo-m9.sh`) y los resultados en `res/`.
- **Volúmenes Docker propios:**
  - `devb-m2`: caché de Maven;
  - `devb_devb-datos-bd`: la base de `devb`.
- **Imágenes propias:**
  - `devb-api-java:dev`;
  - `devb-api-py:ref`: la API Python de referencia, construida desde `services/api`. Hace falta porque `movil-buscador-api:latest` quedó como imagen Java.
- No uso venv ni SDK de Android, ni carpetas de fotos o APK: eso es de DEV-A, el TESTER y el LEAD.

## 6. Comandos clave y entorno

Windows 11, Docker Desktop, Git Bash. Java 21 + Spring Boot 4.1.3; Maven en contenedor, sin JDK local.

```bash
# Pruebas unitarias (desde la raiz del worktree)
MSYS_NO_PATHCONV=1 docker run --rm -v devb-m2:/root/.m2 -v "$(pwd -W):/build" \
  -w /build/services/api-java maven:3.10.2-eclipse-temurin-21-noble mvn -B test

# Entorno aislado devb (sin puertos publicados, red interna, volumen propio)
C="docker compose -p devb --env-file <scratch>/.env -f services/api-java/diferencial/compose-aislado.yml -f <scratch>/py-ref.yml"
$C build api
$C --profile py up -d --no-build db auth simuladores api apipy doble
# Diferenciales: se corren dentro de apipy con el diferencial montado en /r
$C --profile py run --rm --no-deps -T -e CLAVE_USUARIOS_PRUEBA -e DATABASE_URL -e MIGRACION_DATABASE_URL \
  -v <worktree>/services/api-java/diferencial:/r:ro -w /r --entrypoint python apipy /r/escritura.py   # rostro.py, aviso.py, aviso.py e8
$C run --rm --no-deps -T -v <worktree>/services/api-java/diferencial/rutas.sh:/rutas.sh:ro --entrypoint bash api /rutas.sh
$C --profile py --profile cliente down     # al terminar; nunca -v sobre volumenes del proyecto
```

Antes de cada diferencial, desbloquea las cuentas con `DELETE FROM control_acceso` en la base de `devb`.

Para comparar, los valores esperados hoy son:

| Prueba | Esperado |
|---|---|
| `mvn test` | 18/0 |
| escritura | 109/109 |
| rostro | 139/139 |
| rutas | 94/96 o 96/96 |
| aviso.py | 50/0 |
| aviso.py e8 | 3/0 |

Reglas que no cambian:
- **El compose del proyecto** (`infra/…`, proyecto `movil-buscador`) **no es de DEV-B.**
  - Solo el LEAD lo levanta, lo reconstruye o lo restaura.
  - Nunca `down`, `down -v`, `volume rm` ni `prune` sobre él.
- **`infra/.env`** no se lee. El LEAD lo copia a `-hu09java` en cada turno y lo borra al cerrar.
- **HTTPS desde Git Bash:** `curl --cacert ca.crt --ssl-no-revoke`.
- **Comunicación con el LEAD:**
  - avisos al LEAD con `herdr agent prompt w9:p2 "ESTADO DEV-B: ..."`;
  - dudas al LEAD, nunca al humano directamente;
  - DEV-B no pasa trabajo al TESTER ni a DEV-A.
- Solo datos sintéticos. La palabra prohibida (regla 1 de AGENTS.md) no aparece en ningún lado.
- **`postgres-dev`** es un contenedor que arranca solo. No es de este proyecto y no se toca.

## 7. Sesión S23 del sábado 12-dic (domingo 13 de reserva; el PM confirma la hora)

Las fuentes son el guion `informes/DEV-HU-09-SESION-S23.md` (`900e1a1` + `3fc909b` + `e95b6d9`) y el ENCARGO-HU-09, adendas 5 y 6 de la M-11.

- **El guion no le asigna ningún paso a DEV-B.**
  - Prepara el LEAD unos 45 minutos antes: compose, APK y `adb devices`.
  - El compose del turno es el de `-hu09java` con el override Java (`services/api-java/docker-compose.java.yml`), con `db` sobre **`datos-bd-java`**, porque no hubo V5.
  - Ejecutan DEV-A, el TESTER y el humano.
- **Hasta el aviso del LEAD ese día: nada de HU-09.**
- **Qué toca a DEV-B: quedar disponible.** Si la API Java falla durante la sesión, el LEAD pedirá diagnóstico con una M-n.
  - Se trabaja solo en `devb`. No se usa el compose del proyecto, ni adb, ni APK.
  - Puntos de la sesión que tocan a Java:
    - `aviso-105` de placa (R1) y de rostro tras **Confirmar coincidencia** (R2);
    - la vista previa con candidatos desde `requisitorias-personas`;
    - 409 al repetir;
    - el evento `AVISO_105_SIMULADO` en la bitácora del supervisor.
  - Un 503 o 502 en el GET de rostro solo ocurre si la fuente de personas falla. Es el comportamiento esperado.
- **Al aviso, el formato es** `herdr agent prompt w9:p2 "ESTADO DEV-B: ..."`.

## ESTADO 10-dic (cierre)

- Cargué el rol DEV-B en Codex en la rama `hu-09-java`. Revisé `AGENTS.md`, el playbook DEV, este traspaso y la adenda 7 de M-11. Apliqué la regla de un comando por llamada y envié al LEAD `LISTO DEV-B (Codex, reglas nuevas)`.
- Últimos commits de DEV-B antes de este cierre: `7b22b1a` (traspaso a Codex), `ba1fb25` (aviso 105 en Java, aceptado) y, en `api-java`, `f2cee1c` (margen de 5 s para `iat` y `nbf`, aceptado).
- Sin implementación a medias. El worktree estaba limpio al iniciar el cierre. Desde el traspaso no ejecuté pruebas ni hice operaciones de Docker. Sigue sin verificarse la causa de los 401 intermitentes y el log de diagnóstico queda desactivado por defecto.
- El sábado 12-dic, con hora por confirmar por el PM y domingo 13 de reserva, quedo disponible para la sesión S23. El guion no me asigna pasos. Si el LEAD envía una M-n por un fallo de la API Java, revisaré el encargo vigente y haré el diagnóstico en `devb`. El LEAD coordina los turnos de Compose.

## ESTADO 15-dic: corte hecho, rol DEV-B terminado

- **Corte de la API a Java** (CONTRATO-API-JAVA v1.12 §7.1, M-18 paso 1), en `hu-09-java`: `b39c24b` (sale el log de diagnóstico de los 401), `c525ef0` (traslado a `services/api/` y sale el Python) y `6294cf1` (ajustes e informe). **Aceptado** por el LEAD. Veredicto API-JAVA: `57e132f`.
- **Nada a medias** ni cambios sin commitear. Detalle en `informes/DEV-B-API-JAVA.md`, sección M-18.
- Lo anterior de este archivo describe `services/api-java/`, que ya no existe. La API en Python y `diferencial/` están en la etiqueta local `api-python-referencia`.
- **Detenido en Docker, sin borrar:** el proyecto `devb-m18`, su volumen `devb-m18_datos` y la imagen `devb-api-corte:m18`. También se quedan los volúmenes anteriores `devb-m2` y `devb_devb-datos-bd`.
- **El rol DEV-B terminó:** su fila salió de `AGENTS.md`. Lo que haga falta en `services/api/` es de DEV-A.
