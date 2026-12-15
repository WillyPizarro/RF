# Informe TESTER — API-JAVA

**Contrato:** `docs/contratos/CONTRATO-API-JAVA.md` **v1.9** (`7ad8333`). **Encargo:** `ENCARGO-API-JAVA.md` M-6 y M-7 (solo el arnés, §4.2).
**Rama:** `api-java`, worktree `Movil_Buscador-java`. Sin push.
**Estado (6-dic, M-10):** **GATE CONTRA PYTHON VERDE** sobre `api-java` rebasada en `main` `5a03648` (HEAD `6a232f5`): arnés de hoy (`main`) y adaptado dan las mismas 375 / 13 / 147 pruebas con el mismo resultado prueba por prueba (§5). Lo de abajo, hasta §4, es el estado de la M-7 y se conserva.

**Estado (M-7):** arnés v1.9 adaptado en las tres suites (`services/api/tests`, `services/motor/tests` y `services/simuladores/tests`), **listo para el gate y SIN CORRER**. Hasta el turno del LEAD no levanté, recreé ni toqué contenedores ni el compose del proyecto, y no corrí nada con `--integracion`. No leí `services/api-java/` ni `informes/DEV-B-*`: del *override* solo uso su ruta.

Commits: `9786608` (M-6, `services/api/tests`) y el commit de la M-7 (búsqueda con el auxiliar, motor y simuladores, docstring de `test_red`, este informe).

## 1. Base del gate ("el arnés de hoy")

| Dato | Valor |
|---|---|
| Arnés de hoy | `c575c35`. `services/api/tests/` es idéntico en `e0cc4f3`, `89c7808` y `c575c35`; su último cambio es `791c15f` |
| Pruebas recogidas, arnés de hoy frente al adaptado | `services/api/tests` **375 = 375**; `services/motor/tests` **12 = 12**; `services/simuladores/tests` **147 = 147**. Los mismos IDs, comparados uno a uno |
| Resultado sin `--integracion` (arnés de hoy copiado dentro del worktree, igual que en el gate) | Igual en las dos versiones. api: 375 omitidas. motor: 1 verde y 11 omitidas. simuladores: 33 verdes, 112 omitidas y 2 rojos |
| Los 2 rojos de simuladores sin `--integracion` | `test_aislamiento.py::test_caddyfile_no_enruta_a_simuladores` y `::test_app_no_conoce_el_simulador`. Ya están en el arnés de hoy y no son del arnés de Java: van a dar igual en las dos corridas del gate. Los informo, no los toqué |

El 204 del contrato era un dato errado (M-7, punto 4; corregido en la v1.9).

## 2. Cambios del arnés, por archivo (solo mecanismo)

Ninguna aserción se quitó ni se aflojó. Las líneas `assert` del diff son mensajes de falla del mecanismo ("en api" → "en la red interna") y el `returncode == 0` de la búsqueda, que ahora es el del auxiliar (`arnes_api.buscar_marcas`). Lo que se compara en cada prueba no cambia.

### `services/api/tests/`

| Archivo | Cambio | Evaluación §2.1 |
|---|---|---|
| `arnes_api.py` (nuevo) | Ver abajo. Lo usan las tres suites | 1 a 6 |
| `compose.pruebas.yml` (nuevo) | Contenedor de pruebas `pruebas` (`python:3.12.8-slim`, la misma imagen de `motor-doble`) en **otro proyecto** (`movil-buscador-pruebas`), unido a la red `interna` del proyecto como red externa. Sin puertos, sin volúmenes, solo lectura. Así `docker compose config` del proyecto no cambia (`test_red`, `test_compose_vps`, `test_aislamiento`, `test_herramientas`). Lo levanta el arnés la primera vez que lo necesita y lo baja al final de la sesión de pytest | 1 |
| `conftest.py` | `--api-java` (con `agregar_opcion_api_java`). `Compose._base` arma los `-f` con `archivos_compose`. `get_en_red` hace el GET desde el contenedor de pruebas (pierde el parámetro `desde`). `pytest_sessionfinish` baja el contenedor de pruebas | 3 |
| `red_interna.py` | `Sistema(api_java=…)`. `_base` con `archivos_compose`. `lote` y el nuevo `en_red` corren el trabajador en el contenedor de pruebas. `asegurar_config_base` lee el entorno de `api` con `docker inspect` (misma regla de antes: si `api` no está en marcha, entorno vacío). Nuevos `comando`, `id_contenedor` y `buscar_marcas` | 1 |
| `test_hu05_rostro.py` | `test_no_candidato_no_deja_nada`: la búsqueda de la marca pasa de `python` dentro de `api` al **auxiliar** (v1.9). Mismo recorrido: se saltan las carpetas que empiezan con `/proc`, `/sys`, `/dev` y `/app/tests`, los enlaces y lo que pasa de 50 MB. La aserción (ninguna marca en ningún archivo) no cambia | 4, 7 |
| `test_hu06_revision.py` | `en_paralelo`: el trabajador con hilos corre en el contenedor de pruebas | 2 |
| `test_hu01_bitacora_config.py` | `test_carga_de_usuarios_idempotente`: el comando sale de `comando("cargar_usuarios")`. Contra Python sigue siendo `python -m app.cargar_usuarios`, contra Java `cargar-usuarios` | 5 |
| `test_hu07_bitacora_db.py` | `test_base_recien_migrada`: `comando("migrar_esquema")`. Contra Python sigue siendo `alembic upgrade head`, contra Java `migrar` | 6 |
| `test_red.py` | `test_api_alcanza_simuladores_por_la_red_interna`: el GET sale del contenedor de pruebas. Mismo ID y misma aserción. La docstring cita las pruebas que demuestran que `api` alcanza a `simuladores`: `test_hu03_placa.py::test_resultados_y_registro` y, por el proxy, `test_hu04_sin_cache.py::test_no_store_por_el_proxy[placa-200]` (M-7, duda 3; nota para el veredicto) | 3 |
| `ayudas_rostro.py` | Solo el docstring de `Doble` | — |

**`arnes_api.py`:**
- `archivos_compose(raiz, api_java, con_fotos=True)`:
  - con `--api-java` agrega `-f services/api-java/docker-compose.java.yml`;
  - si se pide Java y el archivo no está, la sesión **falla**: nunca corre contra Python sin avisar;
  - `con_fotos=False` conserva el comando de simuladores, que hoy no usa `docker-compose.fotos.yml`.
- `agregar_opcion_api_java`: la opción en cada `conftest`.
- `comando_api`: los comandos de la §3.6.
- `ContenedorPruebas`: el contenedor de pruebas de la red `interna`.
- `entorno_contenedor`: el entorno con `docker inspect`.
- `buscar_marcas` y `comando_auxiliar`:
  - el auxiliar corre `docker run --rm --pid container:<id de api> --cap-add SYS_PTRACE --network none --read-only --user 0 python:3.12.8-slim python -c BUSCAR_MARCAS /proc/1/root …`;
  - con `--pid=container:` el PID 1 del auxiliar es el proceso principal de `api`, y `/proc/1/root` es el sistema de archivos tal como lo ve ese proceso, **con sus `tmpfs` y volúmenes**;
  - reemplaza a `docker export`, que no los ve (v1.9);
  - `CAP_SYS_PTRACE` va solo en el auxiliar; `api` no cambia.

### `services/motor/tests/` (M-7, duda 2)

| Archivo | Cambio |
|---|---|
| `conftest.py` | `--api-java`. `compose()` arma los `-f` con `archivos_compose` (con fotos, como antes). `desde_api` (el nombre se conserva porque `test_motor.py` lo importa) corre el trabajador en el contenedor de pruebas, no en `api`. `pytest_sessionfinish` baja el contenedor. `arnes_api` se carga por ruta, sin tocar `sys.path`, porque en esa carpeta hay otro `conftest` |

`test_motor.py` no cambia. Sus `exec` en `motor` (`_API_OPENCV`, `_BUSCAR`) siguen corriendo `python` en `motor`, que no cambia (Python). El contrato solo lo prohíbe en `api`.

### `services/simuladores/tests/` (M-7, duda 2)

| Archivo | Cambio |
|---|---|
| `conftest.py` | `--api-java` (solo en el anfitrión; dentro del contenedor, la forma 1, el arnés no está y no hace falta). `_compose_base` con `archivos_compose(…, con_fotos=False)`: sin `fotos.yml`, como antes. `_ejecutar_en_api` (el nombre se conserva) corre el trabajador en el contenedor de pruebas. Docstring y ayuda de `--integracion` al día. `pytest_sessionfinish` baja el contenedor |

Las pruebas de simuladores no cambian. Sus `exec` en `simuladores` (`test_carga_fotos`, `test_hu05_carga_jpeg`) siguen corriendo `python` en `simuladores`, que no cambia.

En las tres suites, ningún archivo corre `exec` en `api` (lo busqué con `grep`).

## 3. Comprobaciones hechas (sin contenedores)

- **IDs recogidos:** iguales entre el arnés de hoy y el adaptado en las tres suites (§1). `--api-java` aparece en el `--help` de cada suite y recoge lo mismo.
- **Corrida sin `--integracion`:** el mismo resultado en las dos versiones. El arnés de hoy se sacó con `git archive c575c35` a `_arnes_hoy_c575c35/`, dentro del worktree, y **se borró al terminar** (nunca se agregó a git).
- **Ensayo de `arnes_api`** (scripts en el scratchpad, no versionados):
  - `archivos_compose` (Python, Java, Java sin el archivo, sin fotos);
  - `comando_api`;
  - `entorno_contenedor` con `docker inspect` simulado;
  - el `docker run` exacto del auxiliar;
  - `buscar_marcas` con el auxiliar simulado, en verde y con un error del auxiliar (falla con su mensaje).
- **Ensayo del script del auxiliar** (`BUSCAR_MARCAS`), corrido de verdad sobre una raíz simulada de `/proc/1/root`:
  - encuentra la marca en un **`tmpfs` simulado** (`/tmp/tomcat.8000/work/upload_1.tmp`), en un **volumen simulado** (`/datos/vol/captura.bin`) y en un archivo de `/`;
  - salta `/proc`, `/sys`, `/dev`, `/app/tests`, un prefijo `/dev…` (como antes) y lo que pasa del tope.
  - Los enlaces simbólicos quedan **NO ENSAYADOS** (Windows no dejó crearlos). Esa parte del script (`islink`, `followlinks=False`) es la misma de la búsqueda de antes.
  - El script normaliza el separador de ruta (`os.sep` → `/`) para que el ensayo valga en Windows; en el auxiliar (Linux) no cambia nada.
- **`docker compose -f services/api/tests/compose.pruebas.yml config`** (solo lee el archivo): válido; sin `RED_INTERNA`, falla con su mensaje.

**NO VERIFICADO hasta el turno:** que el auxiliar pueda leer `/proc/1/root` en Docker Desktop de esta máquina. Depende de `CAP_SYS_PTRACE` y de que no haya un perfil AppArmor que lo impida. Si no puede, `buscar_marcas` falla con el error del auxiliar, nunca da verde sin haber buscado, y te aviso.

## 4. Cómo se corre el gate (con el turno del LEAD, después de la sesión del viernes 4-dic)

El compose y `infra/.env` los resuelve el LEAD en la M-n del turno (M-7, punto 6). Desde la raíz del worktree, con el venv `C:\Willy\Trabajo\MININTER\venv-pruebas`, en segundo plano:

```text
# arnés de hoy: git archive c575c35 services/api/tests services/motor/tests services/simuladores/tests
#               → _arnes_hoy_c575c35/ (dentro del worktree, sin versionar; se borra al terminar)
pytest _arnes_hoy_c575c35/services/api/tests --integracion
pytest _arnes_hoy_c575c35/services/motor/tests --integracion
pytest _arnes_hoy_c575c35/services/simuladores/tests --integracion
# arnés adaptado, contra Python
pytest services/api/tests --integracion
pytest services/motor/tests --integracion
pytest services/simuladores/tests --integracion
```

Cada suite se corre por separado, como dice el contrato §4.1: juntas chocan las opciones `--integracion`, y eso ya pasaba antes. Por cada suite, las dos corridas tienen que dar las mismas pruebas, los mismos verdes y las mismas omitidas. Después del rebase sobre `main` se repite el gate (§9). Contra Java, más adelante, lo mismo con `--api-java`.

Notas para la corrida:
- **Imagen:** el contenedor de pruebas y el auxiliar usan `python:3.12.8-slim`. Si la imagen no está en la máquina, el primer uso la descarga.
- **Contenedor de pruebas:** se une a la red `interna`, con el nombre real tomado de `docker compose config` del proyecto. Si una sesión se corta, puede quedar en marcha y lo bajo con `RED_INTERNA=<red> docker compose -f services/api/tests/compose.pruebas.yml down`. Mientras siga unido, el `down` del proyecto no puede borrar la red.
- **Lo que no cambia:** el arnés de hoy de motor y simuladores sigue corriendo `python` dentro de `api` (Python), como siempre. El auxiliar solo existe en el adaptado.

## 5. Gate contra Python (M-10, 6-dic)

**Base:** la M-10 reemplaza `c575c35` por **`main` `5a03648`** como arnés de hoy (api-java rebasada, HEAD `6a232f5`). `main` trajo una sola prueba nueva frente a `e0cc4f3`: `services/motor/tests/test_motor_umbral_por_defecto.py`. **Compose:** lo levantó el LEAD desde `-java`, proyecto `movil-buscador`, base + `infra/docker-compose.fotos.yml`, **sin** override de Java; `infra/.env` lo copió el LEAD (no lo leí). Nada de `--api-java` en este turno. Venv `C:\Willy\Trabajo\MININTER\venv-pruebas` (Python 3.13.5, pytest 9.2.0).

### 5.1 Paso 0 (sin contenedores)

- `test_motor_umbral_por_defecto.py` **ya corre con el mecanismo adaptado, sin cambios**: pide al motor con `desde_api` (contenedor de pruebas en la red `interna`), recrea el motor con `compose(...)` = `archivos_compose` (base + fotos; override solo con `--api-java`), y su único `exec` es `exec -T motor printenv` (en `motor`, no en `api`). Ninguna aserción tocada. Es idéntica en `main` y en HEAD.
- `--collect-only`: arnés de hoy y adaptado **api 375 = 375, motor 13 = 13 (12 + 1), simuladores 147 = 147**, los mismos IDs (diff vacío).
- Entre `main` y HEAD, en las tres carpetas de pruebas, solo están los cambios del arnés de §2 (12 archivos).

### 5.2 Paso 1: humo y control positivo

- **Humo** (06:32:03Z-06:32:34Z): `PROXY_DISPONIBLE=1 pytest services/api/tests/test_hu05_rostro.py::test_no_candidato_no_deja_nada --integracion --url-base https://localhost:8443` → **1 verde** (30 s). Prueba que el auxiliar arranca y corre en Docker Desktop; por sí solo no prueba que vea el árbol de `api` (la prueba no tiene control positivo).
- **Control positivo, fuera de la suite** (arbitraje del LEAD; no se agregó ninguna prueba): script temporal en el scratchpad con `arnes_api.id_contenedor` + `arnes_api.buscar_marcas`, es decir, el mismo `comando_auxiliar`: `docker run --rm --pid container:<api dd2daabd8e16> --cap-add SYS_PTRACE --network none --read-only --user 0 python:3.12.8-slim python -c BUSCAR_MARCAS /proc/1/root …`, con las exclusiones de `test_hu05_rostro._FUERA` (`/proc`, `/sys`, `/dev`, `/app/tests`). 2026-12-06 06:33:25Z-06:33:26Z. Marcas: dos líneas literales de `services/api/pyproject.toml` (`name = "movil-buscador-api"` y la línea `description`). **Las dos, halladas en `/app/pyproject.toml`.** Nada se escribió en `api`.
- **Resultado:** la lectura de `/proc/<pid>/root` queda **VERIFICADA contra Python** (sale de "NO VERIFICADO" de §3). **`tmpfs` (`/tmp`) NO VERIFICADO:** la api en Python no tiene `/tmp` en `tmpfs` (es solo del override de Java); se repite con una marca en `/tmp` en la corrida con `--api-java`.

### 5.3 Pasos 2 y 3: las dos corridas

Cada suite por separado, en segundo plano y sin cortes, desde la raíz del worktree, con `PROXY_DISPONIBLE=1` y `--integracion` (api además `--url-base https://localhost:8443`; el `conftest` de motor y simuladores no la acepta), `-p no:cacheprovider` y `--junitxml` por suite (logs y XML en el scratchpad, sin imágenes).

| Suite | Corrida 1: arnés de hoy (`_arnes_hoy_5a03648/`) | Corrida 2: arnés adaptado (HEAD `6a232f5`) |
|---|---|---|
| `services/api/tests` | 375: **352 verdes, 0 rojos, 23 omitidas** (06:34:11Z-06:53:49Z, 19 min 37 s) | 375: **352 verdes, 0 rojos, 23 omitidas** (07:01:53Z-07:25:20Z, 23 min 26 s) |
| `services/motor/tests` | 13: **13 verdes** (06:53:49Z-06:54:32Z) | 13: **13 verdes** (07:25:20Z-07:26:04Z) |
| `services/simuladores/tests` | 147: **134 verdes, 2 rojos, 11 omitidas** (06:54:32Z-07:01:40Z) | 147: **134 verdes, 2 rojos, 11 omitidas** (07:26:04Z-07:35:31Z) |

Los 2 rojos son, en las dos corridas, los previos de `test_aislamiento.py` (`test_caddyfile_no_enruta_a_simuladores` y `test_app_no_conoce_el_simulador`), fuera del gate (M-8). Ningún otro rojo. Las cifras coinciden con la suite completa de HU-05/06 (M-44).

### 5.4 Paso 4: comparación

Comparado **prueba por prueba** con los `junitxml` (estado pasa / rojo / omitida por ID): **sin IDs de más ni de menos y sin ninguna diferencia de estado** en las tres suites. Las disruptivas volvieron: al terminar cada corrida, `api`, `auth`, `db`, `motor`, `simuladores` y `proxy` en marcha (todos `healthy` salvo `proxy`, que no tiene healthcheck), y el contenedor de pruebas del arnés ya no estaba. Dato, no es parte del gate: el arnés adaptado tardó más en api (+3 min 49 s, +19 %) y en simuladores (+2 min 19 s).

**Gate (§4.2): VERDE.** Desde este commit del arnés, un rojo de Java se puede arbitrar.

### 5.5 Registro de la carpeta temporal

| Carpeta | Creada | Borrada | Cómo |
|---|---|---|---|
| `_arnes_hoy_5a03648/` (paso 0, `--collect-only`) | 6-dic, antes de 06:29Z | 2026-12-06 06:29:12Z | `git archive 5a03648 services/api/tests services/motor/tests services/simuladores/tests`; `rm -rf`; nunca se agregó a git |
| `_arnes_hoy_5a03648/` (corrida 1) | 2026-12-06 06:34:08Z | 2026-12-06 07:01:49Z (antes de la corrida 2) | igual; `git status` limpio después |

No tiene imágenes ni datos: solo el código de las pruebas de `main`.

## 6. Turno con la API en Java (M-11, M-13 y M-14; 9-dic)

**Compose:** lo levantó el LEAD desde `-java`, proyecto `movil-buscador`, con base + fotos + `services/api-java/docker-compose.java.yml` y `--env-file infra/.env` (adenda M-11, `8e3c7f9`: base en `datos-bd-java`). No lo recreé ni lo toqué; `infra/.env` no lo leí (lo lee el arnés). Venv `C:\Willy\Trabajo\MININTER\venv-pruebas`. Logs, `junitxml` y scripts en el scratchpad de la sesión (`m11/`), sin imágenes.

### 6.1 Paso 1 (M-11): `test_aislamiento.py`

Commit `06af7d2`, solo ese archivo: el proxy lee todos los archivos de `infra/nginx/` (incluidos `templates/`; falla si la carpeta no existe o está vacía) y la app recorre `apps/movil/lib/`. Mismas aserciones; nombres de las funciones sin cambio, para emparejar los IDs con el gate. 2 verdes sin compose. Aceptado por el LEAD.

### 6.2 Control de `tmpfs` (T2 a), fuera de la suite: **VERIFICADO**

`api` = `java -Djava.io.tmpdir=/tmp -jar /app/api.jar` (`docker top`), `HostConfig.Tmpfs = {"/tmp": ""}`, `mount`: `tmpfs on /tmp`. Marca única aleatoria escrita con `sh` por `docker exec` (sin `python`) en `/tmp/marca-tester-m11.txt` y buscada con `arnes_api.buscar_marcas` (el mismo `comando_auxiliar` sobre `/proc/1/root`, exclusiones `/proc`, `/sys`, `/dev`, `/app/tests`):

| Hora (UTC, 9-dic) | Momento | Hallada en |
|---|---|---|
| 20:59:19 | antes de escribirla | — |
| 20:59:22 | con la marca | `/tmp/marca-tester-m11.txt` |
| 20:59:23 | después de `rm -f` | — |

El auxiliar ve el `tmpfs` de `api`. Sale de "NO VERIFICADO" de §5.2. Aceptado por el LEAD.

### 6.3 Corridas `--api-java` (T2 b)

Mismo comando que §5.3 con `--api-java`.

| Suite | Gate contra Python (§5) | Java | Comparación prueba por prueba |
|---|---|---|---|
| `services/api/tests` (20:59:38Z-21:17:35Z) | 352 / 0 / 23 | **349 / 3 / 23** | 3 rojos (abajo); la corrida se detuvo aquí, como pide la M-11 |
| `services/motor/tests` (21:33:08Z-21:33:50Z) | 13 / 0 / 0 | **13 / 0 / 0** | igual |
| `services/simuladores/tests` (21:33:50Z-21:43:06Z) | 134 / 2 / 11 | **136 / 0 / 11** | igual salvo los 2 de `test_aislamiento`, rojo → verde por el paso 1 (referencia de la M-11: 136/0/11) |

**Rojos de api (los tres, 401 `NO_AUTENTICADO` con un token de agente recién emitido; solo en Java):**
1. `test_hu03_placa::test_resultados_y_registro[ZZA-101-con_requisitoria]`: 401 (`id_traza` `973421a5-3228-44f0-9aa9-0e531d7200b0`). Los otros dos parámetros, verdes.
2. `test_hu05_rostro::test_motor_falla_sin_reintento[503]`: 401 en vez de 503 `MOTOR_NO_DISPONIBLE`. `[500]` y `[cortar]`, verdes.
3. `test_hu03_placa::test_formato_configurable_sin_tocar_codigo`: `GET /v1/motivos` sin `formato_placa` (`KeyError`); el cuerpo no quedó en el log, probablemente otro 401. Corre después de recrear `api` con otra configuración.

**Arbitraje:** M-13 (`b4172e7`): nadie se apartó del contrato; hipótesis de DEV-B (`e963ad8`): salto atrás del reloj de la VM con `iat` sin margen, igual en Python. M-14 (`1f47066`): la causa queda **NO VERIFICADA** (§6.4). Ninguna prueba se tocó. La suite de api se repite con logs de diagnóstico (M-14, punto 2).

### 6.4 Reproducción de la hipótesis (M-13 punto 1): **NO reproducida**

Receta de DEV-B (su informe §M-12), solo lectura sobre el compose, solo contra Java (Python no estaba arriba):
- **Bucle:** 2000 pares `POST /v1/auth/login` (`agente1`) → `GET /v1/me`, desde la red interna con el contenedor de pruebas del arnés, en un solo proceso (~60 ms entre login y uso, ~0,126 s por par), 21:28:29Z-21:32:41Z. **2000/2000 con 200**, 0 logins fallidos, **0 rojos**.
- **Medidor:** `eclipse-temurin:21.0.13.1_2-jre-noble` sin red, `date +%s%N` cada 20 ms. **18 retrocesos** en ~4 min, en pares cada ~28,9 s: uno de 434-636 ms y, ~0,45 s después, otro de 425-456 ms (el primero, 21:28:30Z).
- **Lectura:** el reloj de la VM retrocede como dijo DEV-B (**confirmado**), pero con ~9 pares de saltos durante el bucle no salió ningún 401 (la hipótesis esperaba ~1 %). La causa de los 3 rojos queda **NO VERIFICADA**.

### 6.5 Repetición de la suite de api con el log de diagnóstico (M-14 punto 2 y adenda 2): **352 / 0 / 23, igual al gate**

**Imagen:** la `api` la reconstruyó el LEAD desde `4dd7753` (incluye `4e3541b` de DEV-B), con una capa sin versionar que enciende `LOGGING_LEVEL_API_DIAGNOSTICO=DEBUG`. Imagen `82be330d…`, que se conserva en las recreaciones del arnés. No reconstruí ni recreé nada fuera del arnés.

**Cómo se corrió** (2026-12-09, de 21:55:10 a 22:15:34 UTC, 20 min 23 s), en segundo plano y sin cortes:
- La suite completa: `PROXY_DISPONIBLE=1 pytest services/api/tests --integracion --api-java --url-base https://localhost:8443` con `--junitxml`.
- **Logs de `api`:** un bucle busca cada segundo el contenedor `api` del proyecto y, por cada id nuevo, hace `docker logs -f --timestamps`. Siguió **16 contenedores `api`** (el inicial y 15 recreaciones del arnés), con `docker logs` desde la creación de cada uno, sin huecos.
- **Medidor de saltos:** la misma receta de §6.4 (`eclipse-temurin` sin red, `date +%s%N` cada 20 ms).

**Resultado:**
- **375 pruebas: 352 verdes, 0 rojos y 23 omitidas, iguales al gate contra Python prueba por prueba** (`junitxml`, sin IDs de más ni de menos y sin diferencias de estado). Esta vez no salió ningún rojo.
- **El reloj de la VM saltó 41 veces**: un retroceso cada ~29,6 s, de 106 a 390 ms (la mayoría de ~260 a 305 ms; el primero a las 21:55:25). Son más chicos que los de §6.4 (de 425 a 636 ms y en pares).
- **Rechazos 401 en el log durante la corrida: 21, todos con un motivo esperado** por las pruebas que piden un 401:

  | Motivo | Cuántos |
  |---|---|
  | `sin_bearer` | 9 |
  | `token_malformado` | 3 |
  | `firma` | 3 |
  | `sesion_inactiva` | 2 |
  | `sesion_vencida` | 2 |
  | `exp` | 1 |
  | `sesion_cerrada` | 1 |

  **`iat_futuro` = 0, `nbf_futuro` = 0, y ningún 401 inesperado** (ninguna prueba dio rojo). No hay distancia al salto que reportar. Antes de la corrida el log tiene otras 2 líneas, de las 21:54:40 (`sin_bearer` y `token_malformado`), que son el control positivo del LEAD. En los logs hay 0 líneas con `eyJ`: no se filtró ningún token.

**Lectura (dato, no arbitraje):** con el reloj saltando, aunque con saltos menores, la suite no reprodujo los 3 rojos del 9-dic (§6.3). Tampoco hubo ningún `iat_futuro`. La causa de aquellos 3 sigue **NO VERIFICADA**. Logs, saltos y `junitxml` están en el scratchpad (`m11/m14_*`).

### 6.6 Suite de api con `--api-java` y N10 (M-17; contrato v1.11): **358 / 0 / 23 = gate + N10 en verde**

**Imagen:** `api` construida por el LEAD desde `f2cee1c` (V27 de DEV-B), **sin la capa del log** de diagnóstico. Imagen `67dbc813…`. `db` sobre `datos-bd-java`. No reconstruí ni recreé nada fuera del arnés.

**Cómo se corrió** (2026-12-09, de 23:03:38 a 23:25:15 UTC, 21 min 37 s), en segundo plano y sin cortes:
- La suite completa: `PROXY_DISPONIBLE=1 pytest services/api/tests --integracion --api-java --url-base https://localhost:8443 -q -rfEs --junitxml`, **sin `-l` ni `--showlocals`**.
- Logs de `api` con hora en los 16 contenedores (el inicial más 15 recreaciones), y el medidor de saltos, como en §6.5.

**Resultado:**
- **381 recogidas: 358 verdes, 0 rojos y 23 omitidas.**
  - Las 375 del gate quedan **iguales prueba por prueba** (352 / 0 / 23).
  - Las **6 de N10 (`test_api_java_n10.py`) están en verde**: el control positivo de la firma (el token re-firmado sin cambios da 200); `iat` + 3 s → 200; `iat` + 10 s → 401 `NO_AUTENTICADO`; `nbf` + 3 s → 200; `nbf` + 10 s → 401; `exp` − 1 s → 401.
  - Ningún rojo, así que no hay horas que anotar.
- **Medidor:** 42 retrocesos, pero todos de 0 a 33 ms. Esta vez el reloj de la VM casi no saltó (en §6.4 fueron de 425 a 636 ms, y en §6.5 de 106 a 390 ms). Con saltos así, la corrida no ejercita el margen de V27 frente al reloj real; eso lo cubre N10 con tokens fabricados.
- **Secretos:** 0 líneas con `eyJ` en los logs de `api` (el log de diagnóstico estaba apagado) y 0 apariciones de `JWT_SECRETO` en la salida de pytest.

**Pendiente, no es del TESTER:** restaurar `-hu05` y borrar `-java/infra/.env` (lo hace el LEAD).

## 7. M-18 paso 3 (15-dic): arnés después del corte

En `hu-09-java`, con la API trasladada a `services/api` en `6294cf1`, las tres suites usan la API Java del compose base. Se retiraron `--api-java` y el override de Java del arnés. N10 y HU-09 están habilitadas en las corridas de integración. Se conservaron las aserciones y los nombres de las pruebas. El control de carga y el paso P.3 consultan la salud desde el contenedor del motor. El guion del VPS usa `cargar-usuarios`.

Comandos de recolección ejecutados desde la raíz del worktree, uno por llamada en PowerShell.

```powershell
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -B -m pytest --collect-only -q -p no:cacheprovider --rootdir services/api services/api/tests --integracion --url-base https://localhost:8443
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -B -m pytest --collect-only -q -p no:cacheprovider services/simuladores/tests --integracion
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -B -m pytest --collect-only -q -p no:cacheprovider services/motor/tests --integracion
```

Con la salida de `services/api/pyproject.toml`, `--rootdir services/api` conserva los identificadores de API con prefijo `tests/`. Para comparar con los XML de `Movil_Buscador_capturas/HU09/suite-2060596/`, convertí cada ruta de prueba a su nombre de módulo en JUnit y conservé el nombre de prueba con sus parámetros. Los pares `classname` y `name` coinciden prueba por prueba, en el mismo orden.

| Suite | Recogidas | Identificadores ausentes o adicionales |
|---|---:|---:|
| API | 416 | 0 |
| Simuladores | 147 | 0 |
| Motor | 13 | 0 |

La futura corrida de API del paso 4 debe conservar `--rootdir services/api` para que su XML se pueda comparar con `api.xml`. La verificación del paso 3 se limitó a la recolección. Los resultados de ejecución y el turno de compose corresponden al paso 4 del LEAD.

### Adendas 1 y 2 de M-18 (15-dic)

El LEAD aceptó `faa48b5`. El rojo de `test_campos_de_cada_evento` se arbitró como «se apartó la prueba». La consulta de los últimos 500 eventos pasó de ordenar por UUID a ordenar por `ocurrido_en DESC`. Se conservaron las aserciones.

La revisión de las demás consultas quedó cerrada. `red_interna.py` ordena por `id` después de filtrar por traza. Sus consumidores comprueban un solo evento, una colección vacía, presencia, ausencia o tipos ordenados. HU-05 y HU-06 filtran por consulta y comprueban tipos, conteos o campos por tipo. En HU-07, `id DESC` desempata después de `ocurrido_en DESC`. Se conservaron esos órdenes.

El arnés enmascara los valores de credenciales configuradas en el entorno o `infra/.env` y los JWT que aparezcan en los fallos y sus capturas. La sustitución ocurre al preparar el reporte de pytest, después de evaluar las aserciones. Un fallo provocado sin Docker, con una clave de fixture y un segundo secreto inventado en la salida capturada, confirmó el enmascarado en consola y en JUnit. Las corridas usan `--tb=short`.

| Caso de §4.3 | Cobertura en `test_api_java_n2_n5_n8.py` |
|---|---|
| N2 | Un JPEG sintético obtiene candidato. El auxiliar recorre la raíz del proceso y sus montajes, incluidos los temporales. Encuentra la marca de control en `/tmp`, que se borra en la limpieza, y no encuentra la marca del JPEG. El caso sin candidato sigue en HU-05. |
| N3 | Compara el SHA-256 del JPEG enviado con los registrados por el doble en `/calidad` y `/comparar`. El doble conserva el resumen, no el cuerpo. |
| N4 | 401, 403, ruta con escape inválido (V26), cabecera inválida (V24) y `/error`. Comprueba formato JSON, código y cabeceras del contrato, y ausencia de HTML o traza de pila. |
| N5 | `/actuator` y `/actuator/health` devuelven el 404 del contrato. |
| N8 | El contenedor de la API carece de los comandos `python` y `python3`. |

Se recogieron **426 casos de API**, los **416** identificadores de `2060596` en el mismo orden relativo más **10** casos de esta adenda. La ejecución de integración queda para el LEAD.

```powershell
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -B -m pytest --collect-only -q --tb=short -p no:cacheprovider --rootdir services/api services/api/tests --integracion --url-base https://localhost:8443
```

Para ejecutar solo el archivo nuevo en el turno del LEAD:

```powershell
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -B -m pytest -q --tb=short -p no:cacheprovider --rootdir services/api services/api/tests/test_api_java_n2_n5_n8.py --integracion --url-base https://localhost:8443
```
