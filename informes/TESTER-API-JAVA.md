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
