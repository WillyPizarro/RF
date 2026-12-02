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
