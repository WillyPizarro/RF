# Informe TESTER — API-JAVA

**Contrato:** `docs/contratos/CONTRATO-API-JAVA.md` **v1.9** (`7ad8333`). **Encargo:** `ENCARGO-API-JAVA.md` M-6 y M-7 (solo el arnés, §4.2).
**Rama:** `api-java`, worktree `Movil_Buscador-java`. Sin push.
**Estado:** arnés v1.9 adaptado en las tres suites (`services/api/tests`, `services/motor/tests` y `services/simuladores/tests`), **listo para el gate y SIN CORRER**. Hasta el turno del LEAD no levanté, recreé ni toqué contenedores ni el compose del proyecto, y no corrí nada con `--integracion`. No leí `services/api-java/` ni `informes/DEV-B-*`: del *override* solo uso su ruta.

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
