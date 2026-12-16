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
