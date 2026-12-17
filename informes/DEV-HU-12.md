# DEV-A · HU-12 Avisos en la app

Rama `revisor-web`. CONTRATO-HU-12 v1 y adendas 1 y 2 del encargo. Entrega de M-1 y M-2.

## Implementación

- **API** · `c8c9712` aplica la cabecera `X-Consulta-Automatica: 1` en el control común de sesión, que también usa la renovación. El control de vencimiento y su registro siguen el mismo camino con cualquier valor de la cabecera.
- **API** · `68d8e48` excluye la consulta propia de la cola. El detalle y ambas rutas de imágenes registran el rechazo con la consulta antes de evaluar el estado o pedir imágenes. La decisión comparte esa comprobación después de validar el cuerpo.
- **App** · Agente y revisor consultan al entrar y cada 15 s en primer plano. La consulta y la renovación que provoca llevan la cabecera automática. La primera lista correcta sirve de referencia para los avisos posteriores. El número y el aviso de desactualización reflejan la última respuesta confirmada. Un 403 automático detiene la consulta hasta el próximo ingreso.
- **App** · Los avisos de novedad se cierran con ✕. La versión base del aviso del agente abre el detalle desde Inicio o Mis verificaciones y vuelve a VER-01. En placa, cámara, rostro y aviso al 105, queda informativo. Si VER-02 recibe una confirmación automática, la vista previa del aviso al 105 conserva el plazo de 15 s y aplica A13 ante un fallo.
- **Sesión** · Los cambios de texto cuentan como actividad en el móvil y se comunican al servidor con una renovación normal. Una interacción durante la renovación automática queda pendiente para enviarse aunque no haya otro toque. La vibración se cambió en M-6.

| Configuración | Cambio |
|---|---|
| Variables de entorno nuevas | Ninguna |
| Migraciones | Ninguna |
| Permisos Android nuevos | `android.permission.VIBRATE` (M-6). Se concede al instalar |
| Arnés de pruebas | `Dependencias.intervaloNovedades` y `Dependencias.vibrar` son opcionales. Para simular avisos, inyectar un intervalo, un cliente HTTP controlado y una función que cuente vibraciones. Con intervalo nulo se omite incluso la consulta inicial. |

## Verificación de DEV-A

- `mvn -B -DskipTests compile` completó la compilación de la API con Java 21. Verifiqué el parámetro automático en las operaciones autenticadas y en la renovación, y las tres respuestas 403 nuevas en OpenAPI.
- `flutter analyze --no-pub lib` terminó sin incidencias.
- Ocho escenarios pasaron en un arnés Flutter temporal con datos sintéticos. Cubrieron la referencia inicial y el intervalo nulo, los avisos de ambos roles, el fallo por cuerpo inválido o por el límite de 10 s, la recuperación, el 403 persistente, el retorno activo y vencido, el texto y foco de REV-02, la renovación humana concurrente y el tratamiento del 403 de la vista previa automática del 105.
- Si el cliente HTTP conserva una conexión después del plazo, la app muestra el aviso a los 10 s, descarta esa respuesta tardía y espera el fin del transporte antes de enviar otra consulta automática.
- La verificación integrada de la API queda para el turno de Docker coordinado por el LEAD. La vibración física y la lectura de avisos con TalkBack quedan por verificar en el dispositivo.

## Comprobación manual con datos sintéticos

1. Con la API en el entorno local asignado, abrir sesión como revisor. Comprobar el número inicial. Desde una sesión de agente preparar un nuevo pendiente y esperar un ciclo de consulta. Abrir el aviso del revisor y verificar la tarjeta en REV-01. Abrir un caso y escribir un motivo para comprobar que el siguiente aviso conserva el foco y el texto.
2. Como agente, abrir Mis verificaciones con un caso pendiente. Resolverlo desde otra sesión de revisor. Comprobar el aviso, abrirlo y verificar que «←» vuelve a VER-01. Repetir con el formulario de placa visible para comprobar que el aviso es informativo.
3. Simular un error de red y recuperar la conexión. Comprobar la hora de la última actualización, la ausencia de número durante el fallo y la actualización al recuperarse. Repetir con el móvil en segundo plano durante un cambio y volver con sesión activa.
4. Con un plazo corto de inactividad, comparar una sesión que solo consulta automáticamente con otra en la que se escribe o se borra texto. En la primera debe aparecer AUTH-03. En la segunda debe conservarse el texto.
5. Para verificar la consulta propia, usar una consulta sintética y reasignar en la base de prueba su autor al rol revisor. Comprobar que queda fuera de la cola de ese usuario y que el detalle, captura y referencia devuelven 403 con `ACCESO_DENEGADO` vinculado a la consulta. Confirmar que otro revisor sigue viendo el pendiente.

## Capturas para UX

Hay 17 PNG en `%TEMP%/movil-buscador-hu12-ux/capturas`, fuera del repositorio. El arnés usó una vista móvil de 390 × 844 dp, glifos de escritorio para los símbolos y figuras geométricas en los espacios de las imágenes de REV-02.

| Estado | Archivos |
|---|---|
| ALA-01 | `ALA-01-vencida.png`, `ALA-01-revisada-y-VER-02.png`, `ALA-01-placa-no-navegable.png` |
| ALA-02 | `ALA-02-VER-01.png` |
| ALA-03 | `ALA-03-un-caso.png`, `ALA-03-varios-casos.png`, `ALA-03-REV-02-con-motivo.png` |
| ALA-04 | `ALA-04-primera-falla.png`, `ALA-04-REV-01.png` |
| Inicio y REV-01 | `HOME-revisor-numero.png`, `REV-01-numero.png`, `REV-01-cero-confirmado.png`, `REV-01-error-primera-carga.png` |
| Otras vistas | `REV-02-antes-del-aviso.png`, `VER-01.png`, `VER-02-confirmada-A13.png`, `AUTH-03.png` |

## M-5 · Capturas vuelta 2

**BLOQUEA corregido en REV-02.** Al aparecer ALA-03 con el teclado abierto, los últimos 32 dp de «Guardar decisión» quedaban debajo del teclado. REV-02 conserva el botón visible si ya estaba entero y aún cabe junto al campo. Con menos espacio, el campo con foco tiene prioridad y se puede desplazar hasta el botón. La comprobación conservó el foco, el cursor, el motivo, la opción y las imágenes. Al cerrar el aviso se conservó la posición visual.

También comprobé ALA-04 en REV-02 y ALA-01 en placa con el teclado abierto. En ambas vistas quedaron visibles el campo, la flecha y el botón. El ajuste de código se limita al desplazamiento de REV-02.

- Suite completa `apps/movil/test` con el contenido final, antes del commit · **310 aprobadas**.
- Las capturas `02-ALA-03-REV-02-teclado.png`, `03b-ALA-03-REV-02-letra-maxima.png` y `07-ALA-04-REV-02-teclado.png` se repitieron con el contenido final de `pantalla_revision.dart` (blob `af9af680`). Salieron idénticas byte a byte a las anteriores, con el campo y «Guardar decisión» enteros. Las demás no se repitieron.
- Arnés temporal · **13 comprobaciones aprobadas**. Se revisaron las capturas de los seis casos, las comparativas de REV-02 y los dos casos adicionales con teclado.

Los 13 PNG de 780 × 1688 están en `C:/Willy/Trabajo/MININTER/Movil_Buscador_capturas/HU-12/vuelta2`. OCR-01 y ROS-02 usan dobles de cámara. El arnés simula el teclado y su altura, aplica escala de texto 2,0 en las muestras de letra máxima y carga una fuente monoespaciada para la placa sintética `ZZ0-229`. Las imágenes de revisión son figuras geométricas. Algunos iconos decorativos dependen de las fuentes de escritorio del arnés.

| Evidencia | Archivos |
|---|---|
| Cámara OCR-01 y ROS-02 | `01a-ALA-01-OCR-01.png`, `01b-ALA-01-ROS-02.png` |
| Comparación del BLOQUEA | `02-REV-02-teclado-antes-del-aviso.png`, `02-ALA-03-REV-02-teclado-antes-correccion.png`, `02-ALA-03-REV-02-teclado.png` |
| Letra al máximo | `03a-ALA-03-inicio-letra-maxima.png`, `03b-ALA-03-REV-02-letra-maxima.png` |
| Dos avisos juntos | `04a-ALA-04-y-ALA-03.png`, `04b-ALA-02-y-ALA-01.png` |
| REV-01 vacía ante un fallo | `05-REV-01-vacia-ALA-04.png` |
| Placa y motivo | `06-ALA-01-placa-y-motivo.png` |
| Comprobaciones adicionales con teclado | `07-ALA-04-REV-02-teclado.png`, `08-ALA-01-placa-teclado.png` |

## M-6 · Vibración con `VIBRATE`

CONTRATO-HU-12 §4 bis y adenda 8 del encargo.

- `vibrarAviso()` en `lib/bordes/dispositivo.dart` llama a `vibrar` por el canal `pe.prototipo.movilbuscador/vibracion`. `main.dart` la pasa en `Dependencias.vibrar` y ya no usa `HapticFeedback`. No cambia cuándo ni cuántas veces se vibra.
- `MainActivity.kt` hace una sola vibración de 250 ms, con la intensidad por defecto y uso de notificación: `VibrationAttributes` desde Android 13 y `AudioAttributes` en los anteriores, hasta el `minSdk` 24. Un error vuelve por el canal sin registrarse en el log, y `ControladorSesion` lo ignora.
- Sin paquetes ni ajustes nuevos. `VIBRATE` es el único permiso agregado.

| Comprobación | Resultado |
|---|---|
| `flutter analyze --no-pub` | Sin incidencias |
| Niveles de API de las llamadas de Android, contra `api-versions.xml` del SDK 37 | Coinciden con las versiones que separa el código |
| Compilación de Android, `apps/movil/test/` y teléfono | **No verificado.** Espera el aviso del LEAD |

**Por confirmar:** que en silencio no vibre. La app no lee ese ajuste y lo deja en manos de Android. La ronda 3 del S23 lo comprueba solo para la versión de ese teléfono; en Android 12 y anteriores el sistema podría no bloquearla.

## M-8 · APK de *release* final

Adenda 9 del encargo. Compilado en local desde `c61a198` (versión `0.2.0+2`), con el árbol limpio. `apps/movil/lib`, `apps/movil/android` y `pubspec.lock` no cambian desde `ffe11ae`.

- **SHA-256:** `98231b19b804248a0612b1f1e810e1b4faf926563cdff25e80453ada4a92bb20`
- **Guardado** con su `usage.txt` en `C:\Willy\Trabajo\MININTER\Movil_Buscador_apk\hu12-98231b19\`. La copia tiene el mismo SHA-256.

| Comprobación sobre el archivo final, contra M-19 (`ca8237dd`) | Resultado |
|---|---|
| `revisar_registradores_mlkit_apk.py` | Código 0, cuatro registradores OK |
| `apksigner verify --print-certs` | Válido; misma huella SHA-256 del certificado |
| `aapt dump badging` | `pe.prototipo.movilbuscador`, `versionCode` 2, no depurable; mismos `minSdk` 24, `targetSdk` 36 y arquitecturas (`arm64-v8a`, `armeabi-v7a`, `x86_64`) |
| `aapt dump permissions` | Los de M-19 más `android.permission.VIBRATE`, y nada más |
| Dirección de la API en `libapp.so` | Igual, en las tres arquitecturas |

`key.properties` se borró del worktree al terminar.

**Sin registrar:** el código de salida de `flutter build`, porque el script que ocultaba la salida falló al imprimirla. Las comprobaciones de la tabla se hicieron sobre el APK resultante.

**No verificado:** instalación y uso en teléfonos.
