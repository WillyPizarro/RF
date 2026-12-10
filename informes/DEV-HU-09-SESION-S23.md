# Sesión del S23 de HU-09 · vie 11 o sáb 12-dic, reserva dom 13-dic (preparación, M-10 y M-11)

**Contrato:** `docs/contratos/CONTRATO-HU-09.md` v1.4 (§3, §4 y §8.1 punto 5.3). **Encargo:** `docs/contratos/ENCARGO-HU-09.md`, M-10 (DEV-A, punto 3), con las adendas 1, 2 y 3 de la M-10 (la 3 trae las observaciones del TESTER, `b7b0eb7`), y la M-11 con sus adendas 1 y 2 (sesión **sin personas**: R1 con rostros sintéticos SFHQ por `integration_test`; aprobado por el humano y el PM). Día y hora los confirma el PM.
**Quién:** el humano mueve el teléfono y escribe las claves; el PM acompaña; DEV-A corre los `adb` y el `integration_test`; el LEAD cambia los modos del simulador (§6, R2b); el TESTER verifica este guion antes de la sesión y lee los resultados del `integration_test`. **Nada en el S26.**
**Duración estimada:** unas 2 h 15 min con el humano, sin cambio en la M-11 (R1 por `integration_test`, unos 10 min, reemplaza la captura en vivo con hasta 3 intentos). Antes, unos 45 min del LEAD (turno de compose, aviso para compilar el APK, `adb devices`).
**Estado de esta preparación:** es un borrador para que lo verifique el TESTER. **El APK no está compilado** (se compila con el aviso del LEAD, §1). No se corrió ningún `adb` ni compose para escribirlo.

## Reglas durante la sesión

- **Registro:** fuera del repositorio, en `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU09\resultados-sesion.md` (copia de este guion). Columna "Resultado": `OK`, `ROJO: <qué se vio>` o `NO HECHO: <por qué>`. Un `ROJO` se avisa al LEAD en el momento y **no se arregla en la sesión**.
- **Coordenadas (A14, ADR-0016 punto 4):** la pantalla AVI-01 con una lectura **no se captura** (`screencap` escribe en el teléfono) ni se vuelca (`uiautomator dump` sacaría el texto). Al registro va solo "5 decimales: sí/no", "± N m: sí/no" y "hora de la lectura = hora del teléfono al pulsar: sí/no", **nunca los valores**. `dumpsys location` solo por el filtro de la M-37 (§5, por stdin y sin guardar). **AVI-01 se captura solo en "Obteniendo ubicación…"** (adenda M-10, respuesta 4); para los demás estados de AVI-01 vale la captura de `flutter_test`.
- **Claves:** las escribe el humano en el teléfono. DEV no escribe claves por `adb` (incidente del 3-dic) ni vuelca pantallas de login.
- **Rostros:** **ninguna persona real** en esta sesión (M-11). Solo las imágenes sintéticas SFHQ de `C:\Willy\Trabajo\MININTER\pruebas-rostros\dispositivo\` (las preparó el TESTER para HU-05), fuera del repositorio. Ninguna captura de pantalla con un rostro (REV-02 no se captura).
- **Red:** pcap solo por `adb pull` a `C:\Willy\Trabajo\MININTER\flutter-capturas\red\hu09\`; al registro van dominios, categorías, conteos y horas, nunca valores.
- **Pantalla:** antes de cada corrida de `integration_test` y antes de cada paso del humano: `mWakefulness=Awake`, `isKeyguardShowing=false` y `adb reverse --list` con `tcp:8443 tcp:8443` (si se cayó el túnel, se repone y se anota).
- **Compose:** uno solo arriba, el de `-hu09java` con el *override* Java (§8.1 punto 4), en el turno que pida el LEAD al PM. El de `-hu05` sigue detenido.
- **Comandos:** PowerShell 5.1 desde `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09java`. `adb` en `C:\Android\platform-tools`. `$P` = `pe.prototipo.movilbuscador`. `$C` = `docker compose -f infra/docker-compose.yml -f infra/docker-compose.fotos.yml -f services/api-java/docker-compose.java.yml --env-file infra/.env` (el volumen de `db` lo fija el *override*: `datos-bd-hu09` si DEV-B usó V5, si no `datos-bd-java`).

## 1. APK (variante; NO se compila hasta el aviso del LEAD)

| | |
|---|---|
| Variante | **Depuración** (`--debug`): la CA local de NGINX solo vale en depuración (`<debug-overrides>` del `network_security_config`), y la API se alcanza por `adb reverse` en `https://localhost:8443`. Sin APK de release: no hay VPS (K3 lo espera) |
| Origen | `hu-09-java`, en el commit que indique el LEAD. `apps/movil/lib`, `pubspec.*` y `android/` son hoy idénticos a `15d715f` (lo entregado y probado en la M-9) |
| Comando (en `apps/movil`) | `flutter build apk --debug --dart-define=API_URL=https://localhost:8443` |
| `--dart-define` | Solo `API_URL`. `CARPETA_ROSTROS` y `CLAVE_PRUEBAS` no los lee `lib/main.dart` (son de `integration_test`): el APK usa la cámara real |
| Uso | 0.6 (manifiesto) y PCAPdroid (P9, F1) se hacen **con este APK**: es el que corre en todos los pasos a mano. El `integration_test` de §3 (IT.1 y R1) usa su propia build, que no se mide; por eso IT.2 reinstala este APK |
| Destino | `C:\Willy\Trabajo\MININTER\Movil_Buscador_apk\HU-09\movil-buscador-debug.apk`, con `SHA256SUMS.txt` al lado (`Get-FileHash -Algorithm SHA256`). Fuera del repositorio |
| Aviso | `ESTADO DEV: APK HU-09 <sha256 corto>` al LEAD |

## 2. Preparación (PC, sin el humano; unos 20 min)

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| 0.1 | `infra/.env` en `-hu09java`: lo copia **el LEAD** al abrir el turno y lo borra al cerrarlo; nadie más lo crea ni lo lee (adenda M-10, respuesta 1). DEV-A solo comprueba `Test-Path infra/.env` | `True` | |
| 0.2 | `$C ps` | `db`, `auth`, `simuladores`, `motor`, `api` (Java) y `proxy` arriba **desde `-hu09java`**; `api` y `motor` *healthy* | |
| 0.3 | `curl.exe -k -s -o NUL -w "%{http_code}" https://localhost:8443/v1/salud` | `200` | |
| 0.4 | `motor/salud` como en la M-30/M-34 | `listo`, 20 personas, `demo-nocal-2026-11-26` (0,363 / 0,28). Si difiere, no se empieza y se avisa al LEAD | |
| 0.5 | APK de §1: `Get-FileHash` | Igual al de `SHA256SUMS.txt` y al aviso | |
| 0.6 | `apkanalyzer manifest permissions <APK>` y `apkanalyzer manifest print <APK>` filtrado con `Select-String "uses-permission\|GeolocatorLocationService\|foregroundServiceType"` (`C:\Android\cmdline-tools\latest\bin\apkanalyzer.bat`) | **Contrato (§4):** `ACCESS_FINE_LOCATION` y `ACCESS_COARSE_LOCATION` **sí** y `ACCESS_BACKGROUND_LOCATION` **no**; solo esto puede ser `ROJO`. **Se anota, no es `ROJO`:** si aparecen `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_LOCATION`, `RECORD_AUDIO`, `READ_/WRITE_EXTERNAL_STORAGE` o el servicio `GeolocatorLocationService` (el manifiesto los quita con `tools:node="remove"`, pero el resultado del *merge* no está comprobado), va al LEAD y al ARCH. Se anota la lista completa de permisos | |
| 0.7 | `adb devices`; `adb reverse tcp:8443 tcp:8443`; `adb reverse --list` | El S23 (SM-S918B) como `device`; `tcp:8443 tcp:8443` | |
| 0.8 | El humano confirma que la CA local de NGINX sigue en Usuario | Está | |
| 0.9 | El humano reinstala **PCAPdroid** (se desinstaló en la limpieza del 3-dic) y anota la versión de *Acerca de* | Instalado | |
| 0.10 | `adb uninstall $P`; `adb install <APK>`; repetir 0.7. **Sin `pm grant` de ubicación** (A4 necesita el primer pedido). `adb shell pm grant $P android.permission.CAMERA` (la cámara ya se probó en HU-05) | `Success`; `adb shell dumpsys package $P \| Select-String "ACCESS_(FINE\|COARSE)_LOCATION"` → `granted=false` | |
| 0.11 | Ubicación del teléfono encendida y O4 vigente: `adb shell settings get secure location_mode` | `3` (O4 del 3-dic sigue: `network` deshabilitado) | |
| 0.12 | Humano desbloquea (vía PM). `stayon usb` **solo con su OK** | Anotado | |
| 0.13 | `adb shell touch /data/local/tmp/marca-hu09` (para e.4) | Sin error | |

## 3. `integration_test` del TESTER (A4 a A7 y §4, y R1 de la M-11; unos 25 a 30 min, **con el humano**, después de 0.12)

Lo corre **DEV-A** (adenda M-10, respuesta 2); el TESTER no toca el teléfono: lee el resultado y lo vuelca en su informe. Orden y precondiciones del TESTER (`informes/TESTER-HU-09.md`, adenda M-10, `b7b0eb7`). Se arranca desde el estado de 0.10 (app reinstalada, ubicación sin pedir); `flutter test` instala su build encima y los permisos no cambian. Antes de cada archivo: `Awake`, sin bloqueo y `adb reverse --list` (reglas). Si una precondición no se cumple, la prueba falla con "precondición del guion: …" y se anota **NO HECHO**, no `ROJO`.

Comando de cada archivo (IT.1a a IT.1d), **sin `-v`** y **con `--no-uninstall`** (adenda 4 M-11): `flutter test integration_test/<archivo> -d <serie> --no-uninstall --dart-define=API_URL=https://localhost:8443 --dart-define=CLAVE_PRUEBAS=$env:CLAVE_USUARIOS_PRUEBA` (`flutter` 3.50.1 desinstala la app al terminar si falta `--no-uninstall`, y con eso caerían los `pm grant/revoke/set-permission-flags` de IT.1b a IT.1d y la carpeta de R1.0/R1.1; solo IT.2 desinstala; la clave sale del entorno del DEV; no se escribe en ningún archivo ni en el registro). Al registro va el resultado de cada archivo y las líneas `[HU-09 interior] …`; las pruebas no imprimen coordenadas ni el texto de la pantalla. Estas pruebas registran avisos de `agente1` con la placa `ZZA-101` (ver R5).

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| IT.1a | **Junto a la ventana o en el balcón (el mismo lugar de P7):** `hu09_a4_a5_permiso_y_lectura_test.dart`. Antes, solo 0.10 (ubicación sin pedir) y `location_mode` 3. **El humano** toca en AVI-00 "Mientras la app está en uso", con "Precisa" activada; tiene 90 s | Verde. La prueba exige una lectura: con O4 no hay red que ayude. Si no hay *fix*, es **ROJO de entorno** (no de la app): se anota y se cubre con P7 | |
| IT.1b | **Adentro, lejos de ventanas:** `hu09_a5_a7_interior_test.dart`. Antes, `adb shell pm grant $P android.permission.ACCESS_FINE_LOCATION` y `… ACCESS_COARSE_LOCATION` (ya concedidos por IT.1a) | Verde con lectura o sin ella; se anota la línea `[HU-09 interior] apertura n: …` | |
| IT.1c | `hu09_a7_gps_apagado_test.dart`. Antes, `pm grant` FINE y COARSE y `adb shell cmd location set-location-enabled false`. **Después, siempre:** `adb shell cmd location set-location-enabled true` y `settings get secure location_mode` | Verde; al final `location_mode` `3` | |
| IT.1d | **Último de IT.1** (después va R1): `hu09_a6_sin_permiso_test.dart`. Antes, `adb shell pm revoke $P android.permission.ACCESS_FINE_LOCATION` y `… ACCESS_COARSE_LOCATION`, y `adb shell pm set-permission-flags $P android.permission.ACCESS_FINE_LOCATION user-set user-fixed` (y lo mismo para COARSE). **`set-permission-flags` / `clear-permission-flags` están NO VERIFICADOS en el S23** | Verde. Si el S23 rechaza `set-permission-flags`, IT.1d queda **NO HECHO** (se anota el mensaje del comando) y A6 lo cubren P3 y P4 a mano. Las dos coberturas se complementan: P3/P4 prueban una sola negativa (`denied`); IT.1d, el permiso denegado y fijado (`deniedForever`, sin diálogo) | |
| R1.0 | **R1 de la M-11 (antes de IT.2, sobre la misma instalación del `integration_test`)**. Precondiciones: compose con `docker-compose.fotos.yml` y el **motor real** con la galería (0.4: 20 personas, `demo-nocal-2026-11-26`), no el doble; `adb shell pm grant $P android.permission.CAMERA` (la cámara de prueba también pide el permiso real) | Sin error | |
| R1.1 | Carga de la carpeta (opción c de la M-10 de HU-05, **con la app instalada**): `adb shell mkdir -p /data/local/tmp/rostros-prueba`; `adb push` de **`r2_candidato.jpg` y `r2_sin_coincidencia.jpg`** (obligatorias; `r2_no_concluyente.jpg` opcional) desde `C:\Willy\Trabajo\MININTER\pruebas-rostros\dispositivo\`; `adb shell run-as $P mkdir -p files/rostros-prueba`; `adb shell run-as $P cp /data/local/tmp/rostros-prueba/* files/rostros-prueba/`; `adb shell rm -rf /data/local/tmp/rostros-prueba`; `adb shell run-as $P ls files/rostros-prueba` (solo nombres) | Los 2 o 3 archivos; `/data/local/tmp/rostros-prueba` ya no existe. Si falta `r2_sin_coincidencia.jpg`, la consulta con candidato igual queda, pero el caso da rojo en su parte (c) | |
| R1.2 | **Solo el caso R2** de `hu05_rostro_test.dart` (del TESTER, sin cambios), con `--plain-name` del caso R2 y **`--no-uninstall`**: `flutter test integration_test/hu05_rostro_test.dart -d <serie> --no-uninstall --plain-name "R2 · tres resultados con el recorte y el motor reales" --dart-define=API_URL=https://localhost:8443 --dart-define=CLAVE_PRUEBAS=$env:CLAVE_USUARIOS_PRUEBA --dart-define=CARPETA_ROSTROS=/data/user/0/pe.prototipo.movilbuscador/files/rostros-prueba`. Sin `-v`. Antes, pantalla y túnel (reglas) | Verde. Deja para `agente1` una consulta con candidato (ROS-05) **pendiente de revisión**, más sus otras consultas (sin coincidencia y, si estaba la imagen, no concluyente), todas con imágenes SFHQ sintéticas. Se anota la **hora** de la corrida | |
| R1.3 | `V-xxxx` de la consulta con candidato: en VER-01 de `agente1` (APK normal, después de IT.2) por la hora de R1.2; si no se distingue, lo da el **TESTER** desde la API (`GET /v1/consultas` de `agente1`, por hora y resultado candidato) | `V-xxxx` anotado (solo el ID) | |
| R1.4 | Si R1.2 no deja la consulta con candidato | Se avisa al LEAD. **Plan B (M-11, LEAD):** el TESTER crea la consulta con candidato desde la PC (`POST /v1/consultas/rostro` como `agente1` con `r2_candidato.jpg`) y da su `V-xxxx`; se sigue con R2. Si tampoco sale, R2 a R4 y R2b quedan `NO HECHO` | |
| IT.2 | **Después de IT.1 y R1:** `flutter test` instaló su propia build, IT.1d dejó el permiso fijado y R1.1 cargó la carpeta. Se repite 0.10 entero (desinstalar, que borra también `files/rostros-prueba`, instalar el APK de §1, sin permiso de ubicación; la desinstalación borra también las marcas de permiso) para que los pasos del humano corran sobre el APK anotado (lección O-1 de HU-05) | `granted=false` de nuevo; `location_mode` `3` | |

## 4. Con el humano: placa (unos 40 min)

Placas sintéticas del simulador con requisitoria: `ZZ1-228`, `ZZ1-906`, `ZZ2-491`; sin requisitoria: `ZZ0-229`. Usuario `agente1`. PCAPdroid (corrida A, filtro por `$P`, volcado pcap en el teléfono) se arranca antes de P1 y se para después de P4.

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| P0 | Abrir la app e ingresar | **Ningún** diálogo de ubicación al abrir ni al ingresar (A4) | |
| P1 | `ZZ0-229` | PLA-04/PLA-06 **sin** botón (A2) | |
| P2 | `ZZ1-228`, motivo "Control vehicular" | PLA-05 con "Avisar al 105 (simulado)", con borde, no rojo (A1). Captura `PLA-05-boton` | |
| P3 | Pulsar el botón | Aparece AVI-00 (A4). Captura `AVI-00`. El humano elige **No permitir** → AVI-01 "Ubicación no disponible: la app no tiene permiso de ubicación." (A6). Sin captura (adenda M-10). Tarjeta "SIMULACIÓN" arriba, "Placa: ZZ1-228", ID `C-xxxx`, "No incluye fotos.", ninguna imagen (A8) | |
| P4 | "Cancelar" y pulsar otra vez en la **misma** consulta | Vuelve al resultado sin registrar (A9); al pulsar otra vez **no** aparece AVI-00 (A6, una vez por consulta). "Registrar aviso simulado" → AVI-02 con `C-xxxx · hh:mm` (A10); **se anota ese `C-xxxx`** (R5). Captura `AVI-02`. "Volver al resultado" → botón desactivado "Aviso simulado registrado · hh:mm" (A3). Captura `PLA-05-desactivado` | |
| P5 | **Adentro**, nueva consulta `ZZ1-906`, pulsar | En **otra** consulta Android vuelve a preguntar (decisión interna 7 del informe; se anota si no). El humano elige **Mientras se usa la app** y "Precisa". AVI-01 con "Obteniendo ubicación…" y "Registrar" desactivado (A5; captura `AVI-01-obteniendo` solo si no hay lectura en pantalla). Resultado dentro de 10 s: con lectura (5 decimales, "± N m", hora = hora del teléfono al pulsar) **o** "Ubicación no disponible." (A7). Se anota cuál, sin valores. **"✕"** | |
| P6 | Atrás del sistema en AVI-01 (abrir otra vez y volver con Atrás) | Vuelve al resultado; nada registrado (A9) | |
| P7 | **Afuera** (la misma ventana o balcón de IT.1a, cielo abierto), misma consulta `ZZ1-906`, pulsar y esperar | Lectura dentro de 10 s (si no hay *fix*, "Ubicación no disponible." y se anota la hora: con O4 no hay red de Google que ayude). Hora de la lectura = hora del teléfono al pulsar (pendiente M-8). "Registrar" → AVI-02; **se anota el `C-xxxx`** (R5) | |
| P8 | **GPS apagado:** `adb shell cmd location set-location-enabled false`; `adb shell settings get secure location_mode` → `0`. Nueva consulta `ZZ2-491`, pulsar | "Ubicación no disponible." (A7), nunca una ubicación anterior. Sin captura (adenda M-10). "Cancelar". Después `adb shell cmd location set-location-enabled true` → `location_mode` `3` | |
| P9 | `adb pull` del pcap de la corrida A a `flutter-capturas\red\hu09\`; lector propio (SNI, DNS, bytes, hora) | De la app, **ningún** destino fuera de la API. Ojo: la API va por `adb reverse` (loopback), que PCAPdroid probablemente **no** ve; lo que cuenta es que no aparezca ningún otro destino de la app en la ventana de P2 a P8 (fuera de `firebaselogging` con el job, ya conocido de HU-05) | |

## 5. FUSED_PROVIDER (riesgo NO VERIFICADO del ADR-0016, para el ARCH; unos 15 min)

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| F1 | PCAPdroid corrida B, filtro por `com.google.android.gms`; repetir una lectura como P7 (nueva consulta, abrir AVI-01 y cancelar) | Se anotan los hosts de `gms` en la ventana de la lectura (¿algún `*.googleapis.com` de ubicación?). Sin interpretar más: va al ARCH | |
| F2 | `adb shell dumpsys location` por el filtro de la M-37 (stdin, sin guardar), ampliado para sacar solo el **nombre del proveedor** de las solicitudes de `$P` (secciones de historial por proveedor) | Se anota si la solicitud de la app fue a `fused` o a `gps`. Ninguna coordenada en pantalla ni en el registro | |

## 6. Con el humano: rostro y revisor (unos 40 min con R2b; H5 de HU-06)

**Precondiciones (adenda 2 M-11):** R2 a R4 se hacen **en la misma sesión** que R1: la revisión vence a las 24 h (HU-05, decisión 9). **ROS-05 sin botón (A2) no se ve a mano** en esta sesión: la consulta la hace el `integration_test`, no la app manual. Lo cubren `flutter_test` (A2) y la propia `integration_test` (ROS-05); aprobado por el PM y el humano.

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| R1 | Ya hecho en §3 (R1.1 a R1.4): consulta con candidato de `agente1` con `r2_candidato.jpg`, pendiente de revisión, con su `V-xxxx` y su hora anotados | — | |
| R2 | `revisor1` abre en REV-01 **la tarjeta del `V-xxxx` de R1** (por el ID o la hora; **no la primera**: la cola va de la más antigua a la más nueva y en `datos-bd-java` hay pendientes de las suites) y decide **Confirmar coincidencia** con motivo | REV-02 y REV-04 **sin** botón (A2). Sin capturas de REV-02 | |

### R2b · A13 con la API real (adenda 2 M-10; unos 15 min; **antes de R3**, porque el foco del paso 5 necesita el botón y el aviso todavía sin registrar)

Como `agente1`, con TalkBack **encendido** (lo enciende el humano). El LEAD cambia el modo de `requisitorias-personas` con `PUT /control/modos` desde la red interna y dice en voz alta cada cambio; DEV-A anota la hora. Las capturas de esta sección no tienen coordenadas ni rostros (VER-02 muestra solo `V-xxxx` y la revisión).

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| A13.0 | Control previo, hecho por el LEAD en el turno de compose (no en la sesión): con la fuente en `error_500`, el detalle da 200 y `aviso-105` de rostro 503 o 502 | Anotado por el LEAD. Si falló, se arbitró antes de la sesión y R2b sigue lo que decida | |
| A13.1 | **LEAD:** fuente en `error_500` | Confirmado por el LEAD | |
| A13.2 | Abrir VER-02 de `V-xxxx` desde "Mis verificaciones" | VER-02 con la revisión confirmada y, **en lugar del botón**, el bloque gris "No se pudo preparar el aviso simulado al 105; intente nuevamente" con "Reintentar". TalkBack **no** lo anuncia solo (sin `liveRegion` en la carga inicial); orden de lectura título → resultado → datos → bloque. "Reintentar" se anuncia como "Reintentar, aviso al 105 (simulado)". Captura `VER-02-A13-bloque` | |
| A13.3 | "Reintentar" con la fuente **todavía en error** | Mientras pide: el bloque se queda, "Comprobando…" se anuncia y "Reintentar" está desactivado. Al fallar otra vez: el bloque vuelve y **esta vez** TalkBack lo anuncia (`liveRegion`). Nunca AVI-01 | |
| A13.3b | **Aceptado por el LEAD (adendas 3 y 4), para medir los ~40 dp:** con `error_500` "Comprobando…" dura milisegundos y no se puede capturar. El LEAD pone la fuente en `latencia` (5000 ms, por encima de `FUENTE_TIMEOUT_S` = 3; la API responde 503 `FUENTE_NO_DISPONIBLE` en **~3 s**, medido en el control previo de la adenda 4: 3,60 s en el arnés, ~3,0 s en el servidor). "Comprobando…" queda visible **~3 s**: "Reintentar" y, enseguida, durante "Comprobando…", `adb exec-out screencap -p > VER-02-A13-comprobando.png` | Captura con "Comprobando…" visible. **Medición:** se compara con `VER-02-A13-bloque` la posición vertical de lo que está debajo del bloque (en el S23, 1 dp = 2,625 px; 40 dp ≈ 105 px) y se anota el desplazamiento en dp. Al terminar, la API da 503 y el bloque vuelve anunciado, como en A13.3. Si no alcanza, se mide con `adb shell screenrecord --time-limit 10` sin datos personales en pantalla (archivo bajado por `adb pull` y borrado del teléfono) y, si no, queda `NO HECHO`. Después, el LEAD deja la fuente en `error_500` o pasa directo a A13.4 | |
| A13.4 | **LEAD:** fuente en `normal` | Confirmado por el LEAD | |
| A13.5 | "Reintentar" | Aparece "Avisar al 105 (simulado)" en lugar del bloque y **el foco de TalkBack pasa a ese botón**. Captura `VER-02-A13-reintento-bien`. El aviso **no** se registra aquí: se sigue en R3 | |
| A13.6 | Si en A13.2 no aparece el bloque (la vista previa respondió bien) o el LEAD no pudo cambiar la fuente | A13 en el teléfono queda `NO VERIFICADO`; vale `flutter_test` (adenda 2). Se avisa al LEAD y se sigue en R3 | |
| R3 | `agente1` abre VER-02 de `V-xxxx` y pulsa el botón | VER-02 con el botón (A1). AVI-01 de rostro: por cada candidato "Código de requisitoria: …" y "Persona: …", la línea "Posible coincidencia — requiere revisión", `V-xxxx`, "No incluye fotos.", ninguna imagen (A8). Registrar → AVI-02 | |
| R4 | Salir de VER-02 y volver a abrirla | Botón desactivado con la hora (A3, al volver a abrir) | |
| R5 | `supervisor1`: BIT-01 y BIT-02. Se buscan los eventos **de esta sesión por su ID**: los `C-xxxx` de P4 y P7 y el `V-xxxx` de R3, anotados en el registro. **No "el último"**: el `integration_test` (IT.1a, IT.1c, IT.1d) también registra avisos de `agente1`, con la placa `ZZA-101` | `AVISO_105_SIMULADO` con esos `C-xxxx` / `V-xxxx` (v1.3), sin coordenadas. Capturas `BIT-01`, `BIT-02` | |

## 7. Accesibilidad y aspecto (UX; unos 20 min)

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| U1 | TalkBack en AVI-01 (sin lectura en pantalla: sin permiso o GPS apagado) | El foco empieza en el título; "SIMULACIÓN" se lee antes que el mensaje; botones de 48 × 48 (A15) | |
| U2 | TalkBack en A13 | Hecho en R2b (§6) | |
| U3 | TalkBack: botón ⓘ (OCR-01, ROS-02) y flecha ← | Al cerrar la tarjeta el foco vuelve al ⓘ; ← se anuncia como "Volver" (pendiente H6.1 de HU-05) | |
| U4 | Símbolos ✕, ← y ⓘ en PLA-05, AVI-01 a AVI-03 | Se ven como símbolos (en `flutter_test` salen como recuadro) | |

## 8. Limpieza (siempre, aunque algo salga `ROJO`)

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| e.1 | `cmd location set-location-enabled true` si P8 quedó a medias | `location_mode` `3` | |
| e.2 | El humano desinstala PCAPdroid; `adb shell find /sdcard -name '*pcap*'` | 0 archivos | |
| e.3 | Borrar `flutter-capturas\red\hu09\` | `Test-Path` → `False` | |
| e.3b | Carpeta de rostros de prueba (R1.1): `adb shell run-as $P ls files` y `adb shell ls /data/local/tmp` | Sin `rostros-prueba` en ninguno de los dos (la desinstalación de IT.2 borra `files/`; si IT.2 no se hizo, `adb shell run-as $P rm -r files/rostros-prueba`) | |
| e.4 | `adb shell find /sdcard/DCIM /sdcard/Pictures -newer /data/local/tmp/marca-hu09`; después `rm` de la marca | Sin archivos nuevos | |
| e.5 | `adb reverse --remove-all`; `--list` | Vacío | |
| e.6 | `stayon false` si se usó | Anotado | |
| e.7 | Capturas del UX con `adb exec-out screencap -p` a `Movil_Buscador_capturas\HU09\pantallas\` y borradas del teléfono si se guardaron ahí | Ninguna con coordenadas ni rostros | |

## 9. Lista de lo pendiente para la sesión

| # | Pendiente | Origen | Dónde en el guion |
|---|---|---|---|
| 1 | **TalkBack en A13** y "**Comprobando…**" que empuja el botón unos 40 dp. Con la API real y la fuente `requisitorias-personas` en error (adenda 2 M-10) | M-8 (b), M-9 | R2b |
| 2 | TalkBack en **A15** | M-8, M-9 | U1 |
| 3 | Foco del botón **ⓘ** y la flecha **←** con TalkBack | H6.1 de HU-05, M-9 | U3 |
| 4 | **AVI-00** (diálogo del sistema; no sale en `flutter_test`) | M-8 | P3, P5 |
| 5 | **Hora real de la lectura** (en las capturas de `flutter_test` está fija en 14:32) | M-8 | P5, P7 |
| 6 | **Permisos y manifiesto** con `apkanalyzer` | §4, M-9 | 0.6 |
| 7 | **PCAPdroid** (la app solo habla con la API) | §4 | P9 |
| 8 | **FUSED_PROVIDER** (para el ARCH, brecha 10) | §4, informe §4 | F1, F2 |
| 9 | Símbolos ✕, ←, ⓘ | M-8 | U4 |
| 10 | Decisión interna 7 (Android vuelve a preguntar en otra consulta tras una negativa) | Informe §3 | P5 |

**Respondido por el LEAD (adenda y adenda 2 de la M-10):** `infra/.env` lo pone y lo quita el LEAD (0.1); el `integration_test` lo corre DEV-A (IT.1); ninguna captura ni log con coordenadas reales, AVI-01 solo en "Obteniendo ubicación…"; A13 con la fuente en error (R2b).

**A13.3b:** aceptado por el LEAD con `latencia` de 5000 ms (adenda 3); el control previo con `latencia` lo hace el TESTER en el turno.

**Observaciones del TESTER (adenda 3) aplicadas:** 1, IT.1 con el humano y IT.1a junto a la ventana (§3); 2, `set-permission-flags` NO VERIFICADO con P3/P4 de respaldo (IT.1d); 3, U2 y §9 punto 1 sin `MockClient` (ya en `d0ab9aa`); 4, en 0.6 solo FINE/COARSE/BACKGROUND son `ROJO`; 5, R5 por los ID de la sesión.
