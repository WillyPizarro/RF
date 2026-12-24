# HU-12 · Vibración del aviso con `VIBRATE` en el S23

M-7, adenda 8 de [ENCARGO-HU-12](../../docs/contratos/ENCARGO-HU-12.md) y §4 bis de [CONTRATO-HU-12](../../docs/contratos/CONTRATO-HU-12.md). Reemplaza al guion de la M-4, cuyo resultado está en `informes/TESTER-HU-12.md`.

Son tres rondas cortas. En cada una, la app muestra cinco avisos ALA-03, uno cada cinco segundos aproximadamente, y pide vibrar con `vibrarAviso()`. El observador tiene el teléfono en la mano y anota cuántas vibraciones sintió.

| Ronda | "Interacciones táctiles" | Modo del teléfono | Se espera sentir |
|---|---|---|---:|
| 1 | Encendida | Vibración | 5 |
| 2 | Apagada | Vibración | 5 |
| 3 | Apagada | Silencio | 0 |

El TESTER no le dice al observador cuántas se esperan hasta que haya anotado las tres rondas.

**Reglas.** Solo el S23, nunca el S26. El TESTER no cambia ajustes por `adb`, los cambia el humano. Los volcados quedan fuera del repositorio. Ninguna serie del teléfono en el repositorio.

## 0. Antes del teléfono, en la PC

1. El LEAD da el aviso después de correr `apps/movil/test/` completo en verde sobre el commit de los dos roles.
2. El TESTER corre la prueba del S23 de punta a punta en la PC. Copia `integration_test/hu12_vibracion_test.dart` a `test/tmp_vibracion_test.dart`, cambia `'../test/soporte/` por `'soporte/`, la corre y borra la copia. Deben salir cinco solicitudes y la prueba en verde. En la PC el canal de Android no existe, así que esto comprueba también que ese error no afecta al aviso.
3. Analizar y compilar desde `apps/movil`. Si algo falla, no se toca el teléfono.

   ```powershell
   flutter analyze --no-pub integration_test/hu12_vibracion_test.dart
   flutter build apk --debug --no-pub --target integration_test/hu12_vibracion_test.dart
   ```

4. Leer los permisos del APK compilado con `aapt dump permissions`. Debe aparecer `android.permission.VIBRATE`. Comparar el resto con los del APK de M-19 y anotar cualquier diferencia. Los permisos propios de la compilación de depuración se anotan aparte.

## 1. Hash de M-19 y desinstalación

En PowerShell, `$serieS23` es la serie del S23 y `$apkM19` la ruta al APK de release de M-19.

1. `adb devices` muestra solo el S23, modelo `SM-S918B`.
2. El SHA-256 del archivo empieza en `ca8237dd2610`. `pm path` devuelve una única ruta a `base.apk`. Guardarla en `$rutaBaseS23`, sin el prefijo `package:`.

   ```powershell
   Get-FileHash -Algorithm SHA256 -LiteralPath $apkM19
   adb -s $serieS23 shell pm path pe.prototipo.movilbuscador
   adb -s $serieS23 shell sha256sum $rutaBaseS23
   ```

3. Los **64 dígitos** de los dos hashes tienen que ser iguales. Si no coinciden, si hay más de una ruta o si no se puede leer, no se desinstala y se avisa al LEAD.
4. El humano anota los valores originales y prepara el teléfono:
   - modo (sonido, vibración o silencio), y lo deja en **vibración**;
   - "Interacciones táctiles", y la **enciende**;
   - vibración de las notificaciones y su intensidad, sin cambiarlas;
   - "No molestar" y ahorro de batería, sin cambiarlos. "No molestar" tiene que estar apagado;
   - tiempo de apagado de la pantalla, y lo sube a 10 minutos o al máximo que ofrezca.
5. Con el hash igual y el "listo" del humano por medio del PM, desinstalar.

   ```powershell
   adb -s $serieS23 uninstall pe.prototipo.movilbuscador
   ```

Desde aquí, si algo falla se repone M-19 (sección 3) **antes** de investigar.

## 2. Las tres rondas

Repetir estos pasos en cada ronda.

1. El humano deja los ajustes de la ronda según la tabla inicial, desbloquea el teléfono, lo toma en la mano y dice "listo". Para la ronda 3 cambia solo el modo, a silencio.
2. Comprobar por lectura. Si algo no coincide con la ronda, no se empieza.

   ```powershell
   adb -s $serieS23 shell settings get system haptic_feedback_enabled
   adb -s $serieS23 shell settings get global zen_mode
   adb -s $serieS23 shell settings get global low_power
   adb -s $serieS23 shell dumpsys power | Select-String mWakefulness
   adb -s $serieS23 shell dumpsys window | Select-String isKeyguardShowing
   adb -s $serieS23 shell dumpsys vibrator_manager
   ```

   - "Interacciones táctiles": `1` en la ronda 1, `0` en las rondas 2 y 3.
   - `zen_mode` en `0`, `mWakefulness=Awake` e `isKeyguardShowing=false`.
   - En `dumpsys vibrator_manager`, `ringerMode` en `vibrate` para las rondas 1 y 2, y en silencio para la 3. Anotar la intensidad de `NOTIFICATION`.
   - Guardar ese volcado y la hora del teléfono como referencia anterior.

3. Correr la prueba desde `apps/movil`. El observador no toca la pantalla.

   ```powershell
   flutter test integration_test/hu12_vibracion_test.dart -d $serieS23 --no-uninstall --reporter expanded
   ```

4. Apenas termina, guardar otra vez el volcado de `dumpsys vibrator_manager` y la hora.
5. El humano dice cuántas sintió, de 0 a 5, y si fueron claras o leves.
6. Cruzar las cinco solicitudes de la consola con los eventos de `pe.prototipo.movilbuscador`, por hora, y anotar:
   - cuántas aceptó Android y cuántas ignoró, con su motivo;
   - el **uso**, que tiene que salir como notificación (`NOTIFICATION`). Si en las ignoradas Android no lo muestra, anotar `NO VERIFICADO`;
   - la duración de las aceptadas. Se pidieron 250 ms.

### Cuándo se para

| Qué pasa | Qué se hace |
|---|---|
| La prueba falla técnicamente | Reponer M-19 y avisar al LEAD. La ronda no cuenta y no se anotan ceros |
| La ronda 1 no da 5 de 5 | Reponer M-19 y avisar al LEAD |
| La ronda 2 no da 5 de 5 | Reponer M-19 y avisar al LEAD. Se vuelve a la opción B (§4 bis) |
| Vibra en la ronda 3 | No se acepta. Reponer M-19 y avisar al LEAD |
| El uso no sale como notificación | Terminar las rondas, reponer M-19 y avisar al LEAD |

### Registro

Originales: modo ____ · "Interacciones táctiles" ____ · vibración de notificaciones e intensidad ____ · "No molestar" ____ · ahorro de batería ____ · apagado de pantalla ____. Hash de M-19 inicial coincide ____.

| Ronda | Pedidas | Sentidas | Claras o leves | Android: aceptadas / ignoradas / motivo | Uso | Duración |
|---|---:|---:|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |

**Pasa** con 5 de 5 sentidas en las rondas 1 y 2, 0 en la 3 y el uso de notificación.

## 3. Reponer M-19 y cerrar

1. Desinstalar la app de prueba, instalar el mismo archivo de M-19 y repetir la comparación de los 64 dígitos con la **nueva** ruta.

   ```powershell
   adb -s $serieS23 uninstall pe.prototipo.movilbuscador
   adb -s $serieS23 install $apkM19
   adb -s $serieS23 shell pm path pe.prototipo.movilbuscador
   adb -s $serieS23 shell sha256sum $rutaBaseS23
   ```

2. El humano abre la app e ingresa, y dice si pudo.
3. El humano devuelve el modo, "Interacciones táctiles" y el apagado de pantalla a los valores anotados.
4. Pasar el registro y el dictamen a `informes/TESTER-HU-12.md`, sin series, credenciales, fotos ni volcados. Avisar al LEAD.

Queda pendiente la comprobación con el APK de release en el S23 y el S26.
