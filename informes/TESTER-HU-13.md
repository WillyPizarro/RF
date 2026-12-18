# HU-13 · Pruebas de M-4 y M-5

Contrato HU-13 v1.3 y adendas 1 a 4 del encargo. Se conserva como regresión el caso de la adenda 5, retirada en `1bc50f9`. Los casos móviles montan la app con `MockClient` y datos sintéticos. Las imágenes de prueba se generan durante la ejecución.

| Contrato | Evidencia automatizada |
|---|---|
| §1 · Primera referencia, mismo contenido que vio el revisor, JPEG y PNG, 1 a 3 candidatos, `no-store` | `test_hu13_referencia.py` · `test_referencias_por_orden_y_un_registro_por_apertura` |
| §1 · Rol, existencia y propiedad, estado, orden y prioridad de rechazos | `test_hu13_referencia.py` · `test_sin_permiso_precede_a_consulta_estado_y_orden`, `test_consulta_no_encontrada_precede_al_estado_y_orden`, `test_estado_no_habilitado_precede_al_orden`, `test_orden_ajeno_a_la_consulta` |
| §1 · Bitácora indisponible, error o respuesta inválida de la fuente, candidato sin foto, imágenes de revisor, eliminación y logs | `test_hu13_referencia.py` · `test_bitacora_caida_impide_entregar_la_imagen`, `test_error_de_fuente_no_registra_apertura`, `test_rutas_del_revisor_y_borrado_de_captura`, `test_logs_sin_imagen_ni_identificador_de_persona` |
| §2 · Evento por apertura, campos y datos excluidos, vista previa sin evento y filtro | `test_hu13_referencia.py` · comprobación por apertura y `test_vista_previa_sin_evento_y_filtro_bitacora`. `hu13_bitacora_test.dart` comprueba la etiqueta en BIT-01, su filtro y BIT-02 |
| §3 · Confirmación, orden de lectura, aviso pendiente o registrado, carga a demanda, uno a tres candidatos, semántica y actualización de HU-12 | `hu13_test.dart` · confirmación y DNI, candidatos, sondeo y aviso registrado |
| §3 · Errores por candidato, reintento, API anterior, 15 s, 401/403, sin datos v1.2 y estados sin confirmar | `hu13_test.dart` · casos de error, expiración, recuperación de datos y estados de revisión |
| §3 · Respuesta tardía, salida por Atrás o AVI-01, vencimiento, retención | `hu13_test.dart` · cambio de consulta y pruebas de archivos Dart, caché de Flutter y almacén seguro simulado |
| §3 v1.3 · Pausa tras recuperar «sin datos» | `hu13_test.dart` · nueve casos `M-9`. Segundo toque en el centro de «Reintentar» para uno, dos y tres candidatos, las tres fotos y el aviso a 499 y 500 ms, y ambas acciones sin pausa en la primera carga |
| Regresión · Un reintento fallido no acorta la siguiente pausa | `hu13_test.dart` · el segundo reintento sale bien 200 ms después del fallo. Se descarta el toque a 400 ms del éxito y se acepta un nuevo toque a 501 ms. Aprobado en `820c163` |
| §4–5 · Lectura manual, pegado, borrado, cursor, regex del catálogo, ambigüedad, validación remota, actividad y cámara | `hu13_guion_test.dart` · 19 casos, incluidos los cuatro de la adenda 3. `test_hu13_referencia.py` · `test_api_no_completa_el_guion` verifica el 422 en la API real |

## Pruebas existentes actualizadas

- `hu06_test.dart` · VER-02 revisada con `confirmar` espera el texto del DNI.
- `hu09_test.dart` · los dos casos A13 de VER-02 confirmada con fallo al preparar la vista previa verifican el texto v1.2. Los casos de PLA-05 conservan el texto de A13.
- `hu12_test.dart` · los casos de vista previa automática con expiración de 15 s, HTTP 403 y HTTP 503 verifican el texto v1.2.

## Ejecuciones

| Muestra | Resultado |
|---|---|
| Guion sobre `2026ca1` | 9 fallas funcionales y 10 casos aprobados |
| Guion en `hu-13` con `05ee9a7` | 19 aprobados |
| Etiqueta de bitácora en Flutter | 1 aprobado |
| VER-02 móvil | 23 aprobados, incluidos el foco al cargar o fallar la foto y la posición de los botones al recuperar «sin datos». En el tamaño del arnés, el centro de «Reintentar» quedó fuera del área posterior de «Ver foto de referencia» |
| Regresión dirigida VER-02 y vista previa automática | 28 aprobados |
| M-9 sobre `0f12276` | 5 fallas funcionales y 4 aprobados. Un segundo toque con un candidato abrió AVI-01. A 499 ms, los tres botones de foto hicieron su GET y el botón del aviso abrió AVI-01 |
| M-9 con M-8 en `hu-13` | 9 aprobados. Los botones conservaron su posición, el estado habilitado anunciado y el foco de A13 durante la pausa |
| API | 24 casos recolectados. La preparación de la segunda imagen sintética se corrigió en `3112e15`. El LEAD ejecuta el rojo y el verde en Compose |

Desde `apps/movil`:

```powershell
flutter test --no-pub --reporter expanded test/hu13_guion_test.dart test/hu13_bitacora_test.dart test/hu13_test.dart
flutter test --no-pub --reporter expanded --name 'VER-02|vista previa automática' test/hu06_test.dart test/hu09_test.dart test/hu12_test.dart
flutter test --no-pub --reporter expanded --name M-9 test/hu13_test.dart
flutter test --no-pub --reporter expanded --name 'un reintento fallido' test/hu13_test.dart
```

Desde la raíz, con el proyecto y los volúmenes aislados del turno de Docker y una carpeta de galería de prueba sin fotos previas de los tres candidatos:

```powershell
python -m pytest services/api/tests/test_hu13_referencia.py --integracion -q
```

## Pendiente de verificación

- Composición del teclado Samsung en S23 y S26, TalkBack, capturas y revisión visual en Android. Flutter simula las ediciones del IME y verifica las etiquetas semánticas. El observador de archivos cubre la E/S desde Dart en el arnés.
- Suite completa sobre el commit definitivo, tras conformidad de UX y orden del LEAD.

## Traspaso TESTER

- **Estado.** Pruebas de HU-13 entregadas y UX conforme. Del cierre automatizado queda la suite completa de la API, a cargo del LEAD. Último commit TESTER de pruebas `13e4924`, con la regresión del reintento fallido aprobada.
- **Martes 22 de diciembre.** Validar la foto de referencia en el S23 con el APK de depuración y la API local por cable, usando datos sintéticos. Validar el guion y la composición del teclado Samsung en S23 y S26 con el APK de release. LEAD emite el veredicto de corte con el resultado de la API y de los teléfonos.
- **Worktrees temporales del TESTER.** Conservar los tres bajo `C:\Willy\Trabajo\MININTER\`.

  | Worktree | Base y archivos de prueba copiados |
  |---|---|
  | `Movil_Buscador-hu13-rojo` | `2026ca1` · `apps/movil/test/hu13_guion_test.dart` |
  | `Movil_Buscador-hu13-m9-rojo` | `0f12276` · `apps/movil/test/hu13_test.dart` para el rojo de la pausa |
  | `Movil_Buscador-hu13-m10-rojo` | `820c163` · `apps/movil/test/hu13_test.dart` para la regresión aprobada del reintento fallido |

  Las ejecuciones dejaron archivos generados de Flutter dentro de esos worktrees, como `apps/movil/.dart_tool/` y `apps/movil/build/`.
