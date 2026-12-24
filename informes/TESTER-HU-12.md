# TESTER · HU-12 · M-3

Contrato HU-12 v1 y adendas 1 y 2 del encargo. Pruebas de caja negra de las partes 1 y 2. El rojo se comprobó sobre `c13e7e8` en el worktree temporal `Movil_Buscador-hu12-rojo`.

## Parte 1 · API Java

| Contrato | Prueba en `services/api/tests/test_hu12_avisos.py` |
|---|---|
| §1 · Solo automáticas | `test_solo_automaticas_vencen`. Tres rutas, respuesta `401 SESION_VENCIDA`, un evento de vencimiento e invalidación de ambos tokens. |
| §1 · Actividad real y cabecera distinta de `1` | `test_solo_la_solicitud_normal_reinicia_el_plazo`. Una solicitud normal desplaza el plazo, con cabecera ausente o con valor `0`. |
| §1 · Renovación y paridad de acceso | `test_cabecera_en_refresh` y `test_cabecera_no_altera_cuerpo_permisos_ni_bitacora`. Token utilizable y vencimiento según la cabecera. Comparación de cuerpo, código y eventos entre solicitudes normales y automáticas. |
| §2 · Cola y acceso propio | `test_cola_excluye_solo_la_propia` y `test_consulta_propia_pendiente`. Ausencia en cola normal y automática, `403` con `consulta_id` en bitácora en detalle y las dos imágenes. Otro revisor conserva acceso. |
| §2 · Decisión y precedencia | `test_decision_propia_se_rechaza_y_otro_puede_decidir` y `test_consulta_propia_se_rechaza_antes_de_mirar_el_estado`. Rechazo antes de decidir y también cuando la revisión ya está decidida o vencida. |
| §2 · Bitácora caída | `test_denegacion_propia_con_bitacora_caida`. `503` con solo el JSON de error en detalle y las dos rutas de imágenes. |

La recolección sin Docker encontró 18 casos. El arnés reutiliza `config_corta` (12 s), el doble de HU-05 y las referencias sintéticas de HU-06. Restaura el rol de prueba y el permiso de inserción de la bitácora mediante `finally`. La prueba de revisión vencida reutiliza la cadencia de purga de HU-06.

| Corrida del LEAD | Resultado |
|---|---|
| `c13e7e8`, Compose aislado `hu12rojo` | **14 rojas y 4 verdes** en 291 s. Los verdes cubren el rechazo de decisión propia, la paridad de cuerpo y permisos con la cabecera, la renovación con valor distinto de `1` y la bitácora caída en la ruta de captura. |
| `68d8e48`, Compose aislado `hu12verde` | **18 verdes**. |

```powershell
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -m pytest services/api/tests/test_hu12_avisos.py --collect-only -q -p no:cacheprovider
C:/Willy/Trabajo/MININTER/venv-pruebas/Scripts/python.exe -m pytest services/api/tests/test_hu12_avisos.py --integracion -q -p no:cacheprovider --tb=short
```

## Parte 2 · Flutter

| Contrato | Casos en `apps/movil/test/hu12_test.dart` |
|---|---|
| §3 · Sondeo | Rutas, cabecera, primer estado silencioso, cadencia de 15 s, supervisor, intervalo nulo, tiempo máximo de 10 s, respuesta tardía y ausencia de solapamiento. |
| §3 · Fallos y ciclo de vida | Red, respuesta HTTP, cuerpo incompatible, última hora confirmada y recuperación. `401` a AUTH-03. `403` muestra ALA-04 y detiene el sondeo hasta volver a ingresar, incluso si la app vuelve del segundo plano. Pausa, retorno y salida. |
| §4 · Revisor | ALA-03, cantidad de casos nuevos aún pendientes, descarte del aviso, vibración agrupada, números y apertura de REV-01. Lista abierta con desplazamiento preservado y tratamiento de lista vacía o error inicial. REV-02 conserva foco, texto, selección e imágenes. |
| §4 · Agente | ALA-01 y ALA-02, cierres en orden, recuperación de VER-01 y VER-02, navegación base desde el aviso y persistencia durante placa, cámara, rostro y aviso simulado al 105. |
| Adenda 2 · Vista previa del 105 | GET automático en VER-02 al confirmarse por sondeo, sin actividad ni ubicación. GET manual y POST sin cabecera automática. Límite de 15 s, tratamiento de A13, 401, 403 y 503, y continuidad del sondeo cuando la sesión sigue activa. |
| §5 · Sesión | Inactividad activa y en segundo plano, limpieza de sesión, imágenes y avisos. Edición y borrado en placa, motivo, corrección OCR y motivo de revisión. Escritura en ingreso sin sesión y actividad durante renovación automática. |

Ejecutar desde `apps/movil`.

```powershell
C:/Programas_Portables/flutter_3.50.1/flutter/bin/flutter.bat test --no-pub --reporter expanded test/hu12_test.dart
C:/Programas_Portables/flutter_3.50.1/flutter/bin/flutter.bat test --no-pub --reporter expanded test
```

La prueba monta `MovilBuscadorApp` con `MockClient` y un reloj que avanza con `WidgetTester`. El arnés registra las solicitudes y las llamadas al doble de vibración. La interfaz visual, la lectura con TalkBack y la vibración física siguen pendientes de la revisión UX y las sesiones con S23 y S26.

### Evidencia contra `c13e7e8`

- El archivo de entrega falla al cargar porque la versión base de `Dependencias` carece del parámetro `intervaloNovedades`.
- Una copia temporal de la suite, con solo los argumentos `intervaloNovedades` y `vibrar` retirados de la llamada al constructor, ejecutó 44 casos tras la adenda 2. Resultado **40 rojos y 4 verdes**. La base no envía sondeos automáticos al entrar, no muestra el cero confirmado en el inicio del revisor y no comunica al servidor la edición en los cuatro campos autenticados probados. Los casos que requieren un sondeo automático, incluida la vista previa del 105, se detuvieron en esa precondición. Los verdes fueron supervisor, sondeo apagado, escritura en AUTH-01 y GET manual y POST del 105 sin cabecera automática.

Las pruebas existentes de HU-01 y HU-06 se conservaron. Las de HU-01 que esperan actividad al renovar hacen renovaciones normales y la prueba previa de inicio de HU-06 monta la app sin sondeos.

### Verificación de la app de `5762ac7` · Adenda 3

La corrida inicial del LEAD obtuvo **306 verdes y 2 rojas**. La adenda 3 atribuyó ambas fallas a la preparación o a la expectativa de la prueba. Se corrigieron estos dos casos en `hu12_test.dart`.

- La vista previa automática del 105 conserva su límite de 15 s. La prueba verifica A13, comprueba que se omite el sondeo que coincide con la vista previa, completa la respuesta tarde y constata que el siguiente intervalo consulta sin mostrar ALA-02.
- La prueba de escritura enfoca la placa vacía. Escribe con el teclado durante la renovación automática y verifica que la actividad llega al servidor sin otro toque y que se conserva la placa.

La corrida de TESTER de `hu12_test.dart` dio **44 verdes y 0 rojas**. A continuación, la suite completa de `apps/movil/test/` dio **308 verdes y 0 rojas**.

## M-4 · Vibración en el S23, 16 de diciembre de 2026

Sesión según `pruebas/datos/GUION-HU12-VIBRACION-S23.md`, con la app de depuración compilada desde `2f836a8` y el cliente HTTP simulado. Un observador, a ciegas. Modo vibración y ahorro de batería encendido en ambas rondas.

| Vibración al tocar | Bloque | Llamada de Flutter | Solicitadas | Sentidas | Android |
|---|---:|---|---:|---:|---|
| Encendida | 1 | `lightImpact`, la actual | 5 | 5, leves | 5 aceptadas |
| Encendida | 2 | `heavyImpact` | 5 | 5, leves, igual que el bloque 1 | 5 aceptadas |
| Encendida | 3 | `vibrate` | 5 | 5, ligeramente más claras, muy parecidas | 5 aceptadas |
| Apagada | 1 | `lightImpact` | 5 | 0 | 5 ignoradas, `ignored_for_settings` |
| Apagada | 2 | `heavyImpact` | 5 | 0 | 5 ignoradas, `ignored_for_settings` |
| Apagada | 3 | `vibrate` | 5 | 0 | 5 ignoradas, `ignored_for_settings` |

Bloque más claro: el 3 por poco con el ajuste encendido, ninguno con el ajuste apagado. Las 30 solicitudes se cruzaron una por una con el historial de vibración de Android.

**Dictamen.** En este S23, las tres opciones sin permiso dependen de "Vibración al tocar" ("Interacciones táctiles" en este teléfono). Cambiar `lightImpact` por otra de las tres no evita esa dependencia. El humano decide con el LEAD.

**Primer intento, no válido.** Falló por la prueba al ingresar, antes del primer aviso. No hubo solicitudes ni vibraciones contadas. El servidor simulado hacía un `expect` durante un `pump` con reloj real, `flutter_test` lo rechazaba y la app lo recibía como falla de red. La falla se reprodujo en la PC. La misma comprobación de la cabecera pasó al final de cada bloque (`2f836a8`) y la prueba completa corrió en la PC antes de repetir la ronda.

**Estado del teléfono.**

| Dato | Valor |
|---|---|
| App de M-19 antes de cada desinstalación | SHA-256 completo igual al del archivo, `ca8237dd2610…` |
| App de M-19 repuesta al final | SHA-256 completo igual al del archivo |
| "Vibración al tocar" original | Apagada, y apagada al cierre |
| Apagado de pantalla original | No anotado. El humano no lo recuerda. 10 minutos durante la prueba. El valor final lo elige el humano |
| Apertura e ingreso con la app repuesta | Correctos, confirmados por el humano |

**NO VERIFICADO.** El S26, el APK de release, otros modos de sonido, el ahorro de batería apagado y la alternativa con `VIBRATE`.

## Adenda 7 · Tres pruebas de la API corregidas

| Prueba | Corrección |
|---|---|
| `test_hu07_bitacora_db.py::test_la_api_usa_api_app` y `test_hu03_mock_y_roles.py::test_mock_del_contrato` | El contenedor de la API se obtiene con `compose ps -q` del arnés. Ya no quedan nombres fijos de contenedor en las pruebas de `services/`. |
| `test_hu12_avisos.py::test_cola_excluye_solo_la_propia` | Compara con la cola del otro revisor sin ninguna consulta del mismo usuario, tomadas de la base. Crea además una consulta propia anterior, para que el caso no dependa de lo que haya en la base. Sigue exigiendo la ajena, el mismo orden y que el otro revisor vea las propias. |

Corrida de TESTER en `hu12verde`, solo estas tres: **3 verdes** en 59 s. La suite completa la corre el LEAD.

`pruebas/carga/estado_carga.py` y `pruebas/datos/impostores_sfhq.py` también usan nombres fijos de contenedor. Son herramientas aparte, fuera de la suite, y no se cambiaron.

## M-7 · Vibración con `VIBRATE` (contrato §4 bis, adenda 8)

Pruebas y guion escritos desde el contrato, sin mirar el código del DEV. El LEAD corrió la suite completa de la app sobre `ffe11ae`: **320 verdes**.

| Contrato | Prueba |
|---|---|
| Canal, método y sin argumentos | `hu12_vibrar_aviso_test.dart`: `vibrarAviso()` llama una sola vez a `vibrar` |
| Cuándo y cuántas veces se vibra no cambia | Una llamada por actualización, aunque traiga dos casos. Ninguna al entrar ni sin novedades |
| Error al vibrar: no falla nada y el aviso se ve igual | Revisor y agente, con error de Android y con el canal ausente. El aviso sigue, la sesión sigue abierta y la consulta automática continúa |
| `VIBRATE` es el único permiso que se agrega | Manifiesto principal, comparado con los permisos del APK de M-19 |
| `main.dart` usa `vibrarAviso`, sin `HapticFeedback` ni paquetes nuevos | Lectura de `main.dart` y `pubspec.yaml` |
| Vibra como notificación, con el ajuste táctil encendido o apagado, y no en silencio | Guion del S23, tres rondas, con `integration_test/hu12_vibracion_test.dart` |

`Prueba.abrir` de `hu12_test.dart` acepta ahora una función `vibrar`. Los casos existentes no cambian.

**NO VERIFICADO:** "No molestar", vibración de notificaciones apagada y teléfono sin vibrador. Por decisión del LEAD no se agregan rondas para estos casos.

### Sesión del S23, 16 de diciembre de 2026

Código `ffe11ae`, APK de depuración, según `pruebas/datos/GUION-HU12-VIBRACION-S23.md`. Antes del teléfono, la prueba corrió completa en la PC con 5 de 5 solicitudes, el análisis salió limpio y el APK compiló. Sus permisos son los del APK de M-19 más `VIBRATE`, sin otra diferencia.

| Ronda | Interacciones táctiles | Modo | Pedidas | Sentidas | Android | Uso |
|---|---|---|---:|---|---|---|
| 1 | Encendida | Vibración | 5 | 5, claras | 5 aceptadas, 288 a 303 ms | `NOTIFICATION` |
| 2 | Apagada | Vibración | 5 | 5, claras | 5 aceptadas, 290 a 296 ms | `NOTIFICATION` |
| 3 | Apagada | Silencio | 5 | 0 | 5 ignoradas, `ignored_for_ringer_mode` | `NOTIFICATION` |

Las 15 solicitudes se cruzaron una por una con el historial de Android. El patrón pedido fue de 250 ms. La duración de la tabla es la que registró Android.

**Dictamen: PASA** según la adenda 8. El aviso vibra con "Interacciones táctiles" apagada, no vibra en silencio y Android lo trata como notificación.

**Las rondas no son a ciegas.** El PM le adelantó al humano lo que se esperaba en cada una. La comprobación independiente es el registro de Android, que coincide con lo que anotó el humano en las tres.

**Estado del teléfono.**

| Dato | Valor |
|---|---|
| App de M-19 antes de desinstalar y después de reponer | SHA-256 completo igual al del archivo, `ca8237dd2610…` |
| Apertura e ingreso con la app repuesta | Correctos, confirmados por el humano. El teléfono quedó en modo vibración |
| Ajustes leídos por `adb` antes de desinstalar, ya preparados para la ronda 1 | Modo vibración, "No molestar" apagado, ahorro de batería encendido, vibración de notificaciones encendida con intensidad 5 |
| "Interacciones táctiles" original | Apagada, según la sesión de la M-4 |
| Apagado de pantalla original | No se conoce. Lo elige el humano |

**NO VERIFICADO en esta sesión:** el S26, el APK de release y el ahorro de batería apagado.
