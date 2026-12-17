# VEREDICTO HU-12: avisos en la app (partes 1 y 2)

**LEAD, 2026-12-16.** Contrato: CONTRATO-HU-12 **v1.2** (solo retira la parte 3), con las adendas 1 a 8 de ENCARGO-HU-12. Rama `revisor-web`, código `ffe11ae`.

## Resultado

**VERDE en local**, con los puntos NO VERIFICADO de abajo. La unidad **no se cierra** hasta probar el APK de *release* en los teléfonos (martes 22). La parte 3 (VER-02 encima) **no se hace**: el PM confirmó el 2026-12-16 la versión base aprobada por el humano. Queda como mejora futura.

| Corrida del LEAD | Sobre | Resultado |
|---|---|---|
| API, suite completa con integración | `2188609` (pruebas `434610e`) | **431 verdes, 0 rojas, 24 omitidas** (22 del VPS, sin `URL_VPS`, y 2 que se omiten siempre), 33 min |
| App, `apps/movil/test/` completo | `ffe11ae` | **320 verdes, 0 rojas**; analizador limpio |

La API no cambió entre las dos corridas: de `434610e` a `ffe11ae` no hay cambios en `services/`, `infra/` ni `contratos/`.

**Vibración en el S23** (TESTER, `9caa73d`, app de depuración con `ffe11ae`): 5 de 5 con "Interacciones táctiles" encendida, 5 de 5 apagada y 0 en silencio. Uso de notificación en las 15. El observador conocía lo esperado; el registro de Android coincide con lo que anotó.

## Trazabilidad

| Criterio (HU-12) | Contrato | Prueba | Resultado |
|---|---|---|---|
| E1 · Aviso al revisor | §4 | `hu12_test.dart`, "§4 · revisor" | 🟢 |
| E2 · Aviso al agente, también durante otra consulta | §4 | `hu12_test.dart`, "§4 · agente" | 🟢 |
| E1 y E2 · Vibra | §4 y §4 bis | `hu12_vibrar_aviso_test.dart` y guion del S23 | 🟢 en depuración |
| E3 · Falla la consulta automática | §3 | `hu12_test.dart`, "§3 · sondeo automático" | 🟢 |
| E4 · La consulta automática no prolonga la sesión; escribir sí | §1 y §5 | `test_hu12_avisos.py` (vencimiento, cabecera y renovación) y `hu12_test.dart`, "§5 · sesión" | 🟢 |
| E5 · Su propia consulta | §2 | `test_hu12_avisos.py` (cola, acceso, estado, decisión y bitácora caída) | 🟢 |
| E6 · Vuelve del segundo plano | §3 | `hu12_test.dart` (pausa, vuelta y sesión vencida) | 🟢 |
| HU-09 · Vista previa del 105 automática | Adenda 2 | `hu12_test.dart`, "Adenda 2" | 🟢 |
| Diseño (UX) | Wireframe HU-12 | `docs/ux/revisiones/HU-12.md`, 30 capturas | 🟢 0 BLOQUEA |

Casos del contrato que la HU no pide: la actividad durante una renovación automática (decisión propuesta 2) y el permiso `VIBRATE` (§4 bis). Los dos están aprobados por el humano.

## Arbitrajes

| # | Rojo | Desenlace | Cita |
|---|---|---|---|
| 1 | Vista previa del 105 y sondeo a la vez | Se apartó la **prueba** | §3: "Nunca dos automáticas a la vez" |
| 2 | Escribir durante una renovación automática | Se apartó la **prueba**, solo en la preparación. **Lo que comprueba no cambió** | §5: "Esa actividad llega igual al servidor, sin esperar otro toque" |
| 3 | Cola del revisor con casos propios anteriores | Se apartó la **prueba**; ahora es más estricta | §2: `GET /v1/revisiones` "No la incluye. Las demás siguen igual" |
| 4 | HU-03 y HU-07: contenedor buscado por un nombre fijo | Se apartó la **prueba**: dependía del nombre del proyecto Docker | Sin cambio de contrato |
| 5 | REV-02: "Guardar decisión" quedaba bajo el teclado | Se apartó el **código**. Corregido en `4e38a07`; dos pruebas nuevas, rojas sin el arreglo | Criterio del UX, `docs/ux/revisiones/HU-12.md` |
| 6 | La vibración dependía de "Interacciones táctiles" | **El contrato no lo decía.** El humano eligió `VIBRATE`: contrato v1.1 | §4 bis |

Ningún desacuerdo llegó a una segunda vuelta. Ninguna prueba se aflojó.

**Prueba de vibración:** su primera versión falló en el teléfono por un error propio. El LEAD la había aceptado sin pedir una corrida completa en la PC; desde entonces se exige.

## Rutas y commits

Cada rol tocó solo sus rutas, salvo una excepción autorizada por el LEAD: el TESTER escribió `apps/movil/integration_test/hu12_vibracion_test.dart` y pruebas en `apps/movil/test/`, carpetas que el mapa de `AGENTS.md` no nombra. Todos los commits llevan prefijo y ninguno lleva coautor. Sin IP, dominio, claves ni fotos reales.

## NO VERIFICADO

1. El APK de *release* con HU-12 en el S23 y el S26: avisos, vibración, placa y rostro.
2. La API de HU-12 en el VPS.
3. TalkBack: que lea el aviso una sola vez y que ✕ diga "Cerrar aviso".
4. Teclado abierto con la letra al máximo, en un teléfono.
5. Vibración con "No molestar", con la vibración de notificaciones apagada, en un teléfono sin vibrador y en Android 12 o anterior, donde el silencio podría no bloquearla.

## Antes del PR único

Control del lunes 21 · APK de *release* con `revisar_registradores_mlkit_apk.py` en verde · teléfonos el martes 22 · ADR-0022 a Aceptado solo en lo que usa HU-12, con `VIBRATE` anotado (lo pide el PM a ARCH) · OK del humano. DESPLIEGUE-01 tiene su propio veredicto: `informes/VEREDICTO-DESPLIEGUE-01-M20.md`.
