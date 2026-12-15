# ENCARGO — HU-09 Aviso simulado al 105 (DEV-A y TESTER), parte app

**Contrato:** `docs/contratos/CONTRATO-HU-09.md` **v1.1, aprobado** (humano vía PM, 2026-12-02). Este encargo también está aprobado.
**Rama:** `hu-09`, desde `hu-05` `89c7808`. Worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09`. Sin push ni merge.
**LEAD:** herdr `w5:pA`, nombre `lead` (confírmalo con `herdr agent list`). **PM:** `w5:p1`.

## Reglas

1. Cada uno toca solo sus rutas (`AGENTS.md` y contrato, "Rutas de cada rol"). Commits con `git add` de archivos explícitos y `git commit -- <rutas>`, con el prefijo `[DEV]` o `[TESTER]`, sin `Co-Authored-By`. El worktree es compartido.
2. **DEV-A y el TESTER no ven el trabajo del otro.** El TESTER no lee `apps/movil/lib/` fuera de `bordes/` y `api/` (las interfaces). El DEV-A no lee `apps/movil/test/` ni `integration_test/`. Lo que no dice el contrato se me pregunta a mí.
3. **Nada de contenedores, compose, `--integracion`, adb ni APK** en este encargo. El compose del proyecto es el de `hu-05` y lo usa el bloque. Solo `flutter analyze`, `flutter test` y, para las capturas, `flutter_test`. SDK: `C:\Programas_Portables\flutter_3.50.1\flutter`.
4. **Calendario (condición del humano):**
   - **Jueves 3-dic:** la prioridad del DEV-A es revisar el guion del bloque con el humano (`ENCARGO-HU-05.md`, M-36). Retoma HU-09 solo después de mandar su ESTADO DEV del guion, y lo suelta si el humano o el PM lo necesitan.
   - **Viernes 4-dic:** HU-09 en pausa para los dos, sin `flutter test` ni builds, hasta mi aviso de fin de la sesión.
   - **Desde el sábado 5-dic:** los arreglos del bloque (HU-05/06) van antes que HU-09.
5. La palabra prohibida de la regla 1 no aparece en ningún lado.

## Qué entrega cada uno (en esta etapa)

**DEV-A** (`informes/DEV-HU-09.md`):
- El borde `UbicacionAviso` de la §3.1, con los nombres exactos, y la implementación real con `geolocator` (versión fijada, `forceLocationManager: true`) en `dispositivo.dart`.
- La app: A1 a A15 (§3) y las etiquetas de la bitácora (§2: "Aviso simulado al 105", "Ubicación disponible: sí/no").
- `contratos/api/openapi.json` (§6). La app genera sus modelos desde ahí.
- Capturas para el UX desde `flutter_test` (PLA-05 y VER-02 con el botón y desactivado, AVI-01 a AVI-03, BIT-01/BIT-02), fuera del repo, en `C:\Willy\Trabajo\MININTER\flutter-capturas\hu09\`.
- En el informe: la versión de `geolocator`, el `grep` de la §3.1 y el riesgo NO VERIFICADO del ADR-0016 (§4), que se cierra en el S23 más adelante.

**TESTER** (`informes/TESTER-HU-09.md`):
- `apps/movil/test/`: A1 a A15 con el doble de `UbicacionAviso` y `MockClient` con las formas de la §1 (incluidos 201, 409 de los dos tipos, 503, 502, sin red y tiempo agotado), y el `grep` de la §3.1 y la palabra prohibida.
- **No** en esta etapa: `services/api/tests/` (va contra Java, después del merge de `api-java`) ni `integration_test/` (después del *endpoint*). Llegan con otra M-n.

## Lo que queda para después (contrato §8)

Endpoint de DEV-B en Java (20 al 23-dic, después del merge de `api-java`) → rebase de `hu-09` → pruebas de API del TESTER contra Java, `integration_test` y sesión en el S23 → UX → suite completa una sola vez → veredicto de HU-09 → PR.

## Aviso de vuelta

`herdr agent prompt lead "ENTREGA <ROL>: <resumen + commit + informe>"`, o `ESTADO <ROL>: …` para un avance.

## Instrucciones del ciclo (M-n)

### M-1 (2026-12-02): arranque (v1.1 aprobada, 2-dic)

- **DEV-A:** lees el contrato v1.1 y empiezas por el borde de la §3.1 y `openapi.json`. Me avisas con `ESTADO DEV: borde + openapi <commit>` antes de las pantallas.
- **TESTER:** lees el contrato v1.1 y escribes A1 a A15 contra las interfaces de la §3.1 y la §1. Mientras el DEV-A no tenga el borde, tus pruebas pueden no compilar: no inventes la implementación, me avisas.
- Los dos: el calendario de la regla 4.

### M-2 (2026-12-02): borde y `openapi.json` recibidos (DEV `3e567ef`); hallazgos de `geolocator`

**Reemplaza:** nada.

- **TESTER:** el borde ya existe (`3e567ef`). Corres A1 a A15 contra él con `flutter test`. Solo lees `bordes/` y `api/`, como dice la regla 2.
- **DEV-A, sigues con las pantallas (A1 a A15).**
- **Hallazgo (b1), el servicio `GeolocatorLocationService` (`foregroundServiceType=location`), que no usamos: se saca del manifiesto con `tools:node="remove"`.** Lo mismo con cualquier permiso `FOREGROUND_SERVICE*` que meta el *merge* del plugin. Aplica la minimización del ADR-0016 y la §4 (sin ubicación en segundo plano). En el informe va el manifiesto final del APK, que se comprueba con `apkanalyzer` cuando haya APK (en esta etapa no se compila).
- **Hallazgo (b2), excluir `com.google.android.gms` (`play-services-location`): NO, por ahora.** Puede romper el plugin en tiempo de ejecución y no se puede verificar sin el S23. Va al ARCH junto con (a).
- **Hallazgo (a): en Android 12 o superior, `forceLocationManager` usa `FUSED_PROVIDER`, que en un teléfono con Google implementa Play services.** Refuerza el riesgo NO VERIFICADO del ADR-0016 (§4) y no cambia el contrato ahora. Lo documentas en tu informe. Va al ARCH (brecha 10) vía PM, y se mide en la sesión del S23 con PCAPdroid, después del *endpoint*. Si el ARCH pide otro proveedor (por ejemplo, `GPS_PROVIDER` explícito), será un contrato v1.2.

### M-3 (2026-12-02): A13, arbitrado como "el contrato no lo decía" → contrato v1.2 PROPUESTA

**Reemplaza:** nada todavía. Cuando la v1.2 esté aprobada, A13 es el de la v1.2.

- **El DEV-A tiene razón:** en la app, ERR-01 es la pantalla del 403 (HU-02), no un error genérico. Además, la v1 no decía cuándo se pide la vista previa. La v1.2 propone lo que planteó el DEV-A, (i) a (iii), con una precisión: el resultado de la consulta se sigue viendo igual y el bloque gris reemplaza solo al botón.
- **DEV-A:** sigues con A1 a A12, A14, A15 y la bitácora. A13 queda aislado hasta mi aviso de aprobación.
- **TESTER:** A13 no lo escribes hasta mi aviso. El resto sigue igual.

### M-4 (2026-12-02): ENTREGA DEV de la parte app (`eb6762b`, informe `b7d6eba`); la v1.2 PROPUESTA suma A16 a A19

**Reemplaza:** nada. Todo sigue pendiente de la aprobación de la v1.2.

- **Lo que el contrato no fijaba (informe del DEV-A, §3)** pasa a la v1.2 PROPUESTA, porque el TESTER tiene que poder probarlo sin ver el código:
  - A16: 409 `AVISO_NO_HABILITADO` → vuelve al resultado, sin botón;
  - A17: 201 con otra forma → AVI-03;
  - A18: ID `C-`/`V-` con los últimos 4 caracteres (wireframes y HU-06) y la hora al abrir AVI-01;
  - A19: 15 s en el `GET` y el `POST`.

  Lo que implementó el DEV-A coincide con la propuesta.
- **A15 (foco y orden de lectura):** en `flutter_test` se comprueba el orden de la semántica. TalkBack queda NO VERIFICADO hasta la sesión en el S23.
- **TESTER, con la v1.2 aprobada (mi aviso):** escribes A13 y A16 a A19 y revisas tus pruebas de PLA-05 con requisitoria en los demás archivos. Desde A13, la app pide `GET …/aviso-105` en PLA-05 y VER-02 confirmada, y si el `MockClient` no tiene esa ruta muestra el bloque gris. Después corres **toda** la suite `flutter test` sobre `b7d6eba` (o el commit que te indique) y me mandas la ENTREGA TESTER. Si alguna prueba vieja falla por esto, se adapta el doble, nunca la aserción.
- **DEV-A:** entrega recibida. Hasta nuevo aviso, nada más de HU-09. Mañana jueves, el guion (M-36).
- **UX (vía PM):** capturas en `C:\Willy\Trabajo\MININTER\flutter-capturas\hu09\` (12; AVI-00 queda para el S23).

### M-5 (2026-12-02): CONTRATO-HU-09 v1.2 APROBADA (con los agregados del humano) y revisión del UX

**Reemplaza:** en la M-4, "todo sigue pendiente de la aprobación". En A13, el texto del bloque de la v1.2 propuesta.

**Lo aprobado** (contrato v1.2):
- A13, con el texto **"No se pudo preparar el aviso simulado al 105; intente nuevamente"** y la accesibilidad del UX: sin `liveRegion` en la carga inicial, "Comprobando…" con "Reintentar" desactivado mientras reintenta, el foco al botón si el reintento sale bien, y "Reintentar" de 48 × 48 con la etiqueta "Reintentar, aviso al 105 (simulado)".
- A16 a A19.
- BIT-02 con el ID de la consulta (`C-…` o `V-…`).

**DEV-A** (hoy, o el jueves **después** del guion):
1. A13 con el texto y la accesibilidad de la v1.2, y el ID en BIT-02.
2. Lo que el código no respetó del wireframe (sin decisión): **✕ a la izquierda del título** en AVI-00 a AVI-03, y el botón desactivado "Aviso simulado registrado · hh:mm" con contraste legible (`Colores.tenue` o más oscuro).
3. Capturas nuevas en `flutter-capturas\hu09\`: VER-02 con el botón desactivado y VER-02 con el bloque gris. Opcionales: PLA-05 cargando y AVI-01 "Obteniendo ubicación…". Rehaces las que cambien.
4. Aviso: `ENTREGA DEV: HU-09 v1.2 <commit>`.

**TESTER:**
1. Escribes A13 (texto, orden y accesibilidad de la v1.2: etiqueta, 48 × 48, "Comprobando…" y el foco después del reintento), A16 a A19 y el ID en BIT-02.
2. Revisas tus pruebas de PLA-05 con requisitoria en los demás archivos: desde A13, la app pide `GET …/aviso-105` en PLA-05 y en VER-02 confirmada. Se adapta el doble, nunca la aserción.
3. **La corrida de entrega** (toda la suite `flutter test`) va sobre el commit de la `ENTREGA DEV: HU-09 v1.2`. Te aviso cuál es. Antes de eso puedes correr lo tuyo, pero esa corrida no cuenta.
4. El ✕ a la izquierda y el contraste los revisa el UX con las capturas, no hace falta prueba.

**Calendario:** el de la regla 4. **Viernes 4-dic: pausa total.**

### M-6 (2026-12-02): el ID de BIT-02 → CONTRATO-HU-09 v1.3 (opción a)

**Reemplaza:** en la M-5, "el ID en BIT-02" se arma así.

- El evento `AVISO_105_SIMULADO` lleva `parametros.tipo` (`placa` o `rostro`), y BIT-02 arma `C-…` o `V-…` con él. Si falta o trae otro valor, muestra el `consulta_id` completo, sin prefijo (§2, v1.3).
- **DEV-A:** BIT-02 con esa regla, y `openapi.json` si el esquema de `parametros` de la bitácora lo describe.
- **TESTER:** en BIT-02 pruebas los tres casos (`placa`, `rostro`, sin `tipo`). En la etapa de la API (contra Java), sumas que el evento traiga `tipo`.
- **DEV-B (más adelante, en el *endpoint*):** pone `tipo` en `parametros`. Lo anoto para su M-n.

### M-7 (2026-12-02): ENTREGA DEV HU-09 v1.2/v1.3 (`15d715f`, informe `9778e4f`) → corrida de entrega del TESTER

**Reemplaza:** en la M-5 punto 3, "te aviso cuál es": es **`9778e4f`**.

- **TESTER:** terminas A13, A16 a A19 y BIT-02 (los tres casos de la M-6), commiteas y corres **toda** la suite `flutter test` sobre `9778e4f` más tus commits (el DEV-A no toca nada en el medio). Con eso mandas `ENTREGA TESTER: HU-09 parte app <commit>, informes/TESTER-HU-09.md`, con el conteo, cada rojo con su caso y el NO VERIFICADO de TalkBack para el S23.
- **DEV-A:** entrega recibida. Las rutas del commit son tuyas. Nada más de HU-09 hasta mi aviso. Jueves, el guion; viernes, pausa total.
- **UX (vía PM):** 17 capturas en `flutter-capturas\hu09\`. Las nuevas son VER-02-desactivado, VER-02-A13-error-vista-previa, PLA-05-A13-comprobando, PLA-05-cargando y AVI-01-obteniendo-ubicacion.

### M-8 (2026-12-02): revisión del UX sobre `15d715f`: CONFORME en `flutter_test`

**Reemplaza:** nada.

- **(a) `PLA-05-cargando.png` es idéntica a `PLA-05-boton.png`.** DEV-A: la regeneras de modo que se vea el indicador. Es solo la captura, sin cambiar código: hoy, o el jueves después del guion. Avisas con `ESTADO DEV: captura PLA-05-cargando`.
- **(b) "Comprobando…" empuja el botón unos 40 dp:** **queda para la vuelta del S23**, junto con lo que salga de ahí. Ahora no se toca código, para no repetir la corrida de entrega del TESTER por algo opcional.
- **Para la sesión del S23 (aprobación final del UX), ya en el guion de HU-09:** TalkBack en A13 y A15, AVI-00, los símbolos, y que la hora de la lectura de ubicación sea la del momento de pulsar (en las capturas está fija en 14:32 por el doble).

### M-9 (2026-12-02): etapa de la app CERRADA en `flutter_test` (sin veredicto todavía)

**Reemplaza:** nada.

- **ENTREGA TESTER `3cdffbd`** (pruebas `3ac4f36`). Corrida de **toda** la suite `flutter test` sobre `1da8e98` (app idéntica a `15d715f`) más `3ac4f36`: **241/241 verdes**, 0 rojos y 0 saltados. `hu09_test` tiene 68.
- **Revisado por el LEAD:** cada rol tocó solo sus rutas, y ningún `expect` se quitó en el diff de `apps/movil/test/`. El cambio de A18 (el salto de reloj pasó de 32 a 2 minutos para no chocar con la inactividad de la sesión) no toca la aserción. Ninguna prueba vieja de PLA-05 necesitó adaptar su doble.
- **UX:** conforme en `flutter_test` (M-8).
- **Pendiente para el veredicto de HU-09** (hacia el 23-dic):
  - la captura `PLA-05-cargando` (DEV-A, M-8);
  - el *endpoint* de DEV-B en Java, con `parametros.tipo`;
  - el rebase;
  - las pruebas de API del TESTER contra Java;
  - `integration_test` y la sesión en el S23: TalkBack en A13 y A15, AVI-00, la hora real de la lectura, los permisos y el manifiesto con `apkanalyzer`, PCAPdroid y el riesgo FUSED_PROVIDER (ARCH);
  - la aprobación final del UX (con "Comprobando…");
  - la suite completa una sola vez;
  - el veredicto y el PR.
- **DEV-A y TESTER:** nada más de HU-09 hasta una M-n mía. Jueves: el DEV-A, el guion. Viernes: pausa total. El TESTER sigue en espera del turno del gate de API-JAVA.

### M-10 (2026-12-09): CONTRATO-HU-09 v1.4. Adelanto en local en la rama `hu-09-java`, con DEV-B en el *endpoint*

**Reemplaza:**
- **Rama:** `hu-09-java`, worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09java`. Es `hu-09` `7e939c1` más el merge local de `api-java` `1e30504` (merge `0ee7715`). Sin push ni merge.
- **LEAD:** herdr `w9:p2` (`lead`). **PM:** `w9:p1`.
- **Regla 3 en esta M-n:** sigue sin compose del proyecto, sin `--integracion`, sin adb y sin APK hasta mi aviso. Lo único que se permite es el compose aislado propio de DEV-B (`devb`).
- **M-9, "nada más de HU-09 hasta una M-n mía":** esta es la M-n.
- **Contrato §8 puntos 2 y 3:** los reemplaza la §8.1 (v1.4).

**Regla nueva (DEV-B):** DEV-B y el TESTER no se pasan trabajo, y DEV-A y DEV-B tampoco. DEV-B no lee `apps/movil/` ni `services/api/tests/`. DEV-A no toca `services/api-java/`.

**DEV-B** (rutas: `services/api-java/` e `informes/DEV-B-*.md`):
1. *Endpoint* `/v1/consultas/{id}/aviso-105` con la §1 y la §2 completas: `GET` de la vista previa y `POST`, códigos y errores, un aviso por consulta, los dos `POST` a la vez, el rechazo de cualquier campo de más, y `AVISO_105_SIMULADO` con `parametros.tipo` y **sin coordenadas** en la bitácora.
2. El *endpoint* sale del `contratos/api/openapi.json` de la rama, que ya trae las dos operaciones. No lo editas: es de DEV-A.
3. **Si necesitas Flyway V5:** en esta rama el *override* `docker-compose.java.yml` monta `db` en el volumen **nuevo `datos-bd-hu09`**, no en `datos-bd-java` (§8.1 punto 4). Si no la necesitas, no tocas el volumen.
4. Pruebas unitarias propias en Maven. `mvn test`. Los diferenciales de escritura, rostro y rutas contra Python siguen iguales en todo lo que no es HU-09. Informe `informes/DEV-B-HU-09.md`. **Aviso:** `ESTADO DEV-B: HU-09 M-10 <commit>` (V5 sí o no).

**TESTER** (rutas de siempre):
1. Pruebas de la API de HU-09 (§5, primera fila) en `services/api/tests/`, **solo con `--api-java`**. Sin la opción se omiten.
2. `--collect-only` en los dos modos.
3. `flutter test` completo en la rama integrada: tiene que salir 241/241, igual que la M-9.
4. Prepara `integration_test` para A4 a A7 y la §4, para la sesión del lunes 14-dic, sin correrlo en el teléfono.
5. **Aviso:** `ESTADO TESTER: HU-09 M-10 <commit>, conteos`.

**DEV-A** (rutas de `AGENTS.md`):
1. **(a) de la M-8:** regeneras `PLA-05-cargando.png` de modo que se vea el indicador. Es solo la captura, sin cambiar código.
2. `flutter analyze` y `flutter test` en la rama integrada.
3. Preparas la sesión del lunes 14-dic, unas 2 h, con el humano y el PM; tú corres los `adb`, y nada en el S26:
   - el **guion de pasos de adb**, que el TESTER verifica;
   - la variante del APK, que **no se compila hasta mi aviso**;
   - la lista de lo pendiente: TalkBack A13/A15, foco del botón ⓘ y flecha ←, AVI-00, hora real de la lectura, permisos y manifiesto con `apkanalyzer`, PCAPdroid, FUSED_PROVIDER (ARCH) y "Comprobando…" de 40 dp.
4. **Aviso:** `ESTADO DEV: HU-09 M-10 <commit>`.

**Después de los tres avisos:** pido al PM el turno de compose desde `-hu09java` (*override* Java; `datos-bd-hu09` si hay V5) para las pruebas de HU-09 y la suite de api `--api-java` completa. Sigue el orden de la §8.1 punto 5.

**Adenda M-10 (9-dic): entregas del TESTER y de DEV-A, y respuestas para la sesión del lunes.**
- **TESTER `c1bc8c9`, aceptado:**
  - `test_hu09_aviso_105.py`, con 35 pruebas que solo corren con `--api-java`. Se recogen 416 en los dos modos.
  - `flutter test` 241/241.
  - `integration_test` A4 a A7 listo, sin correr.
- **DEV-A `872b010`, aceptado:**
  - `PLA-05-cargando` regenerada, con el indicador visible.
  - `flutter test` 241/241.
  - Guion de la sesión en `informes/DEV-HU-09-SESION-S23.md`. Lo verifica el TESTER.
- **Respuestas del LEAD a DEV-A:**
  1. **`infra/.env` en `-hu09java`:** lo copia el LEAD al abrir cada turno y lo borra al cerrarlo. Nadie más lo crea ni lo lee.
  2. **Quién corre `integration_test` el lunes:** **DEV-A**, con los `adb` y `flutter test integration_test/...` en el S23, como en la sesión de HU-05. El TESTER no toca el teléfono: lee el resultado y lo vuelca en su informe.
  3. **TalkBack en A13 (bloque gris con "Reintentar"):** se provoca **con la API real**. Durante ese paso el LEAD detiene solo `api` (`stop api`), y después la vuelve a levantar (`start api`). No se usa `MockClient`. Si el lunes no sale así, cae a `flutter_test` y queda como NO VERIFICADO en el teléfono.
  4. **Captura de AVI-01 con coordenadas:** **ninguna captura ni log con coordenadas reales**. AVI-01 se captura solo en el estado "obteniendo ubicación". Si la pantalla muestra la posición, no se captura: va la de `flutter_test`.
- **TESTER, al pasar:** los 3 avisos de `flutter analyze` en `test/hu09_test.dart` (líneas 10, 12 y 1151) se limpian en tu próximo commit, sin tocar ninguna aserción. No bloquean.
- **Sigue faltando:** la entrega de DEV-B (*endpoint*). Con ella pido el turno de compose.

**Adenda 2 M-10 (9-dic): A13 en el S23, con la fuente en error.** **Reemplaza** la respuesta 3 de la adenda anterior. Con la `api` detenida también falla la llamada previa y no se llega al bloque gris (DEV-A).

**Lo que se hace:** el LEAD pone `requisitorias-personas` del simulador en `error_500`, con `PUT /control/modos` desde la red interna. Así lo dejó viable DEV-A, leyendo solo la app y el contrato:
- VER-02 pide solo `GET /v1/consultas/{id}`, que no usa datos de la fuente (CONTRATO-HU-06).
- El `GET aviso-105` de rostro lee los nombres de los candidatos de esa fuente y da 503 o 502 si falla (§1.1).
- En la app, cualquier respuesta que no sea un 200 válido lleva al bloque gris.

**Orden en la sesión:**
1. Fuente en `error_500`.
2. Abrir VER-02: aparece el bloque gris.
3. Reintentar con la fuente todavía en error: "Comprobando…", Reintentar desactivado, `liveRegion`, y se mide el desplazamiento de ~40 dp.
4. Fuente a `normal`.
5. Reintentar: aparece el botón y el foco pasa a "Avisar al 105".

**Control previo en el turno de compose (LEAD):** con la fuente en `error_500`, el detalle tiene que dar 200 y `aviso-105` de rostro 503 o 502. Así se descarta que la implementación en Java consulte la fuente al pedir el detalle. Si eso falla, se arbitra antes del lunes.

**DEV-A:** actualiza el guion `informes/DEV-HU-09-SESION-S23.md` con este orden. Commit `[DEV]`.

**Adenda 3 M-10 (9-dic): guion del S23 y turno de compose.**
- **Aceptados:**
  - TESTER `b7b0eb7`: guion verificado sin bloqueos; orden de IT.1 a4_a5 → interior → a7 → a6; analyze limpio, 68/68.
  - DEV-A `d0ab9aa`: guion §6 R2b para A13 y adenda 1 aplicada. Duración: unas **2 h 15 min**.
- **A13.3b (decisión del LEAD):** para capturar "Comprobando…" y medir los ~40 dp, la fuente va en modo **`latencia` de 5000 ms**, mayor que `FUENTE_TIMEOUT_S` de 3 s, así que la API da 503 en ~6-7 s. Lo pone el LEAD, solo para ese paso. Si no alcanza, `screenrecord` sin datos personales y, si no, NO HECHO.
- **Observaciones del TESTER para DEV-A**, que corrige el guion **antes del lunes** en un commit `[DEV]`:
  1. IT.1 necesita al humano en AVI-00, y el paso a4_a5 va junto a la ventana o con P7.
  2. `pm set/clear-permission-flags` está NO VERIFICADO en el S23. Si falla, A6 queda NO HECHO y lo cubren P3 y P4.
  3. U2/§9.1 todavía dice `MockClient`: se reemplaza por la adenda 2.
  4. Si aparecen FOREGROUND_SERVICE o GeolocatorLocationService en 0.6, se anotan. No son ROJO del contrato.
  5. En R5 se buscan los ID C-/V- de la sesión, porque las IT también registran avisos.
- **Turno arriba (LEAD, 9-dic):**
  - desde `-hu09java` en `b7b0eb7`, con el *override* Java;
  - `db` sobre `datos-bd-java`, imagen sin la capa del log;
  - `/v1/salud` 200 (0.2.0); motor con 20 personas, `demo-nocal-2026-11-26`;
  - `aviso-105` sin token responde 401.
- **TESTER, en el turno, en este orden:**
  1. **Control previo de A13.** Con una consulta de rostro de agente1 con candidato confirmado y la fuente `requisitorias-personas` en `error_500`: `GET /v1/consultas/{id}` da 200 y `GET aviso-105` da 503 o 502. Con la fuente en `latencia` de 5000 ms: el detalle da 200 y `aviso-105` da 503 en ~6-7 s, con el tiempo medido. Después, la fuente vuelve a `normal`. Si algo no da así, paras y me avisas.
  2. `test_hu09_aviso_105.py` y la suite de api `--api-java --integracion` completa (416), en segundo plano y sin cortar. Sin `-l`.
  3. **Aviso:** `ESTADO TESTER: HU-09 turno <commit>, conteos, control A13`.

**Adenda 4 M-10 (9-dic): control previo de A13, aceptado.** Medido por el TESTER desde el arnés (un pedido normal tarda ~0,6 s, casi todo de transporte):

| Estado de la fuente | Detalle | `aviso-105` |
|---|---|---|
| `normal` | 200 | 200, habilitado |
| `error_500` | 200 | 503 `FUENTE_NO_DISPONIBLE` |
| `latencia` de 5000 ms | 200 | 503 `FUENTE_NO_DISPONIBLE` en 3,60 s (~3,0 s en el servidor) |
| de vuelta en `normal` | — | 200 |

**Arbitraje:** el "~6-7 s" de la adenda 3 era una estimación, y la aceptó el LEAD. Lo que se ve, ~3 s, es lo que corresponde con `FUENTE_TIMEOUT_S` = 3: el corte llega a los 3 s. Nadie se apartó. Para el S23 alcanza: "Comprobando…" queda visible ~3 s. **Reemplaza** en la adenda 3 "503 en ~6-7 s" por "503 en ~3 s".
- **DEV-A:** en el guion, A13.3b pasa a ~3 s (va en el commit del guion final).
- **TESTER:** sigue con el punto 2 (test_hu09 y la suite de 416).

**Adenda 5 M-10 (9-dic): resultado del turno y arbitraje de 1 rojo.**
- TESTER, con `--api-java --integracion`, sin cortar y sin `-l`:
  - `test_hu09_aviso_105.py`: **35/35**;
  - suite de api: **416 recogidas, 392 verdes, 1 rojo y 23 omitidas**. Se esperaba 393/0/23.
- **Rojo:** `test_contrato_openapi.py::test_contrato_rutas_vigentes`. El `openapi.json` trae `/v1/consultas/{id}/aviso-105` (get, post), que `RUTAS_VIGENTES` no tiene.
- **Arbitraje: se apartó la prueba.** La §6 del contrato manda a DEV-A agregar esas dos operaciones, y la prueba no se actualizó en la M-10. Es la vuelta 1.
- **TESTER:**
  - agrega `'/v1/consultas/{id}/aviso-105': {'get', 'post'}` a `RUTAS_VIGENTES`, citando el CONTRATO-HU-09 §6. No quita ninguna aserción. Commit `[TESTER]`;
  - repite **solo** `test_contrato_openapi.py` con `--api-java --integracion`.

  **La suite completa no se repite ahora.** Corre una sola vez, sobre el commit definitivo, después del S23 y de la aprobación final del UX (contrato §7).
- Después el LEAD restaura `-hu05`, lo detiene y borra `-hu09java/infra/.env`.

**Cierre del turno (9-dic):**
- **TESTER `6a9232b`, aceptado:** una sola línea en `RUTAS_VIGENTES`, con la cita. Ninguna aserción quitada. `test_contrato_openapi.py` 4/4 en verde contra Java.
- **Restaurado:**
  - se borró `-hu09java/infra/.env`;
  - `-hu05` `up -d --build --force-recreate`: `api` en Python, `/v1/salud` 200, `db` sobre `datos-bd`;
  - `stop`: 0 contenedores arriba.
  - Se conservan los volúmenes (`datos-bd-java` con los avisos sintéticos del turno) y los respaldos.
- **Lo que sigue:**
  1. Sesión en el S23 el **lunes 14-dic**, unas 2 h 15 min. Guion `9904ad3` + `d247a37`. Turno de compose desde `-hu09java`. Antes de la sesión, el APK debug se compila con mi aviso.
  2. Aprobación final del UX.
  3. Suite completa una sola vez sobre el commit definitivo.
  4. Veredicto de HU-09 y PR, sin push sin el OK del humano.

### M-11 (2026-12-10): sesión del S23 sin P1/P2. R1 con la carpeta de rostros de prueba (opción A, aprobada por el humano vía PM)

**Reemplaza:**
- **Fecha:** lo antes posible, el **viernes 11-dic o el sábado 12-dic**, con el **domingo 13-dic** de reserva. El día y la hora los confirma el PM. Sigue siendo con el humano y el PM; DEV-A corre los `adb`; nada en el S26.
- **Guion §6 R1:** **sin P1/P2 ni ninguna persona.**
  - R1 se hace con el APK debug compilado con `--dart-define CARPETA_ROSTROS` (la opción c de la M-10 de HU-05: carpeta interna `files/rostros-prueba`, cargada por `/data/local/tmp` y `run-as cp`).
  - La imagen es `r2_candidato.jpg`: un rostro sintético SFHQ de la galería, no una persona real.
  - Esperado: ROS-05.
  - Con eso se pierde solo la cámara en vivo, que está fuera del CONTRATO-HU-09 y ya se verificó en HU-05 H1. H5 de HU-06, A13, R3 y R4 quedan cubiertos igual.
  - Sin rostros reales, no hay datos de P1/P2 que anotar en FR-10.

**DEV-A, hoy 10-dic:**
1. **Antes de compilar nada**, confirmas leyendo el código que `CARPETA_ROSTROS` **solo cambia la fuente de la imagen** de la captura. Nada de permisos, AVI-00, manifiesto, red ni HU-09. Si no es así, paras y me avisas.
2. Ajustas el guion `informes/DEV-HU-09-SESION-S23.md`:
   - R1 con la carpeta. Los pasos para cargar `r2_candidato.jpg` y borrarlo al final van en la limpieza.
   - Quitas toda mención a P1/P2 y al consentimiento.
   - Revisas si 0.6 (manifiesto) y PCAPdroid se hacen con este APK.
   - Duración nueva.

   Commit `[DEV]`. **El APK no se compila hasta mi aviso del día de la sesión.**
3. **Aviso:** `ESTADO DEV: M-11 <commit>, CARPETA_ROSTROS solo imagen: sí/no`.

**TESTER, después del aviso de DEV-A:** verificas el guion nuevo contra tu `integration_test` y el contrato. Tus IT no cambian. **Aviso:** `ESTADO TESTER: M-11 guion <commit o sin cambios>`.

**El día de la sesión (LEAD):**
1. Turno de compose desde `-hu09java`, ~10 min.
2. Aviso a DEV-A para compilar el APK con su SHA, ~20 min.
3. Verificación de `adb devices`, con el S23 conectado por el humano.

En total, unos 45 min antes de empezar.

**Adenda M-11 (10-dic): corrección del LEAD, el mecanismo de R1.** **Reemplaza** en la M-11 "APK debug compilado con `--dart-define CARPETA_ROSTROS`" y el punto 1 de DEV-A. `CARPETA_ROSTROS` **no existe en `apps/movil/lib/`**: la usan solo las `integration_test` de HU-05/06 (`soporte_hu05.dart`), que dan la imagen desde la carpeta. Una app manual no puede leerla. Error del LEAD.
- **R1 nuevo, sin personas, con el mismo espíritu de la opción A que aprobó el humano:**
  - DEV-A corre en el S23 **solo el caso R2** de `integration_test/hu05_rostro_test.dart` (`--plain-name`), con `CARPETA_ROSTROS`, `r2_candidato.jpg` cargada por la opción c y `--no-uninstall`, como en la sesión corta de HU-05. Ese caso deja en la API, para `agente1`, una consulta con candidato (ROS-05) pendiente de revisión, además de sus otras dos consultas, todas con imágenes SFHQ sintéticas.
  - Después se instala el APK debug **normal** y la sesión sigue a mano, desde R2, con el `V-xxxx` de esa consulta: se busca en "Mis verificaciones" por hora, y si hace falta lo da el TESTER desde la API.
  - **Lo que se pierde, además de la cámara en vivo:** ver ROS-05 sin botón (A2) en la app manual. Lo cubre `flutter_test`, y la propia `integration_test` comprueba ROS-05.
- **DEV-A, hoy:** confirmas que el caso R2 corre solo y deja la consulta con candidato, y ajustas R1 del guion con estos pasos: carga de la carpeta, corrida, reinstalación del APK normal y borrado de la carpeta en la limpieza. Si ves una forma más simple sin personas, me la propones antes. **Aviso:** `ESTADO DEV: M-11 <commit>`.
- **TESTER:** verificas el guion como dice la M-11. R2 de `hu05_rostro_test` es tuyo: confirma qué deja en la API, sin cambiarlo.

**Adenda 2 M-11 (10-dic): precondiciones de R1, a partir de lo que leyó el TESTER en el caso R2, sin cambiarlo.** El PM aprobó la corrección de R1 y la pérdida de A2 a mano, que cubren `flutter_test` y la `integration_test`. Esto va en el guion. Para DEV-A:
1. **La carpeta lleva `r2_candidato.jpg` y también `r2_sin_coincidencia.jpg`.** Si falta el segundo, la consulta con candidato igual queda hecha, pero la prueba da rojo en (c). `r2_no_concluyente.jpg` es opcional. Todas son SFHQ sintéticas.
2. **Motor real** con la galería, en un compose con `docker-compose.fotos.yml`. No el doble.
3. La revisión vence a las 24 h (HU-05, decisión 9): R2 a R4 se hacen **en la misma sesión**.
4. `revisor1` elige la tarjeta **por el `V-xxxx` o la hora**, no "la primera": la cola va de la más antigua a la más nueva y en `datos-bd-java` hay pendientes de las suites.
5. Si hace falta, el `V-xxxx` lo saca el TESTER desde la API con `GET /v1/consultas` de `agente1`, filtrando por hora y por resultado candidato.

**Adenda 3 M-11 (10-dic):**
- **DEV-A `900e1a1`, aceptado.** Confirmó leyendo su código que `CARPETA_ROSTROS` solo cambia de dónde sale la foto: ML Kit, el recorte y el envío son los reales. No toca la ubicación, AVI-00, el manifiesto, la red ni HU-09. El guion lleva R1.0 a R1.4 en la §3, entre IT.1d e IT.2, con todas las precondiciones de la adenda 2.
- R1 se queda con el caso de `integration_test`, que aprobó el humano: `--plain-name 'R2 · tres resultados con el recorte y el motor reales'`.
- **Plan B, solo si R1 falla en la sesión:** el TESTER crea la consulta con candidato desde la PC, con `POST /v1/consultas/rostro` como `agente1` y `r2_candidato.jpg`, y da el `V-xxxx`. Se anota como desvío.

**Adenda 4 M-11 (10-dic): verificación del guion por el TESTER (`238e338`).**
- **BLOQUEA, arbitrado como "se apartó el guion" (vuelta 1).** En IT.1a a IT.1d falta `--no-uninstall`. En `flutter` 3.50.1, `--[no-]uninstall` viene encendido por defecto, así que cada archivo desinstala la app al terminar. Entonces caen los `pm grant/revoke/set-permission-flags` de IT.1b a IT.1d, y también R1.0 y R1.1. El comando venía del TESTER (`b7b0eb7`); el guion es de DEV-A.
- **DEV-A:** agrega `--no-uninstall` a los 4 comandos de IT.1, igual que en R1.2. IT.2 sigue desinstalando. Commit `[DEV]`.
- El resto del guion queda verificado sin observaciones.
- **Plan B de R1.4, aprobado:**
  - El TESTER prepara **ahora** el script, **fuera del repo** y sin contenedores. El script usa el arnés: `POST /v1/consultas/rostro` como `agente1` desde el contenedor de pruebas y el `V-xxxx` por `GET /v1/consultas`.
  - Para bajar el riesgo de que el motor no dé candidato con la imagen entera, el script manda `r2_candidato.jpg` **con el mismo recorte de la app**. Ya lo usaba el TESTER: es el script de procesado de `49c26b0`, con margen de 0,35 × el lado mayor, lado mayor de 720 y JPEG de hasta 1 MB. Si igual no da candidato, NO HECHO.
  - El compose se usa **solo durante la sesión**, dentro del turno que abre el LEAD, y solo si R1 falla.

**Adenda 5 M-11 (10-dic): guion cerrado para la sesión.**
- DEV-A `e95b6d9` (`--no-uninstall` en IT.1a a IT.1d), verificado por el TESTER sin observaciones. **Guion final:** `900e1a1` + `3fc909b` + `e95b6d9`.
- **Plan B de R1, listo** (TESTER, fuera del repo, en el scratchpad `planb`):
  - **Imagen:** `r2_candidato.jpg` con el recorte de la app (606x720, JPEG q90, 46 KB, sin EXIF). Queda marcada "recorte al borde" (YuNet; la caja de ML Kit sigue NO VERIFICADA).
  - **Script:** usa el motor real y el token de `agente1` por el arnés. Imprime solo el estado, el resultado, el `V-xxxx` y la hora.
  - **Uso:** solo en el turno de la sesión y solo si R1 falla. Se copia a `services/api/tests/`, se corre una vez con `--integracion --api-java` y se borra. Nunca se commitea.
- **Pendiente:** el día y la hora (PM). El día de la sesión: turno de compose desde `-hu09java`, APK debug compilado por DEV-A con mi aviso, `adb devices` y 45 minutos de preparación.

**Adenda 6 M-11 (10-dic): fecha.** La sesión del S23 es el **sábado 12-dic**, con el domingo 13 de reserva. El PM confirma la hora. DEV-A, el TESTER y DEV-B no hacen nada de HU-09 hasta mi aviso de ese día. El LEAD empieza a preparar unos 45 minutos antes: compose, APK y `adb devices`.

**Adenda 7 M-11 (10-dic): DEV-A, DEV-B y el TESTER pasan a Codex (decisión del humano vía PM).**
- **Traspasos** en sus rutas: DEV-A `54f0ba9`, DEV-B `7b22b1a`, TESTER `26d3efd`, sin secretos.
- **Paneles:** Codex `dev-b` en `w9:p6`, `tester` en `w9:p7` y `dev-a` en `w9:p8`. Los tres confirmaron que están listos: guion OK, venv, `pytest`, `adb` y `flutter` funcionan **fuera del sandbox de Codex**.
- **Regla de Codex:** un comando por llamada. Las tuberías del guion (0.6 y 0.10) DEV-A las resuelve con un comando por llamada, con el mismo resultado.
- **`CLAVE_PRUEBAS` como `--dart-define` en los artefactos del build de `integration_test` (decisión del LEAD):**
  - Se permite, como en HU-05. Es la clave sintética de los usuarios de prueba.
  - `apps/movil/build/` está en `.gitignore` (verificado), así que **nunca se versiona ni se copia fuera del worktree**.
  - Al terminar la sesión: IT.2 desinstala la app del teléfono y DEV-A corre `flutter clean` en `apps/movil`, que borra el build con la clave. Va al registro de la sesión.
  - Sigue valiendo **nunca `-v`**.
- **Pendiente, decide el humano:** dentro del sandbox de Codex, `flutter` no devuelve salida y `adb devices` no llega al servidor de adb. El sábado, DEV-A necesita los dos.

**Adenda 8 M-11 (10-dic): opción A del humano verificada.**
- **Reglas de Codex:** `~/.codex/rules/default.rules`, del PM. Los tres Codex se relanzaron sin `--focus` para tomarlas: `dev-b` en `w9:p9`, `tester` en `w9:pA` y `dev-a` en `w9:pB`. `dev-a` usa `-c sandbox_workspace_write.network_access=true`.
- **Prueba sin teléfono, dentro del sandbox y sin pedir aprobación:**
  - **DEV-A:** `adb version` (37.0.3), `adb start-server`, `adb devices` (lista vacía), `flutter --version` (3.50.1) y `flutter analyze` (sin problemas). Todo OK.
  - **TESTER:** `pytest` 9.2.0 del venv, que recoge 35 pruebas. OK.
- **Codex se queda en 0.174.0** hasta después de la sesión del sábado (PM).
- **Regla para los tres:** un comando por llamada. Si no, las reglas no aplican.

### M-12 (2026-12-15): la sesión del S23 es HOY, sin TalkBack y con la red reducida a un solo aviso

**Origen:** decisión del humano vía PM (15-dic). CONTRATO-HU-09 **v1.5** (§4.1). Turno de compose aprobado por el PM, desde `-hu09java`, con `datos-bd-java`. Nadie borra volúmenes ni respaldos.

**Reemplaza:** la fecha de la M-11 (adenda 6) y los pasos del guion que se listan aquí. Todo lo demás de la M-10, la M-11 y sus adendas sigue igual: un comando por llamada, nunca `-v`, sin coordenadas en el registro, las claves las escribe el humano y `flutter clean` al cierre.

**Cambios en el guion `informes/DEV-HU-09-SESION-S23.md` (DEV-A):**
1. **Sin TalkBack.** Salen U1, U2 y U3. Quedan NO VERIFICADO. U4 (símbolos) se queda y se mira durante los otros pasos, sin tiempo propio.
2. **R2b se queda, sin TalkBack.** Es el comportamiento visible de A13 con la API real: bloque gris, "Reintentar" con la fuente en error, la medición de los ~40 dp (A13.3b) y el botón al volver la fuente. Se quita de A13.2, A13.3 y A13.5 lo que se oye y el foco.
3. **Red: una sola corrida de PCAPdroid, en P7** (aviso de placa con GPS real), filtro por `$P`, sin descifrado. Arranca con AVI-01 cerrada, justo antes de pulsar "Avisar al 105 (simulado)", y se para al ver AVI-02. Ya no se arranca antes de P1. P9 analiza solo ese pcap.
4. **Sale F1** (`com.google.android.gms`): NO VERIFICADO.
5. **F2 se queda**, porque no es una prueba de red: solo el nombre del proveedor, por `adb` después de P7, sin otra lectura ni tiempo del humano. Si el filtro no sale limpio a la primera, NO HECHO.
6. **Título, duración, §9 y versión del contrato** al día. §9 separa lo que se hace hoy de lo NO VERIFICADO (contrato §4.1 punto 3).

**DEV-A, ahora, en este orden:**
1. Compilas el APK debug de la §1 del guion. `apps/movil` no cambia en la M-12. Aviso: `ESTADO DEV: APK HU-09 <sha256 corto>`.
2. Mientras compila, o después, ajustas el guion. Un commit `[DEV]`. Aviso: `ESTADO DEV: guion M-12 <commit>, duración <h:min>`.
3. Haces 0.6. Cuando el S23 esté conectado y yo te avise, 0.7, 0.10, 0.11 y 0.13.

**TESTER:** con mi aviso del commit, verificas el diff del guion contra esta M-12 y el contrato v1.5. Aviso: `ESTADO TESTER: guion M-12 <OK u observaciones>`. Mientras tanto, confirmas que el plan B de R1 sigue en su sitio, sin correrlo. Durante la sesión lees los resultados de `integration_test`.

**LEAD:** compose, modos del simulador en R2b, arbitraje de cada ROJO y restauración al cierre.

**Aviso de vuelta:** `herdr agent prompt lead "ESTADO ..."`.

**Adenda 1 M-12 (15-dic, en sesión): IT.1a ROJO, arbitrado como "se apartó la prueba" (vuelta 1).**
- **Qué falló:** `unAviso` (`soporte_hu09.dart:151`) aplica `pareceCoordenada` al JSON del evento entero. La expresión `-?\d{1,3}[.,]\d{4,}` coincide con los segundos y microsegundos de `ocurrido_en` (`49.783846`).
- **Comprobado en la base, solo lectura:** el evento de las 15:57:49Z tiene en `parametros` únicamente `{"tipo": "placa", "ubicacion_disponible": true}`, con `resultado`, `score`, `motivo` y `codigo_error` en null. **No hay coordenadas en la bitácora.** El código cumple la §2.
- **Lo que sí pasó antes del fallo:** todas las aserciones de A4 y A5 (permiso solo al pulsar, lectura con 5 decimales, "± N m", tiempo y hora) y el registro del aviso. No se repite IT.1a en la sesión: P3, P5 y P7 lo cubren a mano. En el registro queda ROJO de la prueba, con este arbitraje.
- **TESTER, ya:** en `unAviso`, la búsqueda de coordenadas mira el evento **sin `ocurrido_en`**, y `ocurrido_en` se comprueba aparte como fecha y hora ISO válida. No se afloja la expresión ni se quita ningún otro campo. `flutter analyze` limpio y commit `[TESTER]`. Aviso: `ESTADO TESTER: unAviso <commit>`.
- **DEV-A:** no corre ninguna prueba que use `unAviso` hasta mi aviso con ese commit.

**Adenda 2 M-12 (15-dic, en sesión): toda la sesión en el puesto de la PC (humano vía PM; CONTRATO-HU-09 v1.6).**
- **Reemplaza** el lugar de IT.1b ("adentro, lejos de ventanas"), P5 ("adentro") y P7 ("afuera"). Los tres se hacen en el puesto donde IT.1a obtuvo lectura. No hace falta el aviso "adentro".
- **En el registro:** "IT.1b y P5 en el puesto de la PC, no lejos de ventanas; interior profundo NO VERIFICADO; A7 se cubre con GPS apagado (IT.1c y P8)". Se anota además si en alguna apertura se agotaron los 10 s con el GPS encendido. Si no pasó en ninguna, ese caso de A7 queda NO VERIFICADO en el teléfono.
- TESTER: `d74f597` aceptado, `flutter analyze` limpio.

**Adenda 3 M-12 (15-dic, en sesión): IT.1d NO HECHO, arbitrado como "se apartó la prueba" (vuelta 1).**
- **Qué pasó:** la precondición espera `LocationPermission.deniedForever` de `Geolocator.checkPermission()`. En `geolocator_android` 5.2.1, la versión fijada, `checkPermissionStatus` devuelve `denied` para todo permiso no concedido; `deniedForever` sale solo del resultado de **pedir** el permiso. La precondición no se puede cumplir en ningún teléfono. El S23 **sí** aceptó `set-permission-flags` (USER_SET y USER_FIXED confirmados por `adb`).
- **TESTER, ya:** en `hu09_a6_sin_permiso_test.dart`, las dos comprobaciones de `precondicionPermiso` esperan `LocationPermission.denied`. Que el permiso está fijado lo confirma DEV-A por `adb`, antes y después. Ninguna otra aserción cambia. `flutter analyze` limpio y commit `[TESTER]`. Aviso: `ESTADO TESTER: IT.1d <commit>`.
- **DEV-A:** R1 sigue como está. **Después de R1.2 y antes de IT.2**, con el commit del TESTER aceptado por mí, repite las precondiciones de IT.1d y la corre **una sola vez**. Si vuelve a fallar, se anota y vale lo de P3 y P4.

**Adenda 4 M-12 (15-dic, en sesión): P9 ROJO, arbitrado como "el contrato no lo decía". PENDIENTE de decisión del humano.**
- **Qué falló:** el contrato v1.5 §4.1 punto 2 espera ningún destino de la app fuera de la API durante el aviso. En la ventana de P7 la app habló con `firebaselogging.googleapis.com`. Es la telemetría de ML Kit aceptada en la PA #31 (opción A), pero ni la §4 ni la §4.1 la nombran como excepción. No hay otro destino: solo una consulta DNS de resolución (`_dns.resolver.arpa`).
- **Lo que cuadra con la cola de ML Kit** (leído por el LEAD en el teléfono, solo lectura, sin valores; copias borradas):
  - Hora: el job `JobInfoSchedulerService` de `datatransport` de la app corrió a las 11:29:19 y duró 0,34 s. El flujo TLS va de 11:29:19,34 a 11:29:19,64.
  - Tamaño: la app envió 1536 B de carga TCP (saludo TLS incluido; el bloque mayor, 844 B) y recibió 1381 B.
  - Cola: cada lectura de placa (OCR) deja 5 eventos, uno de ellos en otro contexto de envío. Faltan justo los de ese contexto: id 2, 7 y 12. El 12 está entre dos eventos de las 11:20:28, o sea, antes de que se diera el permiso de ubicación en P5 (después de las 11:20:35) y 8 min antes de la lectura GPS de P7 (11:29:00 a 11:29:05).
  - Los 17 eventos que había en la cola, incluido uno del mismo contexto que el enviado, no tienen palabras de ubicación, textos con forma de coordenada ni números en el rango de Lima. Las lecturas GPS de P5 a P7 no dejaron ningún evento en la cola.
- **Lo que NO se puede afirmar:** el contenido enviado va cifrado y **no se miró**. SQLite puede reutilizar el último id, así que la cola sola no descarta un evento creado después de las 11:20:28 y enviado a las 11:29:19. "No lleva ubicación" queda **muy probable, NO VERIFICADO**.
- **Dato nuevo para el ARCH (ADR-0017 punto 3, brecha 10):** la subida **automática** ocurre, sin forzar el job, y puede coincidir con un aviso. Estaba NO VERIFICADA.
- **Opciones para el humano:**
  - **A.** Aceptar con esta evidencia, contenido NO VERIFICADO. Sin costo.
  - **B (recomendada).** En R3, que ya incluye un aviso con GPS, DEV-A copia la cola antes de pulsar y después de registrar, y compara cuántos eventos nuevos hay y qué contienen. Unos 5 min de DEV-A, nada más para el humano, sin CA ni proxy. Muestra lo que entra a la cola, no lo que viaja.
  - **C.** Nivel 2 con mitmproxy durante un aviso: se lee lo que viaja. Entre 30 y 45 min, con el humano instalando y quitando una CA. Cambia su decisión de hoy de no hacer nivel 2.
- **Mientras tanto:** el pcap no se borra, ni en el teléfono ni en la PC. P8 sigue.

**Adenda 5 M-12 (15-dic, en sesión): P9 resuelto. El humano eligió la opción A (vía PM).**
- **CONTRATO-HU-09 v1.7** (§4.1 punto 5). P9 pasa a **OK con la v1.7**: único destino fuera de la API, `firebaselogging.googleapis.com`, que cuadra con la telemetría de ML Kit. En el registro se conserva que dio ROJO con la v1.5.
- **NO VERIFICADO, al veredicto y a lo pendiente antes de un piloto:** que ese envío no lleve ubicación.
- **No confirmado:** si PCAPdroid se detuvo después de ver "Aviso simulado registrado". El último paquete es de las 11:29:19,64 y el aviso, de las 11:29:20,99 (hora del servidor). La cobertura del final del aviso queda **no confirmada**.
- **R3 queda libre**, sin copia de la cola ni nivel 2. El pcap se borra en la limpieza (e.2 y e.3).
- **Para el ARCH, por el PM:** la subida automática de la telemetría ocurre y puede coincidir con un aviso (ADR-0017 punto 3, brecha 10).
- **Explicación probable del envío, no prueba** (dato del humano): estuvo probando con fotos en la app. Cuadra con las lecturas de placa (OCR) de la cola: los cuatro grupos de eventos vistos hasta las 11:33 van segundos antes de las cuatro consultas de placa hechas a mano hasta esa hora.
- **Rostros a mano (solo lectura, hacia las 11:40):** ninguna consulta de rostro desde las 11:08. Las únicas dos de hoy son las de R1.2 (11:06:01 y 11:06:04, SFHQ sintéticas). Sin archivos nuevos en la galería del teléfono ni imágenes en la carpeta de la app. La API no ve un intento de rostro que la app rechace antes de enviarlo: se confirma con el humano.

**Adenda 6 M-12 (15-dic): cierre de los pasos manuales de la sesión del S23.**

| Paso | Resultado |
|---|---|
| IT.1a | ROJO de la prueba, arbitrado (adenda 1). A4, A5 y el aviso, comprobados. Corregida en `d74f597`; **no se repitió** |
| IT.1b, IT.1c | VERDE |
| IT.1d | NO HECHO dos veces: precondición mal escrita (corregida en `f38d7bd`) y ubicación apagada. Causa del apagado de las 11:04:44, no determinada |
| R1 | VERDE: `V-bf93`, SFHQ sintética |
| P0 a P8 | OK. P1 se repitió a las 11:33. Avisos `C-9650` (11:17:35, sin ubicación) y `C-2f9d` (11:29:20, con ubicación). `C-9e11` sin aviso |
| P9 | ROJO con la v1.5, OK con la v1.7 (adendas 4 y 5) |
| F2 | NO HECHO |
| R2, R3, R4 | OK. Decisión 11:40:35; aviso de `V-bf93` 11:44:55, con ubicación; un solo aviso por consulta |
| A13 visible | OK. "Reintentar" baja 99 px = **33 dp** durante "Comprobando…" (lo decide el UX) |
| R5, U4 | OK |

**Desvíos:** el PM hizo por `adb`, por pedido del humano, los ingresos y parte de los toques (A13, R4 y R5). El motivo fue "Intervención policial". La sesión entera fue en el puesto de la PC.

**NO VERIFICADO, para el veredicto:** TalkBack (A13, A15, ⓘ y ←); permiso denegado y fijado (A6, `deniedForever`); GPS encendido sin respuesta en 10 s e interior profundo (A7); que la telemetría no lleve ubicación; red fuera de la ventana de P7; parada de PCAPdroid después del registro; Google Play services por FUSED y proveedor de la lectura (F2); si el humano apuntó la cámara a una cara (sin respuesta expresa; ninguna consulta de rostro a mano en la API).

**Observación para el UX:** BIT-01 muestra la etiqueta interna "PA 24" en Filtros. Está en sus wireframes (HU-07) y no es de HU-09. Quitarla toca `pantalla_bitacora.dart` y quizá pruebas de HU-07: si el humano la quiere fuera antes de la demo, se hace **antes** de la suite completa.

**Sigue:** limpieza e informe de DEV-A → informe del TESTER → UX → suite completa una sola vez, con M-n → veredicto.

### M-13 (2026-12-15): UX, aprobación final de HU-09 con las capturas del S23

**Para:** UX. **Reemplaza:** la aprobación final pendiente de la M-8 y la M-9. Solo `docs/ux/`; sin código, sin compose y sin teléfono.

**Material:** las 15 capturas de `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU09\pantallas\` (fuera del repo: no se copian ni se versionan), el CONTRATO-HU-09 v1.7 (§3, §4.1 y §7), tus wireframes de HU-09 y la adenda 6 de la M-12. AVI-01 no tiene captura del teléfono, para no guardar coordenadas: vale la de `flutter_test` y lo que vio el humano.

**Qué decides:**
1. **Pantallas de HU-09:** PLA-04 sin botón, PLA-05, AVI-00, AVI-02, VER-02, BIT-01 y BIT-02 contra los wireframes y el contrato. Cada observación va como BLOQUEA, MEJORA u OPCIONAL.
2. **"Comprobando…":** mides en `VER-02-A13-bloque.png` y `VER-02-A13-comprobando.png` cuánto baja "Reintentar" (S23 a 480 dpi, 3 px por dp) y dices si se acepta. Mides por tu cuenta, antes de mirar la cifra de la adenda 6.
3. **"PA 24" en Filtros de BIT-01:** tu opinión sobre quitarla de la app, y qué cambiaría en tus documentos de HU-07. **No cambies nada todavía:** lo decide el humano.

**Fuera, por decisión del humano:** TalkBack. Apruebas sin ese punto y lo escribes como **NO VERIFICADO** (A13, A15, ⓘ y ←).

**Entrega:** revisión en `docs/ux/revisiones/`, un commit `[UX]` sin coautor y solo con tus rutas, sin push. **Aviso:** `herdr agent prompt lead "ENTREGA UX: HU-09 <commit>, <conforme o no>, <n> BLOQUEA, desplazamiento <dp>, PA 24: <opinión>"`.

### M-14 (2026-12-15): quitar la etiqueta "PA 24" de Filtros en BIT-01 (CONTRATO-HU-07 v8)

**Decisión del humano (vía PM):** la etiqueta se quita de la app, con el visto del UX. Sin compose y sin teléfono.

| Rol | Qué hace |
|---|---|
| **TESTER** (primero) | En `apps/movil/test/hu03_hu07_test.dart` (título de la línea 435 y `expect` de la 470) y `test/soporte/pantalla.dart:61`: BIT-01 **no** muestra "PA 24" y conserva "Filtros" y los cuatro filtros. Corre solo ese archivo: rojo solo por la etiqueta. Commit `[TESTER]` |
| **DEV-A** (después) | Quita el `Container` de la etiqueta en `apps/movil/lib/pantallas/pantalla_bitacora.dart` (línea 334), sin cambiar nada más de la pantalla. Corre ese archivo de pruebas en verde y `flutter analyze` limpio. Captura nueva de BIT-01 con `flutter_test`, con datos sintéticos, en `Movil_Buscador_capturas\HU09\pantallas\BIT-01-sin-PA24.png` (fuera del repo). Commit `[DEV]` |
| **DEV-A**, revisión | Lista toda marca interna **visible en pantalla** (PA nn, ADR, HU, códigos de pantalla como BIT-01): archivo, línea y texto, incluidos los textos que arma el código o que llegan de la API. **Solo la lista: no quita nada más.** Si no hay, lo dice |
| **UX** | Da o no el visto con la captura nueva y ajusta sus documentos de HU-07, en `docs/ux/` |

**Avisos:** `ENTREGA TESTER: M-14 <commit>` · `ENTREGA DEV: M-14 <commit>, otras marcas: <lista o ninguna>` · `ENTREGA UX: M-14 <commit>, <visto o no>`. Sin push.

**Adenda 1 M-13 (15-dic): entrega del UX ACEPTADA (`61eb49b`).** Conforme con observaciones, 0 BLOQUEA. Solo tocó `docs/ux/`. "Comprobando…": 99 px = 33 dp, medido por separado por el UX y el LEAD; se acepta. La MEJORA de PLA-05 ("Nueva consulta" queda donde estaba "Reintentar") es un cálculo, no algo visto: queda anotada, sin cambio en este cierre.

**Vacío del contrato: permiso "Aproximada" (`ACCESS_COARSE_LOCATION` solo).** Android lo ofrece en AVI-00 y la app lo trata como concedido. La A7 dice "nunca una ubicación aproximada", pero para el GPS apagado o sin respuesta; para este permiso el contrato no dice nada. Es un punto del LEAD, no un rojo del DEV. En el teléfono, **NO VERIFICADO**. Lo decide el humano vía PM; mientras tanto va al veredicto y a lo pendiente antes de un piloto.

**Adenda 2 M-13 (15-dic): "Aproximada", resuelta.** El humano confirmó la opción A (vía PM): queda como está, sin cambio en la app ni en las pruebas. CONTRATO-HU-09 **v1.8**, §4.1 punto 6. Va al veredicto como NO VERIFICADO; la exactitud necesaria la pregunta el PM al MININTER en el PRD.

### M-15 (2026-12-15): la ubicación del aviso en la guía de uso, y O4 en el manual (solo documentación)

**Pedido del humano (vía PM). Para:** DEV-A, después de entregar la M-14. Solo `docs/despliegue/GUIA-PROBADORES.md` y `docs/despliegue/MANUAL-DESPLIEGUE.md` (el LEAD autoriza esas dos rutas para este encargo). Sin código, compose ni teléfono. No frena la suite.

**1. GUIA-PROBADORES, sección corta en lenguaje simple: "Avisar al 105 (simulado)" y la ubicación.**
- Es una simulación: no llama ni avisa a nadie.
- La primera vez que toque **Avisar al 105 (simulado)**, Android pide la ubicación. Elegir **Precisa** y **Mientras la app está en uso**.
- Con **Aproximada** la app funciona, pero la ubicación es menos exacta: mirar el "± N m".
- Sin permiso, o con la ubicación del teléfono apagada, la pantalla dice "Ubicación no disponible." y el aviso simulado **se puede registrar igual**.
- Cómo cambiarlo después: Ajustes › Aplicaciones › Movil Buscador › Permisos › Ubicación; ahí, permitir con la app en uso y activar la ubicación precisa. Si Android ya no pregunta, es el único camino. Los nombres pueden cambiar según el teléfono: no se comprobaron en el S23 y la guía lo dice así ("pueden variar").
- La ubicación que se ve **es la real del teléfono**, aunque el resto sea ficticio: no compartir capturas de esa pantalla. El servidor del proyecto no la recibe: solo registra si estaba disponible. Ajusta la sección 9 para que no contradiga esto. **No** escribas que la ubicación no sale del teléfono: eso está NO VERIFICADO.

**2. O4, pendiente desde HU-05 (M-37).** En MANUAL-DESPLIEGUE, preparación de los teléfonos: apagar "Precisión de la ubicación de Google", la búsqueda de Wi-Fi y la de Bluetooth, y dejar **encendida** la ubicación del teléfono; en producción, por MDM. Fuente: `informes/DEV-HU-09.md` §6, sin afirmar más de lo que midió. En la guía, una línea: esos ajustes los deja listos el responsable del demo, y bajo techo la lectura puede tardar o no llegar.

**Aviso:** un commit `[DEV]` sin coautor y sin push; `ENTREGA DEV: M-15 <commit>`.

**Dato para la adenda 6 de la M-12 (15-dic, humano vía PM):** las fotos de la sesión fueron **solo de placas; ninguna cara**. El punto "si el humano apuntó la cámara a una cara" sale de la lista de NO VERIFICADO: no hay nada que sumar a FR-10. Es lo que dijo el humano, y cuadra con la bitácora (ninguna consulta de rostro a mano).

### M-16 (2026-12-15): textos de los resultados de rostro en la bitácora (CONTRATO-HU-07 v9, §5 "Etiquetas de resultado")

**Solo la app.** No cambian la API, la base, la pantalla del revisor ni los códigos de error. Sin compose y sin teléfono. M-14 y M-15 aceptadas (`6b9bd6f`, `fea2d57`, `eb05b15`; la guía, con su retoque).

| Rol | Qué hace |
|---|---|
| **TESTER** (primero) | En `apps/movil/test/hu03_hu07_test.dart`: los seis valores nuevos muestran su texto exacto en BIT-01 y en BIT-02, y el código crudo no aparece; `no_concluyente`, igual en los dos eventos; un valor inventado muestra "Resultado no reconocido"; sin resultado, no hay línea; el filtro "Resultado" ofrece **solo** las cuatro opciones de antes; "Código de error" sigue igual. Rojo solo por lo nuevo. Commit `[TESTER]` con el total nuevo de Flutter (antes 241) y su fila corregida en `informes/TESTER-HU-09.md`; ahí mismo, "Aproximada" ya está resuelta (CONTRATO-HU-09 v1.8) y las fotos fueron solo de placas |
| **DEV-A** (después) | En `pantalla_bitacora.dart`: los textos de la v9 y el valor desconocido, con la tabla del filtro **separada** de la de etiquetas. `flutter test` completo en verde y `analyze` limpio. Capturas con `flutter_test` y datos sintéticos: `BIT-01-resultados.png` (los siete textos) y `BIT-02-resultado.png` (un `candidato`), en `Movil_Buscador_capturas\HU09\pantallas\`. Commit `[DEV]` |
| **UX** | Visto con las dos capturas y los textos en su wireframe de HU-07 |

**Avisos:** `ENTREGA TESTER: M-16 <commit>, total Flutter <n>` · `ENTREGA DEV: M-16 <commit>` · `ENTREGA UX: M-16 <commit>, <visto o no>`. Sin push. Después, la suite completa una vez.

### M-17 (2026-12-15): la tilde de "Intervención policial" (CONTRATO-HU-07 v10)

M-16 **aceptada** (`3bc96e3`, `44e1b54`, `11511db` con visto del UX). Último cambio antes de la suite; solo la app, sin compose ni teléfono. Los textos son los del catálogo de CONTRATO-HU-03: "Control vehicular", "Intervención policial", "Denuncia", "Operativo" y "Otro".

- **TESTER** (primero): en `hu03_hu07_test.dart`, BIT-02 muestra el texto exacto de los cinco motivos, con "Otro: <texto>" igual que antes. Rojo solo por la tilde. Total nuevo de Flutter en `informes/TESTER-HU-09.md`.
- **DEV-A** (después): corrige el texto en la app. Si la función de `comunes.dart` (línea 398) tiene el mismo defecto en otra pantalla, una sola fuente para las dos. `flutter test` completo y `analyze` limpio. Sin captura nueva: es una tilde y la cubre la prueba; el UX ya dijo que su visto no cambia.

**Avisos:** `ENTREGA TESTER: M-17 <commit>, total Flutter <n>` · `ENTREGA DEV: M-17 <commit>`. Sin push. **Después de esta entrega no entra ningún otro cambio antes de la suite.**

### M-18 (2026-12-15): suite completa de HU-09, una sola vez (la corre el LEAD)

M-17 **aceptada** (`d002df0`, `2060596`). Commit de código bajo prueba: **`2060596`**. Turno de compose aprobado por el PM (delegación), desde `-hu09java`, con `datos-bd-java`; no se tocan volúmenes ni respaldos. Comandos y orden: los de `informes/TESTER-HU-09.md`. Esperado: API Java 416 (393 verdes, 23 omitidas) · simuladores 147 (136 y 11) · motor 13 · Flutter 264 · `analyze` 0 incidencias. Un rojo o un total distinto se arbitra antes de seguir. **TESTER, DEV-A y UX: nada en el worktree hasta que el LEAD avise.** Al terminar: compose restaurado a `-hu05` y detenido, `infra/.env` borrado de `-hu09java`.
