# VEREDICTO — API-JAVA Reescritura de la API en Java 21 con Spring Boot 4.1.x

**Contrato:** `docs/contratos/CONTRATO-API-JAVA.md` **v1.12**. Cambios en su changelog y en las M-n de `ENCARGO-API-JAVA.md` (M-1 a M-18, con sus adendas).
**Rama:** `hu-09-java`, sin push. Contiene `api-java` `1e30504` completa y HU-09, que se juzga aparte en `VEREDICTO-HU-09.md`.
**Commits bajo prueba:** código de la API `6294cf1`; compose y despliegue `10b6627`; pruebas `490e084` en la suite, y después `faa48b5`, `8dae1b1` y `475bb9b`. El código de la API no cambió después de la suite.
**Referencia en Python:** etiqueta local `api-python-referencia` (`eae3be2`).
**Entregas:** DEV-B `informes/DEV-B-API-JAVA.md` · DEV-A `10b6627` · TESTER `informes/TESTER-API-JAVA.md`.
**Fecha:** 2026-12-15 · **LEAD**, skill `veredicto`
**Resultado:** 🟢 **VERDE con `NO VERIFICADO`**. La suite completa dio **1 rojo**, arbitrado, corregido y repetido (§3); no queda ninguno abierto. **El humano aceptó los 7 puntos de la §7 para el MVP** (vía PM, 2026-12-15); N1, N6 y N9 se repiten antes de un piloto.

---

## 1. Propiedad de rutas

Revisé los commits de `origin/main..HEAD` sin merges, agrupados por prefijo.

| Rol | Archivos | ¿En sus rutas? |
|---|---|---|
| `[DEV-B]` | `services/api-java/`; en la ventana de corte, `services/api/` sin `tests/`; `informes/DEV-B-*.md` | Sí |
| `[DEV]` (corte) | `infra/`, `scripts/desplegar.ps1`, `docs/despliegue/`, `README.md` | Sí |
| `[TESTER]` | `services/{api,motor,simuladores}/tests/`, `pruebas/`, `informes/TESTER-*.md` | Sí |
| `[LEAD]` | `docs/contratos/`, `AGENTS.md`, `informes/VEREDICTO-*.md` | Sí |

En el corte, `services/api/tests/` no cambió en los tres commits de DEV-B. El traslado (`c525ef0`) es puro: los archivos de Java y sus pruebas unitarias son los mismos, byte a byte. La palabra prohibida no aparece en la API ni en `openapi.json`.

## 2. Versión del contrato

Todos trabajaron en el corte con la v1.12, avisada en la M-18. **El veredicto vale.**

## 3. Suite completa, una sola vez, corrida por el LEAD

Sobre `490e084`, con el compose base (API en Java, `datos-bd-java`) y el motor real con 20 personas `demo-nocal-2026-11-26`. Comparada **prueba por prueba** con la de `2060596`, de antes del corte.

| Corrida | Hora | Resultado | Frente a `2060596` |
|---|---|---|---|
| API | 16:07 a 16:40 | **416: 392 verdes, 1 rojo, 23 omitidas** | Una diferencia: el rojo |
| Simuladores | 16:40 a 16:50 | **147: 136 verdes, 0 rojos, 11 omitidas** | Igual |
| Motor | 16:50 a 16:51 | **13 de 13** | Igual |
| `flutter test` | 16:52 | **264 de 264** | Mismo total |
| `flutter analyze` | 16:52 | **0 incidencias** | Igual |

**No fue una suite toda verde.** Lo que siguió:

| Paso | Resultado |
|---|---|
| Rojo: `test_campos_de_cada_evento`, "falta `LOGOUT`" | **Se apartó la prueba** (§5). Arreglo `faa48b5` |
| Esa prueba, 30 veces seguidas | 30 de 30 en verde |
| Su archivo completo | 13 verdes y 1 omitida, la misma que antes |
| Pruebas nuevas N2 a N5 y N8 (`8dae1b1`) | 10 de 10 en verde |
| HU-05, HU-06 y HU-09 otra vez, porque `8dae1b1` cambió `motor_doble` | 128: 127 verdes y **1 rojo del propio doble**, sin relación con la API (§5) |
| Su archivo completo, con el arreglo `475bb9b` | 20 de 20 en verde |

La suite completa no se repitió (PM, 15-dic): después de ella solo cambiaron pruebas. El último cambio del arnés, que oculta claves en los reportes de fallo (`8dae1b1`), corrió con 138 casos de la API, no con los 426.

**Omitidas, ninguna cuenta como verde:** las mismas 34 de `2060596`. 21 necesitan el VPS; el resto está detallado en `VEREDICTO-HU-09.md` §3.

Las salidas están fuera del repositorio.

## 4. Matriz de trazabilidad

| Contrato | Evidencia | Resultado |
|---|---|---|
| §1.1 a 1.18 y §2, comportamiento que no cambia | Las mismas pruebas contra Python y contra Java: gate del 6-dic contra Python (375: 352/0/23) y M-17 del 9-dic contra Java (`5573068`): iguales prueba por prueba. Después del corte, la suite de la §3 | 🟢 |
| §1.2 `openapi.json` publicado tal cual | `test_contrato_openapi.py` | 🟢 |
| §1.12 y §3.2 R6, la captura no queda en disco | **N2**: `test_no_candidato_no_deja_nada` y, con candidato, `test_n2_candidato_no_deja_jpeg_en_api`, con control positivo en `/tmp` | 🟢 |
| §3.2 R7, mismos bytes al motor | **N3**: `test_n3_motor_recibe_los_mismos_bytes` | 🟢 |
| §1.4 a 1.7, errores y cabeceras | **N4**: 401, 403, ruta mal codificada (V26), cabecera inválida (V24) y `/error` | 🟢 |
| §3.5 C7, sin Actuator | **N5** | 🟢 |
| §3.5 C1, imagen sin `python` | **N8**; usuario 10001 comprobado en el contenedor | 🟢 |
| §3.5 C6, Flyway en lugar de Alembic | **N7**, hecha por el LEAD el 15-dic con dos bases desde cero en contenedores temporales. El esquema solo difiere en `alembic_version` / `flyway_schema_history`, con su clave, índice y permiso de lectura para `api_app`. Roles y datos iniciales, idénticos | 🟢 |
| V27, margen de 5 s | **N10**: 6 de 6, ahora sin opción | 🟢 |
| §3.1 V1 a V26 y §3.2 R1 a R5 (**N1**) | Solo DEV-B | `NO VERIFICADO` por el TESTER, §7 |
| §3.3, cifrado compatible con Python (**N6**) | Solo DEV-B | `NO VERIFICADO` por el TESTER, §7 |
| §1.13, purga en carrera con una decisión (**N9**) | Solo DEV-B | `NO VERIFICADO` por el TESTER, §7 |
| §3.5 C2 a C5, compose | `api` sana con el *healthcheck* de `curl`; `/tmp` en `tmpfs`; 0 montajes; tope de la JVM en el log | 🟢 |
| §3.6, comandos `migrar` y `cargar-usuarios` | `test_base_recien_migrada`, `test_carga_de_usuarios_idempotente` | 🟢 |
| §4.4, ningún `.py` en `services/api/` fuera de `tests/` | `git ls-files` → 0 | 🟢 |
| §7.1 p. 5, sin log de diagnóstico | `b39c24b`; las reglas que dan 401 quedaron iguales; 18 pruebas unitarias antes y después | 🟢 |
| §7.1 p. 6, bases | `db` monta `datos-bd-java`; `datos-bd` no se montó; volúmenes y respaldos, intactos | 🟢 |

### Carga B2 con el corte (se informa, no se juzga; decisión 5)

De 1 a 10 agentes durante 6 minutos, en la PC, 1080 pedidos: **0 errores, 0 respuestas 401 y 0 violaciones de la regla 7**.

| p95 | Python, 2-dic | Java, 9-dic | Corte, 15-dic |
|---|---|---|---|
| Placa | 71 ms | 58 ms | 63 ms |
| Rostro | 140 ms | 120 ms | 130 ms |
| Login | 190 ms | 180 ms | 190 ms |

- Memoria de `api`: 320 MiB de pico. No se llega a ningún límite de escalamiento (el doble del p95 o 768 MB).
- **Máximos de 3,5 s en placa y 2,9 s en rostro**, contra 67 y 147 ms el 9-dic. Causa no investigada.
- 19 discrepancias, en la cara sintética `carga_026`, que el motor rechaza por exposición. Es lo mismo que en las corridas anteriores; no es un resultado negativo.

## 5. Arbitrajes del corte

| Rojo | Desenlace | Destino y vuelta |
|---|---|---|
| `test_campos_de_cada_evento`: no ve el evento `LOGOUT` | **Se apartó la prueba.** El evento sí estaba en la bitácora. La prueba pedía "los últimos 500" ordenando por un UUID aleatorio, así que miraba 500 al azar de 4663. Repetida la consulta de ese momento: 0 `LOGOUT` por `id`, 1 por fecha. La línea es anterior al corte | TESTER, 1 vuelta: `faa48b5` |
| `test_cuenta_llamadas_sin_guardar_la_imagen`: aparece `sha256` | **Se apartó la prueba.** Fijaba la lista de campos que anota el doble del motor, y N3 pide que registre el sha256. La lista sigue siendo exacta | TESTER, 1 vuelta: `475bb9b` |

Los arbitrajes anteriores, incluidos los 401 intermitentes del 9-dic que dieron origen a V27, están en `ENCARGO-API-JAVA.md` (M-11 a M-17). Su causa quedó `NO VERIFICADA`.

## 6. Trampas

- **Aserciones:** el corte (`490e084`) no cambió ninguna; quitó el mecanismo `--api-java`. `faa48b5` solo cambia el orden de una consulta.
- N10 y las pruebas de HU-09 dejaron de poder omitirse: corren siempre.
- Las pruebas nuevas toman lo esperado del contrato, y N2 demuestra primero que su búsqueda encuentra una marca.
- En el código del corte no hay casos especiales para pasar pruebas.

## 7. NO VERIFICADO: aceptados por el humano para el MVP

> **Humano vía PM, 2026-12-15:** acepta los 7 para el MVP. **Condición del PM antes de un piloto:** el TESTER repite N1, N6 y N9 (puntos 1 a 3). Hace falta la API en Python de la etiqueta `api-python-referencia` para comparar.

**Por el TESTER** (contrato §4.3). Hay evidencia de DEV-B, que revisó su propio código, en un entorno aislado y **antes del corte**:

| # | Qué | Evidencia de DEV-B | Fecha y commit |
|---|---|---|---|
| 1 | **N1**, tablas de validación V1 a V26 y R1 a R5 | Java y Python con los mismos pedidos: escritura 109 de 109, rostro 139 de 139, rutas 94 de 96. Las 2 rutas difieren en el orden de `Allow`, que el contrato no fija | 9-dic, `f2cee1c` |
| 2 | **N6**, cifrado de la captura | Cada API leyó la captura que cifró la otra | 2-dic, `c98d1cd` |
| 3 | **N9**, purga en carrera con una decisión | 40 decisiones: 15 decididas y 25 vencidas, 0 incoherentes | 2-dic, `c98d1cd` |

Cambios en el código desde entonces: después del 9-dic, el *endpoint* de HU-09 y el corte; entre el 2 y el 9-dic, además, el enrutamiento de métodos (`9cb533d`), la interfaz `VerificadorCredenciales` (`897571f`), el log de diagnóstico, ya quitado, y V27. El 9-dic no consta que DEV-B repitiera N6 y N9. La suite cubre parte de N1, sin un recuento fila por fila.

**Otros:**

4. **El VPS** (21 pruebas omitidas). Con la API en Java, `herramientas migrar` va **antes** de levantar `api`: si falta una migración, la API no sirve. DEV-B lo comprobó en un entorno aislado.
5. **Que Flyway pueda adoptar una base creada por Alembic.** No se probó. `datos-bd` queda como evidencia.
6. **La causa de los máximos de la carga** (§4).
7. **La causa de los 401 del 9-dic.** V27 los tolera; no reaparecieron en la suite ni en la carga de hoy.

## 8. Desvíos y deuda

- **Hueco del LEAD:** la M-6 aplazó N1 a N9 y nunca las encargué. Lo detecté el 15-dic, al preparar este veredicto. El PM aprobó escribir N2 a N5 y N8, y que yo comprobara N7.
- **Clave de los usuarios de prueba:** al fallar, pytest la imprimió en la salida local, fuera del repositorio. Ya está enmascarada ahí, no está en ningún commit, y el arnés ya no imprime claves. La clave local no se cambia (PM, 15-dic): solo quedó en esta PC, y cambiarla tocaría las bases. **El VPS lleva una nueva, obligatoria.**
- **DEV-B** corrió en Claude solo para este corte; DEV-A y el TESTER, en Codex.
- **Deuda conservada a propósito:** V22 y V23 (dos 500 de la bitácora, iguales que en Python).
- **Después del merge:** DESPLIEGUE-01 v3 (LEAD) y TECH-DESIGN (ARCH), contrato §8.

## 9. PR

**Un solo PR con HU-09** (humano vía PM, 15-dic). Vuelta atrás si hubiera que separarlas: `api-java` `1e30504`. **El LEAD no sube ni mergea nada:** el push lo hace el PM; el PR y el merge esperan el OK del humano.
