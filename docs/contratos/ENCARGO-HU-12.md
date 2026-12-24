# ENCARGO LEAD → DEV-A y TESTER — HU-12 Avisos en la app

**Spec:** `CONTRATO-HU-12.md` v1 (aprobado) · `docs/hus/HU-12-avisos-en-la-app.md` (`ed0f31e`) · `docs/ux/wireframes/HU-12-avisos-en-la-app.md` (`24f60ad`) · ADR-0022 §1, §4 y §5
**También cambian:** CONTRATO-HU-01 v7 y CONTRATO-HU-06 v1.3
**Rama:** `revisor-web`, worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-revisorweb`. Ya incluye DESPLIEGUE-01
**Control:** lunes 2026-12-21 · **Corte:** miércoles 2026-12-23

## Reglas para los dos

1. Solo tus rutas (`AGENTS.md`). Commits con archivos explícitos: `git add -- <archivos>` y `git commit -m "..." -- <archivos>`. Prefijo `[DEV]` o `[TESTER]`, sin `Co-Authored-By`, sin push y sin merge.
2. El repositorio es público: nunca IP, dominio, claves ni fotos. Solo caras sintéticas.
3. Todo es local. Nadie entra al VPS.
4. **Docker, solo con un turno del LEAD**, y siempre con un proyecto y volúmenes propios. Nunca los de `movil-buscador`.
5. Un comando por llamada: sin `;`, `&&`, `||`, tuberías ni variables delante.
6. No leas el trabajo del otro rol. Lo que el contrato no diga se pregunta: `PREGUNTA <ROL>` al LEAD.
7. **La parte 3 del contrato no se toca** hasta el control del lunes 21.

## M-1 · DEV-A, parte 1 (API) — empieza ya

- Contrato §1 y §2, en `services/api/`. Un commit para la cabecera y otro para la consulta propia.
- La actividad se actualiza en un solo lugar, `Acceso.controlarSesion`, y también al renovar: revisa los dos.
- La consulta propia se comprueba en la cola, el detalle y las dos fotos. El orden es: no existe → `404`; propia → `403`; luego el estado.
- Actualiza `contratos/api/` con la cabecera y los `403`.
- Pruebas unitarias tuyas en `services/api/src/test/`, si ayudan. No cuentan para el veredicto.
- Aviso: `ESTADO DEV: HU-12 parte 1, <commit>`. Sigue con la M-2 sin esperar respuesta.

## M-2 · DEV-A, parte 2 (app)

- Contrato §3 a §5 y los wireframes ALA-01 a ALA-04, inicio del revisor y REV-01. Versión **base** del aviso del agente.
- Con `intervaloNovedades` en `null` no hay consulta automática, ni siquiera al entrar. La app real usa 15 s.
- El límite de 10 s es solo para la consulta automática; las demás llamadas no cambian.
- Los tres campos de texto: `comunes.dart`, `pantalla_ocr.dart` y `pantalla_placa.dart`. Revisa que no falte ninguno, incluido el motivo de REV-02 y el ingreso (sin sesión no hace nada).
- No agregues permisos a Android sin avisarme. Si la vibración los necesita, es `PREGUNTA DEV`.
- Deja capturas de cada aviso y pantalla **fuera** del repositorio para el UX, con datos sintéticos.
- Informe en `informes/DEV-HU-12.md` y `ENTREGA DEV: HU-12, <commit>`.

## M-3 · TESTER, después de la C4 (M-21 de DESPLIEGUE-01)

- **Primero termina la C4.** Después, pruebas de la parte 1 y de la parte 2.
- **El rojo se demuestra contra `c13e7e8`**, en un worktree temporal tuyo (`git worktree add --detach C:\Willy\Trabajo\MININTER\Movil_Buscador-hu12-rojo c13e7e8`), porque DEV-A ya está escribiendo. Bórralo al terminar.
- Parte 1: `services/api/tests/`, con `SESION_INACTIVIDAD_S` corto, como en HU-01. Para la consulta propia, cambia el rol del usuario en la base de prueba. Déjala escrita y avísame: el turno de Docker lo doy yo.
- Parte 2: `apps/movil/test/hu12_test.dart`, con `MockClient` y el reloj de pruebas. No hace falta Docker.
- No cambies pruebas que ya existen, salvo las que contradigan CONTRATO-HU-01 v7 o CONTRATO-HU-06 v1.3. Si hay alguna, nómbrala en el informe.
- Informe en `informes/TESTER-HU-12.md`. Avisos: `ESTADO TESTER: HU-12 en rojo, <commit, rojos y verdes>` y `ENTREGA TESTER: HU-12, <commit>`.

## Cierre

Veredicto de las partes 1 y 2 el lunes 21. La suite completa corre una sola vez, con mi orden, después de que el UX apruebe las capturas.

## Adenda 1 (2026-12-16), para los dos

1. **`403` en la consulta automática** (contrato §3; pregunta de DEV-A). Valen las dos filas a la vez: sale ALA-02 o ALA-04, sin número de pendientes, y la consulta se detiene hasta un nuevo ingreso, también al volver del segundo plano. No cambia de pantalla ni muestra ERR-01. El aviso se queda, porque la información sigue sin actualizarse.
2. **Docker, parte 1.** El LEAD levanta dos proyectos aislados, uno a la vez: `hu12rojo` (worktree `Movil_Buscador-hu12-rojo`, `c13e7e8`) y `hu12verde` (worktree `Movil_Buscador-revisorweb`). Cada uno tiene su `infra/.env`, que **no se versiona**, y su nombre de proyecto va ahí. El TESTER corre sus pruebas con mi aviso. Nadie los apaga ni los recrea a mano.

## Adenda 2 (2026-12-16), para los dos: la vista previa del aviso al 105

Si VER-02 está abierta y la **consulta automática** trae la decisión "Confirmar", la app monta la sección de HU-09 y pide `GET …/aviso-105` sin que la persona haga nada. Ese pedido lleva `X-Consulta-Automatica: 1` y no cuenta como actividad, ni en la app ni en el servidor.

- Conserva su límite de 15 s (CONTRATO-HU-09, A19). Si falla, rige A13. **No** hace salir ALA-02 ni detiene la consulta automática.
- `401` cierra la sesión como hoy. `403` no muestra ERR-01.
- No pide el permiso de ubicación ni lee la ubicación (A4 y A5).
- Cuando la persona abre VER-02, el `GET` va **sin** la cabecera, como hoy. El `POST` nunca la lleva.

## Adenda 3 (2026-12-16): arbitraje de la app, vuelta 1

Corrida del LEAD sobre `5762ac7` con todo `apps/movil/test/`: **306 verdes y 2 rojas**. En las dos **se apartó la prueba**. Corrige el TESTER; DEV-A no cambia nada.

| Prueba de `hu12_test.dart` | Qué dice el contrato | Qué hay que corregir |
|---|---|---|
| "vista previa automática: conserva 15 s y A13 sin interrumpir el sondeo" (línea 790, espera 3 sondeos y hay 2) | §3: "Nunca dos automáticas a la vez". La vista previa lleva la cabecera (adenda 2), así que es una de ellas | Mientras está en curso, el sondeo que coincide **se salta**. Con la vista previa terminada, el siguiente intervalo vuelve a consultar, y no sale ALA-02. El doble tiene que terminar la respuesta, tarde, después de los 15 s |
| "escribir durante refresh automático…" (línea 943, no hay renovación automática) | §5: escribir cuenta como actividad. Cómo y cuándo renueva la app es libre (CONTRATO-HU-01 §4) | La escritura previa de "ZZA-100" ya provoca una renovación normal y el token no llega a vencer. Prepara el caso **sin** escribir antes. Lo que se comprueba no cambia: lo escrito durante la renovación automática llega al servidor sin otro toque |

**Precisión de la adenda 2:** "ni detiene la consulta automática" significa que sigue en el intervalo siguiente, no que corra a la vez.

## Adenda 4 (2026-12-16): prueba corta de vibración en el S23, jueves 17 o viernes 18

Pedido del PM. **Pregunta:** ¿el aviso vibra con la "vibración al tocar" de Android encendida y apagada? La app usa `HapticFeedback.lightImpact`, que en Android es la respuesta táctil de una tecla (`VIRTUAL_KEY`). Que dependa de ese ajuste está **NO VERIFICADO**.

**M-4 · TESTER (cuando la app esté en verde):** `apps/movil/integration_test/hu12_vibracion_test.dart`. Monta la app real con un cliente HTTP simulado y datos sintéticos, como en `hu12_test.dart`, y con la vibración **real** (`HapticFeedback.lightImpact`, la misma llamada de `main.dart`). Entra el revisor y llega un caso nuevo cada 5 s, cinco veces. No usa API, Docker, certificados, cámara ni cuentas reales. Termina mostrando cuántas veces pidió vibrar.

**Sesión, con el S23 conectado (solo el S23; nada en el S26):**

| Paso | Quién | Qué |
|---|---|---|
| 1 | Humano | Conecta el S23, lo desbloquea y anota el modo: sonido, vibración o silencio |
| 2 | Humano | **Enciende** la "vibración al tocar" en Ajustes, Sonidos y vibración |
| 3 | TESTER | Corre la prueba. El humano tiene el teléfono en la mano y dice cuántas de las 5 sintió |
| 4 | TESTER | Lee en `adb shell dumpsys vibrator_manager` si Android aceptó o ignoró cada vibración de `pe.prototipo.movilbuscador` |
| 5 | Humano | **Apaga** ese ajuste. Se repiten los pasos 3 y 4 |
| 6 | Humano | Deja el ajuste como estaba |

Los nombres de los ajustes pueden cambiar según la versión del teléfono. `adb` solo lee: el ajuste lo cambia el humano. El resultado va a `informes/TESTER-HU-12.md`. No reemplaza la prueba del martes 22 con el APK de *release*.

**Cómo se decide (el humano):**

| Resultado | Recomendación del LEAD |
|---|---|
| Vibra en los dos casos | No cambiar nada |
| Vibra solo con el ajuste encendido | Dejarlo así para la demo, con ese ajuste encendido en los teléfonos. El aviso se ve igual |
| No vibra en ninguno, o casi no se siente | Aplicar la alternativa |

### Alternativa con el permiso `VIBRATE` (ADR-0022 §4). **Escrita, sin aplicar**

- **Qué cambia:** la línea `<uses-permission android:name="android.permission.VIBRATE" />` en el manifiesto, una función corta en `MainActivity.kt` que hace vibrar el teléfono con el servicio de Android, y la función `vibrar` de `main.dart`, que pasa a llamarla. Sin dependencias nuevas. `Dependencias.vibrar` no cambia, así que las pruebas de la app tampoco.
- **Para el usuario:** `VIBRATE` es un permiso normal. Android lo concede al instalar y no muestra ninguna pregunta.
- **Costo:** un permiso más en el APK, que hay que declarar en el contrato y en los documentos que listan los permisos; una revisión del manifiesto; todas las pruebas de la app otra vez, y repetir esta sesión en el S23. Si se decide después de compilar el APK de *release*, también hay que compilarlo y probarlo de nuevo.
- **Límite:** puede seguir sin vibrar en silencio, con "No molestar" o con la intensidad en cero. **NO VERIFICADO.**
- **Fecha límite para decidirlo sin mover el plan:** viernes 18, antes del control del lunes 21.

## Adenda 5 (2026-12-16): revisión del UX (`3f497ba`, 0 BLOQUEA, 3 MEJORA)

**M-5 · DEV-A, ya.** Seis capturas sintéticas, con `a94102b` o posterior, en `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU-12\vuelta2\`, **fuera** del repositorio. Mismo tamaño que las anteriores:

| # | Captura |
|---|---|
| 1 | ALA-01 sobre la cámara: OCR-01 y ROS-02, con "←" y el obturador a la vista (dos archivos) |
| 2 | ALA-03 en REV-02 con el **teclado abierto**: el campo del motivo a la vista |
| 3 | Avisos con la **letra al máximo** de Android. Como mínimo, el inicio y REV-02 |
| 4 | **Los dos avisos juntos**: ALA-04 con ALA-03 y ALA-02 con ALA-01 |
| 5 | REV-01 **vacía** con la consulta fallando: solo ALA-04 |
| 6 | ALA-01 en la placa, con la **placa legible** y un motivo elegido. Si hace falta, carga una fuente real en el arnés |

Mira cada una antes de entregarla. Si un aviso tapa o saca de la pantalla "←", el obturador, el campo o un botón, **es BLOQUEA**: corrígelo, dime qué cambió y repite la captura. Si no, no cambies la app. La cámara puede ir con el doble; dilo en el informe. Aviso: `ENTREGA DEV: HU-12 capturas vuelta 2, <commit o "sin cambios">`.

**MEJORA 2** (el "›" en VER-02 de la misma verificación): se deja así. Decisión del PM.

**Cambio en la M-4 (vibración).** Se comparan **tres** opciones sin permiso, en este orden, con 5 avisos cada una y el humano sin saber cuál es cuál:

| Opción | Qué usa en Android, según el código de Flutter |
|---|---|
| A, la actual | `lightImpact` → `VIRTUAL_KEY` |
| B | `heavyImpact` → `CONTEXT_CLICK` |
| C | `vibrate()` → `LONG_PRESS` |

"Heavy" es el nombre de Flutter: en Android no garantiza que se sienta más fuerte, por eso entra también la C. Las tres se corren con la "vibración al tocar" encendida y apagada. El humano dice cuántas sintió y cuál fue la más clara. Pasar de A a B o C cambia una línea de `main.dart`, sin permisos. `VIBRATE` queda como último recurso.

## Adenda 6 (2026-12-16): la sesión del S23 reemplaza la app instalada

La prueba de vibración se compila en depuración. Usa el mismo identificador que la app de *release*, pero otra firma: Android no instala una sobre la otra. Por eso, en la sesión:

1. Antes: el PM tiene a mano el APK de *release* que hoy usa el S23. **Sin ese archivo no se empieza.**
2. Se desinstala la app de *release* **con el visto bueno del humano** en ese momento. Se cierra la sesión que hubiera; los datos del VPS no se tocan.
3. Se corre la prueba con las tres opciones de la adenda 5, con `--no-uninstall` y el método de la 0.10 de `GUION-HU05-HU06-dispositivo.md`.
4. Al terminar: se desinstala la de depuración, se instala otra vez la de *release* y se comprueba que abre y deja ingresar.

El guion y la prueba los prepara el TESTER **sin conectar el teléfono**.

**Precisión de la adenda 6 (PM, 2026-12-16).** El APK de *release* es el de M-19, sha256 que empieza en `ca8237dd2610`; el archivo lo tiene el PM. Antes de desinstalar, con el S23 conectado:

1. `adb shell pm path pe.prototipo.movilbuscador` da la ruta del `base.apk`, y `adb shell sha256sum <ruta>` su sha256. Tiene que ser **igual, completo**, al del archivo del PM, calculado en ese momento.
2. Si no coincide, si sale más de un archivo o si no se puede leer: **no se desinstala** y se avisa al LEAD.
3. Aunque coincida, sin el sí del humano, que llega por el PM, **no se desinstala**.
4. Al reponer la app, se repite el punto 1 y el sha256 tiene que volver a ser el mismo.

**Visto bueno (humano vía PM, 2026-12-16):** aprobado desinstalar la app de *release* del S23 para esta prueba y reinstalar la misma (`ca8237dd2610…`) al final. **Solo el S23; el S26 no se toca.** Sigue en pie la comprobación previa del sha256: si no coincide, no se desinstala.

## Adenda 7 (2026-12-16): suite completa de la API, vuelta 1

Corrida del LEAD sobre `c0051a1`, proyecto Docker `hu12verde`: **428 verdes, 2 rojas, 1 error y 24 omitidas** (22 del VPS, sin `URL_VPS`, y 2 que se omiten siempre), en 33 min. Los tres se repitieron al correr solo esos archivos. En los tres **se apartó la prueba**: corrige el TESTER y la API no cambia.

| Prueba | Causa | Corrección |
|---|---|---|
| `test_hu07_bitacora_db.py::test_la_api_usa_api_app` y `test_hu03_mock_y_roles.py::test_mock_del_contrato` (error) | Buscan el contenedor por el nombre fijo `movil-buscador-api-1`. Con otro nombre de proyecto encuentran el de otro worktree, apagado: sin IP, o con Prism conectado a otra red | Obtener el contenedor con el arnés (`compose ps -q`, `arnes_api.py:64`). Ninguna prueba usa nombres fijos |
| `test_hu12_avisos.py::test_cola_excluye_solo_la_propia` | CONTRATO-HU-12 §2 excluye **todas** las consultas propias del revisor. La prueba descuenta solo la que creó ella, y había 7 pendientes anteriores de `agente1` | Comparar con la cola del otro revisor sin **ninguna** consulta de ese agente, con las propias tomadas de la base. Sigue exigiendo que la ajena aparezca y que el orden sea el mismo |

`test_eventos_de_la_iteracion` sale roja si se corre sola, porque necesita los eventos del resto de la suite. En la corrida completa pasó.

**Cierre:** los tres en verde en una corrida **completa** sobre el commit final.

## Adenda 8 (2026-12-16): vibración con `VIBRATE` (opción A aprobada)

Spec: CONTRATO-HU-12 §4 bis. Se trabaja en paralelo. Nadie compila Android ni corre pruebas hasta el aviso del LEAD: hay una corrida de la API en curso.

**Nombres que no se negocian**

| Qué | Nombre |
|---|---|
| Función de Dart, en `lib/bordes/dispositivo.dart` | `Future<void> vibrarAviso()` |
| Canal y método | `pe.prototipo.movilbuscador/vibracion`, `vibrar`, sin argumentos |

**M-6 · DEV (`dev-claude`).** Permiso en el manifiesto principal. En `MainActivity.kt`, el canal y una sola vibración de **250 ms** con la intensidad por defecto, con uso de **notificación** (`VibrationAttributes` desde Android 13; `AudioAttributes` en los anteriores) y compatible con el `minSdk` actual. `main.dart` pasa `vibrar: vibrarAviso` y deja de usar `HapticFeedback`. Sin paquetes, sin ajustes nuevos y sin registrar nada en el log.

**M-7 · TESTER (`tester-claude`).**

1. En `apps/movil/test/`: `vibrarAviso()` llama una vez a ese canal y método; el manifiesto declara `VIBRATE`; `main.dart` usa `vibrarAviso`; un error del canal no quita el aviso ni cierra la sesión.
2. `hu12_vibracion_test.dart`: un solo bloque de cinco avisos con `vibrarAviso`. Antes del teléfono, corrida completa en la PC.
3. Guion del S23: ronda 1 con "Interacciones táctiles" encendida y ronda 2 apagada, con el teléfono en modo vibración, como hoy. **Ronda 3, corta, en silencio:** se esperan 0 vibraciones. Antes, anotar los ajustes de vibración de notificaciones y el apagado de pantalla. En `dumpsys vibrator_manager`, el uso tiene que salir como notificación.
4. Hash de M-19 antes de desinstalar y después de reponer, como en la adenda 6.

**Pasa** si se sienten 5 de 5 en las rondas 1 y 2, y 0 en la 3. Si falla la ronda 2, se vuelve a la opción B. Si vibra en la ronda 3, no se acepta: avisar al LEAD.

**Antes del teléfono:** `apps/movil/test/` completo en verde, corrido por el LEAD sobre el commit de los dos.

## Adenda 9 (2026-12-16): M-8 · APK de *release* final, adelantado

**Para `dev-claude`.** El humano adelantó el control del lunes 21 y los teléfonos del martes 22. Spec: CONTRATO-HU-12 §6. **Todo local:** sin push, sin VPS, sin Docker y sin teléfonos.

1. **Versión.** En `apps/movil/pubspec.yaml`, `0.1.0+1` pasa a `0.2.0+2`. M-19 tiene `versionCode` 1: con 2 y la misma firma se instala encima. Commit `[DEV]`, solo ese archivo, **antes** de compilar. El APK sale de ese commit, con el árbol limpio.
2. **Código.** Entre `ffe11ae` y ese commit, `apps/movil/lib`, `apps/movil/android` y `pubspec.lock` no cambian. Si cambian, no compiles y avisa.
3. **Firma.** `key.properties` no está en este worktree. Copia el de `Movil_Buscador-despliegue3/apps/movil/android/` **sin abrirlo ni mostrarlo**; git lo ignora. Bórralo de aquí al terminar.
4. **Dirección de la API.** La misma de M-19. `MOVIL_DOMINIO` no está definida en esta PC: sácala del `libapp.so` del APK de M-19 a una variable, con un script fuera del repositorio. **Nunca** la escribas en pantalla, en un archivo del repositorio ni en el informe. Oculta también la salida de los comandos que la lleven.
5. **Compilar** como `publicar-apk.ps1`, paso 1: `flutter build apk --release --dart-define=API_URL=https://<dominio>`. No corras ese script: publica en el VPS.
6. **Comprobar sobre el archivo final**, y comparar con `Movil_Buscador_apk/m19-ca8237dd/app-release.apk`:

| Qué | Tiene que dar |
|---|---|
| `python -I pruebas/datos/revisar_registradores_mlkit_apk.py <apk>` | Código 0 |
| `apksigner verify --print-certs` | Misma huella SHA-256 del certificado que M-19 |
| `aapt dump badging` | `pe.prototipo.movilbuscador`, `versionCode` 2, no depurable, mismos `minSdk`, `targetSdk` y arquitecturas |
| `aapt dump permissions` | Los de M-19 más `android.permission.VIBRATE`, y nada más |
| Dirección de la API en `libapp.so` | Igual a la de M-19. Informa solo "igual" o "distinta" |

7. **Guardar** `app-release.apk` y su `usage.txt` en `C:\Willy\Trabajo\MININTER\Movil_Buscador_apk\hu12-<8 primeros del sha256>\`, y comprobar que la copia tiene el mismo sha256. No toques la carpeta de M-19 ni `movil-buscador-descargas`.
8. **Informe:** sección corta en `informes/DEV-HU-12.md` con el commit, el sha256 completo y la tabla del punto 6. Commit aparte.

Si algo no da lo esperado, no lo arregles por tu cuenta: avisa. Aviso: `herdr agent prompt lead "ENTREGA DEV: HU-12 M-8, <commit>, sha256 <8 primeros>, <resultado>"`.
