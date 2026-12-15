# Traspaso DEV-A → Codex (10-dic-2026)

Decisión del humano, vía LEAD: desde ahora el rol DEV-A (app Flutter, `apps/movil/` y las demás rutas de DEV en `AGENTS.md`) lo asume Codex. Este archivo es todo lo que hace falta para seguir; no hay que leer la memoria de Claude. **Sin secretos:** ninguna clave, ningún token ni código de sanidad aquí; las claves salen del entorno del DEV (`$env:CLAVE_USUARIOS_PRUEBA`) y nunca se escriben en archivos ni en el registro.

## 1. Qué está a medias

**Nada.** Todo lo entregado está commiteado y aceptado por el LEAD. **No hay nada que hacer de HU-09 hasta el aviso del LEAD el sábado 12-dic** (adenda 6 M-11). El APK de la sesión **no está compilado**: se compila solo con ese aviso.

## 2. Ramas y worktrees

| Worktree | Rama | Uso de DEV-A |
|---|---|---|
| `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09java` | `hu-09-java` (local, **sin push**) | **El actual.** HU-09 con la API en Java (CONTRATO-HU-09 v1.4 §8.1). Compartido con el TESTER y DEV-B: **commit siempre con pathspec** (`git add -- <archivo>` y `git commit -m "[DEV] …" -- <archivo>`), nunca `git add` de una carpeta. Los cambios en `services/api-java/` son de DEV-B: no se tocan |
| `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09` | `hu-09` (7e939c1) | Rama origen de la app de HU-09 (v1.3). Sin trabajo pendiente |
| `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu05` | `hu-05` | HU-05/06. Su compose está **DETENIDO** (`stop`, no `down`): no se levanta sin aviso. Nunca dos compose a la vez (el proyecto se llama `movil-buscador` en todos los worktrees) |
| `Movil_Buscador-java` (`api-java`) | — | De DEV-B. **DEV-A no toca `services/api-java/`** |

Reglas: sin push, sin merge (los decide el humano). Commits con prefijo `[DEV]`, **sin** línea `Co-Authored-By`.

## 3. Últimos commits de DEV-A y estado

Todos en `hu-09-java`, aceptados por el LEAD:

| Commit | Qué |
|---|---|
| `872b010` | M-10: `PLA-05-cargando.png` regenerada (indicador visible), `flutter analyze` y `flutter test` 241/241, primer guion del S23, `informes/DEV-HU-09.md` §7 |
| `d0ab9aa` | Adenda 2 M-10: A13 en VER-02 con la fuente `requisitorias-personas` en error (R2b) |
| `9904ad3` | Adenda 3 M-10: observaciones 1-5 del TESTER al guion |
| `d247a37` | Adenda 4 M-10: A13.3b con `latencia` da 503 en ~3 s |
| `900e1a1` | M-11: sesión **sin personas**; R1 por `integration_test` |
| `3fc909b` | M-11: nombre exacto del caso para `--plain-name` y plan B de R1.4 |
| `e95b6d9` | Adenda 4 M-11: `--no-uninstall` en IT.1a a IT.1d |

**Guion final de la sesión:** `informes/DEV-HU-09-SESION-S23.md` = `900e1a1` + `3fc909b` + `e95b6d9` (adenda 5 M-11). Código de la app (`apps/movil/lib`, `pubspec.*`, `android/`): sin cambios desde `15d715f` (HU-09 v1.2/v1.3). Informe de la HU: `informes/DEV-HU-09.md`.

## 4. NO VERIFICADO abierto

- **HU-09 en el teléfono (para la sesión del sábado):** TalkBack en A13 y A15; foco del ⓘ y la flecha ← (HU-05 H6.1); AVI-00; hora real de la lectura; "Comprobando…" que empuja el botón ~40 dp; permisos y manifiesto final del APK (`apkanalyzer`; el *merge* puede meter `FOREGROUND_SERVICE` o `GeolocatorLocationService` aunque el manifiesto los quita con `tools:node="remove"`); red con PCAPdroid; `pm set-permission-flags` en el S23.
- **FUSED_PROVIDER (para el ARCH, brecha 10):** con `forceLocationManager: true`, `geolocator_android` 5.2.1 en Android 12+ usa `FUSED_PROVIDER` si está habilitado, que en el S23 es de Google Play services (`com.google.android.gms`, medido el 3-dic, `informes/DEV-HU-09.md` §6). No está medido si eso manda datos a Google: va en F1/F2 del guion.
- **De HU-05 (rama `hu-05`, sin encargo):** VER-01 de la M-42 verificado por base y código, no en pantalla; riesgo "el cierre por 401 puede pisar un login nuevo" (fix propuesto, no aplicado). Pendiente sin urgencia: O4 (precisión de Google y búsqueda Wi-Fi/BT apagadas) en `docs/despliegue/MANUAL-DESPLIEGUE.md`, en la rama que indique el LEAD.

## 5. Rutas fuera del repositorio (no se copia nada de ahí)

| Ruta | Qué |
|---|---|
| `C:\Programas_Portables\flutter_3.50.1\flutter\bin` | Flutter 3.50.1 (**no está en el PATH**: agregarlo en cada consola) |
| `C:\Android\platform-tools\adb.exe` | `adb` |
| `C:\Android\cmdline-tools\latest\bin\apkanalyzer.bat`, `C:\Android\build-tools\36.0.0` | `apkanalyzer`, `aapt2` |
| `C:\Willy\Trabajo\MININTER\Movil_Buscador_apk\HU-09\` | Destino del APK de la sesión + `SHA256SUMS.txt` (todavía no existe) |
| `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU09\` | Registro de la sesión (`resultados-sesion.md`) y `pantallas\` (a crear el sábado) |
| `C:\Willy\Trabajo\MININTER\flutter-capturas\hu09\` | 17 capturas de `flutter_test` para el UX |
| `C:\Willy\Trabajo\MININTER\flutter-capturas\red\hu09\` | pcap de PCAPdroid (solo por `adb pull`; se borra en la limpieza e.3) |
| `C:\Willy\Trabajo\MININTER\pruebas-rostros\dispositivo\` | Imágenes **sintéticas SFHQ** del TESTER (`r2_candidato.jpg`, `r2_sin_coincidencia.jpg`, `r2_no_concluyente.jpg`) para R1 |
| Carpeta temporal de la sesión de Claude | Arnés de capturas de `flutter_test` (paquete con `path:` a `apps/movil`, fuentes Roboto de `flutter\bin\cache\artifacts\material_fonts`). Puede haberse borrado; no hace falta para la sesión |

## 6. Entorno y comandos clave

PowerShell 5.1, desde la raíz del worktree `-hu09java`.

- **Flutter:** `$env:Path = "C:\Programas_Portables\flutter_3.50.1\flutter\bin;$env:Path"`; en `apps/movil`: `flutter analyze`, `flutter test`.
- **Compose (lo abre y cierra el LEAD, que también pone y quita `infra/.env`):** `$C` = `docker compose -f infra/docker-compose.yml -f infra/docker-compose.fotos.yml -f services/api-java/docker-compose.java.yml --env-file infra/.env`. API por NGINX en `https://localhost:8443` (`/v1/salud` → 200). Docker Desktop puede estar cerrado: abrirlo a mano.
- **APK (solo con el aviso del LEAD):** en `apps/movil`, `flutter build apk --debug --dart-define=API_URL=https://localhost:8443`; copiar `build\app\outputs\flutter-apk\app-debug.apk` a `Movil_Buscador_apk\HU-09\movil-buscador-debug.apk`; `Get-FileHash -Algorithm SHA256` a `SHA256SUMS.txt`; avisar `ESTADO DEV: APK HU-09 <sha256 corto>`.
- **`integration_test`:** `flutter test integration_test/<archivo> -d <serie> --no-uninstall --dart-define=API_URL=https://localhost:8443 --dart-define=CLAVE_PRUEBAS=$env:CLAVE_USUARIOS_PRUEBA` (+ `--dart-define=CARPETA_ROSTROS=/data/user/0/pe.prototipo.movilbuscador/files/rostros-prueba` en R1.2). **Nunca `-v`** (imprime los `--dart-define`, y con ellos la clave). **Siempre `--no-uninstall`** salvo IT.2.
- **Teléfono:** S23 (SM-S918B) = depuración; **nada en el S26 Ultra**. `adb reverse tcp:8443 tcp:8443`. Antes de cada corrida: `dumpsys power` → `mWakefulness=Awake`, `dumpsys window` → `isKeyguardShowing=false`, `adb reverse --list` con el túnel (se cae si el USB se reenumera). El humano desbloquea vía PM; `stayon usb` solo con su OK.
- **Claves en el teléfono:** las escribe el humano. No escribir claves por `adb` ni volcar pantallas de login (incidente del 3-dic).
- **Coordenadas:** ninguna captura, `uiautomator dump`, log ni archivo con coordenadas reales; AVI-01 solo se captura en "Obteniendo ubicación…". `dumpsys location` solo filtrado, por stdin y sin guardar.
- **Capturas y pcap:** solo por `adb` a la PC, nunca por correo ni nube.
- **Avisos al LEAD:** `herdr agent prompt w9:p2 "ESTADO DEV: …"` (PM en `w9:p1`).

## 7. La sesión del S23 del sábado 12-dic (domingo 13 de reserva; hora la da el PM)

Encargo: `docs/contratos/ENCARGO-HU-09.md`, M-10 y M-11 con sus adendas (la 5 y la 6 de la M-11 cierran el guion y fijan la fecha). Guion: `informes/DEV-HU-09-SESION-S23.md`. Sesión **sin personas reales**, ~2 h 15 min con el humano y el PM; DEV-A corre los `adb` y el `integration_test`; el TESTER solo lee resultados.

Antes (unos 45 min, con el aviso del LEAD): el LEAD abre el compose desde `-hu09java`; DEV-A compila el APK (§6) y avisa el SHA; `adb devices` con el S23.

Lo de DEV-A, en el orden del guion:
1. **§2 Preparación (0.1-0.13):** comprobaciones del compose y del motor (20 personas, `demo-nocal-2026-11-26`); `apkanalyzer` del APK (0.6: solo FINE/COARSE sí y BACKGROUND no pueden ser ROJO); reinstalar el APK sin permiso de ubicación y con `pm grant CAMERA`; el humano reinstala PCAPdroid.
2. **§3 con el humano:** IT.1a (junto a la ventana; el humano acepta AVI-00), IT.1b (adentro), IT.1c (GPS apagado y vuelto a encender), IT.1d (sin permiso; `set-permission-flags` NO VERIFICADO); después **R1.0-R1.4**: `pm grant CAMERA`, carpeta `files/rostros-prueba` con `r2_candidato.jpg` y `r2_sin_coincidencia.jpg` (opción c: `/data/local/tmp` + `run-as cp`), y solo el caso `"R2 · tres resultados con el recorte y el motor reales"` de `integration_test/hu05_rostro_test.dart` con `--no-uninstall`; anotar la hora y el `V-xxxx` de la consulta con candidato. Si falla, plan B del TESTER (consulta creada desde la PC). Luego **IT.2**: desinstalar e instalar el APK normal (borra la carpeta).
3. **§4 placa (P0-P9)** con `ZZ0-229`, `ZZ1-228`, `ZZ1-906`, `ZZ2-491`; anotar los `C-xxxx` de P4 y P7; PCAPdroid corrida A.
4. **§5 FUSED_PROVIDER (F1, F2).**
5. **§6 rostro:** R2 (`revisor1` elige la tarjeta por `V-xxxx`/hora, no la primera), **R2b A13** (el LEAD pone la fuente en `error_500`, en `latencia` 5000 ms para medir "Comprobando…" ~3 s y luego en `normal`), R3, R4, R5 (BIT-01/BIT-02 por los ID de la sesión). R2-R4 en la misma sesión (la revisión vence a las 24 h).
6. **§7 UX** (TalkBack, símbolos) y **§8 limpieza** (siempre, aunque algo salga ROJO).

Un ROJO se anota y se avisa al LEAD en el momento; no se arregla en la sesión. Registro y capturas fuera del repo (§5). Al final: resultados en `informes/DEV-HU-09.md` y `ESTADO DEV` al LEAD.

## ESTADO 10-dic (cierre)

- **Desde el traspaso.** Cargué el rol DEV-A con `init-agent` y releí `AGENTS.md`, el playbook DEV, el traspaso, las adendas de la M-11 y el guion del S23. En el sandbox con red local ejecuté, en orden, `adb version` (OK, 37.0.3), `adb start-server` (OK), `adb devices` (OK, lista vacía), `flutter --version` (OK, SDK 3.50.1) y `flutter analyze` en `apps/movil` (OK, `No issues found!`). Ningún comando pidió aprobación. Envié `LISTO DEV-A` al LEAD en `w9:p2`.
- **Últimos commits DEV-A anteriores a este cierre.** `54f0ba9` dejó el traspaso inicial. El guion final aceptado reúne `900e1a1` (R1 con rostros sintéticos por `integration_test`), `3fc909b` (nombre exacto del caso y plan B) y `e95b6d9` (`--no-uninstall` en IT.1a a IT.1d).
- **Pendientes.** Nada a medias. La comprobación de hoy se hizo sin teléfono ni compilación. Queda pendiente la verificación en el S23. El APK debug se compila cuando el LEAD dé el aviso de la sesión.
- **Sábado 12-dic, hora por confirmar por el PM.** Al aviso del LEAD, compilar el APK debug, comunicar su SHA-256, verificar el S23 con `adb devices` y hacer la preparación del guion §2. Con el humano y el PM, ejecutar IT.1, R1 con rostros sintéticos e IT.2, y seguir los pasos de placa, ubicación, revisión y UX. El LEAD maneja el turno de Compose y los cambios del simulador para A13. Registrar los resultados según el guion, hacer la limpieza del §8 y ejecutar `flutter clean` en `apps/movil` según la adenda 7. Volcar el resultado en `informes/DEV-HU-09.md` y avisar al LEAD.

## Estado vigente al 15-dic-2026

DEV-A en `hu-09-java`. Nada a medias y sin encargo activo. HU-09 quedó **verde con NO VERIFICADO** en `e67daf0`. La suite cerró con 806 verdes, 0 rojos y 34 omitidas. [Veredicto de HU-09](VEREDICTO-HU-09.md).

Commits de DEV-A del 15-dic:

- `b4c872f` y `0a2902f` — Guion M-12, resultados y limpieza de la sesión S23.
- `6b9bd6f` — M-14, retiro de «PA 24» de Filtros.
- `1631583`, `eb05b15` y `bf943f6` — M-15, guía de probadores, preparación O4 en el manual y retoque de la guía.
- `44e1b54` y `2060596` — M-16 y M-17, textos de resultados y motivos en la bitácora.

El siguiente encargo será el corte de la API Java. DEV-A empieza **solo con el aviso del LEAD**. [CONTRATO-API-JAVA v1.12 §7.1](../docs/contratos/CONTRATO-API-JAVA.md) y [ENCARGO-API-JAVA M-18, paso 2](../docs/contratos/ENCARGO-API-JAVA.md).
