# VEREDICTO — HU-05 Verificar un rostro y HU-06 Revisar una posible coincidencia (bloque)

**Contratos:** `docs/contratos/CONTRATO-HU-05.md` **v1.8**, `CONTRATO-HU-06.md` **v1.2**, `CONTRATO-HU-04.md` **v9** (botón ⓘ), `CONTRATO-HU-07.md` **v7** (etiquetas de la bitácora) y `contratos/motor/motor.yaml`. Las versiones las aprobó el humano vía PM y las cambios están registrados en el changelog de cada contrato y en las M-n de `ENCARGO-HU-05.md`.
**Rama:** `hu-05` (base `main` `3394312`) · **Commit definitivo del código:** `9bdb022`. Después solo hubo commits de documentos: encargo `1620d6b` e informe del TESTER `954936c`.
**Código del DEV:** el último de la app es `0ebbbe7`, que generó el APK `07ca9f28…03cb3` usado en el S23. El último del servidor es `75948c6` (M-34 p.3). Informe: `informes/DEV-HU-05.md` (hasta `501abed`, M-42).
**Pruebas del TESTER:** `apps/movil/test/`, `apps/movil/integration_test/`, `services/{api,motor,simuladores}/tests/` y `pruebas/datos/`. Informe: `informes/TESTER-HU-05.md` (hasta `954936c`, M-44).
**Revisión del UX:** `docs/ux/revisiones/M-43-capturas-HU05-HU06.md` (`9bdb022`): conforme con observaciones, 0 BLOQUEA.
**Fecha:** 2026-12-05 · **LEAD**, skill `veredicto`
**Resultado:** 🟢 **VERDE con `NO VERIFICADO` y un desvío del ADR-0008**:
- no queda ningún rojo propio de HU-05/06;
- los 2 rojos de la suite son **previos** y ajenos al bloque, y están arbitrados (§5);
- los `NO VERIFICADO` (§7) y el desvío de retención (§8) **los acepta o no el humano** antes del PR.

---

## 1. Propiedad de rutas

Revisé `git log 3394312..hu-05 --name-only` (219 commits): agrupé por prefijo y comparé cada archivo con el mapa de `AGENTS.md` de la rama.

| Rol | Archivos | ¿Dentro de sus rutas? |
|---|---|---|
| `[DEV]` | `apps/movil/` sin `test/` ni `integration_test/`, `services/{api,motor}/` sin `tests/`, `infra/`, `contratos/{api,motor}/`, `docs/despliegue/`, `informes/DEV-HU-05.md` | Sí |
| `[TESTER]` | `apps/movil/{test,integration_test}/`, `services/{api,motor,simuladores}/tests/`, `pruebas/{carga,datos}/`, `informes/TESTER-{HU-05,CARGA}.md` | Sí |
| `[UX]` | `docs/ux/` | Sí |
| `[BA]` | `docs/hus/` | Sí |
| `[LEAD]` | `docs/contratos/`, `AGENTS.md` | Sí |
| `[PM]` | `PRD.md`, `entregables/osigp/OSIGP-FR-01_*` | Sí |
| `[PM]` | `42f6765`: `entregables/osigp/OSIGP-FR-02_*.docx` | **No**: FR-02 es del BA |
| `[PM]` | `384cbb0`: `entregables/osigp/diagramas/fr02_{contexto,arquitectura}.svg` | **No**: `diagramas/` no tiene dueño en `AGENTS.md` |

- **Hallazgo de rutas, sin efecto en el código:** los dos commits del PM del 2-dic. El humano decide si los acepta y si `entregables/osigp/diagramas/` entra en el mapa de `AGENTS.md`. No es un rojo del bloque.
- Todos los commits llevan prefijo de rol.
- En la diferencia con `main` no hay imágenes, APK, llaves, certificados ni `.env`. Lo comprobé con `git diff --name-only` filtrando por extensión.

## 2. Versión del contrato

El DEV y el TESTER trabajaron sobre las mismas versiones: HU-05 v1.8, HU-06 v1.2 y HU-04 v9. Las citan los dos informes y las M-9 a M-44 del encargo. Cada versión nueva se avisó a los dos en la misma M-n: v1.8 en la M-9 y v9/v1.7 en la M-5. **El veredicto vale.**

Desde `0ebbbe7` no hay commits de la app fuera de las pruebas (`git log 0ebbbe7..hu-05 -- apps/movil` sin `test/` ni `integration_test/` da vacío), así que el APK del S23 es el código que se entrega. En el servidor, el único cambio posterior es `75948c6`, el umbral bajo por defecto, y lo cubre `test_sin_variables_arranca_con_0363_028_y_demo_nocal`.

## 3. Corridas

| Corrida | Quién | Resultado |
|---|---|---|
| Suite completa M-44 sobre `9bdb022` (una sola vez, 28 min) | TESTER (`954936c`) | `api --integracion` **352 / 0 rojos / 23 omitidas**; motor **13 / 0 / 0**; simuladores **134 / 2 previos / 11 omitidas**; `flutter test` **173 / 0 / 0**. Total **672 en verde, 0 rojos nuevos** |
| `flutter test` completo sobre `954936c` (la app es idéntica a `9bdb022`) | **LEAD**, 5-dic | **173 de 173 en verde** (`All tests passed!`) |
| `integration_test` en el S23 (R1 a R8, R4, R6 v1.8, R7, R7b, R8.a/b) con el APK `07ca9f28` | DEV por `adb` (M-13 a M-23, 30-nov) | **Todo en verde** (ENTREGA DEV `2e379ee`) |
| Sesión del bloque en el S23 (H1 a H10, M-40/M-41, 3-dic) | Humano, DEV-A y TESTER | **Sin rojos** (`0363712`, `c75fb23`) |
| Borrado por vencimiento (M-42, 5-dic) | DEV-A (`501abed`), TESTER (`b32aac7`) | 55 vencidas (44 de P1/P2 y 11 sintéticas), 55 `CAPTURA_ELIMINADA` por vencimiento, **0 guardadas** |
| Estado final de la `api` | TESTER | `infra/.env` (15 claves iguales), salud `200`, motor `listo` con 20 personas, 0,363/0,28 `demo-nocal-2026-11-26` |

**El LEAD no repitió la suite contra el sistema.** El humano ordenó correrla una sola vez y el arnés recrea la `api` con configuraciones de prueba. Comprobé por mi cuenta la parte que no toca el sistema (`flutter test`, 173/173). Lo demás descansa en el registro del TESTER: comandos, horas y logs en su scratchpad `m44\`.

**Omitidas (34), ninguna cuenta como verde:**
- 21 de `test_despliegue_vps.py`, porque K3 espera el VPS.
- 2 esqueletos de HU-01/02, cubiertos por otras pruebas.
- 3 de `test_contratos_yaml.py`, porque falta `openapi-spec-validator` en el venv.
- 4 de `test_herramientas.py`, que se verifican dentro del contenedor.
- 3 de `test_hu05_carga_jpeg.py`, que no pisan la galería de la demo; el §7 ya estaba en verde en `bd788e2`.
- 1 de `test_reinicio.py`, que pide `--reinicio`.

## 4. Matriz de trazabilidad

### HU-05 (escenarios 1 a 7; del 8 al 10 quedan fuera del MVP, decisión del humano del 24-nov)

| Criterio de aceptación (HU) | Caso del contrato | Prueba | Resultado |
|---|---|---|---|
| E1 · Captura válida con posible coincidencia | v1.8 §1 (`POST /v1/consultas/rostro`, candidato), §4 (captura cifrada), §6 ROS-05 | `test_posible_coincidencia`, `test_candidato_cifrada`; `integration_test` R2; bloque H1 y H10 (P1 5/5, P2 10/10) | 🟢 |
| E2 · Mala calidad, se rechaza con su motivo y no se compara | §5 (en el dispositivo), §1 (en el servidor), §6 ROS-03 | R1 (dispositivo, nada en la API), R3 ("Imagen borrosa"), `test_rechazada_en_el_servidor`, `test_imagen_sin_rostro`; bloque H2 (3 malas) | 🟢 · **H2.b contraluz `NO VERIFICADO`** |
| E3 · No concluyente (banda intermedia) | §1 (0,28 ≤ s < 0,363), ROS-06 | `test_no_concluyente_y_sin_coincidencia[banda]`; R2 (`r2_no_concluyente`) | 🟢 |
| E4 · Sin coincidencia | §1 (< 0,28), ROS-07; no se guarda nada | `test_no_concluyente_y_sin_coincidencia`, `test_no_candidato_no_deja_nada`; R2 (`r2_sin_coincidencia`) | 🟢 |
| E5 · El servicio de comparación no responde, y nunca se convierte en negativo | §2 (errores del motor), §3 (motor aparte) | `test_motor_falla_sin_reintento`, `test_motor_detenido`, `test_motor_lento`, `test_motor_sin_galeria`, `test_respuesta_fuera_de_contrato`, `test_vuelve_el_motor`; `integration_test` R4 | 🟢 · ROS-08 en captura `NO HECHO` (lo cubre R4) |
| E6 · Permiso de cámara negado | §6 ROS-09, R6 v1.8 (*user-fixed*) | `integration_test` R6 v1.8; captura `B6-ROS-09` | 🟢 |
| E7 · Permiso retirado después | §6 ROS-09 | bloque H4; captura `H4-ROS-09-permiso-retirado` | 🟢 · **1.er intento de H3 `NO VERIFICADO`** |
| Explicación de ML Kit a pedido (PA #31, nota de la HU) | v1.7/v1.8 §6 R5 y HU-04 v9 (decisiones 6 a 8) | `integration_test` R5; `hu04_ocr_test.dart` (44, v9); UX B1 a B6 y M-43 | 🟢 · **H6.1 TalkBack y foco de la precisión 5 `NO VERIFICADO`** |
| Motivo obligatorio (regla 2) | §1 | `test_sin_motivo`, `test_otro_corto`, `test_faltan_motivo_y_captura` | 🟢 |
| Solo el agente, con sesión | §1 | `test_otro_rol`, `test_sin_sesion` | 🟢 |
| La captura se borra (regla 5, ADR-0008) | §4 | `test_no_candidato_no_deja_nada`, `test_vencimiento`; M-42 (55 de 55, 0 guardadas) | 🟢 · **ver el desvío de §8** |
| Sin imagen en eventos ni logs | §8 | `test_ningun_evento_lleva_la_imagen`, `test_logs_sin_la_imagen`, `test_no_guarda_nada` | 🟢 |
| La palabra prohibida no aparece (regla 1) | §8 | `test_palabra_prohibida_en_el_repositorio`; UX M-43 (25 capturas) | 🟢 |
| Motor en un servicio aparte, con umbrales por variable | §3 (ADR-0019) | `services/motor/tests` (13), `test_cambiar_la_version_del_umbral_sin_tocar_codigo`, `test_sin_puerto_publico` | 🟢 · **umbrales NO CALIBRADOS** (`demo-nocal`) |
| Sin dejar nada en el teléfono | §8, R8 | `integration_test` R8 (almacén, dos veces), R8.a/b; bloque H9.4 | 🟢 |

### HU-06 (escenarios 1 a 4)

| Criterio de aceptación (HU) | Caso del contrato | Prueba | Resultado |
|---|---|---|---|
| E1 · El revisor confirma una coincidencia | v1.2 §1 (cola), §2 (imágenes), §3 (decidir), §5 REV-01/02/04 | `test_cola_y_detalle`, `test_captura_descifrada_y_vista_registrada`, `test_referencia`, `test_decision_valida`; `hu06_test.dart` REV-01/02/04; R7; bloque H5 (V-295e) | 🟢 · **REV-01 a REV-03 en el teléfono sin revisión del UX (no hay capturas)**; REV-04 lo confirmó el humano |
| E2 · Decidir sin motivo | §3 | `test_sin_motivo`, `test_sin_decision`; `hu06_test.dart` REV-03 | 🟢 |
| E3 · Nada automático antes de revisar (regla 4) | §4 (lo que ve el agente) | `test_lo_que_ve_el_agente`, `test_rutas_del_agente_para_otro_rol`; `hu06_test.dart` VER-01/VER-02 pendiente | 🟢 |
| E4 · Revisión vencida a las 24 h | §3, §4 (vencida), ADR-0008 | `test_vencida_no_aparece_y_el_agente_la_ve`, `test_vencimiento`; `hu06_test.dart` VER-01 "⌛ … No concluyente" y VER-02 vencida; R7b; M-42 en la base | 🟢 · **VER-01 tras el vencimiento visto en el S23 `NO VERIFICADO`** |
| La revisión no la hace quien consultó (ADR-0003) | §1, §3 | `test_rutas_del_revisor_para_otro_rol` | 🟢 |
| Concurrencia y fallos | §3 (409, *fail-closed*, bitácora caída) | `test_ya_decidida_y_410_en_las_imagenes`, `test_decisiones_simultaneas_solo_una_gana`, `test_captura_fail_closed`, `test_decision_con_bitacora_caida`; `hu06_test.dart` 409 | 🟢 |
| Bitácora de la revisión (HU-07 v7) | §6 | `test_bitacora_de_la_revision`, `test_get_bitacora_sin_score` | 🟢 · etiquetas provisionales revisadas por el UX |

**Criterios sin caso o sin prueba:** ninguno dentro del alcance.
**Casos del contrato sin criterio de la HU:** la explicación de ML Kit (R5) viene de PA #31, decisión del humano. La galería de 20 y la sanidad (§7) son datos de la demo, no de la HU. El negocio ya los aprobó, así que no hay nada que confirmar.

## 5. Arbitrajes

**De este veredicto:**

| Rojo | Lo que dice el contrato y lo que pasa | Desenlace | Destinatario | Vuelta |
|---|---|---|---|---|
| `test_aislamiento::test_caddyfile_no_enruta_a_simuladores` (simuladores, **previo**) | Busca `infra/Caddyfile`, pero desde DESPLIEGUE-01 v2 el proxy es NGINX | **Se apartó la prueba** | TESTER | 1 |
| `test_aislamiento::test_app_no_conoce_el_simulador` (simuladores, **previo**) | Busca `apps/movil/src/`, pero desde CONTRATO-MIGRACION-FLUTTER la app está en `apps/movil/lib/` | **Se apartó la prueba** | TESTER | 1 |

Los dos son **anteriores al bloque** (anotados el 2-dic en el gate de API-JAVA) y no prueban nada de HU-05/06, así que **no bloquean este veredicto**. Su corrección va al TESTER en una M-n aparte, fuera de este PR, salvo que el humano diga otra cosa.

**Del ciclo (ya cerrados, para el registro):**
- R6 → el contrato no lo decía → v1.8.
- R8 almacén → se apartó el código → `c21467d` y `0ebbbe7`.
- R2 → se apartó el dato → TESTER `66c0777`.
- Sin `Salir` entre casos → se apartó la prueba, en 2 vueltas: M-13 b y M-19 (`6715fa1`). No llegó a la 3.ª.
- R7b, aserción global → se apartó la prueba → `e71f50d`.
- 8.5 y sección 10 (migración) → se apartó la prueba.
- Bloque del 3-dic: sin rojos (M-41).

## 6. Trampas

Ninguna detectada:
- Los cambios de pruebas entre vueltas los verifiqué. En M-13 b y M-19 usé `diff -w`: solo cambia el envoltorio y no se quitó ninguna aserción. En M-22 (`e71f50d`) se acota la aserción a su fila y se agrega una guarda contra `findsNothing` vacío.
- En el código del DEV no hay casos especiales para pasar pruebas.
- Las pruebas de vencimiento y de borrado afirman sobre la base y los eventos, no solo sobre la respuesta.

## 7. `NO VERIFICADO` (para que el humano los acepte o no)

1. **H2.b contraluz:** dio ROS-05 (V-c949) en lugar de un rechazo. Es un dato del flujo, no un rojo.
2. **H6.1 TalkBack**, el foco al abrir y cerrar la tarjeta del ⓘ (precisión 5) y el área táctil de la "←". Pasan a la vuelta del S23 con TalkBack de HU-09.
3. **VER-01 en pantalla tras el vencimiento:** cubierto por `flutter test` y por la base (M-42), pero no visto en el S23.
4. **La fila "● … Revisada" de V-295e en captura** (obs. 2 del UX). La revisión se ve correcta en VER-02.
5. **REV-01 a REV-03 en el teléfono:** sin capturas para el UX. REV-04 lo confirmó el humano.
6. **Vuelta al ingreso a las 20:52** del 3-dic (se infiere que fue `Salir`) y **1.er intento de H3**.
7. **Carrera "el cierre por 401 pisa un login nuevo"** (M-23): riesgo anotado, sin rojo que la muestre y sin cambio de código.
8. **Default externo de `CARPETA_ROSTROS`** en el soporte de las pruebas: el `--dart-define` lo reemplaza.
9. **EXIF de salida del recorte de la app** (sección "Recorte de la app" del DEV).
10. **La app en el S26 Ultra (K3)** y la descarga del release: esperan el VPS.
11. **Las omitidas de §3**, en especial las 3 de carga JPEG y las 3 de contratos YAML.
12. **Umbrales 0,363/0,28 NO CALIBRADOS** (`demo-nocal-2026-11-26`). La tabla C y la sanidad son datos con n = 2, sin conclusión de calibración (ADR-0019 punto 5).

## 8. Desvío del ADR-0008 (retención máxima de 24 h)

- **Qué pasó:** las 55 capturas con candidato sin decidir de la sesión del 3-dic estuvieron guardadas unas **44 a 45 h**, no 24 h:
  - 44 de P1 y P2, tomadas entre el 4-dic a las 01:49Z y a las 02:20Z;
  - 11 sintéticas, tomadas hasta las 03:22Z de ese día;
  - la purga corrió el 5-dic a las 23:14:37Z.
- **Por qué:** el compose estuvo detenido con `stop` desde el apagado de la PC del 3-dic (decisión del humano) hasta el 5-dic. La purga corre dentro de la `api`, así que con la `api` detenida no puede correr. No es un fallo del código: con la `api` arriba, `test_vencimiento` y R7b muestran el borrado a tiempo.
- **Evidencia:**
  - el DEV-A en `501abed` (log `capturas_vencidas revisiones=55` a las 23:14:37Z);
  - el TESTER en `b32aac7` (Registro de borrado, con la nota del exceso);
  - la adenda de la M-42 y la adenda 2 de la M-42 del encargo.
- **Riesgo para producción:** si la `api` está caída más de 24 h, la retención se alarga sin control. Como brecha posible para el ARCH queda la purga al arrancar, que **sí** existe, frente a una purga independiente de la `api`. No se resuelve en este PR.
- **Para el humano:** aceptar el desvío y que conste en el acta OSIGP FR-10 (PM).

## 9. Lo que sigue

- **PR preparado SIN push:** la rama `hu-05` contra `main`, con este veredicto, la matriz y las versiones de los contratos en la descripción. El push y la apertura del PR esperan el OK del humano vía PM.
- **Después del PR:**
  - M-n al TESTER por los 2 previos de `test_aislamiento`;
  - vuelta del S23 de HU-09 (TalkBack, H6.1, precisión 5, área táctil, VER-01 vencida en pantalla);
  - gate de API-JAVA.
