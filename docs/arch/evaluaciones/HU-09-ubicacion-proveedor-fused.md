# HU-09: `geolocator` con `forceLocationManager` usa el proveedor *fused* (brecha 10)

**Autor:** ARCH · **Fecha:** 2026-12-02 · **Encargo:** PM (hallazgo del LEAD), autorizado por el humano · **Estado:** DECIDIDO EN PARTE (humano vía PM, 2026-12-02): **O4 ya**; **O2 se decide después** del chequeo `dumpsys location` en el S23 del viernes 4-dic. Ver la §7.

## 1. El hallazgo, comprobado en el código

Fuente: `geolocator_android` 5.2.1 (la que fija `apps/movil/pubspec.lock` de la rama `hu-09` `c2172f0`, con `geolocator` 14.1.2), leído del caché de pub de esta máquina.

1. **`forceLocationManager: true` sí evita el cliente de Google**, pero no el proveedor de Google. Con esa opción, el plugin usa `LocationManagerClient` (el `LocationManager` de Android) y no `FusedLocationClient` (`location/GeolocationManager.java:77-82`).
2. **Pero el `LocationManagerClient` elige el proveedor *fused* primero** en Android 12 o posterior (`location/LocationManagerClient.java:78-97`, `determineProvider`):
   - Precisión `lowest` → `PASSIVE_PROVIDER`.
   - Si `FUSED_PROVIDER` está habilitado y `SDK_INT >= S` (Android 12) → **`FUSED_PROVIDER`**.
   - Si no, `GPS_PROVIDER`; si no, `NETWORK_PROVIDER`.
   - La app pide `LocationAccuracy.best` (`apps/movil/lib/bordes/dispositivo.dart:397-401`), así que en el S23 y el S26 (Android 12 o posterior) va a `FUSED_PROVIDER`. El plugin **no deja elegir** el proveedor.
3. **El APK incluye `play-services-location`.** `geolocator_android` lo declara como `implementation 'com.google.android.gms:play-services-location:21.2.0'` (`android/build.gradle:45`), aunque con `forceLocationManager` el código que lo usa no se ejecuta.
4. **Quién implementa `FUSED_PROVIDER`:** en un teléfono con Google, el sistema enlaza el proveedor *fused* del `LocationManager` a Google Play services, que combina GPS, Wi-Fi y antenas, y con **"Precisión de la ubicación de Google"** encendida usa el servicio de ubicación por red de Google. **NO VERIFICADO en el S23**: se ve con `adb shell dumpsys location` (el paquete enlazado al proveedor `fused` y al `network`), ver §4.

**Consecuencia:** lo que el ADR-0017 daba como "Mejora" ("con `geolocator` y `forceLocationManager`, la app no depende del proveedor de ubicación de Google Play services") **no se cumple en Android 12 o posterior**. La app no habla con Google, pero le pide la ubicación a un proveedor del sistema que en estos teléfonos es de Google. El riesgo NO VERIFICADO del ADR-0016 (que se manden datos de Wi-Fi o de antenas a Google) se **refuerza**: ahora hay un camino concreto por el que la acción de la app lo dispara.

## 2. Qué parte del riesgo depende de la app y qué parte no

Esto es lo que más importa para decidir:

| Qué | ¿Depende de la app? |
|---|---|
| Que **nuestra lectura** pase por el proveedor *fused* de Google y, con "Precisión de la ubicación de Google" encendida, use Wi-Fi y antenas consultando a Google | **Sí.** Se evita leyendo de `GPS_PROVIDER` |
| Que Google Play services junte Wi-Fi y antenas **por su cuenta** (búsqueda de Wi-Fi en segundo plano, otras apps, el propio sistema) | **No.** Pasa aunque nuestra app no exista. Solo se controla con la configuración del teléfono o con MDM |
| Que el GPS use **asistencia por red** (A-GPS/SUPL): el chip puede pedir datos de asistencia a un servidor SUPL (a veces de Google, a veces del operador) y en ese pedido puede ir la antena a la que está conectado el teléfono | **No del todo.** Pasa también con `GPS_PROVIDER`; lo configura el fabricante o el operador. **NO VERIFICADO** en el S23 |
| Que `play-services-location` esté dentro del APK | **Sí.** Sale si se quita `geolocator` |

Por eso, ningún cambio en la app lleva el riesgo a cero: la app solo controla su propia parte.

## 3. Opciones

| | Qué se hace | Qué resuelve | Qué no resuelve / costo | Esfuerzo (ARCH, sin reestimar por el DEV) |
|---|---|---|---|---|
| **O1. Mantener y documentar** | Nada en el código. Se corrige la "Mejora" del ADR-0017, se agrega a la brecha 10 y al aviso al usuario, y se mide en el S23 (§4) | Que lo escrito diga la verdad | La lectura sigue pasando por Google con "Precisión de la ubicación de Google" encendida. `play-services-location` sigue en el APK | 0 días de DEV |
| **O2. Canal propio con `GPS_PROVIDER`** | Se quita `geolocator`. En `dispositivo.dart`, la implementación de `UbicacionAviso` llama por un `MethodChannel` a unas 50 a 80 líneas de Kotlin que usan `LocationManagerCompat.getCurrentLocation(…, GPS_PROVIDER, …)` (de `androidx.core`, funciona en todas las versiones). El permiso se pide con `permission_handler`, que ya está en el `pubspec` y no trae Google Play services | La lectura no pasa por el proveedor de Google. `play-services-location` sale del APK (**NO VERIFICADO** que ninguna otra dependencia lo traiga: el DEV lo comprueba con `gradlew :app:dependencies`). El borde `UbicacionAviso` y sus nombres (CONTRATO-HU-09 §3.1) **no cambian**, así que los `flutter_test` de A4 a A7 y A14 siguen sirviendo | **Funcional:** el GPS solo, sin Wi-Fi ni antenas, tarda más en dar la primera posición (de segundos a más de 30 s en frío) y bajo techo puede no darla. Con el tiempo máximo de 10 s (ADR-0017), van a salir más avisos con "Ubicación no disponible", también en una demo bajo techo. El aviso igual se registra (HU-09 ya lo prevé). Código nativo propio que mantener | DEV unos 1 a 1,5 días; TESTER unos 0,5 (repetir A4 a A7 en el S23 con el GPS dentro y fuera de un edificio); LEAD v1.4 |
| **O3. Parchar `geolocator_android`** | Una copia parchada del plugin (`dependency_overrides`) que no elija `FUSED_PROVIDER` y, si se quiere, sin `FusedLocationClient` ni `play-services-location` | Lo mismo que O2 en la lectura | Mantener una copia de un plugin de terceros y rehacer el parche en cada versión. El mismo costo funcional de O2 | DEV unos 0,5 a 1 día, más el mantenimiento |
| **O4. Configurar los teléfonos del piloto** | En los equipos del piloto: "Precisión de la ubicación de Google" apagada, búsqueda de Wi-Fi y de Bluetooth apagadas. En producción, por MDM (TECH-DESIGN, controles del dispositivo). Se agrega al manual de instalación y a la brecha 10 | Es lo **único** que actúa sobre lo que Google Play services hace por su cuenta (§2). Se combina con O1, O2 u O3 | Depende de que alguien configure cada teléfono; un usuario puede volver a encenderlo. Con la precisión de Google apagada, el *fused* también tarda más (mismo efecto funcional que O2, en menor medida) | 0 días de DEV; unos minutos por teléfono y una línea del manual |

**Descartadas:**
- **Pedir `NETWORK_PROVIDER`:** es justo el servicio de ubicación por red de Google.
- **Seguir con `FusedLocationClient` sin `forceLocationManager`:** es directamente el cliente de Google, peor que hoy.
- **Excluir `play-services-location` del *build* con `geolocator`:** el plugin referencia `FusedLocationClient`; sin la dependencia no compila o falla en ejecución.

## 4. Medición en el S23 (la sesión con PCAPdroid después del *endpoint*)

Propuesta para el guion del TESTER, con la regla de siempre (capturas solo por `adb`, fuera del repositorio, sin valores identificadores):

1. **Antes de nada:** `adb shell dumpsys location` y anotar qué paquete implementa el proveedor `fused` y el `network`, y si "Precisión de la ubicación de Google" está encendida. **Con eso se confirma o se descarta el punto 4 de la §1 en cinco minutos**, sin tráfico.
2. PCAPdroid filtrando **por la app** y, en otra corrida, **por Google Play services** (como en la verificación de ML Kit del 25-nov). Pulsar el aviso al 105 y anotar la hora.
3. Leer el resultado con cuidado: el tráfico de Google Play services hacia sus servicios de ubicación **no se puede atribuir** a nuestra app solo por coincidir en el tiempo (pasa lo mismo que con `mtalk.google.com` el 25-nov). Se escribe "se observó tráfico de Google Play services a … en la ventana", nunca "la app manda la ubicación a Google". Y si no se ve nada, "no se observó en la ventana", nunca "no manda".
4. Si se elige O2 u O3: repetir con el APK nuevo, y además buscar tráfico al puerto 7275 (SUPL) del sistema, para la asistencia del GPS (§2).

## 5. Recomendación (decide el humano)

**O4 siempre, y O2 si el humano quiere que la lectura de la app no pase por Google.**

- **O4** no cuesta días y es lo único que cubre lo que hace el sistema por su cuenta. Lo recomiendo en cualquier caso.
- **O2** cumple lo que el ADR-0017 creía tener (la app no depende del proveedor de Google) y saca `play-services-location` del APK, sin tocar el borde ni los nombres del contrato. Su costo real es funcional: más "Ubicación no disponible" bajo techo. Si eso pesa más para la demo, **O1 + O4** es un mínimo aceptable para el MVP, siempre que el riesgo quede escrito en la brecha 10 y en el aviso al usuario.
- **No recomiendo O3**: da lo mismo que O2 con más mantenimiento.
- Sea cual sea la opción, la medición de la §4 se hace igual. El paso 1 (`dumpsys location`) se puede hacer **antes** de decidir, con cualquier APK, porque no depende del código.

Si el humano elige O2 u O3, el LEAD hace la v1.4 de CONTRATO-HU-09 (§3.1: cómo se lee la ubicación y la dependencia; quizás el tiempo máximo, que hoy es de 10 s y que el UX tendría que revisar si se alarga).

## 6. Qué cambió en los documentos (este commit)

- [ADR-0017](../adrs/0017-app-movil-flutter-mlkit.md): nota en la fila de ubicación y en la "Mejora", que no se cumple en Android 12 o posterior.
- [ADR-0016](../adrs/0016-ubicacion-aviso-105-simulado.md): el riesgo NO VERIFICADO, con el camino concreto que encontró el LEAD.
- [TECH-DESIGN](../TECH-DESIGN.md), brecha 10: la ubicación de HU-09 como otro flujo hacia Google.

## 7. Decisión del humano (2026-12-02, vía PM)

| Opción | Decisión |
|---|---|
| **O4** (configurar los teléfonos del piloto) | **Sí, ya.** "Precisión de la ubicación de Google" y la búsqueda de Wi-Fi y de Bluetooth, apagadas en los equipos del piloto; en producción, por MDM. Va al manual de instalación y a la brecha 10 |
| **O2** (canal propio con `GPS_PROVIDER`) | **Se decide después** del paso 1 de la §4 (`adb shell dumpsys location`) en el S23, en el bloque del viernes 4-dic. Hasta entonces, el código de HU-09 no cambia y no hay v1.4 |
| O1 | Queda como estado actual hasta la decisión sobre O2 (el riesgo ya está escrito en el ADR-0016, el ADR-0017 y la brecha 10) |
| O3 | No se pidió |

**Para el chequeo del viernes:** anotar el paquete que implementa los proveedores `fused` y `network` y si "Precisión de la ubicación de Google" está encendida **antes** de aplicar O4, y repetir `dumpsys location` **después** de aplicarla. Así se ve qué cambia O4 por sí sola. El resultado vuelve al ARCH, que lo agrega acá, y al humano vía PM para decidir O2.
