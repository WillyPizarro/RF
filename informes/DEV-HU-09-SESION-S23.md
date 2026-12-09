# Sesión del S23 de HU-09 · lunes 14-dic (preparación, M-10)

**Contrato:** `docs/contratos/CONTRATO-HU-09.md` v1.4 (§3, §4 y §8.1 punto 5.3). **Encargo:** `docs/contratos/ENCARGO-HU-09.md`, M-10 (DEV-A, punto 3), con la adenda y la adenda 2 de la M-10.
**Quién:** el humano mueve el teléfono y escribe las claves; el PM acompaña; DEV-A corre los `adb` y el `integration_test`; el LEAD cambia los modos del simulador (§6, R2b); el TESTER verifica este guion antes de la sesión y lee los resultados del `integration_test`. **Nada en el S26.**
**Duración estimada:** unas 2 h 15 min con el humano (bloques con su tiempo abajo; R2b suma unos 15 min a las 2 h de la M-10).
**Estado de esta preparación:** es un borrador para que lo verifique el TESTER. **El APK no está compilado** (se compila con el aviso del LEAD, §1). No se corrió ningún `adb` ni compose para escribirlo.

## Reglas durante la sesión

- **Registro:** fuera del repositorio, en `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU09\resultados-sesion.md` (copia de este guion). Columna "Resultado": `OK`, `ROJO: <qué se vio>` o `NO HECHO: <por qué>`. Un `ROJO` se avisa al LEAD en el momento y **no se arregla en la sesión**.
- **Coordenadas (A14, ADR-0016 punto 4):** la pantalla AVI-01 con una lectura **no se captura** (`screencap` escribe en el teléfono) ni se vuelca (`uiautomator dump` sacaría el texto). Al registro va solo "5 decimales: sí/no", "± N m: sí/no" y "hora de la lectura = hora del teléfono al pulsar: sí/no", **nunca los valores**. `dumpsys location` solo por el filtro de la M-37 (§5, por stdin y sin guardar). **AVI-01 se captura solo en "Obteniendo ubicación…"** (adenda M-10, respuesta 4); para los demás estados de AVI-01 vale la captura de `flutter_test`.
- **Claves:** las escribe el humano en el teléfono. DEV no escribe claves por `adb` (incidente del 3-dic) ni vuelca pantallas de login.
- **Rostros (H5):** solo integrantes con consentimiento firmado (ADR-0008); ninguna captura de pantalla con un rostro (REV-02 no se captura).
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
| 0.6 | `apkanalyzer manifest permissions <APK>` y `apkanalyzer manifest print <APK>` filtrado con `Select-String "uses-permission\|GeolocatorLocationService\|foregroundServiceType"` (`C:\Android\cmdline-tools\latest\bin\apkanalyzer.bat`) | `ACCESS_FINE_LOCATION` y `ACCESS_COARSE_LOCATION` **sí**; `ACCESS_BACKGROUND_LOCATION`, `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_LOCATION`, `RECORD_AUDIO`, `READ_/WRITE_EXTERNAL_STORAGE` **no**; sin `GeolocatorLocationService` (§4). Se anota la lista completa de permisos | |
| 0.7 | `adb devices`; `adb reverse tcp:8443 tcp:8443`; `adb reverse --list` | El S23 (SM-S918B) como `device`; `tcp:8443 tcp:8443` | |
| 0.8 | El humano confirma que la CA local de NGINX sigue en Usuario | Está | |
| 0.9 | El humano reinstala **PCAPdroid** (se desinstaló en la limpieza del 3-dic) y anota la versión de *Acerca de* | Instalado | |
| 0.10 | `adb uninstall $P`; `adb install <APK>`; repetir 0.7. **Sin `pm grant` de ubicación** (A4 necesita el primer pedido). `adb shell pm grant $P android.permission.CAMERA` (la cámara ya se probó en HU-05) | `Success`; `adb shell dumpsys package $P \| Select-String "ACCESS_(FINE\|COARSE)_LOCATION"` → `granted=false` | |
| 0.11 | Ubicación del teléfono encendida y O4 vigente: `adb shell settings get secure location_mode` | `3` (O4 del 3-dic sigue: `network` deshabilitado) | |
| 0.12 | Humano desbloquea (vía PM). `stayon usb` **solo con su OK** | Anotado | |
| 0.13 | `adb shell touch /data/local/tmp/marca-hu09` (para e.4) | Sin error | |

## 3. `integration_test` del TESTER (A4 a A7 y §4; unos 15 min)

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| IT.1 | Lo corre **DEV-A** (adenda M-10, respuesta 2): comprobaciones de pantalla y túnel, y `flutter test integration_test/...` en el S23 con el comando y las precondiciones que dejó el TESTER en `c1bc8c9`. El TESTER no toca el teléfono: lee el resultado y lo vuelca en su informe | Lo que diga el TESTER | |
| IT.2 | **Después:** `flutter test` instala su propia build. Se repite 0.10 entero (desinstalar, instalar el APK de §1, sin permiso de ubicación) para que los pasos del humano corran sobre el APK anotado (lección O-1 de HU-05) | `granted=false` de nuevo | |

## 4. Con el humano: placa (unos 40 min)

Placas sintéticas del simulador con requisitoria: `ZZ1-228`, `ZZ1-906`, `ZZ2-491`; sin requisitoria: `ZZ0-229`. Usuario `agente1`. PCAPdroid (corrida A, filtro por `$P`, volcado pcap en el teléfono) se arranca antes de P1 y se para después de P4.

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| P0 | Abrir la app e ingresar | **Ningún** diálogo de ubicación al abrir ni al ingresar (A4) | |
| P1 | `ZZ0-229` | PLA-04/PLA-06 **sin** botón (A2) | |
| P2 | `ZZ1-228`, motivo "Control vehicular" | PLA-05 con "Avisar al 105 (simulado)", con borde, no rojo (A1). Captura `PLA-05-boton` | |
| P3 | Pulsar el botón | Aparece AVI-00 (A4). Captura `AVI-00`. El humano elige **No permitir** → AVI-01 "Ubicación no disponible: la app no tiene permiso de ubicación." (A6). Sin captura (adenda M-10). Tarjeta "SIMULACIÓN" arriba, "Placa: ZZ1-228", ID `C-xxxx`, "No incluye fotos.", ninguna imagen (A8) | |
| P4 | "Cancelar" y pulsar otra vez en la **misma** consulta | Vuelve al resultado sin registrar (A9); al pulsar otra vez **no** aparece AVI-00 (A6, una vez por consulta). "Registrar aviso simulado" → AVI-02 con `C-xxxx · hh:mm` (A10). Captura `AVI-02`. "Volver al resultado" → botón desactivado "Aviso simulado registrado · hh:mm" (A3). Captura `PLA-05-desactivado` | |
| P5 | **Adentro**, nueva consulta `ZZ1-906`, pulsar | En **otra** consulta Android vuelve a preguntar (decisión interna 7 del informe; se anota si no). El humano elige **Mientras se usa la app** y "Precisa". AVI-01 con "Obteniendo ubicación…" y "Registrar" desactivado (A5; captura `AVI-01-obteniendo` solo si no hay lectura en pantalla). Resultado dentro de 10 s: con lectura (5 decimales, "± N m", hora = hora del teléfono al pulsar) **o** "Ubicación no disponible." (A7). Se anota cuál, sin valores. **"✕"** | |
| P6 | Atrás del sistema en AVI-01 (abrir otra vez y volver con Atrás) | Vuelve al resultado; nada registrado (A9) | |
| P7 | **Afuera** (ventana o balcón, cielo abierto), misma consulta `ZZ1-906`, pulsar y esperar | Lectura dentro de 10 s (si no hay *fix*, "Ubicación no disponible." y se anota la hora: con O4 no hay red de Google que ayude). Hora de la lectura = hora del teléfono al pulsar (pendiente M-8). "Registrar" → AVI-02 | |
| P8 | **GPS apagado:** `adb shell cmd location set-location-enabled false`; `adb shell settings get secure location_mode` → `0`. Nueva consulta `ZZ2-491`, pulsar | "Ubicación no disponible." (A7), nunca una ubicación anterior. Sin captura (adenda M-10). "Cancelar". Después `adb shell cmd location set-location-enabled true` → `location_mode` `3` | |
| P9 | `adb pull` del pcap de la corrida A a `flutter-capturas\red\hu09\`; lector propio (SNI, DNS, bytes, hora) | De la app, **ningún** destino fuera de la API. Ojo: la API va por `adb reverse` (loopback), que PCAPdroid probablemente **no** ve; lo que cuenta es que no aparezca ningún otro destino de la app en la ventana de P2 a P8 (fuera de `firebaselogging` con el job, ya conocido de HU-05) | |

## 5. FUSED_PROVIDER (riesgo NO VERIFICADO del ADR-0016, para el ARCH; unos 15 min)

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| F1 | PCAPdroid corrida B, filtro por `com.google.android.gms`; repetir una lectura como P7 (nueva consulta, abrir AVI-01 y cancelar) | Se anotan los hosts de `gms` en la ventana de la lectura (¿algún `*.googleapis.com` de ubicación?). Sin interpretar más: va al ARCH | |
| F2 | `adb shell dumpsys location` por el filtro de la M-37 (stdin, sin guardar), ampliado para sacar solo el **nombre del proveedor** de las solicitudes de `$P` (secciones de historial por proveedor) | Se anota si la solicitud de la app fue a `fused` o a `gps`. Ninguna coordenada en pantalla ni en el registro | |

## 6. Con el humano: rostro y revisor (unos 45 min con R2b; H5 de HU-06)

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| R1 | `agente1`, motivo "Operativo", captura en vivo de **P1** (en la galería, consentimiento firmado) | ROS-05 "Posible coincidencia — requiere revisión", **sin** botón (A2). Se anota solo el `V-xxxx`. Hasta 3 intentos (regla de H1 de HU-05); si ninguno da ROS-05, R2 a R4 quedan `NO HECHO` | |
| R2 | `revisor1` abre esa tarjeta y decide **Confirmar coincidencia** con motivo | REV-02 y REV-04 **sin** botón (A2). Sin capturas de REV-02 | |

### R2b · A13 con la API real (adenda 2 M-10; unos 15 min; **antes de R3**, porque el foco del paso 5 necesita el botón y el aviso todavía sin registrar)

Como `agente1`, con TalkBack **encendido** (lo enciende el humano). El LEAD cambia el modo de `requisitorias-personas` con `PUT /control/modos` desde la red interna y dice en voz alta cada cambio; DEV-A anota la hora. Las capturas de esta sección no tienen coordenadas ni rostros (VER-02 muestra solo `V-xxxx` y la revisión).

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| A13.0 | Control previo, hecho por el LEAD en el turno de compose (no en la sesión): con la fuente en `error_500`, el detalle da 200 y `aviso-105` de rostro 503 o 502 | Anotado por el LEAD. Si falló, se arbitró antes del lunes y R2b sigue lo que decida | |
| A13.1 | **LEAD:** fuente en `error_500` | Confirmado por el LEAD | |
| A13.2 | Abrir VER-02 de `V-xxxx` desde "Mis verificaciones" | VER-02 con la revisión confirmada y, **en lugar del botón**, el bloque gris "No se pudo preparar el aviso simulado al 105; intente nuevamente" con "Reintentar". TalkBack **no** lo anuncia solo (sin `liveRegion` en la carga inicial); orden de lectura título → resultado → datos → bloque. "Reintentar" se anuncia como "Reintentar, aviso al 105 (simulado)". Captura `VER-02-A13-bloque` | |
| A13.3 | "Reintentar" con la fuente **todavía en error** | Mientras pide: el bloque se queda, "Comprobando…" se anuncia y "Reintentar" está desactivado. Al fallar otra vez: el bloque vuelve y **esta vez** TalkBack lo anuncia (`liveRegion`). Nunca AVI-01 | |
| A13.3b | **Propuesta de DEV-A, a aceptar por el LEAD (para medir los ~40 dp):** con `error_500` "Comprobando…" dura milisegundos y no se puede capturar. El LEAD pone la fuente en `latencia` (5000 ms, por encima de `FUENTE_TIMEOUT_S` = 3; la API responde 503 en unos 6 a 7 s tras su reintento, CONTRATO-HU-03). "Reintentar" y, durante "Comprobando…", `adb exec-out screencap -p > VER-02-A13-comprobando.png` | Captura con "Comprobando…" visible. **Medición:** se compara con `VER-02-A13-bloque` la posición vertical de lo que está debajo del bloque (en el S23, 1 dp = 2,625 px; 40 dp ≈ 105 px) y se anota el desplazamiento en dp. Al terminar, la API da 503 y el bloque vuelve anunciado, como en A13.3. Si el LEAD no acepta `latencia`, se mide con `adb shell screenrecord --time-limit 10` en A13.3 (archivo bajado por `adb pull` y borrado del teléfono) o queda `NO HECHO` | |
| A13.4 | **LEAD:** fuente en `normal` | Confirmado por el LEAD | |
| A13.5 | "Reintentar" | Aparece "Avisar al 105 (simulado)" en lugar del bloque y **el foco de TalkBack pasa a ese botón**. Captura `VER-02-A13-reintento-bien`. El aviso **no** se registra aquí: se sigue en R3 | |
| A13.6 | Si en A13.2 no aparece el bloque (la vista previa respondió bien) o el LEAD no pudo cambiar la fuente | A13 en el teléfono queda `NO VERIFICADO`; vale `flutter_test` (adenda 2). Se avisa al LEAD y se sigue en R3 | |
| R3 | `agente1` abre VER-02 de `V-xxxx` y pulsa el botón | VER-02 con el botón (A1). AVI-01 de rostro: por cada candidato "Código de requisitoria: …" y "Persona: …", la línea "Posible coincidencia — requiere revisión", `V-xxxx`, "No incluye fotos.", ninguna imagen (A8). Registrar → AVI-02 | |
| R4 | Salir de VER-02 y volver a abrirla | Botón desactivado con la hora (A3, al volver a abrir) | |
| R5 | `supervisor1`: BIT-01 y BIT-02 del evento | `AVISO_105_SIMULADO` con `C-xxxx` / `V-xxxx` (v1.3), sin coordenadas. Capturas `BIT-01`, `BIT-02` | |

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

**Abierto para el LEAD:** A13.3b, usar `latencia` (5000 ms) para que "Comprobando…" dure lo suficiente para medir los ~40 dp. Si se acepta, conviene sumarlo al control previo A13.0 (con `latencia`, `aviso-105` de rostro da 503 en ≤ 7 s).
