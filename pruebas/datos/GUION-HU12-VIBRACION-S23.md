# HU-12 · Prueba corta de vibración en el S23

M-4, adendas 4 a 6 de [ENCARGO-HU-12](../../docs/contratos/ENCARGO-HU-12.md). Se ejecutan dos rondas con el teléfono en la mano. En cada ronda la app muestra tres bloques de cinco avisos ALA-03, separados aproximadamente por cinco segundos dentro de cada bloque. Cada bloque usa una llamada háptica de Flutter distinta.

El observador ve los números de bloque y anota cuántos avisos sintió. El TESTER guarda la correspondencia de las opciones hasta que se hayan anotado ambas rondas. El conteo de la app mide solicitudes hápticas. La percepción del humano y el registro de Android se anotan por separado.

Preparar la prueba en la PC desde `apps/movil`.

```powershell
flutter analyze --no-pub integration_test/hu12_vibracion_test.dart
flutter build apk --debug --no-pub --target integration_test/hu12_vibracion_test.dart
```

## 1. Verificación del APK instalado y autorización

1. El PM tiene a mano el **APK de release de M-19** que usa el S23. Sin ese archivo se suspende la sesión. El humano conecta y desbloquea solo el S23. El TESTER confirma el destino con `adb devices` y usa su serie en todos los comandos. En PowerShell, `$serieS23` es la serie del S23 y `$apkM19` la ruta al archivo del PM.
2. Calcular el SHA-256 del archivo del PM en ese momento. Debe empezar por `ca8237dd2610`. Obtener la ruta de la app instalada con el siguiente comando.

   ```powershell
   Get-FileHash -Algorithm SHA256 -LiteralPath $apkM19
   adb -s $serieS23 shell pm path pe.prototipo.movilbuscador
   ```

3. Debe haber una única ruta y debe corresponder a `base.apk`. Guardar la ruta sin el prefijo `package:` en `$rutaBaseS23` y calcular su hash.

   ```powershell
   adb -s $serieS23 shell sha256sum $rutaBaseS23
   ```

4. Comparar los **64 dígitos hexadecimales** de los dos hashes, sin distinguir mayúsculas de minúsculas. Si difieren, hay más de un archivo o no es posible leer el instalado, suspender la sesión y avisar al LEAD. Anotar si la verificación fue completa.
5. El PM pide el **sí del humano en ese momento** para desinstalar el release. La desinstalación cierra la sesión local. El TESTER ejecuta el comando solo con el hash completo coincidente y el sí anotado.

   ```powershell
   adb -s $serieS23 uninstall pe.prototipo.movilbuscador
   ```

## 2. Dos rondas con diagnóstico de Android

1. El humano anota el modo original del S23 (sonido, vibración o silencio) y cómo estaba el ajuste **Vibración al tocar**. Lo enciende en Ajustes → Sonidos y vibración. También anota el tiempo actual de **apagado automático de la pantalla** y lo sube a 10 minutos, o al máximo que ofrezca el S23, porque cada ronda transcurre sin tocar el teléfono y un bloqueo la haría fallar. Los ajustes los cambia solo el humano, nunca el TESTER por `adb`. Mantener el mismo modo y la misma intensidad en ambas rondas. El nombre del ajuste puede variar según la versión de Android.
2. Antes de **cada** ronda, verificar que el S23 esté despierto y desbloqueado según [el paso 0.10 del guion HU-05/HU-06](GUION-HU05-HU06-dispositivo.md#0-preparación-pc). Esperar `mWakefulness=Awake` e `isKeyguardShowing=false`. Si falta una condición, pedir al humano que desbloquee antes de continuar. El chequeo de redirección de puertos de ese paso no aplica aquí, porque el cliente HTTP está simulado.

   ```powershell
   adb -s $serieS23 shell dumpsys power | Select-String mWakefulness
   adb -s $serieS23 shell dumpsys window | Select-String isKeyguardShowing
   ```

3. Antes de correr, guardar fuera del repositorio la hora de inicio y una referencia del historial. Desde `apps/movil`, ejecutar la prueba una vez para esa posición del ajuste. El observador sostiene el S23 sin pulsarlo durante los bloques. Anota en cada pausa cuántas sintió de las cinco. Al final de la ronda anota el bloque más claro, si lo hay.

   ```powershell
   adb -s $serieS23 shell date
   adb -s $serieS23 shell dumpsys vibrator_manager
   flutter test integration_test/hu12_vibracion_test.dart -d $serieS23 --no-uninstall --reporter expanded
   ```

   La corrida instala depuración y la deja instalada. La consola registra el bloque, la hora UTC y el número de cada solicitud. Al cerrar cada bloque, la pantalla muestra su conteo. Debe haber cinco solicitudes por bloque. Se usan el cliente HTTP simulado y un revisor sintético. La sesión no requiere API, Docker, certificados, cámara ni cuentas reales.

4. Inmediatamente después de cada ronda, leer de nuevo el historial y la hora del dispositivo. En la ventana de las marcas de consola, buscar solo los eventos de `pe.prototipo.movilbuscador`. Cruzar cada solicitud numerada con el historial y anotar si Android la aceptó o ignoró, con el motivo que muestre. Resumir los conteos por bloque en la tabla. Si la salida no permite atribuir o clasificar un evento, registrar `NO VERIFICADO` para ese dato. Conservar los volcados solo fuera del repositorio.

   ```powershell
   adb -s $serieS23 shell date
   adb -s $serieS23 shell dumpsys vibrator_manager
   ```

5. El humano apaga **Vibración al tocar**. Repetir los pasos 2 a 4 sin desinstalar entre rondas. Si una ronda falla técnicamente, registrar el punto de fallo y avisar al LEAD. Completar la reposición del release antes de terminar la sesión.

### Registro para ambas rondas

Modo original ____ · ajuste original ____ · apagado de pantalla original ____ · apagado de pantalla durante la prueba ____ · hash M-19 inicial coincide ____ · visto bueno del humano ____.

| Ajuste | Bloque | Solicitadas | Sentidas | Android aceptadas / ignoradas / motivo |
|---|---:|---:|---:|---|
| Encendido | 1 | | | |
| Encendido | 2 | | | |
| Encendido | 3 | | | |
| Apagado | 1 | | | |
| Apagado | 2 | | | |
| Apagado | 3 | | | |

Bloque más claro con el ajuste encendido ____ · con el ajuste apagado ____.

## 3. Reponer el release y cerrar

1. El humano devuelve **Vibración al tocar** y el **apagado automático de la pantalla** a los valores originales anotados. El TESTER desinstala la app de depuración y reinstala el mismo archivo M-19 del PM.

   ```powershell
   adb -s $serieS23 uninstall pe.prototipo.movilbuscador
   adb -s $serieS23 install $apkM19
   adb -s $serieS23 shell pm path pe.prototipo.movilbuscador
   ```

2. Verificar otra vez que haya una única ruta a `base.apk`. Actualizar `$rutaBaseS23` con la **nueva** ruta devuelta y ejecutar `adb -s $serieS23 shell sha256sum $rutaBaseS23`. Comparar los 64 dígitos con el hash del archivo M-19 anotado al inicio. Con la coincidencia confirmada, el humano comprueba que la app abre y permite ingresar. Si falla la reposición, la comparación o el ingreso, avisar al LEAD y dejar el paso pendiente en el registro.
3. Cerrar el registro con el hash repuesto verificado, los dos ajustes restaurados (**Vibración al tocar** y apagado automático de la pantalla) y el resultado de apertura e ingreso. Trasladar los conteos y el dictamen a `informes/TESTER-HU-12.md`, sin series del dispositivo, credenciales, fotos ni volcados.

## Solo para quien opera la prueba

Consultar esta tabla después de recoger las impresiones del observador.

| Bloque | Opción | Llamada Flutter | Respuesta táctil de Android según la adenda 5 |
|---|---|---|---|
| 1 | A | `HapticFeedback.lightImpact` | `VIRTUAL_KEY` |
| 2 | B | `HapticFeedback.heavyImpact` | `CONTEXT_CLICK` |
| 3 | C | `HapticFeedback.vibrate` | `LONG_PRESS` |

El humano decide con el LEAD qué opción conviene para la demo a partir de ambas rondas. La prueba del S23 con depuración deja pendiente la comprobación con el APK de release del martes 22.
