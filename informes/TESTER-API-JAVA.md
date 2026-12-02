# Informe TESTER — API-JAVA

**Contrato:** `docs/contratos/CONTRATO-API-JAVA.md` v1.8 (`c575c35`). **Encargo:** `ENCARGO-API-JAVA.md` M-6 (solo el arnés, §4.2).
**Rama:** `api-java`, worktree `Movil_Buscador-java`. Sin push.
**Estado:** arnés adaptado y **listo para el gate, SIN CORRER**. Hasta el turno del LEAD no levanté, recreé ni toqué contenedores ni el compose del proyecto, y no corrí nada con `--integracion`. No leí `services/api-java/` ni `informes/DEV-B-*`: del *override* solo uso su ruta.

## 1. Base del gate ("el arnés de hoy")

| Dato | Valor |
|---|---|
| `services/api/tests/` en `e0cc4f3` (base de `api-java`) | idéntico a `hu-05` `89c7808` y a `c575c35` (`git diff --quiet`, sin diferencias) |
| Último commit que cambió el arnés de hoy | `791c15f` ([TESTER] HU-05 v1.6) |
| Pruebas recogidas por el arnés de hoy (`pytest services/api/tests --collect-only`) | **375** |
| Pruebas recogidas por el arnés adaptado, con y sin `--api-java` | **375, los mismos IDs** (comparados uno a uno) |

**Diferencia con el contrato:** el contrato (§4.2 y el paquete de contexto) dice 204 pruebas. El arnés de hoy recoge **375** (por archivo: compose_vps 14, contrato_openapi 4, dependencias 8, despliegue_vps 21, errores 14, hu01_bitacora_config 14, hu01_bloqueo 10, hu01_login 15, hu01_sesion 12, hu02 9, hu03_mock_y_roles 14, hu03_placa 26, hu04_sin_cache 28, hu05_motor_doble 20, hu05_rostro 46, hu06_revision 27, hu07_bitacora_db 21, hu07_consulta_bitacora 18, logs 5, proxy_nginx 36, red 9, salud 4). No sé de dónde sale el 204: puede ser otro conteo, por ejemplo sin las omitidas. Los verdes y las omitidas reales salen solo de la corrida del gate. El criterio que aplico es el de la M-6: **mismas pruebas, mismos verdes, mismas omitidas** entre las dos corridas.

## 2. Cambios del arnés, por archivo (solo mecanismo)

Ninguna aserción se quitó ni se aflojó. Las únicas líneas `assert` del diff son mensajes de falla del mecanismo ("en api" → "en la red interna") y el `returncode == 0` de la búsqueda, que pasó a `arnes_api.buscar_marcas` (`codigo == 0` de `docker export`). Lo que se compara en cada prueba no cambia.

| Archivo | Cambio | Punto de la evaluación §2.1 |
|---|---|---|
| `arnes_api.py` (nuevo) | `archivos_compose` (con `--api-java` agrega `-f services/api-java/docker-compose.java.yml`; si se pide Java y el archivo no está, la sesión **falla**, nunca corre contra Python en silencio); `comando_api` (§3.6); `ContenedorPruebas`; `entorno_contenedor` (`docker inspect`); `buscar_marcas` (`docker export` leído en el anfitrión) | 1, 2, 3, 4, 5, 6, `--api-java` |
| `compose.pruebas.yml` (nuevo) | Contenedor de pruebas `pruebas` (`python:3.12.8-slim`, la misma imagen de `motor-doble`) en **otro proyecto** (`movil-buscador-pruebas`), unido a la red `interna` del proyecto como red externa. Sin puertos, sin volúmenes, solo lectura. Así `docker compose config` del proyecto no cambia (`test_red`, `test_compose_vps`). Lo levanta el arnés la primera vez que lo necesita y lo baja al final de la sesión de pytest | 1 |
| `conftest.py` | Opción `--api-java`. `Compose._base` arma los `-f` con `archivos_compose`. `get_en_red` hace el GET desde el contenedor de pruebas (pierde el parámetro `desde`). `pytest_sessionfinish` baja el contenedor de pruebas | 3, `--api-java` |
| `red_interna.py` | `Sistema(api_java=…)`. `_base` con `archivos_compose`. `lote` y el nuevo `en_red` corren el trabajador en el contenedor de pruebas. `asegurar_config_base` lee el entorno de `api` con `docker inspect` (sigue la regla de antes: si `api` no está en marcha, entorno vacío). Nuevos `comando`, `id_contenedor` y `buscar_marcas` | 1 |
| `test_hu05_rostro.py` | `test_no_candidato_no_deja_nada`: la búsqueda de la marca pasa de `python` dentro de `api` a `docker export` en el anfitrión. Mismo recorrido: se saltan las carpetas que empiezan con `/proc`, `/sys`, `/dev` y `/app/tests`, los enlaces y lo que pasa de 50 MB. La aserción (ninguna marca en ningún archivo) no cambia | 4, 7 |
| `test_hu06_revision.py` | `en_paralelo`: el trabajador con hilos corre en el contenedor de pruebas | 2 |
| `test_hu01_bitacora_config.py` | `test_carga_de_usuarios_idempotente`: el comando sale de `comando("cargar_usuarios")`. Contra Python sigue siendo `python -m app.cargar_usuarios`, contra Java `cargar-usuarios` | 5 |
| `test_hu07_bitacora_db.py` | `test_base_recien_migrada`: `comando("migrar_esquema")`. Contra Python sigue siendo `alembic upgrade head`, contra Java `migrar` | 6 |
| `test_red.py` | `test_api_alcanza_simuladores_por_la_red_interna`: el GET sale del contenedor de pruebas (ver la duda 3) | 3 |
| `ayudas_rostro.py` | Solo el docstring de `Doble` | — |

Lo que no cambió y ya no corre `python` en `api`: `test_hu03_mock_y_roles` y `test_hu07_bitacora_db::test_la_api_usa_api_app` ya usaban `docker inspect movil-buscador-api-1`. `psql` sigue en `db` y `nginx -v` en `proxy`.

## 3. Comprobaciones hechas (sin contenedores)

- `pytest services/api/tests --collect-only`: 375 con y sin `--api-java`, los mismos IDs que el arnés de hoy.
- `pytest services/api/tests` sin `--integracion`: 375 omitidas, como antes.
- Ensayo de `arnes_api` sin Docker (script en el scratchpad, no versionado), con la salida de `docker export` y de `docker inspect` simuladas:
  - `archivos_compose`: Python sin el override; Java con el override al final; Java sin el archivo, falla.
  - `comando_api`: los 4 comandos.
  - `buscar_marcas`: encuentra la marca en un archivo de `/tmp` y en uno de `/`; salta `/proc`, `/dev`, `/app/tests`, un prefijo `/dev…` (como antes), los enlaces simbólicos y duros y lo que pasa del tope.
  - `entorno_contenedor`: valores vacíos y con `=`.
- `docker compose -f services/api/tests/compose.pruebas.yml config` (solo lee el archivo): válido; sin `RED_INTERNA`, falla con su mensaje.

## 4. Cómo se corre el gate (con el turno del LEAD, después de la sesión del viernes 4-dic)

Desde la raíz del worktree, con `infra/.env` (lo resuelve el LEAD en la M-n del turno) y el venv `C:\Willy\Trabajo\MININTER\venv-pruebas`, en segundo plano:

```text
# 1) arnés de hoy (c575c35) contra Python
pytest <copia de services/api/tests en c575c35> --integracion      # ver la duda 5
# 2) arnés adaptado contra Python
pytest services/api/tests --integracion
```

Las dos corridas tienen que dar las mismas pruebas, los mismos verdes y las mismas omitidas. Después del rebase sobre `main`, el gate se repite (contrato §9). Contra Java, más adelante: `pytest services/api/tests --integracion --api-java`.

Notas para la corrida:
- El contenedor de pruebas usa `python:3.12.8-slim`. Si la imagen no está en la máquina, el primer `up` la descarga.
- El contenedor de pruebas se une a la red `interna` (nombre real tomado de `docker compose config` del proyecto). Si se corta la sesión, puede quedar en marcha: `RED_INTERNA=<red> docker compose -f services/api/tests/compose.pruebas.yml down` lo baja. Mientras esté unido, la red no se puede borrar con `down` del proyecto.

## 5. Dudas para el LEAD (no las resolví yo)

1. **`docker export` (y `docker cp`) no ven los `tmpfs` ni los volúmenes.** Contra Python no cambia nada: el `api` de hoy solo monta `/app/tests` (que la búsqueda ya excluía) y no tiene `tmpfs`. Pero el *override* de Java lleva `tmpfs` (contrato §5), y el directorio temporal de Tomcat y del *multipart* es justo lo que N2 quiere revisar. Con lo que fija la §4.2, una marca que quede en el `tmpfs` de Java **no se vería** y la prueba daría verde. Opciones (las elige el LEAD):
   - (a) buscar desde un contenedor auxiliar con `--pid=container:<api>` y `CAP_SYS_PTRACE`, recorriendo `/proc/1/root`, que ve los `tmpfs`;
   - (b) `docker exec api` con una herramienta que no sea `python`, lo que depende de lo que traiga la imagen de DEV-B;
   - (c) dejarlo así para el gate y resolverlo en N2.
   Para el gate contra Python, (c) alcanza.
2. **`services/motor/tests/conftest.py:128` y `services/simuladores/tests/conftest.py:150` también corren `python` dentro de `api`**. El primero es el trabajador; el segundo, un pedido por la red interna. Con Java fallarían. La §4.1 pide que esas dos suites no cambien de resultado, pero la M-6 limita mis commits a `services/api/tests/`. ¿Las adapto en otra M-n (con el mismo `arnes_api` y la opción `--api-java` en sus `conftest`) o quedan fuera?
3. **`test_api_alcanza_simuladores_por_la_red_interna` (`test_red.py`)**: antes el GET salía de `api`; ahora sale del contenedor de pruebas, en la misma red `interna`. La aserción (200 y `{"estado":"ok"}`) no cambia, pero lo que demuestra pasa de "api alcanza simuladores" a "simuladores responde en la red interna". Que la API alcanza los simuladores lo siguen demostrando las consultas de placa de HU-03. Lo dejo a tu arbitraje.
4. **Conteo: 375 frente a 204** (§1).
5. **Cómo corro "el arnés de hoy" en el turno.** No puede estar en otro worktree, porque el nombre de proyecto es fijo y cambiaría el contexto de *build* y el montaje de `api`. Propongo extraer `services/api/tests` y `services/simuladores/tests/ayudas_jpeg.py` de `c575c35` con `git archive` en una carpeta temporal **dentro** del worktree, sin versionar, para que el `conftest` encuentre `infra/`, y borrarla al terminar. ¿Vale, o prefieres otra forma?
