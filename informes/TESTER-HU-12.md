# TESTER · HU-12 · M-3

Contrato HU-12 v1 y adenda 1 del encargo. Pruebas de caja negra de las partes 1 y 2, sobre la base `c13e7e8` en el worktree temporal `Movil_Buscador-hu12-rojo`.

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
| §5 · Sesión | Inactividad activa y en segundo plano, limpieza de sesión, imágenes y avisos. Edición y borrado en placa, motivo, corrección OCR y motivo de revisión. Escritura en ingreso sin sesión y actividad durante renovación automática. |

Desde `apps/movil`:

```powershell
C:/Programas_Portables/flutter_3.50.1/flutter/bin/flutter.bat test --no-pub --reporter expanded test/hu12_test.dart
```

La prueba monta `MovilBuscadorApp` con `MockClient` y un reloj que avanza con `WidgetTester`. El arnés registra las solicitudes y las llamadas al doble de vibración. La interfaz visual, la lectura con TalkBack y la vibración física siguen pendientes de la revisión UX y las sesiones con S23 y S26. La suite completa queda para el commit definitivo y la orden del LEAD.

### Evidencia contra `c13e7e8`

- El archivo de entrega falla al cargar porque la versión base de `Dependencias` carece del parámetro `intervaloNovedades`.
- Una copia temporal de la suite, con solo los argumentos `intervaloNovedades` y `vibrar` retirados de la llamada al constructor, ejecutó 38 casos. Resultado **35 rojos y 3 verdes**. La base no envía sondeos automáticos al entrar, no muestra el cero confirmado en el inicio del revisor y no comunica al servidor la edición en los cuatro campos autenticados probados. Los avisos, fallos y retornos que requieren un sondeo quedaron detenidos en la precondición de que haya una solicitud automática. Los tres verdes fueron supervisor, sondeo apagado y escritura en AUTH-01.

Las pruebas existentes de HU-01 y HU-06 se conservaron. Las de HU-01 que esperan actividad al renovar hacen renovaciones normales y la prueba previa de inicio de HU-06 monta la app sin sondeos.
