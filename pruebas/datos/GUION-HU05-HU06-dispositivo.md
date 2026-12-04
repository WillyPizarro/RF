# Guion de la sesión del teléfono — bloque HU-05 + HU-06 (rostro y revisión)

**Contrato:** `docs/contratos/CONTRATO-HU-05.md` **v1.8** (§5 "Minimización", §6 y §9; R5 con la explicación de ML Kit a pedido, v1.7; R6 con `user-fixed`, v1.8), con CONTRATO-HU-04 **v9** (botón ⓘ de OCR-01) y CONTRATO-HU-07 v6 (`score` null en `GET /v1/bitacora`) y v7 (etiquetas del bloque). HU-06: CONTRATO-HU-06 **v1.2** (R7, R7b, R8 ampliado y H5). **Encargo:** `docs/contratos/ENCARGO-HU-05.md`, punto 5 del TESTER. **Red:** el criterio de la M-6 de DESPLIEGUE-01 para el nivel 2 y la regla de su punto 7 (el pcap sale **solo** por `adb pull`).
**Quién:** los `adb`, `flutter test` y los programas de la PC los corre el **DEV**. El DEV avisa al **LEAD** antes de cada paso del humano, el LEAD se lo pasa al **PM** y el DEV espera el "hecho". El **humano** opera el teléfono. El **TESTER no usa `adb`**: escribe este guion, prepara las fotos de prueba y pasa los resultados a `informes/TESTER-HU-05.md`.
**Cuándo:** lo automatizado (§9.1, sin el humano) ya se corrió en la **sesión corta** por adb (M-5, M-7, M-8 y M-23). Lo del humano (§9.2, H1 a H10) va en la **sesión del bloque, el viernes 4-dic**, en el **S23** (ver la sección siguiente).

## Sesión del bloque · viernes 4-dic (M-25, M-28, M-33, M-34, M-35, M-36, M-38 y M-39)

**Equipo:** solo el **S23** (el de depuración). El **S26 Ultra no se usa** en esta sesión ni recibe nada de depuración (regla de equipos, M-29). **Personas:** el humano opera el teléfono; (**M-39**) **P1** presente desde H1 hasta H9.3 (llega ~T+0:35, cuando 0.x y H10.0 están en verde, y se va al terminar H9.3, ~T+1:50, o ~T+2:10 si se corre el nivel 2 de H8: unos 75 min, o 95); **P2** solo en H10 (llega en H7.1, ~T+0:50, y se va al terminar H10, ~T+1:15: unos 25 min). Las dos avisadas (M-34); la hora real la da el aviso del PM. El DEV corre los `adb` y avisa al LEAD antes de cada paso del humano; el LEAD/PM dirige. **Duración:** la de la tabla "Orden propuesto": hasta H9.3, ~T+1:50 (~T+2:10 con nivel 2), y después, sin P1 ni P2, H9.4 a M-37. Si H1 necesita los 3 intentos, todo corre unos 10 min.

**Requisitos que ya están (M-34, punto 1, y adenda 2):**
- CA de NGINX en el S23, en "Usuario", huella `14:74:99:F3…98:D2`: verificada por el humano el 2-dic (por adb no se puede leer; el primer login de la sesión la confirma de hecho).
- PCAPdroid instalado en el S23 (`com.emanuelef.remote_capture`, confirmado por adb el 2-dic).
- P1 y P2 avisadas. El VPS **no** hace falta: el bloque va contra el compose local de `-hu05` (K3 sigue esperando el VPS).

**Línea base del motor (la deja el DEV el jueves 3-dic; se mira otra vez en 0.3):** `GET motor/salud` con `estado: listo`, **20 personas**, `version_galeria` `g-99503df178596f0b`, `version_umbral` `demo-nocal-2026-11-26`; `docker inspect` del `motor` con `MOTOR_UMBRAL_ALTO` 0.363, `MOTOR_UMBRAL_BAJO` 0.28 y `MOTOR_UMBRAL_VERSION` `demo-nocal-2026-11-26`. El motor de `75948c6` ya arranca con esos valores aunque falten en el `.env` (M-34 punto 3; `services/motor/tests` 13/13 en verde, 2-dic). **Umbrales: opción A del humano (M-33), NO CALIBRADOS; en la sesión no se cambian.**

**APK:** el de depuración `07ca9f28…` (M-25), o uno nuevo si el DEV cambió código de la app; su SHA-256 va en 0.4. **Con un APK nuevo**, antes de H1 van H0 y, si el LEAD lo pide, las R de §9.1 que él diga; con `07ca9f28…`, §9.1 no se repite.

**Orden propuesto (M-39**, T = inicio de 0.1; los tiempos son estimados y la hora real la da el aviso del PM). **Dependencias:** H7.1 va después de H1 y H2 y **antes del primer `run -f`** (H8.1), porque forzar el job vacía la cola. H10 se acota con las horas de H10.1, H10.3a y H10.6, así que el orden con H8 y H9 no lo afecta. H9 reinstala y va después de H10 (H10.6 cierra antes de la captura de H9.3). H3 reinstala y va al final. H5 solo necesita el candidato de H1, que vive 24 h; no necesita a P1 ni a P2.

| # | Paso | Presentes | Tiempo estimado |
|---|---|---|---|
| 1 | 0.1 a 0.11 y H10.0 (lo que haga falta el viernes; el resto lo dejó el DEV el jueves). 0.10 antes de cada paso por adb. **M-38 O-1:** 0.6b reinstala el APK de 0.4, así H1 a H10 corren sobre él y no sobre la build de `flutter test` | Nadie | T+0:00 a T+0:35 |
| 2 | H1 con **P1**. Al salir ROS-05 se anota el ID "V-xxxx" de la consulta (VER-01), para encontrar la tarjeta en H5 | P1 | T+0:35 a T+0:45 |
| 3 | H2 con P1 | P1 | T+0:45 a T+0:50 |
| 4 | H7.1 (solo la copia de la cola; H7.2 a H7.4 van después en la PC) | P1 espera; **P2 llega** | T+0:50 a T+0:55 |
| 5 | H10 completo con H10.1, H10.2, H10.3a, H10.3 y H10.6 (H10.4, H10.5 y H10.7 van después, sin ellas) | P1 y P2. **P2 se va** al terminar | T+0:55 a T+1:15 |
| 6 | H8.1 a H8.4 (la captura de cada corrida es de P1) | P1 | T+1:15 a T+1:40 |
| 6b | H8.5, **solo si H8.4 dice que se corre el nivel 2**: P1 hace la captura que genera los eventos | P1 | T+1:40 a T+2:00 |
| 7 | H9.1 a H9.3 (la captura de H9.3 es de P1; al final: reinstala en modo avión). **P1 se va** al terminar H9.3 | P1 | T+1:40 a T+1:50 (o T+2:00 a T+2:10 con nivel 2) |
| 8 | H9.4 y H9.5 | Nadie | |
| 9 | H5 con la tarjeta "V-xxxx" anotada en H1 (en REV-01 puede haber otras tarjetas, las de H8, H9.3 y H10; **solo se decide la de H1**, H10.5 sigue igual) | Nadie (revisor1 y agente1) | |
| 10 | H7.2 a H7.4, H10.4, H10.5 y H10.7 | Nadie | |
| 11 | H6 y H6.1 a H6.3 (con B1 a B6; cámara contra una pared) | Nadie | |
| 12 | H3 y H4 (H3 desinstala o borra los datos) | Nadie | |
| 13 | (e) Limpieza. Siempre, aunque algo salga `ROJO` | Nadie | |
| 14 | M-37 (DEV-A, fuera del bloque): `dumpsys location` filtrado antes y después de O4; se omite si la sesión se alarga. **M-38 O-6.** No se desconecta el S23 hasta terminar la M-37 | Nadie | |

## Sesión adelantada 3-dic (M-40)

La sesión del bloque **se hizo el jueves 3-dic** (decisión del humano vía PM), no el viernes 4-dic, y con otro orden: primero las personas. Cada paso se ejecutó como está escrito en este guion (`ea39e0c`); cambió el orden, quién estuvo presente y se sumó la lista C. La tabla "Orden propuesto" de arriba **no se usó**. Resultados: `informes/TESTER-HU-05.md`, sección "Sesión del bloque en el S23". Cierre y arbitrajes: M-41 del encargo.

**Orden que se usó:**

| Bloque | Pasos, en orden | Presentes |
|---|---|---|
| A. Preparación mínima | 0.1 a 0.5; H10.0; 0.6, 0.8 y 0.9 (pedidos al humano); 0.6b = **H9.1** (con el `pm grant` de 0.7); 0.10; 0.11; **H9.2** (sin red antes de abrir la app). Nadie abre la app hasta H9.2 | Nadie |
| B. Con las personas, en modo avión (la API va por `adb reverse`) | **H9.3 + H1** en la misma captura (primer uso de ROS-02 sin red; se anota el V-xxxx) → **H2** (perfil, contraluz y, como dato, P1 y P2 juntas en el encuadre) → H10.1 → **H10.2** (P1, 5 de frente) → H10.3a → **H10.3** (P2) → H10.6 → **lista C** de P2 → corte → **lista C** de P1 → corte. Las horas de cada corte las toma el DEV de la cabecera `Date`. Ninguna captura de pantalla | P1 y P2 juntas; se van al terminar la lista C |
| B7 | **H5** con la tarjeta V-xxxx de H1; solo esa | Nadie |
| D. Sin personas | **H9.4** todavía en modo avión (su primera copia de la cola es **H7.1**, antes del primer `run -f`) → **H9.5** → H7.2 a H7.4, H10.4, H10.5, H10.7 y la tabla C → **H8.1 a H8.4** (H8.5 si H8.4 lo pide) → **H6 y H6.1 a H6.3** → el `find` de R8.b (solo lectura, antes de H3) → **H3 y H4** → **(e)** → M-37 | Nadie |

**Cambios respecto de los pasos escritos:**
- **H9 va primero:** la instalación limpia de 0.6b sirve de H9.1, y la primera captura de P1 vale a la vez por H9.3 y por H1. P1 no vuelve para H9.
- **H8 sin persona:** la captura que genera los eventos se hace apuntando la cámara a un rostro **sintético** de SFHQ a pantalla completa en el monitor de la PC (`dispositivo\r2_candidato.jpg`). En H8 esa captura no tiene "Esperado": vale cualquiera de ROS-03 a ROS-07; ROS-08, no.
- **Adenda M-40:** si la primera captura da ROS-03 "No se detectó un rostro" con el rostro de frente y buena luz en los 3 intentos, H9 queda `ROJO`, el humano sale del modo avión, se anota la hora y el bloque B sigue con red desde H1; H9.4 pasa a `NO HECHO`. El 3-dic no hizo falta.

**Lista C: capturas por la aplicación para el informe biométrico §3.4** (`docs/arch/evaluaciones/B1-B3-informe-biometrico.md`, rama `arch-viabilidad`). Una captura por condición y por persona, en este orden, cada una como consulta nueva con el motivo "Operativo". Si la persona no tiene el accesorio, se salta y se anota `NO HECHO`:

1. Poca luz (se apaga la luz principal).
2. Con lentes de medida.
3. Con lentes de sol.
4. Con gorra.
5. Con capucha.
6. Girado unos 15°.
7. Girado unos 30°.
8. Mirando hacia abajo.
9. Lejos: el límite que la app todavía acepta.

La condición base (interior, de frente, sin accesorios) son las capturas de H10. La lista C es **dato del flujo, NO CALIBRADO, con n = 2 personas**: no tiene "Esperado", no dice nada de los umbrales y vale la regla de la M-33 igual que en H10.7. Los candidatos que salgan quedan pendientes y vencen solos (como H10.5).

**Para la próxima vez (lo que faltó el 3-dic):** el humano anota en papel, **por cada captura**, la condición, la persona y la pantalla, y el motivo si es ROS-03. Sin eso, las filas de la bitácora no se pueden asignar a una condición, y los rechazos locales de ML Kit, que no dejan fila, quedan sin conteo. Las dos personas no se alternan dentro de una misma ventana de cortes.

## Reglas durante la sesión

- **Registro:** copia de este guion **fuera del repositorio**, en `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU05-HU06\resultados-sesion.md` (el DEV ya tiene ahí la "Preparación del bloque"; la sesión va en una sección nueva, "Sesión del bloque, viernes 4-dic"). En la columna "Resultado": `OK`, `ROJO: <qué se vio>` o `NO HECHO: <por qué>`. Un `ROJO` se avisa al LEAD en el momento y no se arregla en la sesión.
- **Rostros:** para §9.1, solo los sintéticos de **SFHQ** (decisión del humano, v1.3), preparados por el TESTER en `PRUEBAS_ROSTROS_DIR` (`C:\Willy\Trabajo\MININTER\pruebas-rostros\`), fuera del repositorio. En §9.2, solo integrantes del equipo **que firmaron el consentimiento** (ADR-0008). Ninguna foto de rostro entra al repositorio, a un chat ni al correo.
- **Capturas de pantalla (H6):** nunca con un rostro en la imagen. ROS-02 se fotografía con la cámara apuntando a una pared, sin personas. ROS-03 a ROS-08 no muestran la foto.
- **Capturas de red:** solo en `C:\Willy\Trabajo\MININTER\flutter-capturas\red\`. El pcap se saca del teléfono **solo con `adb pull`**, nunca con "compartir" ni por correo (M-6 p.7). Al registro y al informe van solo dominios, categorías, conteos y horas, **nunca valores** (ni el identificador de instalación, ni la huella del build, ni el UID, ni ids de job).
- **Claves:** la de los usuarios (`CLAVE_USUARIOS_PRUEBA`) la toma el DEV de su entorno para `--dart-define`; no se escribe en ningún archivo ni en el registro.
- **Compose:** uno solo arriba, desde `-hu05` (con NGINX y `motor`). Nunca dos carpetas a la vez.
- **Comandos:** PowerShell 5.1 desde la raíz de `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu05`; `adb` en `C:\Android\platform-tools`. `$C` = `docker compose -f infra/docker-compose.yml -f infra/docker-compose.fotos.yml --env-file infra/.env`.
- **Carpeta de la cámara de prueba en el S23 (M-10, opción c):** `$D` = `/data/user/0/pe.prototipo.movilbuscador/files/rostros-prueba`, interna de la app, con los archivos del uid de la app. Las fotos pasan por `/data/local/tmp/rostros-prueba/` y se copian con `run-as … cp` (F.1). La carpeta externa `Android/data/…/files/rostros-prueba` queda **descartada**: la app no la puede leer (M-10). **Regla de la M-10:** que la app lea un archivo se comprueba **solo con la app** (la propia prueba), nunca con `run-as` ni con `adb shell`.
- **Persona ausente de la galería (M-33 punto 1, opción A del humano: umbrales 0,363 y 0,28 sin cambios y NO CALIBRADOS):** si una persona que **no está** en la galería da "No concluyente — verifique por otros medios", es **comportamiento prudente** y **no una falla**: se anota `OK` y nunca `ROJO`. Se anota `REVISAR UMBRALES` (no es un `ROJO` de la app) y se avisa al LEAD en el momento si un genuino de P1 o P2 (H10) da "Sin coincidencia" o "No concluyente" (por debajo de 0,363), o si aparece un candidato que no es la persona capturada: con eso el humano vuelve a revisar los umbrales (M-33).
- **Filas de bitácora y de consulta que no son de la sesión (M-31 adenda 4 y M-33 adenda):** las de la prueba de carga quedan en la base y **no se borran**. En H10 no se cuentan: humo de B2, **2026-12-02 de 03:46:17 a 03:46:50 UTC** (`agente1` y `agente2`, 28 consultas y 6 `LOGIN_OK`, más 2 `LOGIN_OK` de `revisor1` justo antes y después); corrida medida, **2026-12-02 de 04:08:23 a 04:14:28 UTC** (`agente1` y `agente2`, 908 consultas y 192 `LOGIN_OK`, más 2 de `revisor1`). Detalle en `informes/TESTER-CARGA.md`. Como H10 se acota entre H10.1 y H10.6, quedan fuera también las consultas de `agente1` de H1, H2, H8 y H9 del mismo día.
- **Pantalla (M-12):** las pruebas no corren con el teléfono bloqueado o en reposo (la actividad queda detrás del bloqueo y `flutter test` las da por "did not complete"). Ver 0.8 a 0.10 y e.8.

## 0. Preparación (PC)

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| 0.1 | `$C ps` | `db`, `auth`, `simuladores`, `motor`, `api` y `proxy` arriba, **desde `-hu05`**; `motor` *healthy* | |
| 0.2 | `curl.exe -k -s https://localhost:8443/v1/salud` | `200` | |
| 0.3 | Galería de la demo (M-30): 18 SFHQ (`SIM-P-0001` a `0018`) y P1/P2 (`SIM-P-0019` y `SIM-P-0020`) en `SIM_FOTOS_ORIGEN`. `motor/salud` (**M-38 O-8**, el mismo comando de la M-30/M-34): `$C exec -T motor python -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8002/salud').read().decode())"`; y `docker inspect` del `motor` con **solo** las tres `MOTOR_UMBRAL_*` | `estado: listo`, `personas` **20**, `version_galeria` `g-99503df178596f0b`, `version_umbral` `demo-nocal-2026-11-26`, `version_opencv` `5.1.0.95`; inspect 0.363 / 0.28 / `demo-nocal-2026-11-26`. Si algo difiere de la línea base: **no se empieza** y se avisa al LEAD | |
| 0.4 | APK de depuración de `hu-05` (lo arma el DEV; fuera del repositorio). Anotar su SHA-256 con `Get-FileHash` | `07ca9f28…` (M-25) o el nuevo que avise el DEV; anotado | |
| 0.5 | `adb devices`; `adb reverse tcp:8443 tcp:8443`; `adb reverse --list` | El S23 como `device`; `tcp:8443 tcp:8443` | |
| 0.6 | La CA local de NGINX sigue en Usuario (quedó de DESPLIEGUE-01, huella `14:74:99:F3…98:D2`). Lo confirma el humano | Está | |
| 0.6b | (**M-38 O-1**) `adb uninstall pe.prototipo.movilbuscador`; `adb install <APK de 0.4>`. Después, se repite 0.10 (la reinstalación puede tirar el `adb reverse`) | `Success`; H1 a H10 corren sobre el APK anotado en 0.4 (M-25), no sobre la build de `flutter test`; 0.10 en verde | |
| 0.7 | `adb shell pm grant pe.prototipo.movilbuscador android.permission.CAMERA` (**después** de 0.6b) | Sin error | |
| 0.8 | (M-12) El **humano** desbloquea el S23, pedido **vía PM** | Desbloqueado | |
| 0.9 | (M-12) **Solo con el OK del humano:** `adb shell svc power stayon usb`, para que la pantalla no se apague con el USB conectado. Sin el OK, no se usa `stayon`, y el DEV pide desbloquear de nuevo (vía LEAD → PM) cada vez que haga falta | Anotado el OK (o su falta) | |
| 0.10 | (M-12, M-17) **Antes de cada corrida de `flutter test`** (F.3, R1 a R8, R.L, R4, R6, R7, R7b): `adb shell dumpsys power \| Select-String mWakefulness` y `adb shell dumpsys window \| Select-String isKeyguardShowing` y (**M-17**) `adb reverse --list` | `mWakefulness=Awake` **y** `isKeyguardShowing=false`. Si no, **no se corre**: se pide desbloquear (0.8). **M-17:** `adb reverse --list` muestra `tcp:8443 tcp:8443`; si falta (la desinstalación o la reinstalación pueden tirar el túnel), se repone con el paso 0.5, se vuelve a mirar y se anota en el registro antes de correr | |
| 0.11 | (**M-38 O-2**) Antes de H1: `adb shell touch /data/local/tmp/marca-bloque` (la marca de tiempo para e.5) | Sin error | |

### H0 · Variante empaquetada de ML Kit Face Detection (v1.4 §5)

En el bloque, H0 va **solo con un APK nuevo** (con `07ca9f28…` ya se hizo en la sesión corta).

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| H0.1 | (DEV) Señal 1: el árbol de dependencias de Gradle de `:app` (`.\gradlew :app:dependencies --configuration releaseRuntimeClasspath` en `apps/movil/android`) | `com.google.mlkit:face-detection` declarado directo por el plugin; `play-services-mlkit-face-detection` como transitiva **se anota sin marcar en rojo** (v1.4) | |
| H0.2 | Señales 2 y 3: `python -I pruebas/datos/revisar_variante_face_apk.py <apk de 0.4>` | Código 0: `lib/<abi>/libface_detector_v2_jni.so` en al menos un ABI, y el manifest sin `com.google.mlkit.vision.DEPENDENCIES` con `face` | |

### Fotos de la cámara de prueba (§9.1)

Las prepara el **TESTER** en `PRUEBAS_ROSTROS_DIR\dispositivo\`, a partir de SFHQ, y anota en su informe el origen de cada una. Nombres fijos (los lee `apps/movil/integration_test/soporte_hu05.dart`):

| Archivo | Qué es | Para |
|---|---|---|
| `r1_sin_rostro.jpg` | Una imagen sin rostro (generada) | R1 "No se detectó un rostro" |
| `r1_dos_rostros.jpg` | Dos rostros de SFHQ en la misma imagen | R1 "Hay más de una persona en la foto" |
| `r1_inclinado.jpg` | Un rostro de SFHQ rotado unos 30° (inclinación) | R1 "Mire de frente" |
| `r1_ojos_cerrados.jpg` | Un rostro de SFHQ con los ojos cerrados (si el set lo tiene; si no, `NO HECHO`) | R1 "Abra los ojos" |
| `r1_pequeno.jpg` | Un rostro de SFHQ chico dentro de una imagen grande (menos del 20 % del ancho) | R1 "Acérquese más" |
| `r2_candidato.jpg` | Otra toma de una persona de la galería (la misma foto recortada, con otra escala y luz) | R2 ROS-05 |
| `r2_no_concluyente.jpg` | Un impostor de SFHQ que queda entre los dos umbrales con el motor real (M-14: score 0,2939 con la galería `g-4b11b1f52ea7e2b7` y los umbrales `demo-nocal-2026-11-26`; margen chico, 0,014 sobre 0,28) | R2 ROS-06 |
| `r2_sin_coincidencia.jpg` | Un rostro de SFHQ que no está en la galería, con score menor que 0,28 con margen (M-14: 0,1921 con la misma galería y umbrales) | R2 ROS-07 |
| `r3_borrosa.jpg` | Un rostro que pasa ML Kit pero que el motor rechaza por nitidez | R3 "Imagen borrosa" |

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| F.1 | (M-10, opción c; **con la app ya instalada**) `adb shell mkdir -p /data/local/tmp/rostros-prueba`; `adb push C:\Willy\Trabajo\MININTER\pruebas-rostros\dispositivo\. /data/local/tmp/rostros-prueba/`; `adb shell run-as pe.prototipo.movilbuscador mkdir -p files/rostros-prueba`; `adb shell run-as pe.prototipo.movilbuscador cp /data/local/tmp/rostros-prueba/* files/rostros-prueba/`; al terminar, `adb shell rm -rf /data/local/tmp/rostros-prueba` | Sin error; `/data/local/tmp/rostros-prueba` ya no existe | |
| F.2 | `adb shell run-as pe.prototipo.movilbuscador ls -l files/rostros-prueba` | Los archivos de la tabla, y nada más, con el usuario de la app. **No prueba que la app los lea** (regla de la M-10): eso lo prueba F.3 | |
| F.3 | Prueba de lectura **por la app**: R1 (`hu05_rostro_test.dart`, `--plain-name` del caso R1) con 0.10 en verde y **`--no-uninstall`** (M-14), para que la carpeta siga para R2 a R7 | R1 llega a ROS-03 con `r1_sin_rostro.jpg` (no ROS-08) | |

## 9.1 Automatizado con `integration_test` (DEV, sin el humano)

**En el bloque del 4-dic no se corre:** F.1 a F.3, R.0 a R8.b ya corrieron en la sesión corta. Con un APK nuevo, el LEAD dice cuáles se repiten.

Comando base, desde `apps/movil` (la clave sale del entorno, no se escribe):
`flutter test integration_test/<archivo> -d <serie> --no-uninstall --dart-define=API_URL=https://localhost:8443 --dart-define=CLAVE_PRUEBAS=$env:CLAVE_USUARIOS_PRUEBA --dart-define=CARPETA_ROSTROS=/data/user/0/pe.prototipo.movilbuscador/files/rostros-prueba`. **Nunca con `-v`**: imprime los `--dart-define`, y con ellos la clave (M-11). **`--no-uninstall` (M-14, aprobado):** R1 a R7 se corren **todas** con esa opción, sobre **una sola instalación**: F.1 se hace **una vez**, antes de F.3, y después de R7b van R8.a y R8.b sobre esa misma instalación. Si en el medio la app se desinstala o se reinstala, la corrida no vale para R8 (disco) y se empieza de nuevo desde F.1. Antes de cada corrida, 0.10.

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| R.0 | Antes de R1: `adb shell run-as pe.prototipo.movilbuscador ls -R cache` y guardar la lista (**solo nombres**) en el registro | Lista anotada (para R8) | |
| R1, R2, R3, R5 y R8 (almacén) | `hu05_rostro_test.dart` | Todos en verde. R2 sin `r2_no_concluyente.jpg` corre igual (ese caso queda `NO HECHO`). **R5 (v1.7, explicación a pedido):** al abrir ROS-02 no hay tarjeta ni texto de ML Kit y "Capturar" funciona sin abrirla; el ⓘ ("Datos que usa ML Kit", a la izquierda de "Capturar") la abre; con ella a la vista "Capturar" no responde; "Entendido" y "atrás" la cierran sin salir de ROS-02; no aparece sola al volver ni en otra sesión; ningún evento de rostro | |
| R.L | Inmediatamente después: `adb logcat -d \| Select-String -Pattern 'boundingBox','headEuler','EulerAngle','EyeOpenProbability','smilingProbability','landmark','contour' \| Select-String -NotMatch -SimpleMatch 'Loading models_bundled/' \| Measure-Object` (v1.4 §5). **M-13 (c):** se excluyen **solo** las líneas con `Loading models_bundled/` (la librería carga sus archivos de modelo, por ejemplo `contours.tfl`, aunque `enableContours=false`; cargar un modelo no es un resultado). Todo lo demás se sigue contando. Aparte, para el ARCH (H7), se anota cuántas líneas se excluyeron y qué archivos de modelo nombran (solo los nombres): `adb logcat -d \| Select-String -SimpleMatch 'Loading models_bundled/'` | `Count` = 0: ningún resultado de la detección en `logcat` (coordenadas, ángulos ni probabilidades) | |
| R4 | `$C stop motor`; `hu05_r4_motor_caido_test.dart`; `$C start motor` y esperar *healthy* | Verde: ROS-08, un `ERROR_FUENTE` con `fuente = motor` y ningún resultado | |
| R6 (**v1.8**) | Antes: `adb shell pm revoke pe.prototipo.movilbuscador android.permission.CAMERA` **y** `adb shell pm set-permission-flags pe.prototipo.movilbuscador android.permission.CAMERA user-fixed` ("no volver a preguntar"). `hu05_r6_sin_permiso_test.dart`. Al terminar, **siempre** (aunque salga `ROJO`): `adb shell pm clear-permission-flags pe.prototipo.movilbuscador android.permission.CAMERA user-fixed` y `adb shell pm grant pe.prototipo.movilbuscador android.permission.CAMERA` | Verde: "Continuar a cámara" muestra ROS-09 **sin** el diálogo de Android, sin el botón ⓘ ni la tarjeta (v1.7), y ningún evento. El diálogo de Android ("No permitir") se ve en H3, no acá | |
| R7 + R8 ampliado (almacén) | `hu06_r7_test.dart` (CONTRATO-HU-06 v1.2 §9). Sin precondición de cola vacía: la prueba mira solo la tarjeta de REV-01 y la fila de VER-01 de su "V-xxxx" (M-22) | Verde: `agente1` deja un candidato con `r2_candidato.jpg` y sale; `revisor1` ve la tarjeta "V-xxxx" en REV-01, REV-02 con las dos imágenes y sin score, "Guardar decisión" sin opción ni motivo da REV-03 sin ningún `DECISION_REVISION`, "Descartar" con motivo da REV-04 y la tarjeta desaparece; `agente1` ve "Revisada" en VER-01 y "Revisión: coincidencia descartada por el revisor" en VER-02, **sin** el motivo ni el nombre del revisor; el almacén seguro sin claves nuevas | |
| R7b | El DEV **avisa al TESTER** y recrea `api` con `CAPTURA_RETENCION_S` corto (p. ej. 60) y `CAPTURA_PURGA_CADA_S` menor (p. ej. 10); `hu06_r7b_vencida_test.dart` con `--dart-define=ESPERA_VENCIDA_S=<retención + purga + 30>`; después devuelve `api` a su `infra/.env` y espera *healthy* | Verde: pasado el plazo, `revisor1` **no** ve la tarjeta en REV-01 y `agente1` ve "No concluyente — verifique por otros medios" en VER-01 | |
| R8.a (disco, paso 1, M-10) | Después de R7 y R7b: `adb shell run-as pe.prototipo.movilbuscador rm -r files/rostros-prueba` (borra **solo** la carpeta de la cámara de prueba) y `adb shell run-as pe.prototipo.movilbuscador ls files` | `rostros-prueba` ya no está | |
| R8.b (disco, paso 2, ampliado por HU-06) | `adb shell run-as pe.prototipo.movilbuscador find . -name '*.jpg' -o -name '*.jpeg' -o -name '*.png'` y `ls -R cache` | **Cero** resultados en toda la app: ninguna foto de ROS-02 ni imagen de REV-02 (CAPTURA o REFERENCIA); `cache/` sin archivos nuevos respecto de R.0. En el registro quedan los dos pasos | |

## 9.2 Con el humano (viernes 4-dic; unos 80 a 95 minutos, más H9 y H10)

| Paso | Qué hace | Esperado | Resultado |
|---|---|---|---|
| H1 | Como `agente1`, motivo "Operativo": el humano captura en vivo a **P1** (**M-39**; en la galería como `SIM-P-0019` o `SIM-P-0020`, con consentimiento firmado). Se anota a quién, sin el código de galería. (**M-39**) Se anota el ID **V-xxxx de la consulta que dio ROS-05** (VER-01), para encontrar la tarjeta en H5; en el registro va solo ese ID, sin el código de galería | ROS-05 "Posible coincidencia — requiere revisión". Si sale ROS-06 o ROS-07, se anota `REVISAR UMBRALES` (no es un `ROJO` de la app), se avisa al LEAD **en el momento** y se vuelve a capturar, **hasta 3 veces en total**, para tener el candidato de H5. **Cada intento es una consulta nueva, con su motivo**, y se anota con su hora y su resultado (pantalla). **Durante la sesión nadie cambia los umbrales.** Si ninguno de los 3 intentos da ROS-05, H5 queda `NO HECHO` (aprobado por el LEAD, 2-dic) | |
| H2 | Una captura de perfil y otra a contraluz | ROS-03 con su motivo ("Mire de frente", "Más luz" o el que toque); el UX confirma que se lee bien | |
| H3 | (**M-38 O-5**) DEV: `adb uninstall pe.prototipo.movilbuscador`; `adb install <APK de 0.4>` **sin** `pm grant`; 0.10. Después actúa el humano: **Denegar** el permiso en el primer uso; "Abrir ajustes", dar el permiso y volver. Si en lugar de reinstalar se elige `adb shell pm clear`, se anota que quita también los permisos. Al terminar H3 el permiso queda concedido por el humano (no hace falta 0.7 de nuevo) | ROS-09; al volver, ROS-02 **con el mismo motivo** si la app siguió en memoria, o ROS-01 si Android la recreó (PA #30) | |
| H4 | Con la app abierta en ROS-02, retirar el permiso desde Ajustes y volver | Android termina el proceso; la app vuelve con la sesión retomada y ROS-09 al intentar capturar (E7) | |
| H5 | (**M-39**) Con el candidato de H1 (tarjeta V-xxxx anotada en H1), después de H9; en REV-01 se decide **solo** esa tarjeta: el humano entra como `revisor1`, compara lado a lado en REV-02 y decide **Confirmar coincidencia** con motivo; después entra como `agente1` y abre VER-02 (CONTRATO-HU-06 v1.2 §9) | REV-04 "Decisión registrada"; VER-01 "Revisada" y VER-02 "Revisión: coincidencia confirmada por el revisor" con la hora, **sin** el motivo ni el nombre del revisor. La foto real se borra tras la decisión (`CAPTURA_ELIMINADA`, `causa = "decision"`); no se toman capturas de REV-02 (lleva rostros) | |
| H6 | Capturas de pantalla de ROS-01 a ROS-09 (y las de HU-06) para el UX, **sin ningún rostro en la imagen**. **v1.7 / HU-04 v9 (M-5):** además, OCR-01 y ROS-02 con el botón ⓘ, y cada una con la tarjeta abierta (cámara contra una pared). **B1 a B6 en el teléfono** (M-5 adenda; lista de `docs/ux/revisiones/PA-31-boton-ml-kit.md`): B1 OCR-01 recién abierto; B2 OCR-01 con la tarjeta; B3 B1 y B2 con la letra al máximo; B4 ROS-02 recién abierto y con la tarjeta; B5 ROS-02 con la tarjeta y la letra al máximo; B6 OCR-04 y ROS-09. Con la letra al máximo se vuelve después al tamaño de antes | En `Movil_Buscador_capturas\HU05-HU06\pantallas\`, fuera del repositorio, con el nombre del paso (`B1-…` a `B6-…`). Las mira el UX: B1 a B6 como en su revisión (sin tarjeta al abrir, ⓘ a la izquierda de "Capturar", la tarjeta se desplaza y "Entendido" se alcanza, sin ⓘ en OCR-04 ni ROS-09) | |
| H6.1 | **Precisión 5 del UX (M-7), con TalkBack:** en OCR-01 y en ROS-02, abrir la tarjeta con el ⓘ; después cerrarla con "Entendido" y, otra vez, con "atrás" | Al abrir, el foco va al título ("Antes de leer la placa" / "Antes de capturar el rostro"). Al cerrar, el foco vuelve al ⓘ, no al principio de la pantalla. No se cubre en `flutter_test` | |
| H6.2 | **Precisión 6 del UX (M-6, M-7):** dejar presionado el ⓘ en ROS-02 (y en OCR-01) | Aparece la pista "Datos que usa ML Kit" y no se abre la tarjeta. En OCR-01 ya está cubierta en `flutter_test` (`hu04_ocr_test.dart`, "pista al dejar presionado"); acá se mira solo ROS-02 y que se lea bien | |
| H6.3 | **Símbolos de texto (M-7):** mirar ✕, ←, ◉ y 📷 en OCR-01, ROS-02, PLA-01 y donde aparezcan | Se ven como símbolos, no como un cuadro (en el arnés de `flutter_test` salen como cuadro por falta de la fuente; no cuenta) | |

### H7 · Cola de telemetría (v1.2, v1.4)

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| H7.1 | (**M-39**) Después de H1 y H2 y antes de H10 y del primer `run -f` (H8.1), sin forzar el job: copiar la base `com.google.android.datatransport.events` como en la (b) de DESPLIEGUE-01 (b.2) a `flutter-capturas\red\cola-h7` | Copia con más de 0 bytes (una de 0 bytes se descarta y se repite; no cuenta como cola vacía) | |
| H7.2 | `python -I pruebas/datos/revisar_datatransport.py flutter-capturas\red\cola-h7\<base>` | Código 0: ninguna imagen ni texto `ZZ` | |
| H7.3 | Para el ARCH, **solo conteos y categorías**: cuántos eventos nuevos, su `transport_name`, el tamaño de cada payload y las **claves** de los metadatos | Anotado, sin valores. Ningún resultado de la detección (coordenadas, ángulos, probabilidades) | |
| H7.4 | **v1.4:** en las claves de los metadatos aparece **solo** el UUID de instalación como identificador, y **ningún identificador del dispositivo** (ni número de serie, ni IMEI, ni Android ID, ni dirección MAC, ni id de publicidad) | Así. Si aparece uno: `ROJO` y se avisa al LEAD (reabre P3) | |

### H8 · Nivel 1 de red reducido (unos 20 min) y nivel 2 condicional

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| H8.1 | PCAPdroid ya instalado (M-34 adenda 2); el humano confirma la versión en *Acerca de* y se anota (**M-38 O-7**). Volcado **pcap en el teléfono** activado. Corrida A: filtro por la app; captura de rostro de **P1** (**M-39**); forzar el job (`dumpsys jobscheduler`, `cmd jobscheduler run -f`, como en b.3 a b.6 de DESPLIEGUE-01) y esperar 5 min | — | |
| H8.2 | Corrida B: filtro por `com.google.android.gms`; otra captura de rostro de **P1** (**M-39**); mismo procedimiento | — | |
| H8.3 | Los pcap **por `adb pull`** a `flutter-capturas\red\`; se leen con el lector propio (SNI, DNS, bytes, hora; sin cargas útiles) | Corrida A: solo `firebaselogging.googleapis.com` desde la app, y solo con el job. Corrida B: anotar los hosts; **¿Google Play services descarga algo de Face Detection?** (`*.gstatic.com`, `*.googleapis.com` con descargas grandes en la ventana del primer uso) | |
| H8.4 | **Decisión del nivel 2 (criterio de la M-6 de DESPLIEGUE-01):** se corre solo si la corrida A muestra tráfico de la app a Google; si no, al registro va `NO HECHO: nivel 2 no corrido; nivel 1 sin tráfico de la app a Google (M-6)` | Anotado | |
| H8.5 | Nivel 2 (si toca): como la (c) de DESPLIEGUE-01 (c.1 a c.8): mitmdump en el **8090**, **sin `-w`**, con `mitm_guardar_subidas.py`; `revisar_datatransport.py --cuerpos` | Código 0; los cuerpos, solo por categoría | |

### H9 · Instalación limpia en modo avión (v1.4)

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| H9.1 | `adb uninstall pe.prototipo.movilbuscador`; `adb install <apk de 0.4>`; `adb shell pm grant … CAMERA` | `Success` | |
| H9.2 | `adb reverse tcp:8443 tcp:8443` activo. El humano activa el **modo avión** con el Wi-Fi y los datos apagados, **antes** de abrir la app por primera vez | Sin red. `adb reverse --list` sigue con `tcp:8443` (el modo avión no corta el `reverse`) | |
| H9.3 | El humano abre la app, entra como `agente1`, elige el motivo y abre ROS-02 por primera vez; captura en vivo a **P1** (**M-39**) | El login y los motivos funcionan por USB; ML Kit **detecta el rostro en el primer uso, sin red**, y la consulta termina en ROS-05. Si ML Kit no detecta (ROS-03 "No se detectó un rostro" con un rostro de frente), es la variante *thin*: `ROJO` | |
| H9.4 | Copiar la cola (como H7.1), forzar el job (`run -f`), esperar 2 min y copiarla otra vez | La cola **sigue con eventos pendientes** después del `run -f`: no hubo salida a Internet. Si se vació sin red, se avisa al LEAD (anomalía) | |
| H9.5 | El humano desactiva el modo avión | Red de vuelta | |

### H10 · K2: capturas en vivo de P1 y P2 (M-28, aprobado por el humano; unos 15 a 20 min)

En el **S23**, con P1 y P2 **presentes** y en la galería (`SIM-P-0019` y `SIM-P-0020`, cargadas el 1-dic). Prueba el **flujo** con personas reales, no los umbrales: **un genuino en la banda no es una falla** del contrato ni un dato para el umbral. **Sin imágenes:** no se toma ninguna captura de pantalla con rostro, y las capturas se borran como siempre (ADR-0008).

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| H10.0 | (DEV-A; **M-38 O-3**) Consulta de **solo lectura** de `informes/DEV-HU-05.md`, sección "Revisión del guion del bloque (M-36)", aprobada en su forma por el LEAD: el score está en `bitacora.score` (evento `CONSULTA_ROSTRO`), la banda en `bitacora.resultado` y el rechazo del motor es `CAPTURA_RECHAZADA` (`parametros->>'rechazo'`), **no** en la fila de `consulta`. Sin ninguna columna de imagen ni de captura. **Se verifica el viernes**, en la preparación (después de 0.3 y antes de H1): se corre una vez; si un nombre de tabla o columna no existe, el DEV-A lo corrige ahí y lo anota | Devuelve 0 filas o filas sin ninguna columna de imagen; consulta (y su corrección, si la hubo) anotada: "verificada el viernes" | |
| H10.1 | Antes de empezar: anotar la hora del servidor (`curl.exe -k -s -D - https://localhost:8443/v1/salud`, cabecera `Date`) para acotar las consultas. Ver además que `motor/salud` siga como en 0.3 (20 personas, `g-99503df178596f0b`, `demo-nocal-2026-11-26`) | Hora anotada; motor igual que en 0.3 | |
| H10.2 | El humano, como `agente1` y con el motivo "Operativo", captura en vivo a **P1** unas **5 veces** (ROS-02 → "Capturar"), volviendo con "Nueva verificación" o "Repetir captura" | Cada captura termina en ROS-03, ROS-05, ROS-06 o ROS-07. **Ninguna en ROS-08** (si aparece, `ROJO` y se avisa al LEAD) | |
| H10.3a | (**M-38 O-4**) Al pasar de P1 a P2: anotar la hora del servidor (cabecera `Date`, como H10.1) | Hora anotada | |
| H10.3 | Lo mismo con **P2**, unas **5 veces** | Igual que H10.2 | |
| H10.4 | (DEV) Con la consulta de H10.0, **entre la hora de H10.1 y la de H10.6** (así quedan fuera las ventanas de la carga y las capturas de H1, H2, H8 y H9): por cada evento de `agente1`, **solo** el número de orden, la persona (**P1 antes de la hora de H10.3a, P2 después**), el `score` (`bitacora.score`) y la banda (`bitacora.resultado`), o el rechazo del motor (`CAPTURA_RECHAZADA`, `parametros->>'rechazo'`). Ningún identificador más, ningún dato de imagen. Los rechazos **locales** de ML Kit (ROS-03 sin llegar a la API) no dejan fila: se anotan **desde la pantalla**, uno por captura, con su motivo | En el registro, una fila por captura: `P1 · 0,xxxx · candidato`, `P2 · 0,xxxx · no_concluyente`, `P1 · ROS-03 local · Mire de frente`, etc. | |
| H10.5 | Las capturas que dieron candidato dejan una revisión **pendiente**, que vence sola (24 h). **No se decide nada por la API** ni desde la app para estas | Anotado cuántas quedaron pendientes | |
| H10.6 | Al terminar la última captura de P2: anotar otra vez la hora del servidor (como H10.1) | Hora de fin anotada; H10.4 se cuenta entre las dos horas | |
| H10.7 | Revisar las filas de H10.4 con la regla de la M-33 | Un genuino por debajo de 0,363 (o de 0,28), o un candidato que no es la persona capturada: `REVISAR UMBRALES` en el registro y aviso al LEAD **en el momento**. Una captura rechazada (ROS-03) se anota con su motivo y no cuenta como genuino | |

Lo que salga de H10 va al informe del TESTER **como dato del flujo** (cuántas en cada banda por persona), **NO CALIBRADO**, sin conclusión sobre los umbrales. **M-33:** un genuino por debajo de 0,363 o de 0,28, o un candidato falso, se marca en el registro y se le avisa al LEAD, porque reabre la revisión de los umbrales. En la sanidad, una persona ausente que da "No concluyente" fue lo esperado: P1, 19 de 28 (ver "Reglas durante la sesión").

## (e) Limpieza (siempre, aunque algo salga `ROJO`)

**M-38 O-6:** el S23 **no se desconecta** hasta terminar la M-37 (fila 12 del orden, DEV-A). e.6 (`adb reverse --remove-all`) y e.8 (`stayon false`) no impiden la M-37.

| Paso | Comando o acción | Esperado | Resultado |
|---|---|---|---|
| e.1 | Si R8.a no se llegó a hacer: `adb shell run-as pe.prototipo.movilbuscador rm -r files/rostros-prueba`. Siempre: `adb shell rm -rf /data/local/tmp/rostros-prueba` y `adb shell run-as pe.prototipo.movilbuscador ls files`. **Al final, después de e.5 (M-38 O-2):** `adb shell rm -f /data/local/tmp/marca-bloque` | Ni `files/rostros-prueba` ni `/data/local/tmp/rostros-prueba`; al final, tampoco `/data/local/tmp/marca-bloque` | |
| e.2 | Si se corrió el nivel 2: quitar el proxy (`settings put global http_proxy :0`, `settings delete global http_proxy`, `adb reverse --remove tcp:8090`); el humano quita la CA de mitmproxy | `settings get global http_proxy` → `null`; en Usuario solo la CA de NGINX | |
| e.3 | El humano desinstala PCAPdroid; `adb shell find /sdcard -name '*pcap*'` | Desinstalado; 0 archivos | |
| e.4 | Borrar `flutter-capturas\red\` (colas, pcap, cuerpos, `mitm-conf`) | `Test-Path` → `False` | |
| e.5 | En el teléfono: ninguna foto nueva en DCIM ni Pictures (`adb shell find /sdcard/DCIM /sdcard/Pictures -newer /data/local/tmp/marca-bloque`, la marca de 0.11; **M-38 O-2**) | Sin archivos nuevos | |
| e.6 | `adb reverse --remove-all`; `adb reverse --list` | Vacío | |
| e.7 | La galería de la demo y `PRUEBAS_ROSTROS_DIR` **se quedan** hasta el cierre del proyecto (acta). Las fotos de los integrantes, si se tomaron para la calibración, siguen las reglas de su instructivo | Anotado para el acta | |
| e.8 | (M-12) **Siempre**, aunque la sesión se corte: `adb shell svc power stayon false` (si se usó 0.9) | La pantalla vuelve a apagarse sola | |

## Pendientes conocidos

- **§5 "el cuerpo que recibe la API sin campos aparte del recorte y el motivo":** no es observable desde el teléfono sin guardar los flujos de mitmproxy (que llevan el login). Se propone verificarlo del lado de la API (el multipart que recibe), a decidir con el LEAD.
