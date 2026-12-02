# TESTER — HU-09 (Avisar al 105, simulado): pruebas de la app (M-1 y M-2)

**Base:** CONTRATO-HU-09 v1.1 (aprobado, `58b2a23`); ENCARGO-HU-09 M-1, M-2 (`1c9177a`) y M-3 (`9810e95`).
**Rama:** `hu-09`, worktree `Movil_Buscador-hu09`. **Rutas tocadas:** solo `apps/movil/test/` e `informes/TESTER-HU-09.md`.
**Leído de la app:** solo `lib/bordes/` y `lib/api/`.

## Qué hay

| Archivo | Qué es |
|---|---|
| `apps/movil/test/hu09_test.dart` | A1 a A12, A14 y A15 (§3) y BIT-01/BIT-02 (§2) en `flutter_test`, de caja negra. |
| `apps/movil/test/soporte/dobles_hu09.dart` | `UbicacionFalsa` (implementa `UbicacionAviso` de §3.1, cuenta permisos y lecturas y guarda cada `tiempoMaximo`); `CamaraRostroFalsa` (solo para llegar a ROS-05); `EntornoAviso` (`Dependencias` con `ubicacion` y `camaraRostro`); `AvisoFalso` (`GET`/`POST /v1/consultas/{id}/aviso-105` con las formas de §1: 200, 201, 409 `AVISO_YA_REGISTRADO`, 409 `AVISO_NO_HABILITADO`). |
| `apps/movil/test/repositorio_test.dart` | §3.1: `package:geolocator` solo se importa en `lib/bordes/` (se agregó al `grep` de imports). `geolocator` pasa de "prohibido" a "esperado" en `pubspec.yaml` (ADR-0017, §3.1). |

**A13 no se escribió.** La M-3 lo deja en revisión de contrato (v1.2 PROPUESTA). Queda un comentario en su lugar; lo escribo cuando el LEAD avise.

## Caso del contrato → prueba

| Caso | Pruebas (`hu09_test.dart`) |
|---|---|
| A1 | PLA-05 con `habilitado=true` → botón habilitado (con `GET …/aviso-105` y el token del agente, sin POST); VER-02 "confirmar" → botón; `habilitado=false` → sin botón. |
| A2 | Sin botón en: PLA `sin_requisitoria`, `placa_no_registrada`, PLA-07; VER-02 pendiente, descartada, no concluyente y vencida; ROS-05 (con `CamaraRostroFalsa`); REV-02 y REV-04 del revisor. |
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
| A13 | **Pendiente (M-3).** |
| A14 | Las coordenadas no aparecen en ninguna solicitud (URL ni cuerpo), en el `AlmacenSeguro`, en `debugPrint` ni en la pantalla fuera de AVI-01; el cuerpo del POST tiene solo `ubicacion_disponible`. |
| A15 | `androidTapTargetGuideline` (48 × 48); en el orden de lectura hay un encabezado antes de "SIMULACIÓN", y "SIMULACIÓN" va antes del mensaje. |
| §2 BIT | "Aviso simulado al 105" en lugar de `AVISO_105_SIMULADO`; detalle "Ubicación disponible: sí/no" sin coordenadas ni Score; el filtro "Tipo" lo ofrece y pide `tipo=AVISO_105_SIMULADO`. |

## Cómo se corre

```
cd apps/movil
flutter test test/hu09_test.dart test/repositorio_test.dart
```
(SDK fijado 3.50.1. Sin `-v`: imprime la clave.)

## Corrida del 2026-12-02 (M-2)

- Borde del DEV `3e567ef` (más `fe319e0`): coincide con §3.1 (`PermisoUbicacion`, `LecturaUbicacion`, `UbicacionAviso`, `Dependencias.ubicacion` opcional).
- **Resultado: 61/61 en verde**, de los cuales 32 son de `hu09_test.dart` y el resto de `repositorio_test.dart`.
- **Ojo, NO es una corrida de entrega.** Las pantallas del DEV-A **no tienen commit**: corrí sobre su trabajo en curso en el worktree compartido (archivos modificados en `lib/`, más `lib/pantallas/aviso_105.dart` sin versionar). No los leí. El veredicto tiene que repetir la corrida sobre el commit del DEV-A.
- Los 3 rojos de las corridas intermedias eran de mis pruebas, no de la app, y ya están corregidos:
  1. Un JPEG mínimo que no se decodificaba en REV-02. Lo cambié por el PNG 1 × 1 de `hu06_test.dart`.
  2. "Aplicar filtros" estaba fuera de la vista.
  3. La opción del filtro chocaba con una fila de la lista con la misma etiqueta. Ahora esa prueba usa una página vacía.

## NO VERIFICADO / fuera de esta etapa

- **Hallazgo (a) de la M-2:** en Android 12 o superior, `forceLocationManager` usa `FUSED_PROVIDER`, que en un teléfono con Google implementa Play services. Refuerza el riesgo NO VERIFICADO del ADR-0016 (§4): la ubicación podría pasar por Google aunque la app no lo pida. No se puede ver en `flutter_test`. Se mide en la sesión del S23 con PCAPdroid, después del *endpoint*, y va al ARCH (brecha 10) vía PM.
- **Hallazgo (b1):** sin `GeolocatorLocationService` ni `FOREGROUND_SERVICE*` en el manifiesto final. Se comprueba con `apkanalyzer` cuando haya APK; en esta etapa no se compila.
- GPS real, diálogo de permiso del sistema y 10 s reales: van en `integration_test` y en la sesión del S23 (§5), más adelante.
- El lado de la API (`services/api/tests/`) no es de esta etapa.
