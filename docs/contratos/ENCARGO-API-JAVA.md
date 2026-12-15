# ENCARGO — API-JAVA (DEV-B, TESTER y DEV-A)

**Contrato:** `docs/contratos/CONTRATO-API-JAVA.md` **v1, aprobado** (humano vía PM, 2026-12-02, con las decisiones 1 a 7). Este encargo también está aprobado.
**Rama:** `api-java` (worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-java`), desde `hu-05` `e0cc4f3`. Sin push ni merge.
**LEAD:** herdr `w5:p3`. **PM:** `w5:p1`.

## Reglas

1. Cada uno toca solo sus rutas (contrato §10 y `AGENTS.md`). Commits solo de sus rutas, con `git add` de archivos explícitos y prefijo `[DEV-B]`, `[TESTER]` o `[DEV]`. Sin `Co-Authored-By`.
2. Nadie hace push ni merge. Nadie pregunta al humano: las dudas van al LEAD.
3. **El compose del proyecto lo usa uno a la vez**, con el turno que da el LEAD en una M-n (contrato §5). DEV-B no toca el compose, los volúmenes ni los puertos del proyecto sin turno.
4. La suite completa (~10 min) va en segundo plano. Si se corta, se avisa: la `api` puede quedar con una configuración de prueba.
5. Ningún secreto en la consola, en un log ni en un archivo versionado (`JWT_SECRETO`, `CAPTURA_LLAVE`, claves). Las longitudes se comprueban sin imprimir el valor.
6. La palabra prohibida de la regla 1 no aparece en ningún lado.
7. DEV-B y el TESTER no se pasan trabajo entre ellos: lo que no dice el contrato se pregunta al LEAD, y si hace falta hay contrato v2.

## Qué entrega cada uno

**DEV-B** (`informes/DEV-B-API-JAVA.md`):
- La API en Java en `services/api-java/` por bloques (Plan), con el *override* `services/api-java/docker-compose.java.yml` y los comandos `migrar` y `cargar-usuarios`.
- En su informe: las versiones fijadas (Temurin, Spring Boot, Flyway del BOM, driver), cómo se cumple cada fila C1 a C7, la longitud de `JWT_SECRETO` ≥ 32 bytes (sin el valor) y cada diferencia de validación que haya encontrado.
- Rostro y revisión, **solo después** del veredicto de HU-05/06 y del rebase (M-n del LEAD).
- Aviso de cada bloque terminado: `ESTADO DEV-B: <bloque> <commit>`. Al final: `ENTREGA DEV-B`.

**TESTER** (`informes/TESTER-API-JAVA.md`):
- Después de la entrega del bloque HU-05/06 y del rebase: arnés adaptado (contrato §4.2) y **gate contra Python**.
- La fotografía de V1 a V15 y R1 a R5 contra Python, y las pruebas nuevas N1 a N9 (contrato §4.3), corridas primero contra Python.
- Corridas contra Java cuando el LEAD dé el turno. Carga B2 con Java.

**DEV-A** (encargos propios: `ENCARGO-HU-05.md`, HU-09, DESPLIEGUE-01):
- Para esta reescritura: congelar `services/api/` (Python) desde el veredicto de HU-05/06, y en la ventana de corte el compose base, `herramientas`, `scripts/desplegar.ps1` y el manual (contrato §7).

## Aviso de vuelta

`herdr agent prompt lead "ENTREGA <ROL>: <resumen + commit + ruta del informe>"` (o `ESTADO <ROL>: …` para un avance). El nombre del LEAD se confirma con `herdr agent list`.

## Plan (base: evaluación §4.4 del ARCH, ajustada al bloque del viernes 4-dic; días corridos)

La entrega es el **30-dic**. El **31-dic al 2-ene es solo reserva** (R4) y no se usa en el plan. **La demo al MININTER va con la API en Java**, después del veredicto de Java y con el VPS (adendas del humano del 2-dic). **El bloque HU-05 + HU-06 es el viernes 4-dic** (PRD `0ecd0da`): la preparación y el guion van el jueves 3-dic.

**Cuándo arranca DEV-B (decisión del LEAD, dentro de la decisión 4): el jueves 3-dic, sin el compose del proyecto.** Se levanta el 2-dic a la noche solo para leer. El 3-dic escribe código y prueba con contenedores propios (otro nombre de proyecto, sin puertos publicados, sus propios volúmenes): no choca con la preparación de DEV-A, que usa el compose del proyecto. **El 4-dic, durante la sesión del bloque, DEV-B no corre contenedores ni builds de Maven** (la máquina es del bloque). Sí puede escribir código. Retoma los builds cuando yo avise que terminó la sesión. Así gana un día frente al §4.4, sin tocar la máquina del bloque.

| Fechas | DEV-A | DEV-B (Java) | TESTER | LEAD |
|---|---|---|---|---|
| 2-dic (noche) | Se levanta y lee | Se levanta y lee: contrato, `AGENTS.md`, la API en Python | Se levanta y lee | Contrato aprobado; levanta a los tres |
| **Jue 3-dic** | **Preparación del bloque** (M-25 y M-34 de `ENCARGO-HU-05.md`: motor por defecto 0,28 / `demo-nocal`, adb, compose) | Base y migraciones (Flyway V1 a V4), **sin el compose del proyecto** | **Guion del bloque**; prueba del motor por defecto (M-34) | Revisa la preparación |
| **Vie 4-dic** | **Sesión del bloque en el S23 (Python)** | Sesión y acceso (HU-01, HU-02): **solo código**, sin contenedores ni Maven durante la sesión | Sesión | Sesión |
| 5 y 6-dic | Arreglos del bloque en Python, si hay | Sesión y acceso; placa (HU-03) | Informe del bloque; **suite completa en Python** (con mi orden) | **Veredicto HU-05/06** y PR (push y merge solo con el OK del humano) |
| 7-dic | HU-09 en la app, en la rama `hu-09` contra dobles (CONTRATO-HU-09 v1, aprobado) | Placa y bitácora (HU-03, HU-07) | — | Rebase de `api-java` sobre `main` (si ya se mergeó); crea `hu-09` desde `main` |
| 7 al 10-dic | HU-09 en la app | Placa y bitácora; turnos del compose para Java después del gate del arnés | **Arnés adaptado + gate contra Python** (contrato §4.2); fotografía V/R | Turnos del compose |
| 11 al 15-dic | VPS, fase B de DESPLIEGUE-01, cuando exista (en Python) | **Rostro y revisión** (HU-05, HU-06), desde el commit con veredicto | Pruebas nuevas N1 a N9 y de HU-09; corridas con Java | Arbitra los rojos |
| 16 y 17-dic | Apoyo y arreglos | Cierre con la suite en verde con `--api-java` (2) → **ENTREGA DEV-B ~17-dic** | Corridas con Java | — |
| 18-dic | Ventana de corte: compose, `herramientas`, `desplegar.ps1`, manual | Ventana de corte: Java pasa a `services/api/` | — | Etiqueta `api-python-referencia`; M-n de la ventana |
| 18 y 19-dic | — | — | **Una sola suite completa** sobre el commit de corte; carga B2 con Java | **Veredicto de la API en Java** y PR |
| 20 al 23-dic | HU-09: la app (hecha desde el 7-dic en `hu-09`) con el *endpoint* real | **Endpoint de HU-09** en `services/api/` (ya en Java), en `hu-09` rebasada sobre `main` (CONTRATO-HU-09 §8) | Pruebas de HU-09 contra Java y sesión en el S23 | Rebase de `hu-09`; **veredicto de HU-09 ~23-dic** |
| 20 al 28-dic | Despliegue en Java de `api` y `herramientas` en el VPS (sin tocar el motor ni la galería); K3 y aceptación (cuando exista el VPS). **Demo al MININTER con Java**, después del veredicto y del VPS | Arreglos | Pruebas de aceptación | DESPLIEGUE-01 v3; cierre |
| 29 y 30-dic | Documentos de entrega, Keycloak documentado, borrado y acta. **Entrega el 30-dic** | | | |

**Margen:**

- **Estimación central** (14 días de DEV-B desde el 3-dic): ENTREGA hacia el 17-dic y veredicto el 18 y 19-dic. Quedan unos 2 días antes del 21-dic, el hito del cliente.
- **Estimación pesimista** (+3 días): ENTREGA el 20-dic y veredicto el 21 y 22-dic. Consume el margen, pero entra antes del 30-dic. **El 2-ene sigue siendo solo reserva.**
- **Ruta crítica:** el veredicto de HU-05/06 del 5 y 6-dic (de él dependen el rebase, el arnés y el rostro en Java) y la fecha del VPS (la demo y K3).

**Gates del humano en el plan** (vía PM): el push y el merge de `hu-05` hacia el 6-dic, y el push y el merge de `api-java` hacia el 19-dic (el contrato de HU-09 ya está aprobado, 2-dic). Si la demo es antes del 23-dic, puede ir sin HU-09. Si un gate se atrasa, se corre lo que depende de él.

## Instrucciones del ciclo (M-n)

### M-1 (2026-12-02): arranque (contrato v1 aprobado)

- **DEV-B:** hoy, solo lees: el contrato v1, `AGENTS.md` (tu fila) y la API en Python (`services/api/app/`, `alembic/versions/`, `Dockerfile`, `infra/docker-compose.yml` servicio `api`). Desde el **jueves 3-dic**: base y migraciones, en `services/api-java/`, con contenedores propios aislados. **Viernes 4-dic:** solo código, sin contenedores ni Maven hasta mi aviso de fin de la sesión. Avisas cada bloque con `ESTADO DEV-B`. Rostro y revisión, solo con una M-n mía (después del veredicto de HU-05/06).
- **TESTER:** nada de API-JAVA hasta la entrega del bloque. Tu prioridad es `ENCARGO-HU-05.md` (M-34, guion y sesión). El arnés (contrato §4.2) empieza con una M-n mía, después del rebase.
- **DEV-A:** nada de API-JAVA ahora. Tu prioridad es `ENCARGO-HU-05.md` (M-25, M-34 y sesión). No tocas `services/api-java/`.

### M-2 (2026-12-02): DEV-B arranca HOY (aprobado por el humano vía PM)

**Reemplaza:** en la M-1 y en el Plan, "hoy solo lees" y "desde el jueves 3-dic".

- **DEV-B:** desde hoy, 2-dic, escribes código en `services/api-java/`: base, Flyway V1 a V4 y sesión. **Solo código.** Sin contenedores ni Maven contra el compose del proyecto, ni contra sus volúmenes o puertos (decisión 4). Si para compilar o probar necesitas un contenedor, va **propio y aislado**: otro nombre de proyecto, sin puertos publicados y tus propios volúmenes, como estaba fijado para el 3-dic. **El viernes 4-dic, durante la sesión del bloque, no corres contenedores ni Maven** hasta mi aviso. El resto del contrato v1.1 sigue igual. Avisas cada bloque terminado con `ESTADO DEV-B: <bloque> <commit>`.

### M-3 (2026-12-02): HU-09 sale de esta rama (CONTRATO-HU-09 v1, aprobado)

**Reemplaza:** en el Plan, el *endpoint* de HU-09 del 16 y el 17-dic.

- **DEV-B:** el *endpoint* de HU-09 **no** va en `api-java` ni en `services/api-java/`: cambia `openapi.json` y rompería la equivalencia con Python. Lo construyes **después del merge de `api-java`**, en la rama `hu-09`, ya en `services/api/`, con una M-n mía (CONTRATO-HU-09 §8). Tu ENTREGA de la API sigue hacia el 17-dic, sin HU-09.

### M-4 (2026-12-02): memoria del sistema completo con la API en Java (PRD PA #42 a, `89c7808`)

**Reemplaza:** nada; se suma a la mejora medible (contrato §4.4, decisión 5).

El PRD deja el mínimo del VPS (2 vCPU y 4 GB) como **no verificado con la JVM**. Se mide en dos momentos, antes del VPS:

- **DEV-B, en tu primer turno del compose del proyecto con `--api-java`** (yo te lo doy, después del gate del arnés): `docker stats --no-stream` de **todos** los servicios del compose (db, auth, simuladores, motor con la galería de 20, api en Java, proxy), en reposo y después de un humo corto (login, placa y una consulta de rostro). Anotas en tu informe el uso por servicio y la suma, junto con el tope de la JVM (`JAVA_TOOL_OPTIONS`). Sin secretos en la salida.
- **TESTER, en la carga B2 con Java:** el mismo `docker stats` en el pico de la carga, por servicio y la suma, en `informes/TESTER-CARGA.md`.

**Lectura:** la suma frente a 4 GB, dejando lugar al sistema operativo. Si la suma en el pico pasa de unos 3 GB, me avisas en el momento: va al PM como riesgo del mínimo del VPS (PA #42).

### M-5 (2026-12-02): rostro y revisión YA (CONTRATO-API-JAVA v1.4, opción B aprobada por el humano)

**Reemplaza:** en la M-1, la M-2 y el Plan, "rostro y revisión, solo después del veredicto de HU-05/06" y la fila del 11 al 15-dic.

- **DEV-B:** empiezas **ya** rostro y revisión (HU-05 y HU-06; incluye `GET /v1/consultas` y `/v1/consultas/{id}`), con el contrato §3.2 a §3.4, §1.12 y §1.13 y N2/N3/N6/N9 en mente. **Base de referencia: `hu-05` `89c7808`.** Su `services/api/` sin `tests/` es idéntico al de tu rama (`e0cc4f3`), así que lees la copia de `api-java`. Mismas reglas: compose propio aislado, nunca el del proyecto; **el viernes 4-dic, durante la sesión, sin contenedores ni Maven** hasta mi aviso.
- **Después del veredicto de HU-05/06:** te mando una M-n con el diff de `services/api/` (sin `tests/`) entre `89c7808` y el commit con veredicto. Lo portas. Si está vacío, no hay nada que portar.
- **Plan:** la ENTREGA DEV-B puede adelantarse del ~17-dic. Me avisas por cada bloque con `ESTADO DEV-B`.

### M-6 (2026-12-02): TESTER, arnés adaptado DESDE YA (CONTRATO-API-JAVA v1.8, adelanto aprobado por el humano vía PM)

**Reemplaza:** en la M-1, "el arnés empieza con una M-n mía, después del rebase"; en "Qué entrega cada uno" (TESTER), "después de la entrega del bloque HU-05/06 y del rebase"; en el Plan, la fila del 7 al 10-dic para el arnés. **El LEAD ahora es herdr `w5:pA`, nombre `lead`** (confírmalo con `herdr agent list`).

**TESTER, alcance de esta M-6: solo el arnés (contrato §4.2).** La fotografía V/R y las N1 a N9 van en otra M-n.

1. **Dónde:** worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-java`, rama `api-java`. Lo compartes con DEV-B: `git add` de archivos explícitos y `git commit -- <rutas>` solo de `services/api/tests/` e `informes/TESTER-API-JAVA.md`, prefijo `[TESTER]`, sin `Co-Authored-By`. No hay push.
2. **Base del gate:** `services/api/tests/` es idéntico en `e0cc4f3` y en `hu-05` `89c7808`. El "arnés de hoy" es ese, y anotas su commit en el informe.
3. **Qué haces (contrato §4.2, puntos 1 a 7 de la evaluación §2.1):**
   - Nada del arnés corre `python` dentro del contenedor `api`. Los pedidos desde la red interna salen de un **contenedor de pruebas propio en la red `interna`**, con su definición en `services/api/tests/`. El entorno se lee con `docker inspect`. La marca del JPEG se busca en una copia del sistema de archivos (`docker export` o `docker cp`).
   - HU-01 (`cargar_usuarios`) y HU-07 (`alembic upgrade head`) usan contra Java los comandos `migrar` y `cargar-usuarios` (§3.6), y contra Python los de hoy.
   - `--api-java` agrega `-f services/api-java/docker-compose.java.yml`. Sin esa opción, todo corre contra Python como hoy.
   - **Ninguna aserción se quita ni se afloja.** El veredicto lo comprueba con `git diff` de las pruebas. En el informe va la lista de cambios por archivo: solo mecanismo, nunca lo que se compara.
   - Del lado de Java te guías por el contrato. **No lees `services/api-java/` ni `informes/DEV-B-*`**: del *override* solo usas su ruta.
4. **Contenedores y máquina (condiciones del humano):**
   - **Hasta mi turno no corres nada que levante, recree o toque el compose del proyecto.** El nombre de proyecto `movil-buscador` es fijo, así que cualquier `--integracion` desde `-java` pega en el compose de `-hu05`, que tiene la galería de 20 y la evidencia de H10. Eso incluye `docker compose up/run/exec/down` y los volúmenes. Sí puedes: escribir código, `pytest --collect-only` y pytest **sin** `--integracion`, con el venv `C:\Willy\Trabajo\MININTER\venv-pruebas`. Tampoco construyes imágenes ni levantas contenedores propios antes de mi turno.
   - En `-java` no hay `infra/.env`. No lo crees ni lo copies: lo resuelvo yo en la M-n del turno.
   - **Jueves 3-dic:** no le pides nada a DEV-A, que revisa el guion con el humano.
   - **Viernes 4-dic:** tu prioridad es la sesión del bloque (`ENCARGO-HU-05.md`). Durante la sesión el arnés queda en pausa, sin contenedores ni Maven.
5. **Gate (contrato §4.2):** se corre con un turno del compose que te doy en una M-n, **después de la sesión del viernes 4-dic**, coordinado con la suite de HU-05/06. Se hacen dos corridas contra Python, en segundo plano: el arnés de hoy y el adaptado, que tienen que dar las mismas pruebas, los mismos verdes y las mismas omitidas (contrato: 204; si hoy da otro número, me lo informas). Después del rebase sobre `main` se repite el gate (contrato §9, v1.8).
6. **Aviso:** cuando el arnés esté listo para el gate, sin correrlo, me mandas `herdr agent prompt lead "ESTADO TESTER: arnés API-JAVA listo para gate <commit>, informes/TESTER-API-JAVA.md"`. Las dudas me las mandas a mí: no se completan solas ni van a DEV-B.

### M-7 (2026-12-02): respuestas a las 5 dudas del arnés (TESTER `9786608`; CONTRATO-API-JAVA v1.9)

**Reemplaza:** en la M-6 punto 5, "contrato: 204". Ahora vale lo que recoge el arnés de hoy: 375, más motor y simuladores. Lo demás de la M-6 sigue igual: sin contenedores ni `--integracion` hasta mi turno.

**TESTER:**

1. **Duda 1 (`tmpfs`), arbitrada como "el contrato no lo decía": opción (a).** La búsqueda de la marca la hace un contenedor auxiliar de pruebas con `--pid=container:<api>` y `CAP_SYS_PTRACE` (solo en ese auxiliar). Recorre `/proc/<pid de api>/root`, con las mismas exclusiones de hoy (`/proc`, `/sys`, `/dev`, `/app/tests`, enlaces, > 50 MB). **Reemplaza a `docker export`** en `test_no_candidato_no_deja_nada` y corre igual contra Python y contra Java, así que entra en el gate. (b) queda descartada porque depende de la imagen de DEV-B, y (c) porque dejaría pasar en N2 justo lo que N2 quiere ver. Contrato v1.9 §4.2. Lo pruebas como hasta ahora, sin Docker: en el ensayo agregas un `tmpfs` simulado y un volumen.
2. **Duda 2 (motor y simuladores): sí, se adaptan ahora, en esta misma tanda.** `services/motor/tests/` y `services/simuladores/tests/` son rutas tuyas (`AGENTS.md`). Usas el mismo `arnes_api` y `--api-java` en sus `conftest`, con las mismas reglas (ninguna aserción quitada ni aflojada, lista de cambios por archivo en el informe). El gate suma esas dos suites: el arnés de hoy contra el adaptado, contra Python.
3. **Duda 3 (`test_red`): aceptada, sin cambiar el ID de la prueba.** La aserción no se afloja; lo que cambia es desde dónde sale el pedido. En la docstring citas la prueba de HU-03 que demuestra que `api` alcanza a `simuladores` (una consulta de placa por el proxy). Va como nota en el veredicto.
4. **Duda 4 (375 frente a 204):** el 204 del contrato era un dato errado. Lo corregí en la v1.9.
5. **Duda 5 (el arnés de hoy en el turno): vale tu propuesta.** Haces un `git archive` de `c575c35` (`services/api/tests`, `services/motor/tests`, `services/simuladores/tests` y lo que importen) en una carpeta temporal **dentro** del worktree, sin versionarla. La borras al terminar y lo anotas en el informe. Nunca `git add` de esa carpeta.
6. **Para el turno (lo resuelvo yo en la M-n del gate, no tú):** `infra/` y `services/motor/` de `api-java` todavía no tienen el motor por defecto 0,28 de `hu-05` (`75948c6`), y en `-java` no hay `infra/.env`. Antes del gate decido desde qué árbol se levanta el compose y cómo queda restaurado para la suite de HU-05/06.
7. **Aviso:** `ESTADO TESTER: arnés API-JAVA v1.9 listo para gate <commit>`, sin correrlo.

### M-8 (2026-12-02): arnés v1.9 aceptado para el gate (TESTER `132cd9d`)

**Reemplaza:** nada.

- **Revisado por el LEAD:** solo rutas del TESTER. Las aserciones que se fueron (`docker export`, pedidos desde `api`) eran del mecanismo y tienen su reemplazo en el mecanismo nuevo (auxiliar, contenedor de pruebas). Ya no queda ningún `exec` en `api`. Los IDs no cambiaron: api 375, motor 12, simuladores 147.
- **NO VERIFICADO hasta el turno:** que el auxiliar pueda leer `/proc/1/root` en Docker Desktop. Si falla, la prueba falla y no da verde: lo arbitro en el turno. Los enlaces simbólicos quedan sin ensayar en Windows (esa parte del recorrido es la de antes).
- **Rojos de antes, fuera del gate:** `services/simuladores/tests/test_aislamiento.py::test_caddyfile_no_enruta_a_simuladores` y `::test_app_no_conoce_el_simulador`. Ya fallan sin `--integracion` con el arnés de hoy. **No se tocan antes del gate**, para que las dos corridas sean comparables. Después del gate los arbitro aparte (el proxy pasó de Caddy a NGINX; la app es Flutter).
- **TESTER: en espera.** El gate va con mi M-n de turno, después de la sesión del viernes 4-dic. Hasta entonces, nada de API-JAVA.

### M-9 (2026-12-02): DEV-B, interfaz `VerificadorCredenciales` (CONTRATO-API-JAVA v1.10, aprobado por el humano)

**Reemplaza:** nada. Se suma a lo entregado (`11bee83`). **El LEAD ahora es herdr `w5:pA`, nombre `lead`.**

1. **Qué:** la verificación de la clave del login pasa por una interfaz `VerificadorCredenciales` (por ejemplo `claveValida(usuario, clave)`), con **una sola** implementación, la de Supabase de hoy. `AuthControlador` (hoy `new SupabaseAuth(config)`, `auth/AuthControlador.java:53`) recibe la interfaz. Sin implementación de Keycloak, sin variables de entorno nuevas y sin cambio observable. El orden del login no cambia: el bloqueo por intentos (`control_acceso`) va antes de verificar la clave, dentro de la misma transacción. Referencia: `docs/arch/viabilidad/KEYCLOAK.md` patrón 1, rama `arch-viabilidad` `5b7c6eb` (lo lees con `git show 5b7c6eb:docs/arch/viabilidad/KEYCLOAK.md`).
2. **Cómo se comprueba:** tu diferencial contra Python (escritura, rutas, rostro) y el humo de HU-01 (login correcto, clave incorrecta, bloqueo, cuenta desconocida) dan lo mismo que antes. Todo en tu compose propio aislado; nunca en el del proyecto. En el informe van los conteos antes y después.
3. **Calendario:** **jueves 3-dic, libre**. **Viernes 4-dic, durante la sesión del bloque: sin contenedores ni Maven** hasta mi aviso (puedes escribir código).
4. **Aviso:** `ESTADO DEV-B: VerificadorCredenciales <commit>`, con la ruta del informe.

### M-10 (2026-12-06): turno del gate del arnés (plan aprobado por el humano vía PM, 6-dic)

**Reemplaza:** en la M-6 punto 5 y la M-7 punto 5, "el arnés de hoy" = `c575c35`. Después del rebase sobre `main` `5a03648` (api-java `897571f`), **el arnés de hoy es el de `main` `5a03648`** (`services/api/tests`, `services/motor/tests`, `services/simuladores/tests` y lo que importen), con un `git archive` en una carpeta temporal **dentro** del worktree, sin versionar, que se borra al terminar. En la M-7 punto 6: el árbol ya está decidido (abajo). **El LEAD ahora es herdr `w7:p6`, nombre `lead`.** El PM es `w7:p1`.

**Decisiones del turno (las aprobó el humano vía PM el 6-dic):**
- El compose se levanta desde `-java` con el proyecto `movil-buscador`, que es el mismo de `-hu05`. El archivo base va con `infra/docker-compose.fotos.yml` y **sin** el *override* de Java. Este turno es **solo el gate**: las dos corridas son contra Python. **Nada de `--api-java`**, que espera la `ENTREGA DEV-B` (contrato §8).
- Se comparten con `-hu05` los volúmenes `datos-bd`, `fotos-galeria` y `proxy-certs`. Antes de levantar nada, el LEAD respalda `datos-bd` (en solo lectura y fuera del repo). Ese respaldo se conserva hasta que el acta FR-10 esté firmada.
- El LEAD copia `infra/.env` de `-hu05` a `-java`, porque el conftest lo lee de la raíz del worktree. No se versiona y se borra al restaurar. **Tú no lo creas, no lo copias y no lo lees** (las pruebas sí).
- **Nunca** `down`, `down -v`, `volume rm` ni `prune`. El compose lo levanto y lo restauro yo. Tú solo corres pytest, y las disruptivas hacen lo suyo.

**TESTER:**

0. **Antes de cualquier contenedor:** `main` trajo una sola prueba nueva frente a `e0cc4f3`, que es `services/motor/tests/test_motor_umbral_por_defecto.py`. Usa `desde_api` y `compose("exec", "-T", motor, ...)` y recrea el motor con `up --force-recreate`. Revisas que corra con el mecanismo del arnés adaptado: ningún `python` dentro de `api`, y la lectura del entorno por el contenedor de pruebas o por `docker inspect` si hace falta. Ninguna aserción se quita ni se afloja. Después me informas el conteo nuevo con `--collect-only` de los dos arneses: api 375, motor 12+n, simuladores 147. Si cambias algo, `[TESTER]` con `git commit -- <rutas>`. **Aviso:** `ESTADO TESTER: M-10 paso 0 <commit o 'sin cambios'>, conteos`. Espera mi aviso de compose arriba.
1. **Humo (con mi aviso):** primero, solo `test_no_candidato_no_deja_nada` con el arnés adaptado y `--integracion`. Así se ve si el auxiliar lee `/proc/<pid>/root` en Docker Desktop (estaba NO VERIFICADO en la M-8). Si falla, me avisas y paras: lo arbitro antes de seguir.
2. **Corrida 1:** el arnés de hoy (`main`), con api, motor y simuladores y `--integracion`, en segundo plano. **Nunca la cortas:** si se corta, la api puede quedar con una configuración de prueba.
3. **Corrida 2:** el arnés adaptado, igual que la 1.
4. **Comparación:** las mismas pruebas recogidas, los mismos verdes y las mismas omitidas. Los 2 rojos previos de `test_aislamiento` se esperan en las dos corridas y quedan fuera del gate. **Cualquier otro rojo, o una disruptiva que no vuelve, se detiene y me lo avisas** antes de seguir. Informe en `informes/TESTER-API-JAVA.md` con los conteos, la tabla de diferencias y el registro de la carpeta temporal borrada.
5. **Aviso:** `ESTADO TESTER: gate API-JAVA <commit>, informes/TESTER-API-JAVA.md`.

Rutas y commits, como en la M-6: solo `services/api/tests/`, `services/motor/tests/`, `services/simuladores/tests/` e `informes/TESTER-API-JAVA.md`, con prefijo `[TESTER]`, sin `Co-Authored-By` y sin push. Venv: `C:\Willy\Trabajo\MININTER\venv-pruebas`.

**Adenda M-10 (6-dic): arbitraje del humo.** `test_no_candidato_no_deja_nada` salió VERDE: 1 passed, 06:32Z, con el auxiliar `--pid container:<api>` y `SYS_PTRACE`, terminado con código 0. La prueba no tiene control positivo: si no pudiera leer `/proc/<pid>/root`, igual daría "nada hallado". El verde solo prueba que el auxiliar arranca en Docker Desktop. Decisión del LEAD (mecanismo de verificación, sin cambio de contrato):
- (a) Control positivo **fuera de la suite**, para que el gate recoja los mismos IDs. Usa el mismo `comando_auxiliar`, en solo lectura, y busca un texto literal de un archivo de `/app`. Si lo encuentra, `/proc/<pid>/root` queda VERIFICADO contra Python. Si no, se para y se escala.
- (b) La búsqueda en `tmpfs` queda NO VERIFICADA: la api en Python no tiene `/tmp` en `tmpfs`, eso es solo del *override* de Java. Se repite con una marca en `/tmp` en la corrida `--api-java`.
- Con (a) encontrada siguen las corridas 1 y 2.

**Cierre M-10 (6-dic): gate del arnés contra Python VERDE, aceptado por el LEAD.** TESTER `ac79596`/`2dab646`, `informes/TESTER-API-JAVA.md` §5. Arnés de hoy (`main` `5a03648`) frente al adaptado (`6a232f5`):
- api: 375 recogidas, 352 verdes, 23 omitidas.
- motor: 13 recogidas, 13 verdes.
- simuladores: 147 recogidas, 134 verdes, 2 rojos, 11 omitidas.

Las dos corridas son iguales prueba por prueba (`junitxml`). Revisado por el LEAD: los commits solo tocan rutas del TESTER y el árbol está limpio.
- **Arbitraje:** los 2 rojos de `test_aislamiento` (`test_caddyfile_no_enruta_a_simuladores` y `test_app_no_conoce_el_simulador`) son los previos de la M-8. Salen igual en las dos corridas, así que quedan fuera del gate y se arbitran aparte. El gate queda **VERDE**: desde ahora un rojo de Java se puede arbitrar (contrato §4.2).
- **Lo que queda:** `/proc/<pid>/root` quedó VERIFICADO contra Python. `tmpfs` sigue NO VERIFICADO hasta la corrida `--api-java`. Dato, no es parte del gate: el arnés adaptado tarda un 19 % más en api.
- **Restaurado:** se borró `infra/.env` de `-java`. El compose de `-hu05` se recreó (`/v1/salud` 200; motor con 20 personas, `demo-nocal-2026-11-26`) y quedó detenido con `stop`. Siguen los mismos 3 volúmenes. El respaldo de `datos-bd` se conserva hasta el acta FR-10.

### M-11 (2026-12-09): ENTREGA DEV-B, `test_aislamiento`, corrida `--api-java` y memoria (plan aprobado por el humano vía PM, 9-dic)

**Reemplaza:**
- **LEAD:** herdr `w9:p2`, nombre `lead`. **PM:** `w9:p1`.
- **M-5, "diff tras el veredicto":** el diff de `services/api/` (sin `tests/`) entre `89c7808` y `main` `5a03648` (con el veredicto de HU-05/06, `93d6e97`) **está vacío**. También está vacío en `infra/`, `services/motor/` y `services/simuladores/`. No hay nada que portar.
- **M-4:** el "primer turno del compose con `--api-java`" es el paso T1 de abajo, y la "carga B2 con Java" es el paso T3. Esta carga es una medición previa: la carga del corte (contrato §7 punto 4) se sigue corriendo después.
- **M-10, decisiones del turno:** valen igual, salvo que este turno **sí** usa el *override* de Java.

Fuera de esta M-n: el corte (contrato §7), la suite del corte, el veredicto de API-JAVA, HU-09, el S23, el VPS, K3 y S26.

**Decisiones del turno (aprobadas por el humano vía PM el 9-dic):**
- El compose se levanta desde `-java`, con el proyecto `movil-buscador` (el mismo de `-hu05`) y los archivos `infra/docker-compose.yml`, `infra/docker-compose.fotos.yml` y `services/api-java/docker-compose.java.yml`. Los volúmenes `datos-bd`, `fotos-galeria` y `proxy-certs` se comparten con `-hu05`.
- Antes de levantar nada, el LEAD hace un respaldo nuevo de `datos-bd`: `respaldos-compose\datos-bd-pre-api-java-2026-12-09.tar`, con su `.sha256`. El respaldo del 6-dic también se conserva. Los dos se guardan hasta que el acta FR-10 esté firmada.
- El LEAD copia `infra/.env` a `-java` y lo borra al restaurar. **Nadie más lo crea, lo copia ni lo lee** (las pruebas sí lo leen).
- **Nunca** `down`, `down -v`, `volume rm` ni `prune` en el compose del proyecto. El compose lo levantan, reconstruyen y restauran solo el LEAD. DEV-B y el TESTER usan HTTPS, `docker stats`, `docker inspect` y el auxiliar de pruebas.
- Orden dentro del turno: T1 (DEV-B), después T2 y T3 (TESTER). Uno a la vez.

**DEV-B** (sin compose del proyecto hasta mi aviso):
1. Confirmas el diff vacío con `git diff --name-only 89c7808 5a03648 -- services/api infra services/motor services/simuladores`. Si no sale vacío, me avisas y paras.
2. **Cierras la ENTREGA DEV-B** con tu compose aislado `devb` (`diferencial/README.md` §3), nunca con el del proyecto:
   - `mvn test`;
   - los diferenciales escritura, rostro y rutas, en verde;
   - el *override* `docker-compose.java.yml` listo para el turno, con `tmpfs` (C4), `JAVA_TOOL_OPTIONS` y *healthcheck*;
   - el informe `informes/DEV-B-API-JAVA.md` al día: versiones, C1 a C7, longitud de `JWT_SECRETO` sin el valor, diferencias encontradas, V22 a V26.

   Al terminar bajas tu `devb`, como siempre. **Aviso:** `ENTREGA DEV-B: <commit>, informes/DEV-B-API-JAVA.md`.
3. **T1, con mi aviso de compose arriba:** haces lo que pide la M-4. `docker stats --no-stream` de **todos** los servicios, primero en reposo y después de un humo corto por HTTPS (login, placa y una consulta de rostro). Anotas en tu informe el uso por servicio, la suma y el tope de la JVM (`JAVA_TOOL_OPTIONS`), sin secretos. **Aviso:** `ESTADO DEV-B: M-11 memoria <commit>`.

**TESTER:**
1. **Sin contenedores, ya:** arreglas los 2 rojos previos de `services/simuladores/tests/test_aislamiento.py`. Lo arbitré como "se apartó la prueba", porque apunta a archivos que ya no existen:
   - `test_caddyfile_no_enruta_a_simuladores`: el proxy ahora es NGINX. Lee **todos** los archivos de `infra/nginx/` (incluidos `templates/`). La carpeta tiene que existir y tener al menos un archivo, y si no, la prueba falla. Mismas aserciones: ni `simuladores` ni `8001`.
   - `test_app_no_conoce_el_simulador`: la app ahora es Flutter. Recorre `apps/movil/lib/`, con el mismo `assert ...is_dir()` y los mismos cuatro textos. El campo `simuladores` de `/v1/salud` sigue permitido.

   Ninguna aserción se quita ni se afloja. Si cambias el nombre de una función, lo dices. Va en un commit **propio y separado** que toque solo ese archivo, para poder llevarlo a `main` con *cherry-pick*: `[TESTER]` y `git commit -- services/simuladores/tests/test_aislamiento.py`. Lo corres solo si no necesita el compose; si lo necesita, queda para T2. **Aviso:** `ESTADO TESTER: M-11 paso 1 <commit>`.
2. **T2, con mi aviso:**
   - **(a) Control de `tmpfs`**, fuera de la suite, como la adenda de la M-10. Dejas una marca conocida en `/tmp` de la `api` en Java y la buscas con `comando_auxiliar`. Si aparece, `tmpfs` queda VERIFICADO. Después borras la marca. Para dejarla no se usa `python` dentro de `api`. Si la imagen no permite dejarla sin `python`, me propones cómo y esperas.
   - **(b) Corrida completa con `--api-java`** (api, motor y simuladores, con `--integracion`), en segundo plano y **sin cortarla**. Referencia, el gate contra Python: api 352/0/23, motor 13/0/0, simuladores 136/0/11 con el paso 1.
   - Comparas prueba por prueba (`junitxml`). **Cualquier diferencia o rojo para la corrida y me avisas:** lo arbitro con el contrato.
   - Informe en `informes/TESTER-API-JAVA.md`. **Aviso:** `ESTADO TESTER: M-11 T2 <commit>`.
3. **T3, con mi aviso:** carga B2 (`pruebas/carga/`) contra Java. En el pico, `docker stats --no-stream` de todos los servicios, con la suma, en `informes/TESTER-CARGA.md`. **Si la suma en el pico pasa de unos 3 GB, me avisas en el momento.** **Aviso:** `ESTADO TESTER: M-11 T3 <commit>`.

Rutas y commits, como en la M-6 y la M-10: prefijo, `git add` o `git commit --` con archivos explícitos, sin `Co-Authored-By`, sin push. Venv: `C:\Willy\Trabajo\MININTER\venv-pruebas`.

**Rojos:** los arbitro yo con el contrato. Corrige quien se apartó. Si DEV-B corrige, solo el LEAD reconstruye la `api` del compose. Con dos vueltas por el mismo desacuerdo, a la tercera lo escalo.

**Restaurar (LEAD, al final):** se borra `-java/infra/.env`. Desde `-hu05`: `up -d --build --force-recreate` (base, fotos y `--env-file`), salud 200, motor con 20 personas y después `stop`.

**Adenda M-11 (9-dic): turno arriba.**
- **ENTREGA DEV-B `b5030b2`, aceptada.** El diff está vacío. `mvn test` en verde. Escritura 109/109, rostro 139/139 y rutas 96/96. El único cambio del *override* es el *healthcheck* explícito.
- **Volumen de la base:** el *override* monta `db` en `datos-bd-java` y no en `datos-bd`. Así Flyway no toca la base de Python, que guarda la evidencia. **Reemplaza** en esta M-11 "se comparten `datos-bd`…": en este turno `datos-bd` no se monta en ningún servicio, y `fotos-galeria` y `proxy-certs` sí se comparten. `movil-buscador_datos-bd-java` es nuevo y tiene solo datos sintéticos. Nadie lo borra: se decide al cierre, con el acta.
- **Respaldo:** `respaldos-compose\datos-bd-pre-api-java-2026-12-09.tar`, 1562 entradas, sha256 `5c46f7ad…9c63`.
- **Compose arriba desde `-java`** con los tres archivos y `--env-file infra/.env`:
  - el LEAD corrió `run --rm api cargar-usuarios`, que creó 5 usuarios;
  - `/v1/salud` 200, con `bd` y `simuladores` ok;
  - motor `listo` con 20 personas y `demo-nocal-2026-11-26`;
  - `api` con `/tmp` en `tmpfs`.
- **Humo de T1 (DEV-B):** el script puede leer **solo** `CLAVE_USUARIOS_PRUEBA` de `-java/infra/.env` y guardarla en una variable, sin imprimirla ni escribirla en ningún lado. No lee ninguna otra variable.

### M-12 (2026-12-09): diagnóstico de los 3 rojos de T2 (401 intermitente con token recién emitido, solo en Java)

**Reemplaza:** nada. T2 queda parada: motor y simuladores no se corrieron, y T3 sigue esperando.

**Dato (TESTER, sin commit; log y `junitxml` en el scratchpad del TESTER, `m11/java_api.*`):**
- **tmpfs VERIFICADO.** La marca en `/tmp` se dejó con `sh` por `docker exec`, sin `python`. El auxiliar no la ve antes, sí la ve con la marca puesta y deja de verla después de borrarla.
- **api `--api-java`:** 349 verdes, **3 ROJOS** y 23 omitidas. El gate con Python dio 352/0/23.
  1. `test_hu03_placa::test_resultados_y_registro[ZZA-101-con_requisitoria]`: 401 `NO_AUTENTICADO` con un token de agente recién emitido. `id_traza` `973421a5-3228-44f0-9aa9-0e531d7200b0`, `sid` `5231a366-8bc8-4a2e-83c5-8d5ef00be557`. Los otros dos casos de la misma prueba salieron verdes.
  2. `test_hu05_rostro::test_motor_falla_sin_reintento[503]`: 401 en vez de 503 `MOTOR_NO_DISPONIBLE`. `sid` `a1c8ee7f-c26b-490c-aa5f-f8412d3b2cde`. Los casos `[500]` y `[cortar]` salieron verdes.
  3. `test_hu03_placa::test_formato_configurable_sin_tocar_codigo`: `GET /v1/motivos` sin `formato_placa` (probablemente otro 401). Corrió justo después de `test_usuario_inactivo_identico`, con la `api` recreada con la configuración `FORMATO_ALTERNO`.
- Los logs de la `api` de esa corrida se perdieron: el arnés recreó el contenedor al restaurar la configuración.

**Arbitraje provisional:** el arnés pide un login nuevo en cada prueba y salió igual dos veces contra Python. Por eso, en principio, **se apartó el código**: un token válido y recién emitido recibe 401 en Java y 200 en Python. Es la **vuelta 1** de este desacuerdo. Antes de corregir hace falta la causa con evidencia.

**DEV-B (diagnóstico, sin cambiar código ni compose):**
1. Consultas **de solo lectura** a la base de `datos-bd-java`, por `docker exec` en `db` con `psql`, sin imprimir secretos:
   - las filas de `sesion` de los dos `sid`: estado, creación, `ultima_actividad`, usuario;
   - las otras sesiones de `agente1` en ese rango de tiempo;
   - lo que la bitácora tenga del `id_traza` y de esos `sid`;
   - el estado `activo` de `agente1` a lo largo de la corrida, si queda rastro.
2. Comparar `Acceso.controlarSesion`, `usuarioActual` y `Tokens.validar` con `dependencias.py` y lo que use de Python. Revisar en especial:
   - qué cierra o vence las sesiones de un usuario (login nuevo, `test_usuario_inactivo_identico`, la recreación de la `api`);
   - precisión de las marcas de tiempo (segundos frente a milisegundos), `iat`/`exp`/`nbf` y su tolerancia;
   - visibilidad de la transacción del login frente al pedido siguiente;
   - caché, si la hay.
3. Me mandas la **causa con la evidencia** y el **arreglo propuesto, sin aplicarlo**. Si la causa no queda clara, me propones cómo reproducirlo: eso lo corre el TESTER, no tú.

No toques el compose ni ninguna prueba. **Aviso:** `ESTADO DEV-B: M-12 <causa en una línea>`, con los detalles en tu informe (commit `[DEV-B]`).

**TESTER:** esperas. No corres nada hasta mi aviso.

**Adenda M-12 (9-dic, pista del PM, no es una orden):** puede ser una revocación por marca de tiempo. Por ejemplo, un cierre o un vencimiento que guarda un instante y rechaza los tokens emitidos antes. Si en Java hay una diferencia de precisión (segundos frente a milisegundos, `iat` truncado) o de reloj entre la API y la base, fallaría justo un token emitido en el mismo segundo. Se relaciona con el riesgo de HU-05 que quedó NO VERIFICADO: "un cierre de sesión por 401 pisa un login nuevo". DEV-B lo confirma o lo descarta con evidencia. **El arreglo vuelve al LEAD para arbitrarlo. Si cambia algo observable o el contrato, va al humano antes de aplicarse.**

### M-13 (2026-12-09): arbitraje de los 3 rojos de T2 y lo que sigue mientras decide el humano

**Reemplaza:** el arbitraje provisional de la M-12 ("se apartó el código").

**Causa (DEV-B `e963ad8`, `informes/DEV-B-API-JAVA.md` §M-12):**
- El reloj de la VM de Docker Desktop **retrocede** de 0,5 a 0,65 s cada unos 28,8 s (12 saltos en 180 s).
- Un token emitido justo antes de un salto queda con `iat` mayor que "ahora", y `Tokens.validar` responde 401 sin consultar la base. Las dos sesiones siguen `activa`.
- Los rojos caen en fase con los saltos.
- La revocación por marca de tiempo (la pista del PM) **queda descartada**: no existe en ninguna de las dos APIs.

Lo verificó el LEAD en el código:
- Java rechaza `iat > ahora`, con `ahora` en milisegundos dividido por 1000.
- Python firma `iat = ahora` en segundos, y PyJWT 2.15.1 rechaza `iat > now + leeway` con `leeway = 0`.

La regla es la misma, sin margen en ninguna de las dos.

**Arbitraje: nadie se apartó del contrato.** El código hace lo mismo que Python y la prueba es correcta. Que el gate del 6-dic diera verde contra Python no prueba que Python esté a salvo: no se midió si ese día el reloj saltaba. El contrato **no dice** qué tolerancia de reloj se admite en `iat`/`nbf`, así que eso es una **decisión del humano** (posible contrato v1.11). Se escala vía PM. **Nadie corrige nada hasta esa decisión.**

**Mientras tanto (LEAD, sin cambio de contrato ni de código):**
- **TESTER:**
  1. **Reproducción independiente** de la causa con la receta de DEV-B (§M-12 de su informe). Es de solo lectura sobre el compose: sin recrear servicios ni tocar pruebas.
  2. Sigue T2 con las corridas `--api-java` de **motor** y **simuladores** (`--integracion`, en segundo plano, sin cortar). Se comparan con el gate (13/0/0 y 136/0/11). Un 401 por `iat` se anota como "entorno: salto de reloj" con su hora, y no detiene la corrida. Cualquier otro rojo sí la detiene y me avisas.
  3. **T3:** carga B2 con `docker stats` en el pico, como en la M-11. La tasa de 401 que salga va al informe como dato.
- La corrida completa de api contra Java se repite después de la decisión del humano, y con el arreglo, si lo hay.

**Avisos:**
- `ESTADO TESTER: M-13 reproducción <sí/no>`;
- `ESTADO TESTER: M-11 T2 motor/simuladores <commit>`;
- `ESTADO TESTER: M-11 T3 <commit>`. Si el pico pasa de unos 3 GB, me avisas en el momento.

DEV-B espera sin tocar nada.

**Adenda M-13 (9-dic): freno de la carga en T3.** El TESTER preguntó qué hacer con el freno de `pruebas/carga/locustfile.py` (M-31, adenda 3), que corta la corrida ante cualquier 401 o 423. **Decisión del LEAD: opción B**, con tres condiciones:
- El cambio va detrás de una opción **apagada por defecto**, por variable o argumento. Sin la opción, la carga se comporta exactamente como hoy.
- Con la opción encendida:
  - un 401 en una **consulta** se cuenta con su hora y la carga sigue;
  - un 401 o un 423 en el **login**, y un 423 en cualquier lado, siguen frenando;
  - **si los 401 en consultas pasan del 5 % de las consultas, frena igual.** Eso ya no es el salto del reloj.
- En el informe van la tasa de 401 y sus horas. Commit `[TESTER]` solo con el `locustfile` (y su README, si lo tiene).

### M-14 (2026-12-09): la causa de los 401 queda NO VERIFICADA; vuelta 2 del diagnóstico, con evidencia

**Reemplaza:** en la M-13, "Causa" pasa a **hipótesis**. La escala al humano queda **en suspenso** hasta tener evidencia.

**Dato (TESTER):** con la receta de DEV-B **no se reprodujo**. Fueron 2000 pares login → `GET /v1/me` contra Java, todos con 200. En el mismo lapso el medidor confirmó los saltos del reloj: 18 retrocesos en unos 4 minutos, en pares cada ~28,9 s y de 425 a 636 ms cada uno.

Lectura del LEAD:
- Para que `iat > ahora`, el pedido tiene que llegar **antes** de que el reloj recupere el segundo de emisión. Es decir: hueco entre login y uso < salto − fracción del segundo de `iat`.
- En el bucle del TESTER el hueco es de ~60 ms, y aun así salió 0.
- En el arnés el hueco ronda 1 s (cada pedido es un `compose exec`). Eso lo hace **menos** probable todavía, salvo que coincidan los dos saltos del par.
- La hipótesis no queda descartada, pero tampoco explica bien 3 rojos en 289 logins.

**La API en Java no registra por qué rechaza.** Hoy no hay forma de saber cuál de los caminos dio el 401: `Tokens.validar` (iat, nbf, exp, firma o claims) o `controlarSesion` (sesión no encontrada, cerrada, inactiva o `sub` distinto).

**DEV-B (vuelta 2):**
1. Agrega **una línea de log de diagnóstico** en cada camino que termina en 401 `NO_AUTENTICADO` o `SESION_VENCIDA`. La línea lleva el motivo con un código fijo (`iat_futuro`, `nbf_futuro`, `exp`, `firma`, `claim_faltante`, `sesion_no_encontrada`, `sesion_cerrada`, `usuario_inactivo`, `sub_distinto`), el `sid` cuando se pueda leer, y `iat` y "ahora" con milisegundos.
   - **Sin el token**, sin la firma y sin datos personales.
   - No cambia **nada** de la respuesta HTTP ni de la bitácora. Los logs de la aplicación no forman parte del contrato.
2. Revisa también si el login puede responder **antes** de que se confirme la transacción que inserta la `sesion`. En ese caso el pedido siguiente no la encontraría y el resultado sería el mismo: `ultima_actividad = creada_en`.
3. `mvn test` y los diferenciales que toque el cambio. Commit `[DEV-B]`. **Aviso:** `ESTADO DEV-B: M-14 <commit>`. No reconstruyes el compose: lo hago yo.

**TESTER:**
1. Sigue con motor, simuladores y T3 como en la M-13 y su adenda, **sin cambios**.
2. **Después de T3, con mi aviso** (yo reconstruyo solo la `api` con el commit de DEV-B):
   - corres de nuevo la suite de api `--api-java` completa, en segundo plano;
   - mientras corre, guardas los logs de la `api` **con marca de tiempo y sin perderlos en cada recreación** (por ejemplo, un bucle que vuelve a hacer `docker logs -f --timestamps` sobre el contenedor nuevo de `api`), junto con el medidor de saltos;
   - por cada 401 inesperado reportas el motivo del log, la hora y la distancia al salto más cercano.
   - Si no sale ningún 401, también es un dato.

Con esa evidencia arbitro. Si es el reloj, vuelve al humano la decisión de la M-13. Si es otra cosa, se arbitra de nuevo.

**Adenda M-14 (9-dic): condición del PM para el log.** **Reemplaza** el punto 1 de DEV-B en lo que se registra:
- **Qué registra:** solo el **motivo** (el código fijo) y, si hace falta, los tiempos `iat`, `nbf` y "ahora" con milisegundos. **Sin `sid`**, y **nunca** el token (completo o en parte), la clave ni el secreto.
- **Apagado por defecto:** el log sale solo con una variable de entorno o un nivel de logger que DEV-B elige y me informa. Sin esa variable, la API en Java no registra nada nuevo.
- **Cómo se enciende en este turno:** con un archivo extra sin versionar en mi scratchpad, que solo agrega la variable a `api`. Ningún archivo versionado la enciende.
- **Antes del corte:** el log se quita o queda apagado, y eso se revisa en el veredicto.

**Adenda 2 M-14 (9-dic): T3 aceptada y log encendido para la repetición.**
- **TESTER `4dd7753`, aceptado:** carga B2 contra Java, 1098 pedidos, todos 200. 401 en consultas: 0 de 927. Regla 7: 0 violaciones. **Pico de memoria: 734,5 MiB** para los 6 servicios (`api` 373). DEV-B midió 583 MiB en reposo y 602 MiB tras el humo.
- **El log se enciende desde la imagen y no con un *override*.** **Reemplaza** la adenda anterior en este punto: el arnés recrea `api` solo con sus archivos, así que un *override* extra se perdería en cada recreación.
  - Se construyó `api` desde `4dd7753` (que incluye `4e3541b`).
  - Encima va una capa sin versionar (Dockerfile en el scratchpad del LEAD: `FROM movil-buscador-api:latest` + `ENV LOGGING_LEVEL_API_DIAGNOSTICO=DEBUG`), con la misma etiqueta. Imagen `82be330d…`.
  - Las recreaciones del arnés (`up --force-recreate` sin `--build`) la conservan.
  - Al restaurar, `up --build` desde `-hu05` reconstruye la etiqueta con Python.
- **Control positivo:** sin token, `rechazo_401` con `motivo=sin_bearer`; con un token roto, `motivo=token_malformado`. En el log hay 0 líneas con `eyJ`.
- **Aviso al TESTER:** punto 2 de la M-14.

### M-15 (2026-12-09): cierre del diagnóstico de los 401; escala al humano

**Reemplaza:** la suspensión de la escala de la M-14.

**Dato (TESTER `1defda0`, informe §6.5):**
- **Suite de api con `--api-java`, repetida con el log de diagnóstico: 352/0/23.** Es igual al gate prueba por prueba.
- El log se siguió en 16 contenedores (el inicial y 15 recreaciones) sin huecos.
- Hubo 21 rechazos 401, **todos de pruebas que esperan 401**: `iat_futuro` 0, `nbf_futuro` 0. En el log, 0 líneas con `eyJ`.
- El medidor registró 41 saltos atrás del reloj, uno cada ~29,6 s, de 106 a 390 ms. Son más chicos que los de la primera corrida.

**Arbitraje (vuelta 2 cerrada):** los 3 rojos del primer intento **no se repitieron**. **Nadie se apartó del contrato**: el código Java valida igual que Python y las pruebas son correctas. La causa queda **NO VERIFICADA**. La hipótesis más probable es el salto atrás del reloj de la VM, por tres indicios:
- los rojos cayeron en fase con los saltos;
- en la base de Python quedó una sesión con `ultima_actividad` 28 ms antes de `creada_en`;
- `iat` no tiene margen, ni en Java ni en Python.

Ninguna de las dos vueltas lo atrapó con el log encendido. Por la regla de las dos vueltas, **se escala al humano vía PM** con las opciones de la M-13 (A margen de 5 s en `iat`/`nbf` solo en Java; B en Java y en Python; C sin código, con el riesgo NO VERIFICADO para el veredicto).

**Hasta la decisión:** DEV-B y el TESTER sin encargo. El log de diagnóstico se queda en el código, apagado por defecto.

### M-16 (2026-12-09): opción A, CONTRATO-API-JAVA v1.11 (V27 y N10); compose restaurado

**Reemplaza:** la espera de la M-15. **Decisión del humano vía PM (9-dic): opción A.** El contrato pasa a la **v1.11**: V27 en §3.1, N10 en §4.3 y el changelog.

**Compose restaurado (LEAD, 9-dic):**
- `-java/infra/.env` borrado.
- Desde `-hu05`, `up -d --build --force-recreate` con base, fotos y `--env-file`. La `api` volvió a ser Python (`python` responde y `/v1/salud` da 200 con `version` 0.1.0). Motor con 20 personas y `demo-nocal-2026-11-26`. `db` sobre `datos-bd`.
- Después, `stop`: 0 contenedores arriba.
- Se conservan los volúmenes `datos-bd`, `datos-bd-java`, `fotos-galeria` y `proxy-certs`, y los dos respaldos. Nunca `down` ni `-v`.

**DEV-B** (sin compose del proyecto; tu `devb` sí):
1. V27 en `Tokens` (`ComoPyJwt`): rechaza `iat > ahora + 5 s` y `nbf > ahora + 5 s`.
   - **`exp` sin cambio:** `exp <= ahora` → 401.
   - El margen es una constante de 5 s, no una variable de entorno.
   - El log de diagnóstico registra `iat_futuro`/`nbf_futuro` solo cuando se pasa el margen, y sigue **apagado por defecto**.
2. Prueba unitaria propia en Maven para los bordes: 3 s pasa, 10 s falla, `exp` vencido falla.
3. `mvn test`, y los diferenciales de escritura, rostro y rutas contra Python. Deben quedar iguales, salvo el orden de `Allow`, que ya se conocía. Informe al día, con V27. **Aviso:** `ESTADO DEV-B: M-16 <commit>`.

**TESTER** (sin contenedores hasta mi aviso):
1. Escribes **N10** (contrato §4.3 v1.11) en `services/api/tests/`. Se **omite sin `--api-java`**. Los tokens los firma la prueba con el secreto que ya lee el arnés, sin imprimirlo. Usa una sesión real obtenida con login, para que el `sid` y el `sub` sean válidos. Si eso no se puede sin tocar la API, me propones cómo y esperas.
2. `--collect-only` de los dos modos: contra Python, N10 sale como omitida; con `--api-java`, recogida. Commit `[TESTER]`. **Aviso:** `ESTADO TESTER: M-16 <commit>, conteos`.

**Después de los dos avisos:** pido el turno al PM y, en el turno, la suite de api `--api-java` completa con N10. El log de diagnóstico va apagado (imagen sin la capa extra), salvo que haga falta. Antes del corte, el log se quita o queda apagado.

### M-17 (2026-12-09): turno de la suite de api con `--api-java` y N10 (aprobado por el humano vía PM)

**Reemplaza:** nada. DEV-B `f2cee1c` y TESTER `1187ee5`, **aceptados**. Nota para el veredicto (PM): rutas 94/96 por el orden de `Allow` en `/openapi.json`, solo informativa (v1.6).

**Turno:**
- Sin respaldo nuevo: `datos-bd` no se monta y siguen los dos respaldos.
- `infra/.env` copiado a `-java`.
- `up -d --build --force-recreate` con base, fotos y *override* Java, desde `f2cee1c`. La imagen `api` es `67dbc813…`, **sin la capa del log** (0 `LOGGING_LEVEL`).
- `db` sobre `datos-bd-java`, que ya tenía los usuarios.
- `/v1/salud` 200 (`version` 0.2.0). Motor con 20 personas y `demo-nocal-2026-11-26`.

**TESTER:**
- Suite de api con `--api-java --integracion`, **completa** (381 recogidas, N10 incluida), en segundo plano y **sin cortar**.
- Sin `-l` ni `--showlocals`.
- Con el medidor de saltos, si quieres. El log de diagnóstico va apagado.
- Comparas con el gate prueba por prueba: 352/0/23 más las 6 de N10. Cualquier rojo se anota con hora.
- Informe y commit `[TESTER]`. **Aviso:** `ESTADO TESTER: M-17 <commit>, conteos`.

**Después:** el LEAD restaura `-hu05` y lo detiene, y borra `-java/infra/.env`.

**Cierre M-17 (9-dic): suite de api contra Java con V27 VERDE, aceptada.** TESTER `5573068`, informe §6.6:
- **381 recogidas: 358 verdes, 0 rojos, 23 omitidas.** Las 375 del gate salen iguales prueba por prueba (352/0/23).
- N10 6/6 en verde: control positivo, `iat` +3/+10, `nbf` +3/+10 y `exp` −1.
- 0 `eyJ` en los logs y 0 `JWT_SECRETO` en la salida.
- Medidor: 42 retrocesos de 0 a 33 ms, así que el margen frente al reloj real no se ejercitó. Lo cubre N10.

**Restaurado:**
- `-java/infra/.env` borrado.
- `-hu05` `up -d --build --force-recreate`: `api` en Python, `/v1/salud` 200, `db` sobre `datos-bd`.
- `stop`: 0 contenedores arriba.
- Volúmenes y respaldos conservados.

**Queda para el corte:**
- el log de diagnóstico, que se quita o queda apagado;
- rutas 94/96 por el orden de `Allow`, informativo;
- `estado_carga.py` usa `python` dentro de `api`, hallazgo del TESTER;
- el riesgo de `iat` sin margen en el Python de `main`;
- el volumen `datos-bd-java`, que se decide al cierre.

### M-18 (2026-12-15): ventana de corte en `hu-09-java` (CONTRATO-API-JAVA v1.12 §7.1; humano vía PM)

**Todos:** worktree `Movil_Buscador-hu09java`, rama `hu-09-java`. Commits con prefijo, solo archivos propios, con `git commit -- <rutas>`, **sin coautor y sin push**. Nadie toca `datos-bd`, los respaldos, `-hu05` ni `api-java`. **Nadie levanta el compose del proyecto**: el turno es del LEAD. Un rojo o una duda se avisa antes de arreglarlo.

**Orden:** 0 → 1 → 2 y 3 a la vez → 4. Cada paso espera el aviso del LEAD.

**0. LEAD:** contratos, estados de DEV-A y del TESTER guardados, etiqueta local `api-python-referencia`.

**1. DEV-B** (Claude, solo este corte), tres commits:
- a) **Quitar el log de diagnóstico** en `services/api-java/`: `Diagnostico401`, sus llamadas, los parámetros que solo lo alimentan y el logger de `logback.xml`. Sin cambiar ningún 401. `mvn test` en contenedor, con el mismo conteo antes y después.
- b) **Traslado puro:** se borra el Python de `services/api/` (todo salvo `tests/`) y pasa `services/api-java/` a `services/api/` con `git mv`, sin editar el código. No pasan `diferencial/` ni `docker-compose.java.yml`.
- c) **Ajustes de la carpeta:** rutas del `Dockerfile`, comentarios, y `.dockerignore` que deje fuera `tests/` y `target/`. Imagen construida con `docker build` y **etiqueta propia** (no `movil-buscador-api`); `mvn test` otra vez.
- Comprueba §4.4: `git ls-files services/api ':!services/api/tests' | grep -c '\.py$'` → 0.
- Responde, leyendo el código: en el VPS `api` arranca con `api_app` y sin `MIGRACION_DATABASE_URL`. ¿Qué hace `migrar` al arrancar si el esquema ya está al día?
- Informe `informes/DEV-B-API-JAVA.md`, sección corta. **Aviso:** `ENTREGA DEV-B: corte <commits>`.

**2. DEV-A**, un commit:
- `infra/docker-compose.yml`: `api` con lo del *override* (contexto adicional `contratos`, `JAVA_TOOL_OPTIONS`, `tmpfs`, *healthcheck*) y sin el montaje de pruebas; `db` sobre `datos-bd-java`; `datos-bd` sale de `volumes`.
- `infra/docker-compose.vps.yml`: `api` y `herramientas` en Java. Cuidado: la imagen sin argumento **migra y sirve**, así que `herramientas` necesita un comando por defecto que solo muestre el uso.
- `python -m app.migrar` → `migrar` y `python -m app.cargar_usuarios` → `cargar-usuarios` en `scripts/desplegar.ps1`, `docs/despliegue/MANUAL-DESPLIEGUE.md` y los comentarios de `infra/`. `README.md`: lo que hable de FastAPI, Alembic, `pytest` dentro de `api` y `exportar_openapi.py`.
- `docker compose config` sin errores en base, base + fotos y base + VPS. **No imprimas la salida: trae valores del `.env`**; usa `--quiet`.
- **Aviso:** `ENTREGA DEV: corte <commit>`.

**3. TESTER**, un commit:
- Arnés de api, motor y simuladores sin `--api-java` ni *override* (§7.1 punto 8). N10 y HU-09 corren siempre. Los nombres de las pruebas **no cambian**, para comparar una por una.
- `pruebas/carga/estado_carga.py`, `pruebas/datos/GUION-K3-S26.md` P.3 y `pruebas/despliegue/COMANDOS-VPS.md`: sin `python` dentro de `api` y con los comandos nuevos.
- `pytest --collect-only`: 416 + 147 + 13, los mismos identificadores que en `2060596` (XML en `Movil_Buscador_capturas\HU09\suite-2060596\`).
- **Aviso:** `ENTREGA TESTER: corte <commit>, recogidas`.

**4. LEAD:** saca la fila de DEV-B de `AGENTS.md`, levanta el compose, corre la suite **una vez**, compara prueba por prueba con `2060596`, carga B2, restaura y detiene `-hu05`, y dicta los dos veredictos.

**Adenda 1 M-18 (15-dic): pasos 1 a 3 aceptados; suite del corte con 1 rojo, arbitrado.**

- **Entregas aceptadas:** DEV-B `b39c24b`, `c525ef0`, `6294cf1`; DEV-A `10b6627`; TESTER `490e084`.
- **Suite completa sobre `490e084`** (16:07 a 16:52): API 416 (392 verdes, **1 rojo**, 23 omitidas); simuladores 147 (136/0/11); motor 13/13; Flutter 264/264; `analyze` limpio. Prueba por prueba, la única diferencia con `2060596` es el rojo.
- **Rojo:** `test_hu01_bitacora_config.py::test_campos_de_cada_evento`, "falta `LOGOUT`".
- **Arbitraje: se apartó la prueba** (vuelta 1). El evento `LOGOUT` de esa prueba está en la bitácora, a las 16:08:41.810. La consulta usa `order by id desc limit 500`, y `bitacora.id` es un UUID aleatorio: no trae los últimos 500 eventos, sino 500 al azar de 4663, con 19 `LOGOUT`. Repetida la consulta con los eventos de ese momento, da 0 `LOGOUT` por `id` y 1 por `ocurrido_en`. Con esas cantidades falla cerca de 1 de cada 9 veces, y más cuanto más crece la base. La línea es anterior al corte y es igual en `2060596`: no es una diferencia de Java.
- **TESTER:** ordenar esa consulta por `ocurrido_en desc`, sin tocar ninguna aserción. Revisar si otro `order by id` de `services/api/tests` depende del orden; si alguno depende, avisar antes de cambiarlo. Un commit `[TESTER]`. **Aviso:** `ESTADO TESTER: rojo corregido <commit>`.
- **Después:** el LEAD corre solo `test_hu01_bitacora_config.py`. La suite completa no se repite: el cambio no toca el código ni otras pruebas.
- **Salidas de pytest:** un fallo con el rastro largo imprime los argumentos de la prueba, incluida la clave de los usuarios de prueba. Desde ahora, `--tb=short` en todas las corridas.

**Adenda 2 M-18 (15-dic): pruebas N pendientes (opción A, PM por delegación) y cierre del rojo.**

**Hueco del LEAD:** el contrato §4.3 pide N1 a N9 al TESTER. La M-6 las dejó para otra M-n que nunca se escribió. Solo existe N10.

**TESTER, un solo turno:**
1. **`order by id`:** los que tengan el **mismo defecto** del rojo (dependen del orden, o de un `limit`, sobre el UUID) pasan a `ocurrido_en`. Los demás se dejan y se listan en el informe.
2. **Claves en los fallos:** un fallo de pytest no imprime la clave de los usuarios de prueba ni otro secreto (por ejemplo, un `str` con `repr` enmascarado que se envía igual). Se comprueba con un fallo provocado y una clave inventada. Si no es un cambio chico, se avisa y queda pendiente antes del VPS.
3. **Pruebas nuevas, contrato §4.3**, en un archivo propio y con el arnés que ya existe. En este orden:
   - **N2, la prioritaria:** después de una consulta de rostro **con candidato**, ningún archivo del contenedor `api` tiene la marca del JPEG, incluidos `/tmp` y el directorio de *multipart*. El caso sin candidato ya existe (`test_no_candidato_no_deja_nada`). Con control positivo: la búsqueda encuentra una marca puesta a propósito en `/tmp`, y después se borra.
   - **N3:** el motor recibe los mismos bytes (sha256 en `motor-doble`, que es del TESTER).
   - **N4:** 401 y 403 con el formato de error, `WWW-Authenticate` en el 401, `X-Id-Traza` y `no-store`. URL mal codificada, cabecera inválida y `/error`: nunca HTML ni traza de la pila.
   - **N5:** `/actuator` y `/actuator/health` → 404 con el formato de error.
   - **N8:** la imagen de `api` no tiene `python` ni `python3`.
4. Ninguna aserción existente se quita ni se afloja. Los valores esperados salen del contrato, no de lo que responda Java.
5. **No corre nada contra Docker:** solo `--collect-only` y lo que no lo necesite. Las corre el LEAD. Commits `[TESTER]`, sin coautor y sin push. **Aviso:** `ENTREGA TESTER: N2 a N5 y N8 <commit>, recogidas`.

**LEAD:** N7, con dos bases desde cero en contenedores temporales propios (Alembic de `api-python-referencia` contra Flyway); `test_campos_de_cada_evento` 30 veces seguidas y después su archivo completo; las pruebas nuevas. La suite completa no se repite si el código de la API no cambia.

**N1, N6 y N9:** van al veredicto como NO VERIFICADO POR EL TESTER, con la evidencia de DEV-B, su fecha y su commit. **Los acepta o no el humano.**

**Adenda 3 M-18 (15-dic): N2 a N5 y N8 en verde; un rojo en el doble del motor, arbitrado.**

- `faa48b5` y `8dae1b1` **aceptados**. `test_campos_de_cada_evento`: 30 de 30 en verde; su archivo completo, 13 verdes y 1 omitida, como en `2060596`.
- **N2, N3, N4, N5 y N8: 10 de 10 en verde** sobre `8dae1b1`.
- **N7 cumple:** dos bases desde cero, Alembic de `api-python-referencia` contra Flyway. El esquema solo difiere en `alembic_version` / `flyway_schema_history`, con su permiso. Roles y datos iniciales, idénticos.
- **Repetidas por el cambio de `motor_doble`** (HU-05, HU-06 y HU-09): 128, **127 verdes y 1 rojo**, `test_hu05_motor_doble.py::test_cuenta_llamadas_sin_guardar_la_imagen`.
- **Arbitraje: se apartó la prueba** (vuelta 1). Fija la lista exacta de campos que anota el doble, y N3 (§4.3) pide que el doble registre además el sha256. No interviene la API. El LEAD no lo vio al revisar `8dae1b1`.
- **TESTER:** agregar `sha256` a esa lista, que **sigue siendo exacta**, y comprobar que su valor es el sha256 del JPEG enviado. Nada más. El doble sigue sin guardar la imagen. Aviso: `ESTADO TESTER: doble corregido <commit>`.
- **Después:** el LEAD corre `test_hu05_motor_doble.py` completo.

**Cierre M-18 (15-dic):** `475bb9b` aceptado; `test_hu05_motor_doble.py`, 20 de 20. Compose restaurado a `-hu05` (salud 200, motor con 20 personas) y detenido; `infra/.env` borrado de `-hu09java`; volúmenes y respaldos intactos. Veredictos: `informes/VEREDICTO-API-JAVA.md` y la §10 de `informes/VEREDICTO-HU-09.md`. La fila temporal de DEV-B salió de `AGENTS.md`.
