# Informe DEV-A — HU-09 Aviso simulado al 105 (parte app)

**Contrato:** `docs/contratos/CONTRATO-HU-09.md` **v1.3** (v1.2 aprobada por el humano con sus agregados; v1.3 suma `parametros.tipo`). Lo de la v1.2 y la v1.3 está en la §0.
**Encargo:** `docs/contratos/ENCARGO-HU-09.md`, M-1 a M-6.
**Rama:** `hu-09` (worktree `Movil_Buscador-hu09`), sin push ni merge.
**Commits DEV:** `3e567ef` (borde y `openapi.json`), `fe319e0` (manifiesto, M-2 b1), `eb6762b` (pantallas y bitácora), `b7d6eba` (informe), `15d715f` (v1.2 y v1.3, M-5 y M-6) y el de esta actualización del informe.
**En esta etapa no hubo contenedores, compose, adb ni APK.** No leí ni corrí `apps/movil/test/` ni `integration_test/`.

## 0. v1.2 y v1.3 (M-5 y M-6, commit `15d715f`)

- **A13 (v1.2 aprobada):**
  - El texto del bloque es "No se pudo preparar el aviso simulado al 105; intente nuevamente".
  - En la carga inicial el bloque **no** tiene `liveRegion`; solo lo tiene después de un "Reintentar" que vuelve a fallar.
  - Mientras reintenta, el bloque se queda, se ve "Comprobando…" (anunciado con `liveRegion`) y "Reintentar" está desactivado.
  - Si el reintento sale bien y hay botón, el foco pasa a "Avisar al 105 (simulado)". Usé un `FocusNode`, para lo que agregué `focusNode` a `Boton`. Que TalkBack lo siga **no está verificado**: se ve en el S23.
  - "Reintentar" mide al menos 48 × 48 y su etiqueta semántica es "Reintentar, aviso al 105 (simulado)". El texto visible sigue siendo "Reintentar".
- **A16 a A19:** ya estaban así en `eb6762b`. El tiempo de 15 s ahora es una sola constante para el `GET` y el `POST`.
- **✕ a la izquierda del título** en AVI-01 a AVI-03, como en el wireframe. El orden de lectura sigue siendo título → ✕ (`OrdinalSortKey`), así que el título se lee primero (A15). AVI-00 es el diálogo del sistema y no tiene encabezado de la app.
- **Botón "Aviso simulado registrado · hh:mm":** el texto desactivado pasa a `Colores.tenue` (#5B6470 sobre #E3E7EC, contraste de unos 5:1). Agregué `colorTextoDeshabilitado` a `Boton`; el resto de la app no cambia.
- **BIT-02 (v1.2 y v1.3):** el campo "ID de la consulta" va solo en `AVISO_105_SIMULADO`. Muestra `C-` y los últimos 4 caracteres si `parametros.tipo` es `placa`, y `V-` y los últimos 4 si es `rostro`. Si `tipo` falta o trae otro valor, muestra el `consulta_id` completo, sin prefijo. `RegistroBitacora` gana dos campos opcionales: `consultaId` y `tipoConsulta`.
- **`openapi.json`:** sin cambios. `Registro.parametros` es un objeto genérico (`additionalProperties: true`) y no describe campos por evento.
- **Arnés propio (fuera del repo), 8 casos verdes.** A los 6 de antes se suman:
  - A13 completo: bloque sin `liveRegion`, "Comprobando…" con el botón desactivado, `liveRegion` después del reintento fallido, foco después del reintento bueno, y 48 × 48 con la etiqueta pedida.
  - A15: orden de lectura título → ✕ → "SIMULACIÓN" → mensaje, y el ✕ a la izquierda.
  - BIT-02 con `placa` → C-0118, `rostro` → V-0118, sin `tipo` y con otro `tipo` → `consulta_id` completo.
  - VER-02 desactivado y VER-02 con el bloque gris.
- **Capturas rehechas (17)** en `C:\Willy\Trabajo\MININTER\flutter-capturas\hu09\`:
  - nuevas: `VER-02-desactivado`, `VER-02-A13-error-vista-previa`, `PLA-05-A13-comprobando`, `PLA-05-cargando` y `AVI-01-obteniendo-ubicacion`;
  - rehechas: todas las demás, con el ✕ a la izquierda, el texto nuevo de A13 y el contraste nuevo.

## 1. Qué implementé

### Borde de la ubicación (§3.1)
- `apps/movil/lib/bordes/ubicacion.dart`: `PermisoUbicacion`, `LecturaUbicacion` (`latitud`, `longitud`, `precisionM`, `hora`) y `UbicacionAviso` (`asegurarPermisoUbicacion`, `leerUnaVez({required Duration tiempoMaximo})`), con los nombres exactos. Lo exporta `bordes.dart`.
- `Dependencias.ubicacion` es opcional, como `camaraRostro`. Si es `null`, AVI-01 dice "Ubicación no disponible." y no pide permiso.
- `UbicacionAvisoDispositivo`, en `dispositivo.dart`:
  - **Permiso:** usa `Geolocator.checkPermission`. Si está concedido, devuelve `concedido`. Si está `deniedForever`, devuelve `denegado` sin preguntar. Si no, llama a `requestPermission` (AVI-00). Es el mismo patrón que el borde de la cámara.
  - **Lectura:** si el servicio de ubicación está apagado, devuelve `null`. Si no, hace **una** llamada a `getCurrentPosition(AndroidSettings(forceLocationManager: true, accuracy: best, timeLimit: tiempoMaximo))`. Nunca usa `getLastKnownPosition`. Cualquier excepción devuelve `null` y no se registra en ningún lado.
  - Solo la usa `lib/main.dart`.

### Versión de `geolocator`
`geolocator: 14.1.2`, fijada sin rango en `pubspec.yaml`. En `pubspec.lock`, la dependencia transitiva es `geolocator_android` 5.2.1. El `pubspec.lock` solo agrega paquetes: no cambió ninguna versión existente.

### `grep` de la §3.1
```
$ grep -rn "package:geolocator" apps/movil/lib
apps/movil/lib/bordes/dispositivo.dart:8:import 'package:geolocator/geolocator.dart';
```
La palabra prohibida (regla 1) no aparece, buscada con `grep -rni`, en `apps/movil/lib`, `openapi.json`, el manifiesto ni este informe.

### Manifiesto (`android/app/src/main/AndroidManifest.xml`)
- Agregué `ACCESS_FINE_LOCATION` y `ACCESS_COARSE_LOCATION`.
- Saqué con `tools:node="remove"`:
  - `ACCESS_BACKGROUND_LOCATION`;
  - `FOREGROUND_SERVICE` y `FOREGROUND_SERVICE_LOCATION` (M-2 b1). Ningún plugin los declara hoy; quedan por si alguno los mete;
  - el servicio `com.baseflow.geolocator.GeolocatorLocationService` (`foregroundServiceType=location`, M-2 b1).
- **El manifiesto final del APK no está comprobado.** Se comprueba con `apkanalyzer manifest print` cuando haya APK. En esta etapa no se compila.

### `contratos/api/openapi.json` (§6)
- `GET /v1/consultas/{id}/aviso-105`: responde 200 con `VistaAviso105`. Los errores son 401, 403 (`SIN_PERMISO`), 404 (`CONSULTA_NO_ENCONTRADA`), 502 (`FUENTE_RESPUESTA_INVALIDA`) y 503 (`FUENTE_NO_DISPONIBLE` o `SERVICIO_NO_DISPONIBLE`). Todos los errores usan `ErrorRespuesta`.
- `POST /v1/consultas/{id}/aviso-105`: el cuerpo es `SolicitudAviso105` (`ubicacion_disponible` booleano, `additionalProperties: false`). Responde 201 con `RespuestaAviso105`. Los errores son 401, 403, 404, 409 (`AVISO_YA_REGISTRADO` o `AVISO_NO_HABILITADO`), 422 (`SOLICITUD_INVALIDA`) y 503 (`SERVICIO_NO_DISPONIBLE`).
- Esquemas nuevos: `VistaAviso105`, `MensajeAviso105`, `CandidatoAviso105`, `SolicitudAviso105` y `RespuestaAviso105`.
- `AVISO_105_SIMULADO` se sumó al `tipo` de `GET /v1/bitacora`.
- El archivo pasa `openapi-spec-validator`. Mantiene el formato del archivo (`indent=2`, UTF-8, LF) y el único cambio en líneas existentes es la coma después de `CAPTURA_VISTA`.
- **Efecto esperado (§8):** `test_contrato_openapi.py` de la API en Python falla en `hu-09`, porque la API en Python no tiene estas rutas.

### App (§3)

| # | Dónde | Cómo |
|---|---|---|
| A1, A2 | `pantalla_placa.dart`, `pantalla_verificaciones.dart`, `aviso_105.dart` (`SeccionAviso105`) | La sección solo existe en PLA-05 (`con_requisitoria`) y en VER-02 con decisión `confirmar`, y solo ahí se pide el `GET …/aviso-105`. El botón secundario "Avisar al 105 (simulado)" aparece solo si `habilitado` es `true`. Si es `false` y no hay `registrado_en`, no hay botón. El revisor (REV-02, REV-04) no cambió. |
| A3, A11 | `SeccionAviso105` | Si `registrado_en` no es nulo, el botón aparece desactivado con "Aviso simulado registrado · hh:mm" (hora local). Un 409 `AVISO_YA_REGISTRADO` vuelve al resultado, que repite el `GET` y lo muestra así. |
| A4, A6 | `SeccionAviso105._alPulsar` | `asegurarPermisoUbicacion()` se llama solo al pulsar el botón, y a lo sumo una vez por consulta. El resultado se recuerda en `ControladorSesion.permisosUbicacionPorConsulta`, en memoria y solo durante ese montaje de la app. |
| A5, A7 | `PantallaAviso105._leer` | Se hace una lectura por apertura de AVI-01, con `leerUnaVez(tiempoMaximo: 10 s)` y además un `timeout` de 10 s en la app. Si la lectura falla o lanza una excepción, se muestra "Ubicación no disponible.". Mientras tanto se ve "Obteniendo ubicación…" y "Registrar aviso simulado" está desactivado. Las coordenadas van con 5 decimales, "± N m" (redondeado) y la hora de la lectura. |
| A8 | AVI-01 | De arriba abajo: la tarjeta azul "SIMULACIÓN", "Mensaje que se enviaría", la ubicación y luego el contenido según el tipo. Placa: "Placa: …". Rostro: "Posible coincidencia — requiere revisión" una vez y luego cada candidato en su orden, con "Candidato N de M" solo si hay más de uno. Después van el ID, la fecha y hora y "No incluye fotos.". No hay ninguna imagen. |
| A9 | AVI-01 | "Cancelar", "✕" y Atrás vuelven al resultado sin registrar nada. |
| A10 | AVI-02 | Muestra "Aviso simulado registrado", "No se envió nada a ninguna central. Quedó en la bitácora.", "<ID> · hh:mm" y el botón "Volver al resultado". |
| A12 | AVI-03 (gris) | Un 503, otro 5xx, otro 4xx, la falta de red o el tiempo agotado muestran "No se pudo registrar el aviso simulado; intente nuevamente.", con "Reintentar" (repite el `POST` con el mismo `ubicacion_disponible`) y "Volver" (al resultado). Nunca dice que se registró. |
| A13 (v1.2 propuesta) | `SeccionAviso105` y `_BloqueErrorVista` | Si el `GET` falla (cualquier estado distinto de 200, cuerpo con otra forma, sin red o tiempo agotado), en lugar del botón va el bloque gris "No se pudo completar la operación; intente nuevamente" con "Reintentar", y el resultado se sigue viendo igual. AVI-01 usa el `mensaje` de ese mismo `GET`. **Está aislado en un solo lugar** para ajustarlo cuando se apruebe la v1.2. |
| A14 | `PantallaAviso105` | La lectura vive solo en el estado de AVI-01. Se borra al pasar a AVI-02 o AVI-03 y al cerrar. No se guarda, no se registra y no viaja: el `POST` lleva solo `{"ubicacion_disponible": true\|false}`. |
| A15 | AVI-01 a AVI-03 | El título "Aviso al 105 (simulado)" es lo primero del árbol de accesibilidad y está marcado como encabezado. La tarjeta "SIMULACIÓN" va antes que el mensaje. Los botones miden 48 de alto o más (`Boton`, `BotonIcono`). Ver §3. |
| §2 bitácora | `pantalla_bitacora.dart` | La etiqueta es "Aviso simulado al 105", también en el filtro por tipo. En BIT-02, si el evento es `AVISO_105_SIMULADO`, se muestra "Ubicación disponible: sí/no", sin coordenadas. |

Archivos de la app que cambiaron: `api/modelos.dart` (`VistaAviso105`, `CandidatoAviso105`, `RegistroAviso105`; `ResultadoPlaca.consultaId`; `RegistroBitacora.ubicacionDisponible`), `app.dart`, `sesion/ambito.dart`, `sesion/controlador_sesion.dart`, `pantallas/aviso_105.dart` (nuevo), `pantallas/pantalla_placa.dart`, `pantallas/pantalla_verificaciones.dart` y `pantallas/pantalla_bitacora.dart`.

## 2. Cómo se prueba a mano

- `flutter analyze lib` no da ningún problema.
- Armé un arnés `flutter_test` **propio y fuera del repo**: un paquete aparte en el scratchpad de la sesión, que depende de `apps/movil` por `path`. No es la prueba del TESTER. Usa un `MockClient` con las formas de la §1 y un doble de `UbicacionAviso`, y pasaron sus 6 casos:
  1. **Placa:** sin pedir permiso antes de pulsar, el permiso se pide una vez y la lectura se hace una vez. AVI-01 muestra coordenadas, placa y "No incluye fotos.", sin código de requisitoria. El `POST` lleva solo `{"ubicacion_disponible": true}`. Después va AVI-02, y al volver, el botón está desactivado con la hora. Ningún cuerpo lleva coordenadas.
  2. **Sin permiso:** se ve el texto de A6. "Cancelar" y "✕" no generan `POST` y el permiso no se vuelve a pedir. Si el GPS no responde, se ve "Ubicación no disponible.". Un `POST` 503 lleva a AVI-03, y "Reintentar" vuelve a mandar `false`.
  3. **409 `AVISO_YA_REGISTRADO`:** se vuelve al resultado con el botón desactivado. Con `sin_requisitoria` no hay ningún `GET …/aviso-105`.
  4. **A13:** un `GET` 503 muestra el bloque gris en lugar del botón y el resultado se ve completo.
  5. **VER-02 confirmada con 3 candidatos** (desordenados en la respuesta): se muestran en el orden correcto, cada uno con "Candidato N de 3", y sin placa.
  6. **Bitácora:** BIT-01 muestra la etiqueta y BIT-02 "Ubicación disponible: sí", sin coordenadas.
- **Capturas para el UX**, en `C:\Willy\Trabajo\MININTER\flutter-capturas\hu09\`: `PLA-05-boton`, `PLA-05-desactivado`, `PLA-05-A13-error-vista-previa`, `VER-02-boton`, `AVI-01-placa-con-ubicacion`, `AVI-01-sin-permiso`, `AVI-01-ubicacion-no-disponible`, `AVI-01-rostro-3-candidatos`, `AVI-02-registrado`, `AVI-03-no-se-pudo`, `BIT-01-aviso` y `BIT-02-aviso`. Los símbolos ✕, ← y ⓘ salen como recuadros porque la fuente del arnés (Roboto) no los trae; en el teléfono se ven bien, igual que en las capturas de HU-05. **AVI-00** es el diálogo del sistema y no se captura en `flutter_test`: va en la sesión del S23.

No hay variables de entorno nuevas, ni migraciones, ni nuevas `--dart-define`.

## 3. Decisiones internas visibles para revisar (el contrato no las fija)

No las tomo como cerradas. Si alguna no corresponde, se cambia.

1. **ID en el mensaje:** "C-" y los últimos 4 caracteres para la placa, y "V-" y los últimos 4 para el rostro, como en los wireframes (C-0118, V-0005) y en `numeroCorto` de HU-06.
2. **"Fecha y hora" del mensaje:** la hora del teléfono al abrir AVI-01 (`clock.now()`).
3. **Tiempo máximo de los pedidos:** 15 s para el `POST`, igual que el envío de rostro. Pasado ese tiempo, AVI-03. También 15 s para el `GET`; pasado ese tiempo, el bloque de A13.
4. **409 `AVISO_NO_HABILITADO` en el `POST`:** el contrato no dice qué ve la app. Vuelvo al resultado, que repite el `GET` y queda sin botón. No uso AVI-03, porque "intente nuevamente" no serviría.
5. **201 con un cuerpo de otra forma:** lo trato como AVI-03, igual que cualquier respuesta con otra forma en la app. El `GET` siguiente muestra el aviso como registrado.
6. **Si `asegurarPermisoUbicacion()` lanza una excepción:** "Ubicación no disponible." (no digo "sin permiso", porque no se sabe), y cuenta como el único pedido de esa consulta.
7. **Permiso entre consultas:** en Android, después de **una** negativa el estado sigue siendo `denied` y el sistema vuelve a preguntar en **otra** consulta. A6 se cumple, porque solo se pide una vez por consulta. Es el mismo comportamiento que la cámara.
8. **A15, "el foco va al título":** el título es el primer nodo y es encabezado, pero en Flutter la app no mueve el foco de TalkBack por código sin un cambio de ruta. Se verifica con TalkBack en el S23.
9. **`ResultadoPlaca.consultaId` es opcional:** si una respuesta de placa no trae `consulta_id`, PLA-05 muestra el bloque de A13 en lugar del botón, nunca lo oculta en silencio. Así no cambia nada en las pruebas de HU-03 que no mandan el id.

## 4. Riesgo NO VERIFICADO del ADR-0016 (§4) y hallazgos de `geolocator`

- **(a) Riesgo NO VERIFICADO, reforzado por lo que vi en el código:** según el código nativo de `geolocator_android` 5.2.1 (`LocationManagerClient.determineProvider`), con `forceLocationManager: true` y Android 12 o superior el plugin pide la ubicación a `LocationManager.FUSED_PROVIDER` si está habilitado. Solo usa `GPS_PROVIDER` si no lo está. En un teléfono con Google, como el S23, ese proveedor del sistema lo implementa Google Play services, que puede usar Wi-Fi y antenas y mandar datos a Google según "Precisión de la ubicación de Google". Por eso `forceLocationManager` **no** garantiza que la ubicación no pase por Google. El LEAD lo lleva al ARCH (brecha 10) vía PM. Se mide en el S23 con PCAPdroid, después del *endpoint*. Si el ARCH pide `GPS_PROVIDER` explícito, será un contrato v1.2 o posterior (M-2).
- **(b2)** `geolocator_android` mete `com.google.android.gms:play-services-location:21.2.0` en el APK. Por decisión del LEAD (M-2), **no** se excluye por ahora. Va al ARCH junto con (a).
- **Logs:** el código nativo del plugin solo registra mensajes del ciclo de vida del servicio (`Log.d`), nunca coordenadas. La app no registra nada de la ubicación.

## 5. ¿Puede dejar desactualizado el arnés de pruebas?

- **`apps/movil/test/` (TESTER):** `ResultadoPlaca` y `RegistroBitacora` ganan campos **opcionales**: no rompen ningún constructor. Una prueba de PLA-05 con `con_requisitoria` que no tenga una ruta para `GET …/aviso-105` en su `MockClient` va a ver ahora el bloque gris de A13 debajo del resultado, en lugar de nada. Si alguna prueba de HU-03 o HU-06 compara toda la pantalla o cuenta las llamadas, el `GET` nuevo puede cambiar su resultado.
- **`services/api/tests/` (Python):** `test_contrato_openapi.py` falla en `hu-09` por el cambio de `openapi.json` (§8, esperado).

## 6. M-37: proveedores de ubicación del S23 antes y después de O4 (`dumpsys location` filtrado)

Hecho el **jueves 3-dic-2026** (el bloque del S23 se adelantó por la M-40), al final de la sesión de HU-05/06 y con el S23 (SM-S918B) todavía conectado. Horas en UTC (local = UTC − 5).

**Cómo:** `adb shell dumpsys location`, pasado por un filtro **antes** de mostrarlo: de cada sección `<proveedor> provider` salen solo los nombres de paquete o componente de las líneas del servicio que lo implementa, y `enabled` / `allowed`. Se descarta toda línea con una ubicación (`Location[`, "last location", latitud, longitud o un decimal largo). No se guardó la salida de `dumpsys` en ningún archivo y aquí no hay ninguna coordenada. El estado de los ajustes de **antes** lo miró el humano en Ajustes › Ubicación › Servicios de ubicación y lo dictó por el PM; O4 lo aplicó él.

| | Antes de O4 (03:32:46Z) | Después de O4 (03:36:57Z) |
|---|---|---|
| Paquete de `fused` | `com.google.android.gms` (`com.google.android.location.fused.FusedLocationService`) | El mismo: `com.google.android.gms` (`…fused.FusedLocationService`) |
| Paquete de `network` | `com.google.android.gms` (`com.google.android.location.network.NetworkLocationService`) | El mismo: `com.google.android.gms` (`…network.NetworkLocationService`) |
| `gps` y `passive` | Sin paquete en su sección (**no determinado** con este filtro) | Igual |
| Estado de los proveedores en `dumpsys` | **No anotado** (el filtro de la primera pasada no sacaba `enabled` / `allowed`) | `fused`: `enabled=true`, `allowed=true`. **`network`: `enabled=false`, `allowed=false`**. `gps` y `passive`: `enabled=true`, `allowed=true` |
| "Precisión de la ubicación de Google" | **Activado** (dictado por el humano) | Apagado por el humano (O4) |
| Búsqueda de Wi-Fi | **Activado** (dictado por el humano) | Apagado por el humano; por adb, `wifi_scan_always_enabled` = 0 |
| Búsqueda de Bluetooth | **Desactivado** (confirmado por el humano, 22:37 local) | Apagado; por adb, `ble_scan_always_enabled` = 0 |

**Lo que se ve, sin interpretar más:**

- En el S23, `fused` **es de Google Play services** (`com.google.android.gms`), antes y después de O4. O4 no cambia quién lo implementa.
- `network` también es de Google Play services; después de O4 queda **deshabilitado** (`enabled=false`, `allowed=false`). `fused` sigue habilitado.
- En la sección de `network` de la primera pasada salió además el nombre `com.google.android.as`; en la segunda no. No lo atribuyo: el filtro toma nombres de paquete de varias líneas de la sección y ese puede ser de un cliente, no del servicio.
- `location_mode` = 3 después de O4 (la ubicación del teléfono sigue encendida).
- No es una medición de tráfico: eso va en la sesión de HU-09, como dice la M-37.
- El S23 queda **con O4 aplicado**, como los demás teléfonos del piloto.

## 7. M-10 (9-dic-2026, contrato v1.4 §8.1): rama `hu-09-java`

Worktree `Movil_Buscador-hu09java`, rama `hu-09-java`, sin push. Sin compose, `adb` ni APK. No toqué `services/api-java/`. `apps/movil/lib`, `pubspec.*` y `android/` son idénticos a `15d715f`: en esta M-n no cambió código de la app.

- **(a) de la M-8, `PLA-05-cargando.png`:** regenerada en `C:\Willy\Trabajo\MININTER\flutter-capturas\hu09\` (SHA-256 `2f88acc7…`). Se ve PLA-05 con "TIENE REQUISITORIA", el indicador "Cargando" del `GET …/aviso-105` todavía en curso y **sin** el botón. Sale de un arnés propio fuera del repositorio (el del 2-dic se perdió con la carpeta temporal) que deja el `GET` sin responder y captura ese cuadro. Nota: el archivo del 2-dic, de las 15:00, ya mostraba el indicador; el UX pudo haber visto la versión anterior, de las 14:57. Guardé una copia del anterior fuera del repositorio.
- **`flutter analyze`** sobre `c1bc8c9`: `lib/` sin observaciones. Hay **3 en `test/hu09_test.dart`** (rutas del TESTER, no las toco): `unused_import` de `package:flutter/services.dart` (línea 12, *warning*), `unnecessary_import` de `package:flutter/foundation.dart` (línea 10) y `use_null_aware_elements` (línea 1151).
- **`flutter test`** sobre `c1bc8c9`: **241/241**, 0 rojos y 0 saltados (igual que la M-9).
- **Sesión del S23 del lunes 14-dic:** guion, variante del APK (depuración, **sin compilar**) y lista de lo pendiente en `informes/DEV-HU-09-SESION-S23.md`, para que lo verifique el TESTER. Hay tres puntos para el LEAD al final de ese archivo: falta `infra/.env` en `-hu09java`, quién corre `integration_test`, y TalkBack de A13 (no se puede provocar con la API real; propongo una prueba de `integration_test` con `MockClient`).

## 8. Sesión del S23 (15-dic-2026, M-12)

Sesión realizada desde el puesto de la PC con APK debug y API Java. Aplican las adendas 1 a 5 de M-12 y el contrato hasta v1.7. APK entregado fuera del repositorio con SHA-256 `4DED763B8345DBC7B8BE48B3FC3E228D1F51CBCB820CA471044D554973ECDAC8`. El manifiesto declara FINE y COARSE, sin BACKGROUND. El registro detallado y las capturas del PM quedaron en `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU09\`.

### Pruebas en el teléfono

| Paso | Resultado |
|---|---|
| IT.1a | **ROJO de la prueba**, arbitrado por el LEAD en `63a4784`. El filtro confundió los segundos fraccionarios de `ocurrido_en` con una coordenada. A4, A5 y el registro del aviso pasaron antes de la aserción. El LEAD comprobó la bitácora sin coordenadas. |
| IT.1b, IT.1c | **1/1 cada una** con `d74f597`. IT.1b obtuvo dos lecturas en el puesto, a los 8283 y 8187 ms. IT.1c cubrió A7 con GPS apagado y registró `ubicacion_disponible=false`. |
| IT.1d | **NO HECHO**. El LEAD atribuyó la primera corrida a una precondición de la prueba. En la única repetición sobre `f38d7bd`, el servicio de ubicación estaba apagado. FINE y COARSE conservaron `USER_SET` y `USER_FIXED` antes y después. A6 se comprobó en P3/P4 con una negativa. |
| R1, IT.2 | **OK**. R1 pasó 1/1 con las dos imágenes sintéticas y dejó `V-bf93` a las 11:06:01 (Lima). IT.2 restituyó el APK normal, sin permiso de ubicación, y eliminó las imágenes de prueba del teléfono. |
| P0–P8 y U4 | **OK**. P1 se repitió y se confirmó la ausencia del botón. P3 mostró AVI-00 solo al pulsar. En P4 se confirmó la reentrada sin diálogo y el aviso `C-9650` sin ubicación. P5 volvió a pedir permiso en otra consulta. P6 conservó el botón al volver con Atrás. P7 registró `C-2f9d` con lectura. P8 mostró «Ubicación no disponible.» con el GPS apagado. Se vieron los símbolos ✕, ← y ⓘ. |
| R2, A13, R3–R5 | **OK**. El humano confirmó `V-bf93` como revisor1 y la captura se eliminó. Con la fuente en error, VER-02 mostró el bloque y «Reintentar». Con latencia, «Comprobando…» duró unos 3 s con «Reintentar» desactivado. El LEAD midió un descenso de **99 px (33 dp)**. Al restaurar la fuente reapareció el botón. R3 registró el aviso con lectura a las 11:44:55 (Lima). Al reabrir, el botón siguió desactivado. La bitácora mostró ubicación disponible para `V-bf93` y `C-2f9d`, y no disponible para `C-9650`, sin coordenadas. |

El PM efectuó los ingresos y algunos pasos por ADB a pedido del humano. Para UX, la pantalla BIT-01 mostró «PA 24» en Filtros.

### Red y cobertura pendiente

- **P9** fue ROJO con v1.5 y quedó **OK con v1.7**, por decisión del humano. Un solo flujo TLS fuera de la API, hacia `firebaselogging.googleapis.com`, cuadra con telemetría de ML Kit procedente de las lecturas de placa. El pcap tuvo 17 paquetes y 4245 bytes. El último paquete fue a las 11:29:19.635341 y el servidor registró `C-2f9d` a las 11:29:20.99 (Lima). Quedó sin confirmar si se detuvo PCAPdroid después de AVI-02.
- **NO VERIFICADO**. Si la telemetría cifrada lleva ubicación, la red fuera de P7, el contenido del tráfico, la actividad de red de Google Play services por FUSED, TalkBack en el S23, interior profundo y tiempo agotado con GPS encendido. **F2 NO HECHO**, porque el primer filtro no devolvió un proveedor atribuible a P7. El envío automático de telemetría se observó durante el aviso y queda para el ARCH en la brecha 10.
- La ruta **Ajustes › Aplicaciones › Movil Buscador › Permisos › Ubicación** de la guía de probadores queda por comprobar en el S23.

### Limpieza verificada

Ubicación del S23 activa (modo 3). Se eliminaron el pcap del teléfono y su copia de análisis. PCAPdroid quedó desinstalado y la búsqueda halló 0 archivos pcap. No quedaron imágenes sintéticas de R1 ni archivos nuevos en DCIM/Pictures. Se retiraron la marca de sesión y el túnel ADB, y se verificó `stayon false`. `flutter clean` eliminó `build/` y `.dart_tool/`. Se conservaron las capturas de evidencia fuera del repositorio y el APK debug con el mismo SHA-256.
