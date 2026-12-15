# TESTER — HU-09 (Avisar al 105, simulado): pruebas de la app (M-1 a M-8)

**Base:** CONTRATO-HU-09 **v1.3** (v1.2 aprobada por el humano `2777249`; v1.3 `8b07e5d`); ENCARGO-HU-09 M-1 a M-8.
**Rama:** `hu-09`, worktree `Movil_Buscador-hu09`. **Rutas tocadas:** solo `apps/movil/test/` e `informes/TESTER-HU-09.md`.
**Leído de la app:** solo `lib/bordes/` y `lib/api/`.

## Qué hay

| Archivo | Qué es |
|---|---|
| `apps/movil/test/hu09_test.dart` | A1 a A19 (§3) y BIT-01/BIT-02 (§2) en `flutter_test`, de caja negra: 46 `testWidgets`, 68 casos al expandir los bucles. |
| `apps/movil/test/soporte/dobles_hu09.dart` | `UbicacionFalsa` (implementa `UbicacionAviso` de §3.1, cuenta permisos y lecturas y guarda cada `tiempoMaximo`); `CamaraRostroFalsa` (solo para llegar a ROS-05); `EntornoAviso` (`Dependencias` con `ubicacion` y `camaraRostro`); `AvisoFalso` (`GET`/`POST /v1/consultas/{id}/aviso-105` con las formas de §1: 200, 201, 409 `AVISO_YA_REGISTRADO`, 409 `AVISO_NO_HABILITADO`). |
| `apps/movil/test/repositorio_test.dart` | §3.1: `package:geolocator` solo se importa en `lib/bordes/` (se agregó al `grep` de imports). `geolocator` pasa de "prohibido" a "esperado" en `pubspec.yaml` (ADR-0017, §3.1). |

La consulta de placa de estas pruebas tiene un `consulta_id` UUID que termina en `0118` (A18: "C-0118", como el wireframe), en lugar del `c-1` de `resultadoPlaca`.

**Pruebas de PLA-05 con requisitoria en los demás archivos (M-5, punto 2):** desde A13 la app pide `GET …/aviso-105`, y si el `MockClient` no tiene la ruta, muestra el bloque gris. No hizo falta adaptar ningún doble: toda la suite pasa con las aserciones de siempre (corrida de abajo).

## Caso del contrato → prueba

| Caso | Pruebas (`hu09_test.dart`) |
|---|---|
| A1 | PLA-05 con `habilitado=true` → botón habilitado (con `GET …/aviso-105` y el token del agente, sin POST); VER-02 "confirmar" → botón; `habilitado=false` → sin botón. |
| A2 | Sin botón, **y sin `GET …/aviso-105` ni bloque gris (A13 v1.2)**, en: PLA `sin_requisitoria`, `placa_no_registrada`, PLA-07; VER-02 pendiente, descartada, no concluyente y vencida; ROS-05 (con `CamaraRostroFalsa`); REV-02 y REV-04 del revisor. |
| A3 | `registrado_en` → "Aviso simulado registrado · hh:mm" (hora local), desactivado, en PLA-05 y en VER-02. |
| A4 | Ningún pedido de permiso al abrir la app, en el inicio ni en PLA-05; uno solo al pulsar. |
| A5 | "Obteniendo ubicación…" con "Registrar aviso simulado" desactivado (tocarlo no hace POST); `tiempoMaximo` = 10 s; una lectura por apertura (Cancelar y volver a pulsar → 2); 5 decimales, "± 15 m" y "14:32". |
| A6 | Permiso denegado → texto de §3 y se registra con `ubicacion_disponible: false`; no se vuelve a pedir en la misma consulta. `Dependencias.ubicacion` null → "Ubicación no disponible." sin pedir permiso ni leer. |
| A7 | Lectura null y lectura con excepción → "Ubicación no disponible." (sin la causa del permiso), POST con `false`; nunca la lectura anterior. |
| A8 | Tarjeta "SIMULACIÓN" con su texto, arriba de "Mensaje que se enviaría"; "ID de la consulta:", "Fecha y hora: dd/mm hh:mm", "No incluye fotos.", ninguna imagen, sin "score" ni la palabra prohibida. Placa: "Placa: ZZA-101" sin código ni persona (P1). Rostro: "Posible coincidencia — requiere revisión" y 3 candidatos con código y persona en su orden (P2 = A); con 1 candidato, solo el suyo. |
| A9 | "Cancelar", "✕" y Atrás → vuelve al resultado con el botón habilitado; ningún POST. |
| A10 | 201 → AVI-02 con los textos de §3, `"<ID> · hh:mm"` y "Volver al resultado"; POST `{"ubicacion_disponible": true}` con el token; al volver, botón A3. También en VER-02. |
| A11 | 409 `AVISO_YA_REGISTRADO` en el POST → se ve como A3, sin AVI-03. |
| A12 | 503, 500, 502, sin red y `TimeoutException` → AVI-03 con "Reintentar" (vuelve a enviar) y "Volver" (el botón sigue habilitado); nunca "registrado". |
| A13 | Un `GET` al mostrar PLA-05 y AVI-01 usa su `mensaje`, sin otro `GET` al pulsar; en VER-02, el `GET` se repite al volver a abrir la consulta. Si el `GET` falla (502, 503, 500, 404, sin red, `TimeoutException`, 200 con otra forma) en PLA-05, más 503 y sin red en VER-02: el resultado sigue igual, en lugar del botón va "No se pudo preparar el aviso simulado al 105; intente nuevamente", AVI-01 no se abre, no hay POST y "Reintentar" (etiqueta "Reintentar, aviso al 105 (simulado)") repite el `GET`. Accesibilidad: sin región viva en la carga inicial y con región viva si el reintento vuelve a fallar; el bloque se lee después del resultado; "Reintentar" mide al menos 48 × 48; mientras reintenta, "Reintentar" desactivado y "Comprobando…" (en pantalla, en la semántica o anunciado); si el reintento sale bien, aparece el botón con el foco. |
| A16 | 409 `AVISO_NO_HABILITADO` en el POST → vuelve al resultado, sin botón, sin AVI-03 ni "registrado". |
| A17 | 201 `{"ok": true}` → AVI-03; "Reintentar" recibe 409 `AVISO_YA_REGISTRADO` → A11 (botón desactivado con la hora). |
| A18 | Placa: "ID de la consulta: C-0118" y AVI-02 "C-0118 · hh:mm". "Fecha y hora" con `withClock`: la hora al abrir AVI-01 (10:17), no la del resultado (10:15). Rostro: "V-a1b2" en AVI-01 y AVI-02. |
| A19 | `GET` sin respuesta: nada a los 14 s y el bloque de A13 pasados los 15 s. `POST` sin respuesta: nada a los 14 s y AVI-03 pasados los 15 s (reloj falso de `flutter_test`). |
| A14 | Las coordenadas no aparecen en ninguna solicitud (URL ni cuerpo), en el `AlmacenSeguro`, en `debugPrint` ni en la pantalla fuera de AVI-01; el cuerpo del POST tiene solo `ubicacion_disponible`. |
| A15 | `androidTapTargetGuideline` (48 × 48); en el orden de lectura hay un encabezado antes de "SIMULACIÓN", y "SIMULACIÓN" va antes del mensaje. |
| §2 BIT | "Aviso simulado al 105" en lugar de `AVISO_105_SIMULADO`; detalle "Ubicación disponible: sí/no" sin coordenadas ni Score; el filtro "Tipo" lo ofrece y pide `tipo=AVISO_105_SIMULADO`. **ID en BIT-02 (v1.2/v1.3, M-6):** `parametros.tipo` `placa` → "C-0118"; `rostro` → "V-a1b2"; sin `tipo` → el `consulta_id` completo, sin prefijo; un valor que no es `placa` ni `rostro` (`otro`) → igual que sin `tipo`. |

## Cómo se corre

```
cd apps/movil
flutter test test/hu09_test.dart test/repositorio_test.dart
```
(SDK fijado 3.50.1. Sin `-v`: imprime la clave.)

## Corrida de entrega (M-7), 2026-12-02

- **Base:** `1da8e98` (aclaración del LEAD a la M-7). El código es el mismo de `15d715f`/`9778e4f`: entre `9778e4f` y la corrida, `git diff --stat 9778e4f HEAD -- apps/movil/lib` está vacío. Encima, solo `b63e1fd` y `d419bf1` (LEAD, documentos) y mi `3ac4f36`. La corrida se hizo en `d419bf1`.
- **Comando:** `flutter test` en `apps/movil`, la suite completa (SDK 3.50.1).
- **Resultado: 241/241 en verde, 0 rojos, 0 saltados.** Archivos: `hu01_hu02_test`, `hu01_retomar_test`, `hu03_hu07_test`, `hu04_ocr_test`, `hu06_test`, `hu09_test` (68 casos), `red_sin_cache_test` y `repositorio_test`.
- **Ajuste en mi prueba antes de la corrida:** A18 cambiaba el reloj de 10:15 a 10:47, y con 32 minutos AVI-01 no abría (probablemente por la inactividad de la sesión). Lo bajé a 2 minutos (10:17). La aserción no cambió: la hora de AVI-01 es la de abrirlo, no la del resultado.

## Corrida del 2026-12-02 (M-2), anterior

- Borde del DEV `3e567ef` (más `fe319e0`): coincide con §3.1 (`PermisoUbicacion`, `LecturaUbicacion`, `UbicacionAviso`, `Dependencias.ubicacion` opcional).
- **Resultado: 61/61 en verde**, de los cuales 32 son de `hu09_test.dart` y el resto de `repositorio_test.dart`.
- **Ojo, NO es una corrida de entrega.** Las pantallas del DEV-A **no tienen commit**: corrí sobre su trabajo en curso en el worktree compartido (archivos modificados en `lib/`, más `lib/pantallas/aviso_105.dart` sin versionar). No los leí. El veredicto tiene que repetir la corrida sobre el commit del DEV-A.
- Los 3 rojos de las corridas intermedias eran de mis pruebas, no de la app, y ya están corregidos:
  1. Un JPEG mínimo que no se decodificaba en REV-02. Lo cambié por el PNG 1 × 1 de `hu06_test.dart`.
  2. "Aplicar filtros" estaba fuera de la vista.
  3. La opción del filtro chocaba con una fila de la lista con la misma etiqueta. Ahora esa prueba usa una página vacía.

## NO VERIFICADO / fuera de esta etapa

- **TalkBack (S23):** el foco real al título de AVI-01 y al botón después de un reintento, el orden de lectura, el anuncio "Comprobando…" y la región viva de A13 con un lector de pantalla de verdad. En `flutter_test` solo se comprueban la semántica, las banderas y el orden (A13, A15). Va a la sesión del S23 (M-4 y M-8).
- **Para el S23 (M-8):** AVI-00 (el diálogo del sistema) y que la hora de la lectura de ubicación sea la del momento de pulsar. En `flutter_test` la hora la fija el doble.
- **Lado API, contra Java (M-6):** que `AVISO_105_SIMULADO` traiga `parametros.tipo`.

- **Hallazgo (a) de la M-2:** en Android 12 o superior, `forceLocationManager` usa `FUSED_PROVIDER`, que en un teléfono con Google implementa Play services. Refuerza el riesgo NO VERIFICADO del ADR-0016 (§4): la ubicación podría pasar por Google aunque la app no lo pida. No se puede ver en `flutter_test`. Se mide en la sesión del S23 con PCAPdroid, después del *endpoint*, y va al ARCH (brecha 10) vía PM.
- **Hallazgo (b1):** sin `GeolocatorLocationService` ni `FOREGROUND_SERVICE*` en el manifiesto final. Se comprueba con `apkanalyzer` cuando haya APK; en esta etapa no se compila.
- GPS real, diálogo de permiso del sistema y 10 s reales: van en `integration_test` y en la sesión del S23 (§5), más adelante.
- El lado de la API (`services/api/tests/`) no es de esta etapa.

## M-10 (9-dic): rama `hu-09-java`, contrato v1.4 §8.1 — pruebas de la API (solo `--api-java`), `flutter test` e `integration_test`

Worktree `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu09java`, rama `hu-09-java` (`hu-09` `7e939c1` + merge local de `api-java` `1e30504`; sin push). **Sin contenedores, sin compose, sin `--integracion`, sin adb.** No leí `services/api-java/` ni el código de la app. De la implementación real de la ubicación uso solo el nombre que da el informe del DEV-A (`informes/DEV-HU-09.md` §1: `UbicacionAvisoDispositivo`).

### 1. Pruebas de la API (§5, primera fila): `services/api/tests/test_hu09_aviso_105.py`, SIN CORRER

**Se omiten sin `--api-java`** (`skipif` de módulo, como N10), porque la API en Python no tiene el *endpoint*. Las consultas se arman como en HU-03 (placa) y HU-05/06 (rostro con el doble del motor y la decisión del revisor por la API). El código y el nombre de cada candidato se leen de la fuente `requisitorias-personas` del simulador, no se copian.

| Caso del contrato | Prueba |
|---|---|
| §1.1 placa habilitada: 200, `habilitado` true, `registrado_en` null, `mensaje` {placa, candidatos null}, sin código (P1); la vista previa no registra (decisión 4) | `test_get_placa_habilitada` |
| §1.1 placa sin requisitoria / no registrada → no habilitada, `mensaje` null | `test_get_placa_no_habilitada[ZZB-201, ZZZ-999]` |
| §1.1 rostro confirmado: todos los candidatos en su orden (P2 = A), `orden`, `codigo_requisitoria`, `nombre` de la fuente; sin score, `persona_ref_id` ni foto | `test_get_rostro_confirmado` |
| Rostro descartado / no concluyente → no habilitada | `test_get_rostro_no_confirmado[descartar, no_concluyente]` |
| Rostro pendiente de revisión y sin coincidencia → no habilitadas (GET y 409 en POST) | `test_get_rostro_pendiente_y_sin_candidato` |
| §1.1 fuente de personas: 503 `FUENTE_NO_DISPONIBLE` / 502 `FUENTE_RESPUESTA_INVALIDA`, sin mensaje a medias (regla 7) | `test_get_rostro_fuente_falla[error_500, malformada]` |
| §1.1 base caída → 503 `SERVICIO_NO_DISPONIBLE` (detiene `db` y la vuelve a iniciar; `disruptiva`) | `test_get_base_caida` |
| §1.2 habilitada y sin aviso: 201 {consulta_id, registrado_en con Z}; un evento; la consulta no cambia; GET después: `habilitado` false, `registrado_en` igual, `mensaje` sigue | `test_post_placa_registra_un_aviso[True, False]` |
| §1.2 rostro: 201 y ni la consulta ni la revisión cambian | `test_post_rostro_registra_y_no_cambia_la_revision` |
| §1.2 ya tiene aviso → 409 `AVISO_YA_REGISTRADO`, nada nuevo | `test_post_ya_registrado` |
| §1.2 no habilitada → 409 `AVISO_NO_HABILITADO`, nada | `test_post_no_habilitada[ZZB-201, ZZZ-999]` |
| §1.2 dos `POST` a la vez → un 201 y un 409 `AVISO_YA_REGISTRADO`, un evento | `test_post_dos_a_la_vez` |
| §1.2 cuerpo inválido (texto, número, null, vacío, `latitud`, `longitud`, otro campo, lista, no JSON) → 422 `SOLICITUD_INVALIDA`, nada, sigue habilitada | `test_post_cuerpo_invalido[8]`, `test_post_cuerpo_no_json` |
| §1.2 bitácora no escribible (E8) → 503 `SERVICIO_NO_DISPONIBLE` y **no** queda aviso | `test_post_bitacora_caida` |
| §1 otro rol (revisor, supervisor) → 403 `SIN_PERMISO` con `ACCESO_DENEGADO`, en GET y POST | `test_otro_rol[revisor1, supervisor1]` |
| §1 consulta ajena, inexistente o id no UUID → 404 `CONSULTA_NO_ENCONTRADA` "La consulta no existe", sin `ACCESO_DENEGADO` | `test_consulta_no_encontrada[ajena, inexistente, no-uuid]` |
| Sin sesión → 401 `NO_AUTENTICADO` | `test_sin_sesion[sin-token, token-invalido]` |
| §2 evento: `usuario_id`, `rol` agente, `consulta_id`, `parametros` = {ubicacion_disponible, tipo}; `motivo`, `resultado`, `score`, `captura_id` null; nunca coordenadas | `_evento_ok` en las pruebas de 201 |
| §2 `GET /v1/bitacora?tipo=AVISO_105_SIMULADO` | `test_bitacora_filtra_el_evento` |
| §1.2 `X-Id-Traza` y `no-store` en todas las respuestas; nunca la palabra prohibida | `cabeceras()` en cada respuesta revisada |

**`--collect-only`:** sin `--api-java`, **416** en `services/api/tests` (381 + 35 de HU-09); con `--api-java`, **416**. Sin contenedores, con `-rs`: sin `--api-java` las 35 se omiten con el motivo de la §8.1; con `--api-java`, por falta de `--integracion`.

**NO VERIFICADO hasta el turno de compose:** todo lo de arriba. "La API no contacta nada fuera del sistema" (§1.2) no tiene prueba de caja negra en la suite; lo cubre la red de la sesión del S23 (§4, PCAPdroid) y `test_red.py`.

### 2. `flutter test` completo en la rama integrada: **241/241**

`flutter test` desde `apps/movil` (sin `-v`), 9-dic: **241 en verde, 0 rojos** (igual que la M-9). `flutter analyze integration_test`: sin avisos.

### 3. `integration_test` para el S23 (lunes 14-dic), LISTO y SIN CORRER

Archivos nuevos en `apps/movil/integration_test/`. Cada uno trae en la cabecera los `adb` de la precondición, y la prueba **comprueba esa precondición con `Geolocator`** antes de empezar. Si no se cumple, falla sin tocar nada. La app arranca con las dependencias reales y `UbicacionAvisoDispositivo()`. La bitácora se lee por la API real, como supervisor.

| Archivo | Caso | Precondición (DEV por adb) | Qué comprueba |
|---|---|---|---|
| `hu09_a4_a5_permiso_y_lectura_test.dart` | A4, A5 (afuera) | Permiso sin pedir (`pm revoke` + `clear-permission-flags`), ubicación encendida; la persona acepta AVI-00 | Permiso `denied` (nunca pedido) en PLA-05, antes de pulsar; concedido después de AVI-00; "Obteniendo ubicación…" con "Registrar" desactivado; lectura con 5 decimales y "± N m" ≤ 10 s + 5; horas del momento; "No incluye fotos."; registro → evento `{true, placa}` sin coordenadas |
| `hu09_a6_sin_permiso_test.dart` | A6 | Permiso denegado y fijado (`user-fixed`) | Texto de sin permiso, sin coordenadas; Cancelar no registra; la segunda apertura no vuelve a pedirlo; registro → `{false, placa}` |
| `hu09_a7_gps_apagado_test.dart` | A7 (GPS apagado) | Permiso concedido, `set-location-enabled false` | "Ubicación no disponible." en ≤ 15 s, sin coordenadas ni texto de permiso; registro → `{false, placa}` |
| `hu09_a5_a7_interior_test.dart` | A5/A7 (adentro, con o sin *fix*) | Permiso concedido, ubicación encendida, lejos de ventanas | Dos aperturas: cada una resuelve en ≤ 15 s; con lectura, "± N m"; sin lectura, "Ubicación no disponible." y ninguna coordenada; horas del momento (nunca una lectura vieja); no registra |

Apoyo: `soporte_hu09.dart` (reusa `soporte_hu05.dart`: `conAgente`, `eventosDe`, `horaServidor`, `tocarVisible`).

**Fuera de `integration_test` (van al guion de DEV-A, que el TESTER verifica):** AVI-00 con "No permitir" tocado por la persona; §4, los permisos del APK (`apkanalyzer`: FINE y COARSE, **sin** BACKGROUND) y la red con PCAPdroid; el aviso de rostro desde VER-02 (H5 de HU-06), TalkBack (A13, A15), el foco del botón ⓘ y de la flecha ←, FUSED_PROVIDER (ARCH) y "Comprobando…" de 40 dp.

## Adenda M-10 (9-dic): verificación del guion `informes/DEV-HU-09-SESION-S23.md` (DEV-A, `872b010`)

Lo leí y lo comparé con el contrato v1.4 (§3 A4 a A9, §4, §5) y con mi `integration_test` (`c1bc8c9`). **No encontré nada que bloquee.** El guion cubre todo lo que la §4 pide para la sesión:
- con permiso, adentro y afuera: P5 y P7;
- sin permiso: P3 y P4;
- GPS apagado: P8;
- un aviso de placa y uno de rostro: P4 y R3;
- el segundo aviso desactivado: P4 y R4;
- los permisos del APK: 0.6;
- la red con PCAPdroid: P9.

Las placas del guion están en `semilla.json` del simulador. Las observaciones de abajo se arreglan en el guion antes del lunes; el DEV-A decide cómo.

### Qué cambia IT.1 (orden y precondiciones de mi `integration_test`)

Se arranca desde el estado de 0.10: app reinstalada y ubicación sin pedir. `flutter test` instala su build encima y los permisos no cambian. Si una precondición no se cumple, la prueba falla antes de tocar la app con el mensaje "precondición del guion: …". Eso se anota como **NO HECHO**, no como ROJO.

| Orden | Archivo | Antes (adb del DEV) | Quién y dónde |
|---|---|---|---|
| 1 | `hu09_a4_a5_permiso_y_lectura_test.dart` | Nada más que 0.10: ubicación sin pedir, `location_mode` 3 | **El humano** toca en AVI-00 "Mientras la app está en uso", con "Precisa" activada; tiene 90 s. Se corre **junto a la ventana o en el balcón**: la prueba exige una lectura (con O4 no hay red que ayude). Si no hay *fix*, es ROJO de entorno: se anota y se sigue con P7 |
| 2 | `hu09_a5_a7_interior_test.dart` | `pm grant` FINE y COARSE (ya quedan concedidos por el paso 1) | Adentro, lejos de ventanas. Sale bien con lectura o sin ella; se anota la línea `[HU-09 interior] apertura n: …` |
| 3 | `hu09_a7_gps_apagado_test.dart` | `pm grant` y `cmd location set-location-enabled false` | Después: `set-location-enabled true` y `location_mode` → 3 |
| 4 | `hu09_a6_sin_permiso_test.dart` | `pm revoke` FINE y COARSE + `pm set-permission-flags … user-set user-fixed` | Va último: IT.2 reinstala y deja todo limpio |

Comando de cada uno, sin `-v`: `flutter test integration_test/<archivo> -d <serie> --dart-define=API_URL=https://localhost:8443 --dart-define=CLAVE_PRUEBAS=$env:CLAVE_USUARIOS_PRUEBA`. Al registro va el resultado de cada archivo y las líneas `[HU-09 interior]`. Mis pruebas nunca imprimen coordenadas ni el texto de la pantalla: en los fallos solo salen booleanos, horas HH:MM y eventos de la bitácora. Eso cumple la regla de la línea 11 del guion.

### Observaciones

1. **Falta el humano en IT.1.** El guion dice que el DEV corre IT.1, en unos 15 minutos y en la PC. El paso 1 necesita al humano (AVI-00) y un lugar con *fix*. O se mueve IT.1 a después de 0.12 con el humano presente, o el paso 1 se junta con P7.
2. **`pm set-permission-flags` y `clear-permission-flags` están NO VERIFICADOS en el S23.** Si el S23 los rechaza, mi A6 queda NO HECHO. P3 y P4 cubren A6 a mano. Las dos coberturas se complementan:
   - P3/P4 prueban "No permitir" una vez: el permiso queda `denied`.
   - Mi archivo prueba el permiso denegado y fijado: `deniedForever`, sin diálogo.
3. **U2 y la tabla §9 punto 1 quedaron viejos.** Todavía proponen `MockClient`, y la respuesta 3 del LEAD ya decidió `stop api`. Riesgo de esa respuesta, NO VERIFICADO:
   - Si se detiene `api`, también falla la consulta o la apertura de VER-02. Se vería PLA-07 o un error, no el bloque gris de A13.
   - El `GET …/aviso-105` sale justo cuando aparece el resultado, así que no hay un momento práctico para detenerla entre los dos.
   - Propuesta para que decida el LEAD: rostro confirmado con el simulador `requisitorias-personas` en `error_500` (`PUT /control/modos/…`). Así el `GET` da 503 `FUENTE_NO_DISPONIBLE`, que mi prueba `test_get_rostro_fuente_falla` cubre del lado de la API. No sé si la apertura de VER-02 usa esa fuente; si la usa, tampoco sirve y queda el *fallback* a `flutter_test`.
4. **En 0.6 el guion pide más que el contrato.** La §4 solo exige FINE y COARSE, y que no esté BACKGROUND. Que no aparezcan `FOREGROUND_SERVICE`, `FOREGROUND_SERVICE_LOCATION` ni `GeolocatorLocationService` no lo pide el contrato. `geolocator_android` declara su propio servicio, y el *merge* del manifiesto puede meterlo aunque la app no lo use (NO VERIFICADO; no leí el manifiesto del DEV). Si aparece, se anota y va al LEAD y al ARCH, pero **no es ROJO del contrato**. Solo BACKGROUND es ROJO.
5. **R5 va a ver también los avisos de mi `integration_test`.** Los pasos 1, 3 y 4 registran avisos de `agente1` con ZZA-101, en consultas propias, así que no chocan con P4 ni con R3. En R5 hay que buscar el `C-xxxx` y el `V-xxxx` de la sesión, no "el último".
6. **P5 y A6.** Que Android vuelva a preguntar en otra consulta después de un "No permitir" es lo esperado. Un segundo "No permitir" lo deja en `deniedForever`; P5 indica conceder, así que no pasa.
7. **Lo que está bien:**
   - IT.2 reinstala y deja el permiso sin conceder (lección O-1).
   - En AVI-01 con lectura no hay `screencap` ni `uiautomator dump`.
   - `dumpsys location` pasa solo por el filtro de la M-37.
   - El pcap se baja solo por `adb pull`.
   - La limpieza de §8 se hace aunque algo salga ROJO.
   - Nada en el S26.

### `test/hu09_test.dart`: los 3 avisos de `flutter analyze`, limpios

- Línea 10: saqué `import 'package:flutter/foundation.dart'`. Sobraba, porque `rendering.dart` ya trae lo que usa.
- Línea 12: saqué `import 'package:flutter/services.dart'`, que no se usaba.
- Línea 1151: cambié `if (tipo != null) 'tipo': tipo` por `'tipo': ?tipo`. Arma el mismo mapa de la respuesta falsa; no es una aserción.

Ninguna aserción cambió. `flutter analyze test integration_test`: sin avisos. `flutter test test/hu09_test.dart`: 68/68.

## Turno de compose (9-dic, `-hu09java`, Java, `datos-bd-java`)

**Control previo de A13** (adenda 3; aceptado en la adenda 4). Consulta de rostro de `agente1`, confirmada por `revisor1`. Los tiempos son de punta a punta desde el arnés; un pedido normal tarda ~0,6 s.

| Fuente `requisitorias-personas` | Detalle de la consulta | `aviso-105` |
|---|---|---|
| normal | 200 (0,60 s) | 200, habilitado (0,69 s) |
| `error_500` | 200 (0,59 s) | 503 `FUENTE_NO_DISPONIBLE` (0,61 s) |
| `latencia` 5000 ms | 200 (0,59 s) | 503 `FUENTE_NO_DISPONIBLE` en **3,60 s** (~3 s en el servidor: `FUENTE_TIMEOUT_S`) |
| normal otra vez | — | 200, habilitado (0,72 s) |

**Corridas**, en segundo plano, sin cortar y sin `-l`:
- `test_hu09_aviso_105.py --api-java --integracion`: **35/35**.
- Suite api completa `--api-java --integracion`: 416 recogidas → **392 passed, 1 failed, 23 skipped**. Los 23 saltos son los del gate.

**El rojo:** `test_contrato_openapi.py::test_contrato_rutas_vigentes`. `contratos/api/openapi.json` declara `/v1/consultas/{id}/aviso-105`, como manda CONTRATO-HU-09 §6. El LEAD lo arbitró en la adenda 5: **se apartó la prueba**. La arreglé agregando la ruta con `get` y `post` a `RUTAS_VIGENTES`, con la cita del contrato. No quité ninguna aserción. Repetí solo `test_contrato_openapi.py --api-java --integracion`: **4/4**. La suite completa se repite una vez, después de la sesión del S23 y de UX.

## M-11 (10-dic): verificación del guion nuevo de DEV-A (`900e1a1`)

Comparé el guion con el contrato v1.4, con mi `integration_test` (`c1bc8c9`) y con el caso R2 de `hu05_rostro_test.dart`. Ese caso no lo cambié.

**Lo que está bien:**
- R1.0 a R1.4: motor real con la galería, permiso de cámara, carpeta interna cargada con `run-as cp` y con `r2_candidato.jpg` y `r2_sin_coincidencia.jpg`.
- En R1.2, `--plain-name "R2 · tres resultados con el recorte y el motor reales"`: el nombre es exacto y solo coincide con ese caso. Lleva `--no-uninstall`, sin `-v`.
- R2 a R4 en la misma sesión, con la revisión antes de las 24 h.
- `revisor1` elige la tarjeta por el `V-xxxx` o la hora.
- R5 busca por los ID de la sesión.
- e.3b borra la carpeta.
- Las observaciones de la adenda M-10 están aplicadas.

### BLOQUEA (hay que arreglarlo antes de la sesión): falta `--no-uninstall` en IT.1a a IT.1d

`flutter test -h` de este SDK (3.50.1) dice: `--[no-]uninstall  Whether to uninstall the app after running integration tests … (defaults to on)`. O sea que, sin la opción, **cada archivo de IT.1 desinstala la app al terminar**, y con eso se cae toda la cadena:
- Los `pm grant`, `pm revoke` y `set-permission-flags` de IT.1b, IT.1c e IT.1d fallan, porque el paquete no está instalado.
- La siguiente corrida instala una app nueva, con el permiso sin pedir. Las precondiciones de IT.1b (`whileInUse`), IT.1c (`whileInUse`) e IT.1d (`deniedForever`) no se cumplen y los tres archivos quedan **NO HECHO**.
- R1.0 (`pm grant CAMERA`) y R1.1 (`run-as`) también fallan sin la app.

**El error fue mío.** El comando que di en la adenda M-10 (`b7b0eb7`) no llevaba `--no-uninstall`, y escribí "los permisos no cambian" sin contar la desinstalación. **Arreglo:** agregar `--no-uninstall` al comando de **IT.1a, IT.1b, IT.1c e IT.1d**, igual que en R1.2. IT.2 ya desinstala y reinstala el APK normal, así que la limpieza no cambia. Mis archivos de prueba no cambian.

Comando corregido para cada archivo de IT.1: `flutter test integration_test/<archivo> -d <serie> --no-uninstall --dart-define=API_URL=https://localhost:8443 --dart-define=CLAVE_PRUEBAS=$env:CLAVE_USUARIOS_PRUEBA`, sin `-v`.

### Plan B de R1.4: posible, con una condición

Puedo crear la consulta de rostro desde la PC con el arnés de `services/api/tests`: un `POST /v1/consultas/rostro` como `agente1`, motivo "Operativo", enviado desde el contenedor de pruebas en la red interna, como en `test_hu05_rostro.py`. Desde la API saco el `V-xxxx` (`GET /v1/consultas`). Para eso hacen falta dos cosas:
1. Que el LEAD me dé ese momento del turno de compose.
2. Que yo prepare el script antes, en el scratchpad y fuera del repositorio. La imagen sale de `pruebas-rostros\dispositivo\` y la clave la lee el arnés, sin imprimirla.

**Riesgo NO VERIFICADO:** la app manda el **recorte** del rostro que hace ML Kit ("con el recorte y el motor reales"). Desde la PC iría la imagen entera, y el motor puede dar otro resultado. Si no sale `candidato`, queda como dice el guion: R2 a R4 y R2b en **NO HECHO**.

### Detalle menor

En R2, las pendientes de las suites del 9-dic en `datos-bd-java` ya van a estar vencidas el viernes o el sábado (más de 24 h), así que no aparecen en REV-01. Igual se busca por el `V-xxxx`.

## Sesión del S23 (15-dic-2026, M-12 a M-14)

La evidencia de las pruebas en el teléfono, los pasos manuales y la limpieza está en el [informe de DEV-A, §8](DEV-HU-09.md#8-sesión-del-s23-15-dic-2026-m-12) (`0a2902f`). El alcance y los arbitrajes se registraron en las adendas 1 a 6 de la M-12 y la adenda 1 de la M-13 del [encargo HU-09](../docs/contratos/ENCARGO-HU-09.md).

| Cambio en pruebas | Arbitraje y estado |
|---|---|
| `d74f597` · `unAviso` valida `ocurrido_en` como fecha y hora ISO y aplica la misma expresión de coordenadas al resto del evento. | IT.1a quedó **ROJO de la prueba**. El LEAD arbitró «se apartó la prueba» porque el filtro confundió los segundos fraccionarios con una coordenada. La revisión de la bitácora confirmó el cumplimiento de §2. El cambio fue aceptado en la adenda 2 y el análisis quedó limpio. **IT.1a no se repitió tras la corrección**. P3, P5 y P7 aportan la comprobación manual acordada. |
| `f38d7bd` · Las dos comprobaciones de permiso de IT.1d esperan `denied`, que es lo que devuelve `Geolocator.checkPermission()` ante un permiso no concedido en la versión fijada. Las marcas del permiso fijado se comprueban por ADB. | El LEAD arbitró «se apartó la prueba» por la precondición original. El análisis quedó limpio. **IT.1d quedó NO HECHO** porque, tras corregir la precondición de permiso, la única repetición se detuvo con el servicio de ubicación apagado. La causa del apagado quedó sin determinar. P3/P4 cubren la negativa manual. El caso de permiso denegado y fijado sigue **NO VERIFICADO**. |
| `fa92157` · BIT-01 exige la ausencia de «PA 24» y conserva las comprobaciones del título «Filtros» y sus cuatro filtros (M-14, CONTRATO-HU-07 v8). | Entrega TESTER aceptada por el LEAD. En la corrida aislada de `hu03_hu07_test.dart`, 49 pruebas pasaron. El único rojo fue el esperado, por la etiqueta aún visible antes del cambio de DEV-A. |

**P9.** El LEAD arbitró el rojo con v1.5 como «el contrato no lo decía». La excepción por telemetría de ML Kit se aprobó mediante la opción A del humano y P9 quedó **OK con v1.7**. Se conserva el rojo contra v1.5 en el registro. La evidencia de red está en el informe de DEV-A. La subida automática observada durante el aviso queda para el ARCH (ADR-0017, brecha 10).

**UX.** El LEAD aceptó la revisión `61eb49b` con cero bloqueos y la medición de 33 dp durante «Comprobando…». La observación de PLA-05 sobre la posición de «Nueva consulta» quedó registrada como mejora estimada para otro cierre.

### Pendientes para el veredicto

- **TalkBack** en el S23 para A13, A15, ⓘ y ←. Para A13 y A15 se conserva la evidencia de `flutter_test`.
- **A6.** Permiso denegado y fijado, por IT.1d **NO HECHO**. El humano resolvió el permiso «Aproximada» en la adenda 2 de la M-13. CONTRATO-HU-09 v1.8 §4.1 punto 6 lo acepta como concedido. Su comportamiento en el S23 sigue **NO VERIFICADO**.
- **A7.** Interior profundo y GPS encendido sin respuesta en 10 s, ambos **NO VERIFICADO**. La adenda 2, conforme a v1.6, trasladó IT.1b, P5 y P7 al puesto de la PC. El caso de GPS apagado tiene cobertura en IT.1c y P8.
- **Red.** Contenido del tráfico cifrado, incluida la ausencia de ubicación en la telemetría de ML Kit, y red fuera de la ventana de P7, **NO VERIFICADO**. La parada de PCAPdroid después de AVI-02 y la cobertura del final del aviso quedaron sin confirmar.
- **FUSED.** Tráfico de Google Play services **NO VERIFICADO** (F1 fuera del alcance). Proveedor usado en P7 **NO VERIFICADO** (F2 **NO HECHO**).

El humano confirmó vía PM que las fotos tomadas durante la sesión fueron solo de placas. El pendiente sobre uso de la cámara con una cara queda cerrado, según la actualización de la adenda 6 de la M-12.

### M-16 (CONTRATO-HU-07 v9)

En `hu03_hu07_test.dart`, ocho casos de etiquetas recorren BIT-01 y BIT-02 por separado. Cubren los seis valores nuevos, `no_concluyente` en ambos tipos de evento y el valor desconocido. Cada caso exige el texto visible y comprueba que no aparezca el código de resultado. Otros dos casos comprueban la ausencia de resultado y las cuatro opciones del filtro. Se agregó a la prueba existente de BIT-02 la comprobación del rótulo «Código de error».

Corrida del archivo antes del cambio de DEV-A: **52 verdes y 16 rojos esperados**, todos en las etiquetas de resultado de la v9. Pasaron las comprobaciones de resultado nulo, filtro y código de error. El total previsto de Flutter es **259 casos**.

### M-17 (CONTRATO-HU-07 v10)

Cinco casos en `hu03_hu07_test.dart` comprueban el texto exacto de los motivos del catálogo en BIT-02, incluido «Intervención policial» y el formato «Otro: <texto>». El total previsto de Flutter pasa a **264 casos**.

Corrida del archivo antes del cambio de DEV-A: **72 verdes y 1 rojo esperado**, en la comprobación de «Intervención policial». Los otros cuatro motivos pasaron.

### Suite completa pendiente, una sola vez

Ejecutar en orden, sobre el commit definitivo de `hu-09-java`, tras el aviso expreso del LEAD en una M-n. Las tres tandas de pytest se ejecutan desde la raíz de `Movil_Buscador-hu09java`, en segundo plano y sin cortar la corrida. El LEAD prepara y restaura el turno. El arnés usa la red interna y, durante el turno autorizado, aplica las configuraciones de prueba propias de las suites. Guardar los XML fuera del repositorio. Si hay un rojo o un conteo distinto al esperado, informar al LEAD antes de avanzar a la tanda siguiente.

| Orden | Suite | Total esperado (verdes / rojos / omitidas) | Compose necesario |
|---|---|---|---|
| 1 | API Java | 416 (393 / 0 / 23) | `infra/docker-compose.yml` + `infra/docker-compose.fotos.yml` + `services/api-java/docker-compose.java.yml`, con `infra/.env`, NGINX en `https://localhost:8443`, motor con galería sintética y BD en `datos-bd-java`. |
| 2 | Simuladores | 147 (136 / 0 / 11) | Mismo turno. Necesita el simulador en la red interna; su arnés usa base + override Java para las llamadas al compose y omite el de fotos en esas llamadas. Mantener el servicio levantado por el LEAD. |
| 3 | Motor (aplica al turno con motor real) | 13 (13 / 0 / 0) | Mismo turno, con los tres archivos del paso 1 y la galería sintética del motor. |
| 4 | Flutter, pruebas | 264 (264 / 0 / 0) | Ninguno. Ejecutar en `apps/movil`, sin teléfono. |
| 5 | Flutter, análisis | 0 incidencias | Ninguno. Ejecutar en `apps/movil`. |

Las referencias de conteo son la corrida de HU-09 del 9-dic y la comprobación de OpenAPI en `6a9232b` para la API, [TESTER-API-JAVA §6.3](TESTER-API-JAVA.md#63-corridas---api-java-t2-b) para simuladores y motor, y los 241 casos de Flutter documentados arriba más los 18 de M-16 y los cinco de M-17. M-14 cambia una expectativa existente.

Comandos para PowerShell. Definir `PROXY_DISPONIBLE` en el entorno de la misma sesión de PowerShell que ejecutará pytest. Ejecutar una línea por llamada, en el directorio de trabajo indicado.

```powershell
$env:PROXY_DISPONIBLE = '1'
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -m pytest services/api/tests --integracion --api-java --url-base https://localhost:8443 -p no:cacheprovider -q -rfEs --junitxml="$env:TEMP/hu09-suite-api-java.xml"
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -m pytest services/simuladores/tests --integracion --api-java -p no:cacheprovider -q -rfEs --junitxml="$env:TEMP/hu09-suite-simuladores.xml"
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -m pytest services/motor/tests --integracion --api-java -p no:cacheprovider -q -rfEs --junitxml="$env:TEMP/hu09-suite-motor.xml"
```

En `apps/movil`, con el SDK 3.50.1:

```powershell
C:/Programas_Portables/flutter_3.50.1/flutter/bin/flutter.bat test
C:/Programas_Portables/flutter_3.50.1/flutter/bin/flutter.bat analyze
```
