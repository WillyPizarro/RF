# VEREDICTO — HU-09 Avisar al 105 (simulado)

**Contratos:** `docs/contratos/CONTRATO-HU-09.md` **v1.8** y `CONTRATO-HU-07.md` **v10** (textos de la bitácora). Cambios en el changelog de cada uno y en las M-n de `ENCARGO-HU-09.md` (M-1 a M-18).
**Rama:** `hu-09-java` (`hu-09` más el merge local de `api-java` `1e30504`), **sin push** · **Commit de código bajo prueba:** `2060596`. Después, solo documentos del LEAD.
**Entregas:** DEV-A `informes/DEV-HU-09.md` · DEV-B `informes/DEV-B-HU-09.md` (`ba1fb25`) · TESTER `informes/TESTER-HU-09.md` (`d002df0`) · UX `docs/ux/revisiones/HU-09-aprobacion-final-S23.md` (`61eb49b`) y `HU-07-M-14-bitacora.md` (`11511db`).
**Fecha:** 2026-12-15 · **LEAD**, skill `veredicto`
**Resultado:** 🟢 **VERDE con `NO VERIFICADO`**. No queda ningún rojo. **El humano aceptó los 10 puntos de la §7 para el MVP** (vía PM, 2026-12-15); cuatro son condición antes de un piloto.

---

## 1. Propiedad de rutas

Revisé `git log --no-merges api-java..HEAD --name-only` agrupado por prefijo, contra el mapa de `AGENTS.md` de la rama.

| Rol | Archivos | ¿En sus rutas? |
|---|---|---|
| `[DEV]` | `apps/movil/` sin pruebas, `contratos/api/openapi.json`, `docs/despliegue/`, `informes/DEV-HU-09*.md`, `informes/DEV-TRASPASO-CODEX.md` | Sí |
| `[DEV-B]` | `services/api-java/`, `informes/DEV-B-HU-09.md` | Sí |
| `[TESTER]` | `apps/movil/{test,integration_test}/`, `services/api/tests/`, `informes/TESTER-*.md` | Sí |
| `[UX]` | `docs/ux/` | Sí |
| `[LEAD]` | `docs/contratos/` y este informe | Sí |

Sin imágenes, APK, llaves, certificados, pcap ni `.env` en la diferencia (filtro por extensión). La palabra prohibida no aparece en las líneas nuevas de la app, la API Java ni `openapi.json`. Las únicas coordenadas versionadas son los valores fijos de prueba del TESTER, no una lectura del teléfono.

## 2. Versión del contrato

Los roles trabajaron sobre las mismas versiones, avisadas en cada M-n. La v1.8 no cambia código ni pruebas: fija lo que la app ya hacía. **El veredicto vale.**

## 3. Suite completa (M-18), una sola vez, corrida por el LEAD

Compose de `-hu09java` con `datos-bd-java`; motor real con 20 personas `demo-nocal-2026-11-26`.

| Corrida | Hora | Resultado | Esperado |
|---|---|---|---|
| API Java (`services/api/tests --integracion --api-java`) | 12:53 a 13:23 | **416: 393 verdes, 0 rojos, 23 omitidas** | Igual |
| Simuladores | 13:23 a 13:32 | **147: 136 verdes, 0 rojos, 11 omitidas** | Igual |
| Motor | 13:32 a 13:33 | **13 de 13** | Igual |
| `flutter test` | después | **264 de 264** | Igual |
| `flutter analyze` | después | **0 incidencias** | Igual |

Total: **806 verdes, 0 rojos, 34 omitidas**. Salidas en `Movil_Buscador_capturas\HU09\suite-2060596\`, fuera del repo. `test_hu09_aviso_105.py`: **35 de 35**.

**Omitidas, ninguna cuenta como verde:** 21 del VPS (sin `URL_VPS`), 2 esqueletos de HU-01/02, 3 de `test_contratos_yaml.py` (falta `openapi-spec-validator`), 4 de `test_herramientas.py` (se verifican dentro del contenedor), 3 de `test_hu05_carga_jpeg.py` (no pisan la galería) y 1 de `test_reinicio.py`. Ninguna es de HU-09.

Al terminar, el compose volvió a `-hu05` (salud 200, 20 personas) y quedó detenido. Volúmenes y respaldos, intactos; `infra/.env`, borrado de `-hu09java`.

## 4. Matriz de trazabilidad

"API" es `test_hu09_aviso_105.py`; "App", `hu09_test.dart`; "S23", la sesión del 15-dic (`DEV-HU-09.md` §8).

| Criterio de la HU | Caso del contrato | Prueba | Resultado |
|---|---|---|---|
| E1 Placa con requisitoria | §1.1, §1.2, §2, A1, A4, A5, A8, A10, A14, A18 | API `get_placa_habilitada`, `post_placa_registra_un_aviso`; App A1, A4, A5, A8, A10, A14, A18; S23 IT.1b, P2 a P4, P7 | 🟢 |
| E1 y E2: nada sale hacia una central | §1.2, §4, §4.1 p. 2 y 5 | S23 P9, en un solo aviso: único destino fuera de la API, `firebaselogging` | 🟢 en esa ventana; el resto, §7 |
| E2 Coincidencia confirmada | §1.1, §1.2, A1, A8, A18 | API `get_rostro_confirmado`, `post_rostro_registra_y_no_cambia_la_revision`; App A1, A8, A18; S23 R1 a R3 | 🟢 |
| E3 Sin permiso o sin GPS | A6, A7 | API `post_placa_registra_un_aviso[False]`; App A6, A7; S23 IT.1c, P3/P4, P8 | 🟢; dos variantes en el teléfono, §7 |
| E4 Resultados que no habilitan | §1, A2, A16 | API `get_*_no_habilitada`, `get_rostro_no_confirmado`, `get_rostro_pendiente_y_sin_candidato`, `post_no_habilitada`; App A2, A16; S23 P1 | 🟢 |
| E5 Cancelar | §1.1, A9 | App A9; S23 P5/P6 y P8 (`C-9e11`, sin aviso en la bitácora) | 🟢 |
| E6 Un solo aviso por consulta | §1.2, A3, A11 | API `post_ya_registrado`, `post_dos_a_la_vez`; App A3, A11; S23 R4; en la base, un aviso por consulta | 🟢 |
| E7 Solo quien hizo la consulta | §1, A2 | API `otro_rol`, `consulta_no_encontrada[ajena]`; App A2; S23 R2 | 🟢 |
| E8 No se pudo registrar | §1.2, A12, A17, A19 | API `post_bitacora_caida`; App A12, A17, A19 | 🟢; AVI-03 no se provocó en el teléfono |
| Bitácora sin coordenadas | §2, A14 | API `post_cuerpo_invalido[latitud, longitud, otro-campo]`, `bitacora_filtra_el_evento`; App A14; S23 R5 y consulta directa a la base | 🟢 |

**Casos del contrato sin criterio en la HU:** A13 (falla la vista previa), aprobado por el humano en la v1.2, 🟢 en App, API `get_rostro_fuente_falla` y `get_base_caida`, y S23 (VER-02); A15 (accesibilidad), de los wireframes, 🟢 en App y `NO VERIFICADO` en el teléfono; §4 (permisos), 🟢: el manifiesto del APK declara FINE y COARSE, sin BACKGROUND.

**CONTRATO-HU-07 v8 a v10** (sin "PA 24", textos de resultados y motivos): 🟢, `hu03_hu07_test.dart` y visto del UX. Solo en `flutter_test`.

## 5. Arbitrajes de este cierre

| Rojo | Desenlace | Destino y vuelta |
|---|---|---|
| IT.1a: la fecha parecía una coordenada | **Se apartó la prueba** | TESTER, 1 vuelta: `d74f597`. **No se repitió en el teléfono**; lo que comprueba lo cubren P3, P5, P7 y la base |
| IT.1d: precondición imposible | **Se apartó la prueba** | TESTER, 1 vuelta: `f38d7bd`. La repetición no se hizo: ubicación apagada. Queda **NO HECHO** |
| P9: salió telemetría de ML Kit durante el aviso | **El contrato no lo decía** | El humano eligió aceptarla: v1.7 |
| Permiso "Aproximada" (observación del UX) | **El contrato no lo decía** | El humano eligió dejarlo como está: v1.8 |
| Códigos internos en la bitácora (revisión de DEV-A) | **El contrato no lo decía** | PM, por delegación: HU-07 v9 |

Ningún desacuerdo pasó de una vuelta. Los arbitrajes anteriores están en `ENCARGO-HU-09.md`.

## 6. Trampas

- Los cambios de pruebas de hoy tienen respaldo en el contrato o en un arbitraje: `d74f597`, `f38d7bd`, `fa92157` (v8), `3bc96e3` (v9) y `d002df0` (v10). Los tres últimos se vieron en rojo antes del cambio de DEV-A, según el TESTER, y en verde en la suite.
- `d74f597` no debilita la comprobación: valida la fecha aparte y sigue buscando coordenadas en el resto del evento.
- En los cambios de app de hoy no hay casos especiales para pasar pruebas.

## 7. NO VERIFICADO: aceptados por el humano para el MVP

> **Humano vía PM, 2026-12-15:** acepta los 10 para el MVP. **Los puntos 2, 3, 4 y 6 son condición antes de un piloto**: telemetría de ML Kit, red fuera de P7, Google Play services y "Aproximada".

1. **TalkBack en el S23** (A13, A15, ⓘ y ←). Fuera por decisión del humano. Cubierto solo por `flutter_test`.
2. **Que la telemetría de ML Kit no lleve la ubicación.** Va cifrada y no se miró. Se vio un envío durante un aviso, de 1536 bytes. La explicación probable son las lecturas de placa; no está probado.
3. **La red fuera de la ventana de P7**, y que PCAPdroid se detuviera después de registrar el aviso.
4. **Lo que envíe Google Play services** por el proveedor FUSED, y qué proveedor dio la lectura (F2, no hecho).
5. **Permiso denegado y fijado** (IT.1d, no hecho). La negativa simple sí se comprobó.
6. **Permiso "Aproximada"** en el teléfono (v1.8).
7. **GPS encendido sin respuesta en 10 s e interior profundo.** La sesión fue en el puesto de la PC.
8. **Los textos nuevos de la bitácora en un teléfono.** El APK probado (`4ded763b…`) es anterior a `6b9bd6f`, `44e1b54` y `2060596`; esos tres solo cambian textos. El S23 conserva ese APK.
9. **La ruta de Ajustes** que describe la guía de probadores.
10. **El VPS** (21 pruebas omitidas, K3).

**Condición antes de un piloto (humano, 2026-12-15):** los puntos 2, 3, 4 y 6. El 6 depende de la exactitud que pida el MININTER (PRD, a cargo del PM). Para el ARCH: la subida automática de telemetría puede coincidir con un aviso (ADR-0017, brecha 10). Siguen abiertos ante el MININTER los PA #15, #28, #32 y #34.

## 8. Desvíos y observaciones

- **Sesión del S23:** el PM hizo por `adb`, a pedido del humano, los ingresos y parte de los pasos (A13, R4 y R5). Las decisiones de R2 y R3 fueron del humano.
- **Aprobaciones de Codex:** en la sesión pasaron hasta 7 por un Enter (3 del LEAD y 4 del PM). El humano las aceptó y la práctica se cortó.
- **Fotos de la sesión:** solo placas, según el humano. En la base no hay consultas de rostro a mano, y no quedó ninguna captura guardada.
- **UX, MEJORA sin hacer:** en PLA-05, "Nueva consulta" puede quedar donde estaba "Reintentar". Es un cálculo, no algo visto.
- **Bitácora:** el filtro por resultado no ofrece los de rostro (anotado con el PA 24).

## 9. PR

**Depende de `api-java`:** esta rama la incluye y no puede entrar a `main` antes que ella o por separado. El veredicto de la API en Java es `informes/VEREDICTO-API-JAVA.md`. **Decidido (humano vía PM, 2026-12-15): un solo PR con la API en Java**, después del corte en esta rama (CONTRATO-HU-09 v1.9 §8.2). La suite del corte está en la §10. **Sin push ni merge hasta su OK.**

## 10. Adenda (2026-12-15): después del corte de la API en Java

**El veredicto se mantiene: 🟢 VERDE con `NO VERIFICADO`.** La API en Java pasó a `services/api/` (CONTRATO-API-JAVA v1.12 §7.1). El código de la app no cambió desde `2060596`. El *endpoint* de HU-09 se trasladó sin cambios.

**Suite completa sobre `490e084`**, comparada prueba por prueba con la de `2060596`:
- **API 416: 392 verdes, 1 rojo, 23 omitidas.** El rojo es de HU-01 (`test_campos_de_cada_evento`), **no de HU-09**. Se apartó la prueba; arreglo `faa48b5`, 30 de 30 repeticiones en verde y su archivo completo en verde.
- Simuladores 147 (136/0/11), motor 13 de 13, Flutter 264 de 264 y `analyze` limpio: igual que antes.

**HU-09:** `test_hu09_aviso_105.py`, **35 de 35** en esa suite, ya sin `--api-java`. Se repitió sobre `8dae1b1`, porque cambió el doble del motor: otra vez 35 de 35.

Los 10 `NO VERIFICADO` de la §7 siguen iguales. Los aceptó el humano para el MVP; los puntos 2, 3, 4 y 6 son condición antes de un piloto. El detalle del corte está en `VEREDICTO-API-JAVA.md`.

**Sin push del LEAD.** El PR es uno solo, con la API en Java, y espera el OK del humano.
