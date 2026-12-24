# VEREDICTO HU-13 y HU-03 E6: foto de referencia para el agente y guion automático

**LEAD, 2026-12-17.** CONTRATO-HU-13 **v1.3** y ENCARGO-HU-13 con las adendas 1 a 6 (la 5, retirada). Rama `hu-13`, desde `da6aff6`. Código: app `820c163`, API `44ded39`.

## Resultado

**VERDE en local**, con los puntos NO VERIFICADO de abajo. **La unidad no se cierra** hasta la sesión con los teléfonos del martes 22. Si ese día no está en verde, queda fuera del corte del 30 de diciembre.

| Corrida del LEAD | Sobre | Resultado |
|---|---|---|
| API de HU-13, código anterior | `2026ca1` | 23 rojas y 1 verde. Es lo esperado: la ruta no existe, y la verde comprueba algo que no cambió |
| API de HU-13, código nuevo | `44ded39` | **24 verdes, 0 rojas** |
| API, suite completa con integración | `13e4924` | **454 verdes, 1 roja, 24 omitidas** (22 del VPS y 2 que se omiten siempre), 36 min |
| La roja, corregida (arbitraje 1) | `bdfdfa3` | `test_contrato_openapi.py`: **4 verdes** |
| App, `apps/movil/test/` completo, en un checkout limpio | `13e4924` | **373 verdes, 0 rojas**; analizador sin incidencias |
| Simuladores, dentro del contenedor | `13e4924` | 118 verdes, 31 omitidas. HU-13 no los cambia |

La suite completa no se repitió tras la corrección: de `13e4924` a `bdfdfa3` solo cambia una línea de esa prueba. Las 18 unitarias de Java y el rojo de las pruebas de la app los informan el DEV y el TESTER; el LEAD no los repitió.

## Trazabilidad

| Criterio | Contrato | Prueba | Resultado |
|---|---|---|---|
| HU-13 E1 · Confirmada: texto del DNI, código, nombre y foto con un toque | §1 y §3 | `test_hu13_referencia.py` (referencias por orden) y `hu13_test.dart` (confirmación y DNI) | 🟢 |
| HU-13 E1 · Cada apertura es un registro; sin tocar, ninguno | §2 | `test_hu13_referencia.py` (un registro por apertura, vista previa sin evento) y `hu13_bitacora_test.dart` | 🟢 |
| HU-13 E2 · Sin confirmación no hay foto | §1 y §3 | `test_estado_no_habilitado_precede_al_orden` y `hu13_test.dart` (VER-02 por estado) | 🟢 |
| HU-13 E3 · Solo el agente que consultó | §1 | `test_sin_permiso_precede_…` y `test_consulta_no_encontrada_precede_…` | 🟢 |
| HU-13 E4 · Falla la foto, o no se puede registrar | §1 y §3 | `test_error_de_fuente_no_registra_apertura`, `test_bitacora_caida_impide_entregar_la_imagen` y `hu13_test.dart` (errores, 15 s) | 🟢 |
| HU-13 E5 · El revisor no ve más que antes | §1 | `test_rutas_del_revisor_y_borrado_de_captura` | 🟢 |
| HU-13 E6 · La captura se borra igual | §1 | La misma, y `hu13_test.dart` (la foto no queda en caché, archivos ni almacén) | 🟢 |
| HU-13 E7 · Dos o tres candidatos, sin destacar ninguno | §3 | `hu13_test.dart` (candidatos en orden, con fotos independientes) | 🟢 |
| Pausa de 500 ms tras recuperar "sin datos" | §3 v1.3 | `hu13_test.dart`, M-9 | 🟢 |
| HU-03 E6 · Guion automático | §4 y §5 | `hu13_guion_test.dart` y `test_api_no_completa_el_guion` | 🟢 |
| Diseño (UX) | Wireframe HU-13 | `docs/ux/revisiones/HU-13.md`, 13 capturas | 🟢 0 BLOQUEA |

## Arbitrajes y revisión

| # | Hallazgo | Desenlace |
|---|---|---|
| 1 | `test_contrato_rutas_vigentes` no tenía la ruta nueva | Se apartó la **prueba**: §1 la define. La comparación exacta sigue (`bdfdfa3`) |
| 2 | La API decodificaba la foto entera | Se apartó el **código**: podía rechazar una foto que el revisor sí vio (M-6, `44ded39`) |
| 3 | El guion no salía mientras el teclado componía, ni al pegar sobre un texto más largo | Se apartó el **código** (M-7, `05ee9a7`) |
| 4 | Un doble toque podía dejar una apertura no querida | **El contrato no lo decía**: v1.3, decisión del PM |
| 5 | Adenda 5, pausa tras un reintento fallido | **Error de lectura del LEAD.** El código ya cumplía y se retiró. Quedó una prueba de regresión |

Las tres primeras corridas de la API tuvieron errores de montaje, del LEAD o del arnés: no se cuentan, salvo el verde de la tercera. Las pruebas de HU-06, HU-09 y HU-12 solo cambiaron los textos aprobados por el humano. Ninguna se aflojó.

## Rutas y commits

Cada rol tocó solo sus rutas. `apps/movil/test/`, que el mapa de `AGENTS.md` no nombra, la escribió solo el TESTER, como en HU-12. Todos los commits llevan prefijo y ninguno lleva coautor. Sin IP, claves ni fotos. Sin migraciones, variables de entorno ni dependencias nuevas.

## NO VERIFICADO

1. Teclado Samsung real en el S23 y el S26: que el guion aparezca al completar la placa.
2. La foto en un teléfono. El martes 22, en el S23 con la app de depuración y la API local. En el S26, recién tras desplegar la API.
3. La ruta nueva en el VPS.
4. TalkBack y la medida real de los botones (48 dp).
5. Los estados sin captura de la sección 4 de la revisión del UX.

## Antes del PR

1. Desplegar HU-12 y después integrar `main` en `hu-13`. Si el código y las pruebas no cambian, la suite no se repite.
2. APK y teléfonos el martes 22.
3. Nota del ARCH en el ADR-0008 y evento en TECH-DESIGN.
4. PR separado, merge y despliegue el miércoles 23, cada uno con el OK del humano.
