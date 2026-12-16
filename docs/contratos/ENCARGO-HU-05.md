# ENCARGO — HU-05 (escenarios 1 a 7, motor separado)

**Contrato:** `docs/contratos/CONTRATO-HU-05.md` **v1.2** (aprobado por el humano vía PM, 2026-11-25), más CONTRATO-HU-04 **v8** (texto del aviso de OCR-01).
**Rama y worktree:** `hu-05` en `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu05`, desde `main` 889a91b. El contrato v1.1 está en `099193e`.
**Arranque:** cuando termine la sesión 1 de DESPLIEGUE-01, que tiene prioridad.

## Reglas

- Cada rol toca solo sus rutas (`AGENTS.md`, con las del motor desde `099193e`).
- El worktree es **compartido**: se commitea siempre con pathspec, `git commit -m "…" -- <tus archivos>`.
- Commits con el prefijo del rol. Sin `Co-Authored-By`. Sin push ni merge.
- **Ninguna foto en el repositorio.** Los rostros de prueba viven en `PRUEBAS_ROSTROS_DIR`, fuera del repositorio: sintéticos de licencia abierta (respuesta P1), con su origen y su licencia anotados.
- Un hueco del contrato no se resuelve leyendo de más: se me avisa con `ESTADO <ROL>` y la cita del contrato.
- Las instrucciones del ciclo van como M-n en este archivo; los mensajes de herdr son cortos.

## Qué entrega cada uno

**DEV:**
1. **Primero el contrato del motor**, `contratos/motor/motor.yaml` (§3: `POST /comparar`, `POST /calidad` y `GET /salud`). Lo commiteas y me avisas antes de escribir el código, para que el TESTER arme su doble del motor.
2. El servicio `motor` (`services/motor/`): sin puerto público, sin guardar nada y con las versiones fijadas. **Prueba de OpenCV 5.1 en la imagen Linux** (§3). Si falla, se baja a `4.14.0.94` con `2023mar` y lo avisas en la entrega (P8).
3. La API: `POST /v1/consultas/rostro` (§1 y §2), la retención y el vencimiento (§4), y el OpenAPI en `contratos/api/`. `GET /v1/bitacora` **no** devuelve el score (P9).
4. `infra/`: el servicio `motor` en el compose, las variables de §"Nombres" en `.env.example` (los umbrales marcados PROVISIONALES) y el límite de cuerpo de NGINX para `/v1/consultas/rostro`.
5. La app: ROS-01 a ROS-09 (§6), el recorte y el borrado en un `finally` (§5) y la **cámara de prueba para `integration_test`** (decisión 17).
   - ML Kit Face Detection queda **confirmado** (v1.2): variante empaquetada `com.google.mlkit:face-detection` y la minimización de §5 (sin contornos ni seguimiento, landmarks solo si hacen falta, ningún resultado en `logcat`, bitácora ni API). En la entrega va la variante y si usas landmarks.
   - Los avisos de ROS-02 y de OCR-01 (CONTRATO-HU-04 v8) dicen "datos técnicos del teléfono y de uso". El UX y el BA pueden ajustarlos antes de la sesión (P4).
6. `ENTREGA DEV` con `informes/DEV-HU-05.md`: versiones reales (OpenCV y modelos), cómo correr el motor y qué carpeta del S23 lee la cámara de prueba.

**TESTER:**
1. Pruebas de caja negra de §1 a §4, §7 y §8, contra la API por el proxy, el motor desde la red interna y la base. El motor se reemplaza por un doble que cumple `contratos/motor/motor.yaml` (`MOTOR_URL`, §3 "Reemplazable") para fijar las bandas sin depender de los umbrales.
2. **La carga JPEG en el simulador (§7)** va primero: no se carga ningún rostro hasta que esté en verde (P2).
3. El set de rostros sintéticos en `PRUEBAS_ROSTROS_DIR` (fuera del repositorio), con origen y licencia anotados en tu informe.
4. Los recorridos R1 a R8 de §9.1 en `apps/movil/integration_test/`. Los corre el DEV en el S23.
5. El guion del bloque HU-05 + HU-06 en `pruebas/datos/` (§9.2, H1 a H8, con el nivel 2 condicional), sin fotos. Las pruebas del aviso de OCR-01 se ajustan al texto de la v8.
6. `ENTREGA TESTER` con `informes/TESTER-HU-05.md`. Los rojos esperados contra un código que todavía no existe se marcan como tales.

**Calibración de los umbrales** (TESTER y ARCH, P1): va en una M-n aparte, antes de la sesión del bloque, cuando el motor esté entregado.

## Aviso de vuelta

`ENTREGA DEV` y `ENTREGA TESTER` por herdr al LEAD, con el commit. Los dos trabajan sobre el contrato **v1.2**.

## Instrucciones del ciclo (M-n)

_(ninguna todavía)_

### M-1 (2026-11-25) — HU-06 en el mismo bloque (DEV y TESTER)

Contrato: `docs/contratos/CONTRATO-HU-06.md` **v1.1**, aprobado por el humano vía PM el 2026-11-25. Va en la misma rama `hu-05`, con **un solo PR** para el bloque (P4). Las etiquetas de la bitácora (§6 y decisión 13, CONTRATO-HU-07 v7) son **PROPUESTA**: no se construyen hasta mi aviso.

Arranque: el DEV ya. El TESTER, cuando termine la corrida única sobre `76d7e35` y me pase el resultado.

**DEV:**
1. API: §1 a §4 y §6. `CAPTURA_VISTA` es *fail-closed*: si la bitácora falla, no se entrega la imagen. Dos decisiones a la vez: solo una gana (`409`). La decisión, el borrado de la captura y los dos eventos van en una sola transacción. El OpenAPI se regenera.
2. App: REV-01 a REV-04, VER-01, VER-02, "Mis verificaciones" en HOME-01 y "Ver en mis verificaciones" en ROS-05. Las imágenes solo en memoria (§5).
3. `ENTREGA DEV` con el informe actualizado.

**TESTER:**
1. Pruebas de caja negra de §1 a §4 y §6: los roles, el `409` con solicitudes simultáneas, la bitácora caída (sin imagen y sin decisión), `CAPTURA_VISTA` en cada apertura, el borrado de la captura y el `score` en `null`.
2. `flutter test` de REV y VER (textos y nada en disco). R7, R7b y R8 ampliado en `integration_test`. H5 y H6 en el guion del bloque.
3. `ENTREGA TESTER` del bloque HU-05 + HU-06, con `informes/TESTER-HU-05.md` y lo de HU-06 en el mismo informe o en uno aparte.

### M-2 (2026-11-26) — Arbitraje de los 7 rojos de la corrida única del TESTER sobre `76d7e35` (vuelta 1)

| Rojo | Qué dice el contrato | Desenlace | Corrige |
|---|---|---|---|
| (a) `repositorio_test` §2: `DateTime.now()` en `lib/bordes/dispositivo.dart:282`, en el nombre del temporal de la cámara de prueba | CONTRATO-MIGRACION-FLUTTER §2, "Hora y temporizadores": la app toma la hora con `clock.now()`, **nunca** `DateTime.now()` directo | **Se apartó el código** | DEV: `clock.now()` |
| (b) `repositorio_test` §6 prohíbe `google_mlkit_face_detection` | CONTRATO-HU-05 v1.2 §5 lo agrega (variante empaquetada) | **Se apartó la prueba**: es anterior a HU-05 | TESTER: el paquete permitido desde HU-05 v1.2 |
| (c) y (d) `hu01_hu02_test` y `hu03_hu07_test` esperan "Verificar rostro" deshabilitado | CONTRATO-HU-05 §6, HOME-01: se **habilita** | **Se apartó la prueba** | TESTER. Lo mismo vale para "Mis verificaciones", que se habilita con HU-06 §5 |
| (g) `test_contrato_rutas_vigentes`: aparece `/v1/consultas/rostro` | CONTRATO-HU-05 §1 (y las rutas de HU-06 §1 a §4) | **Se apartó la prueba** | TESTER: las rutas vigentes del bloque |
| (e) y (f) `test_compose_vps`: el compose del VPS trae `motor`, que además no tiene perfil | DESPLIEGUE-01 §1 nombra `api`, `simuladores`, `proxy` y `certbot`. ADR-0019 dice que el motor **se agrega al ADR-0009** (despliegue), pero CONTRATO-HU-05 no dice si va al VPS | **El contrato no lo decía** → pregunta al humano. Nadie corrige hasta la respuesta | — |

Las vueltas se cuentan por rojo. Ninguno supera la vuelta 1.

**M-2, vuelta 1 (adenda, 2026-11-26).** (g) siguió rojo por otra causa: el OpenAPI nombra los parámetros `{revision_id}` y `{consulta_id}`, y CONTRATO-HU-06, "Nombres que no se negocian", fija `/v1/revisiones/{id}` y `/v1/consultas/{id}`. La URL real es la misma, pero el OpenAPI es parte del contrato app ↔ API (ADR-0007) y el nombre está fijado. **Se apartó el código** → DEV: renombrar a `{id}` en las 5 rutas. La prueba del TESTER se queda como está.

### M-3 (2026-11-26) — Arbitraje de la corrida única de HU-06 sobre `01116b7` (vuelta 1)

| Rojo | Qué dice el contrato | Desenlace | Corrige |
|---|---|---|---|
| (h) `GET /v1/consultas?tipo=rostro` agrega la clave `resultado` en cada fila | CONTRATO-HU-06 §4 fija la forma `{consulta_id, consultado_en, estado, revision:{estado, decision}}` | **Se apartó el código** | DEV: quitar `resultado` de la lista |
| (i) `GET /v1/bitacora?tipo=CAPTURA_VISTA` → `422 SOLICITUD_INVALIDA` | CONTRATO-HU-06 §6 (aparece en la bitácora) y CONTRATO-HU-07 v7 (las 6 etiquetas, también en el filtro por tipo) | **Se apartó el código** | DEV: el filtro acepta **los 6 eventos del bloque** (`CONSULTA_ROSTRO`, `CAPTURA_RECHAZADA`, `DECISION_REVISION`, `CAPTURA_VISTA`, `CAPTURA_ELIMINADA` y `REVISION_VENCIDA`), no solo `CAPTURA_VISTA` |
| `hu06_test.dart`, 15 rojos en su **primera** corrida | — | **Se apartó la prueba**, por causas mecánicas: buscaba texto sin `findRichText`, tocaba botones fuera de la vista de 800×600 y tomaba la línea base del almacenamiento antes del login | TESTER: corrige esas tres cosas, **sin cambiar ningún texto ni ninguna aserción tomada del contrato**, y la corre **una vez más**. Lo que siga rojo vuelve tal cual |

**M-3, vuelta 1 (adenda, 2026-11-26).**
- **(1) REV-02, 9 rojos.** Hipótesis del TESTER: la decodificación de las imágenes no termina con el tiempo simulado de `flutter_test` si no va en `tester.runAsync`. Queda autorizado como mecánica de la prueba: envolver en `runAsync` la carga y la decodificación, **sin cambiar textos ni aserciones**, y una corrida más. El DEV confirma, en paralelo, qué muestra REV-02 mientras las imágenes no terminan de decodificarse. Si REV-02 esconde el motivo y las opciones hasta tener las imágenes, eso es una decisión de diseño que el contrato no fija, y se ve con los dos.
- **(2) VER-02 revisada, 3 rojos.** VER-02 pide "la hora de la decisión", pero CONTRATO-HU-06 §4 no nombra el campo. **El contrato no lo decía** → pregunta al humano: se propone `revision.decidida_en` (ISO 8601 UTC), en la lista y en el detalle (v1.2). Nadie corrige hasta la respuesta.
- **(3) REV-02 "lado a lado" y "solo en memoria".** La prueba buscaba widgets `Image` y la app dibuja con otro, probablemente `RawImage`. **Se apartó la prueba**: el contrato pide "lado a lado, del mismo tamaño", no un tipo de widget. **Trampa detectada por el propio TESTER:** "imágenes solo en memoria" pasaba sin verificar nada, porque recorría 0 imágenes. Autorizado: buscar las imágenes por lo que se ve (`RawImage` o `Image`), exigir **2 del mismo tamaño** y que la prueba de memoria **falle si no las encuentra**. Una corrida más.

### M-4 (2026-11-30) — SFHQ, sesión corta por adb y sanidad: preparación (TESTER ahora; DEV en la M-5)

Contrato vigente: CONTRATO-HU-05 **v1.6** y HU-06 **v1.2**. Están **propuestas**, sin aprobar, CONTRATO-HU-04 **v9** y CONTRATO-HU-05 **v1.7**. Quitan el aviso automático de ML Kit en OCR-01 y ROS-02, y lo reemplazan por un botón ⓘ con la explicación a pedido (PA #31). **Hasta mi aviso nadie toca el aviso, ni en el código ni en las pruebas** (R5 incluido).

**Novedades:** SFHQ parte 1 (licencia CC0 verificada por el humano el 2026-11-26) ya está en `C:\Willy\Trabajo\MININTER\pruebas-rostros\sfhq-parte1\` (`images/`, `landmarks/`, `archive.zip`…). Las 2 personas firmaron el consentimiento. El humano toma las fotos con el instructivo v3 del PM: 12 fotos por día durante 2 días, más 1 de galería por persona, y antes un piloto de 2 o 3 fotos. Ninguna foto se toma sin la firma (ADR-0008 §2).

**TESTER (ahora):**
1. **Fotos de la cámara de prueba** en `PRUEBAS_ROSTROS_DIR\dispositivo\`, con los nombres fijos del guion (sección "Fotos de la cámara de prueba"), sacadas de SFHQ. `r2_candidato.jpg` sale de una persona que **esté** en la galería, y `r2_sin_coincidencia.jpg` de una que no esté ni en la galería ni en el set de sanidad.
2. **Galería de la demo:** 18 personas de SFHQ en `SIM_FOTOS_ORIGEN`, como `SIM-P-000N__1.jpg`. **Reservas dos códigos para las 2 personas reales.** La lista que relaciona los códigos con las personas la custodia el humano y no se escribe en el repositorio.
3. **Set de sanidad:** 60 o más caras de SFHQ **distintas** de las de la galería y de las de `dispositivo\`, en `PRUEBAS_ROSTROS_DIR\sanidad\sfhq\`. Se usan solo como impostores y se reportan "contra sintéticos" (plan ARCH §4).
4. **Procesado de las fotos del humano** (plan ARCH §5): un script en `pruebas/datos/` que rote según el EXIF, borre el EXIF, reduzca a la resolución de la app y recorte (opción b, con la a de respaldo). Lee y escribe **solo** fuera del repositorio, en `PRUEBAS_ROSTROS_DIR\consentidas\` (la ruta exacta la confirmo con el instructivo v3). Con el piloto, compruebas el recorte **antes** del día 1.
5. **Sanidad:** un script en `pruebas/datos/` que compare contra el motor real por la red interna y produzca lo de la §6 del plan del ARCH: scores genuinos por día y juntos; A contra B; contra SFHQ (máximo, mediana y cuántas caen en la banda o por encima); y las galerías sin A y sin B. Lleva el encabezado obligatorio de "NO CALIBRADOS". Sin FMR ni FNMR. Corre cuando yo te avise que están las fotos de los dos días.
6. En el informe (`informes/TESTER-HU-05.md`): el origen de cada archivo de SFHQ (solo nombres de archivo, nunca imágenes) y la cantidad de cada set.
7. Siguen pendientes R7, R7b y R8 en `integration_test` y H5/H6 en el guion. En el guion, R5 queda marcado "en espera de CONTRATO-HU-05 v1.7".
8. Avisas con `ESTADO TESTER` cuando estén listos 1 a 4, y otra vez con 5. Ninguna imagen va al repositorio, al chat ni al correo.

**DEV (M-5, después de la aprobación de v9/v1.7):** el botón de OCR-01 y ROS-02, **un solo APK** y la sesión corta por adb sin el humano: F.1/F.2 (escritura en la carpeta de la cámara de prueba en Android 16), la resolución real de la cámara, H0 (variante empaquetada), R1 a R8 con R7/R7b y las bandas con el motor real y la galería de 20. Mientras tanto, el DEV no se levanta.

**Orden:** TESTER 1 a 4 → piloto del humano y recorte → (aprobación v9/v1.7 → M-5 DEV) → días 1 y 2 de fotos → sanidad → ARCH → el humano confirma el 0,28 → sesión del bloque con el humano (H1 a H9).

### M-5 (2026-11-30) — Botón de explicación de ML Kit (HU-04 v9, HU-05 v1.7) y sesión corta por adb (DEV y TESTER)

**Aprobados por el humano vía PM el 2026-11-30:** CONTRATO-HU-04 **v9** y CONTRATO-HU-05 **v1.7**, con las decisiones 6 a 8 de HU-04 y el botón **a la izquierda de "Capturar"**. Quedan sujetos a la revisión del UX. Desde ahora esta M-5 **reemplaza** la línea de la M-4 que decía "hasta mi aviso nadie toca el aviso". PA #31 (`PRD.md`, `654f8b9`), decisión A: el envío de ML Kit **se mantiene**. No hay bloqueo, así que H7, H8 y la fila "Cola de telemetría" no cambian. **Ruta de las fotos de las 2 personas** (completa el punto 4 de la M-4): `C:\Willy\Trabajo\MININTER\pruebas-rostros\consentidas\`, fuera del repositorio. Las fechas del piloto y de cada día de fotos las aviso cuando el humano las dé.

**DEV:**
1. OCR-01 (CONTRATO-HU-04 v9 §3) y ROS-02 (CONTRATO-HU-05 v1.7 §6): se quita el aviso automático y su marca de "visto". Va el botón ⓘ a la izquierda de "Capturar", con la etiqueta de accesibilidad "Datos que usa ML Kit". La tarjeta conserva el título, el texto y "Entendido". "Atrás" con la tarjeta abierta solo la cierra. Nada en memoria, en el almacenamiento, en la API ni en la bitácora. OCR-04 y ROS-09 van sin botón.
2. **Capturas para el UX**, sin ningún rostro: OCR-01 y ROS-02 con el botón, y cada una con la tarjeta abierta (de `flutter_test` o de la app en el emulador, como prefieras). Van **fuera del repositorio**, en `C:\Willy\Trabajo\MININTER\flutter-capturas\hu05-boton\`. Me avisas con `ESTADO DEV`: el UX revisa **antes** de que compiles el APK.
3. **Con mi aviso, después de la revisión del UX:** **un solo** APK de depuración (y el de release, si la sesión lo pide) desde el commit definitivo, en `C:\Willy\Trabajo\MININTER\Movil_Buscador_apk\HU-05\`, con `SHA256SUMS`.
4. **Sesión corta por adb, sin el humano** (guion `pruebas/datos/GUION-HU05-HU06-dispositivo.md`): 0, H0, F.1 y F.2 (si `adb` puede escribir en la carpeta de la cámara de prueba en Android 16 o hay que usar la alternativa), la resolución real de la cámara, R1 a R8 con R7/R7b y las bandas con el motor real y la galería del TESTER. El registro va fuera del repositorio (`Movil_Buscador_capturas\HU05-HU06\resultados-sesion.md`). Un `ROJO` me lo avisas en el momento y **no** se arregla en la sesión. Antes de recrear `api` o `motor`, avisas al TESTER. Si en la sesión hace falta tocar el teléfono (USB, permiso de depuración), me avisas y yo se lo paso al PM.
5. `ENTREGA DEV` con `informes/DEV-HU-05.md` actualizado: el commit, los SHA de los APK y lo que salió de la sesión corta.

**TESTER:**
1. Pasa las pruebas del aviso a la v9 y la v1.7: las de OCR-01 en `flutter_test`, las de ROS-02 y R5 en `integration_test`. La tabla "Qué se prueba dónde" de HU-04 v9 dice qué se cubre: ninguna tarjeta en ninguna apertura, "Capturar" activo sin abrirla, el botón la abre, "Entendido" y "atrás" la cierran sin salir, "Capturar" no responde con la tarjeta abierta, nada en el almacén ni en la API, y ni botón ni tarjeta en OCR-04 ni en ROS-09.
2. Guion: R5 con la v1.7; H6 suma las capturas del botón y de la tarjeta abierta (sin rostro).
3. Corres **solo** lo que tocaste. La suite completa va aparte, una sola vez y con mi orden.
4. Sigue la M-4: avisas con `ESTADO TESTER` cuando estén los puntos 1 a 4, para que el DEV tenga las fotos de `dispositivo\` y la galería antes de la sesión corta.

**Orden:** DEV 1 y 2 y TESTER 1 y 2, en paralelo → revisión del UX → mi aviso → DEV 3 y 4 (con la M-4 del TESTER lista) → ENTREGA DEV → yo le paso los resultados al TESTER para su informe.

**M-5, adenda (2026-11-30): revisión del UX (`f6d1e53`).** El UX quedó **conforme sin cambios de contrato**: no sale ninguna versión nueva. Sus precisiones están en `docs/ux/revisiones/PA-31-boton-ml-kit.md`.
- **DEV:** aplicas las precisiones 1 a 6. Son detalles de interfaz que el contrato no fija y que no cambian nada de lo que se observa en él:
  1. ⓘ de 56 × 56, con estilo secundario, y "Capturar" en `Expanded`.
  2. Ícono de tamaño fijo (`Icons.info_outline`).
  3. La tarjeta de ROS-02 con la barra de desplazamiento visible, como OCR-01.
  4. Con la tarjeta abierta, el ⓘ tampoco responde.
  5. Al abrir, el foco va al título; al cerrar, vuelve al ⓘ.
  6. Tooltip con la misma etiqueta. Se quita si el humano no lo quiere.
- **Capturas de tu punto 2:** son las **B1 a B6** de la revisión, sin rostro, en `flutter-capturas\hu05-boton\`. El UX las mira **antes** de que compiles el APK. En la sesión del bloque se repiten en el teléfono.
- **TESTER:** las pruebas siguen el contrato (M-5 TESTER 1). Las precisiones 1 a 6 no se prueban: el UX las mira en las capturas.

### M-6 (2026-11-30): texto escrito de ML Kit en la guía de uso y en el acta de entrega del teléfono (DEV)

**Aprobado por el humano vía PM el 2026-11-30** (`PRD.md`, PA #31, `a7d1976`). Reemplaza lo que decía la adenda de la M-5 sobre la precisión 6: **el tooltip del UX se queda**.

**DEV** (`docs/despliegue/` es tu ruta). Lo haces **después** de entregar el botón y las capturas B1 a B6 (puntos 1 y 2 de la M-5):
1. `docs/despliegue/GUIA-PROBADORES.md`, sección 8: hoy describe el aviso automático. Pasa a describir el botón ⓘ a la izquierda de "Capturar", en OCR-01 y en ROS-02. La sección vale para la placa y para el rostro, así que su título deja de decir solo "Lectura de la placa". Al principio de la sección va el texto literal de abajo, sin la línea de firma. En la sección 6, el paso que dice "muestra un aviso sobre ML Kit (vea la sección 8); toque **Entendido**" se cambia: la explicación está en el botón ⓘ (sección 8).
2. **Acta de entrega del teléfono** (no existe todavía): `docs/despliegue/ACTA-ENTREGA-TELEFONO.md`, una página con el texto literal de abajo y una fila **por agente** para "Nombre · Firma · Fecha". Si el PM la quiere en un formato OSIGP, ese formato lo hace el PM; este archivo es la fuente del texto.
3. El texto se copia **literal**, sin cambiar una palabra:

> Uso de ML Kit (Google) en la app. Para leer la placa y revisar la calidad de la foto del rostro, la app usa ML Kit, una herramienta de Google que funciona en este teléfono. ML Kit no envía a Google las fotos, las placas ni los datos del rostro. Sí le envía datos técnicos del teléfono y de uso, y un código de esta instalación, a servidores fuera del Perú. Puede volver a leer esta explicación en la app con el botón "i", a la izquierda de "Capturar". Recibí esta información: Nombre · Firma · Fecha

4. Commit `[DEV]` con pathspec. Avisas en tu ENTREGA DEV.

### M-7 (2026-11-30): APK y sesión corta por adb (DEV); pendientes del UX en el guion (TESTER)

El UX quedó **conforme con B1 a B6** (`bc30a23`, 0 BLOQUEA). Esta M-7 es el aviso de la M-5, puntos 3 y 4.

**DEV:**
1. **Primero, la guía** (`a777edd`, lo que dejaste a mi criterio): corriges los dos datos viejos de `GUIA-PROBADORES.md`.
   - (a) La sección 7: "Verificar rostro", "Revisión" y "Mis verificaciones" ya vienen en esta versión (bloque HU-05 + HU-06).
   - (b) La sección 8, "Qué no verificó el equipo": la sesión 1 de DESPLIEGUE-01 ya capturó el tráfico, niveles 1 y 2. Solo se vio `firebaselogging`, sin imagen ni placa (veredicto parcial `bece61c`). Va solo ese hecho, sin agregar nada más.
   - Commit `[DEV]`. Así el APK y la guía salen del mismo commit.
2. **Un solo APK** de depuración, más el de release si la sesión lo pide, desde ese commit. Van en `C:\Willy\Trabajo\MININTER\Movil_Buscador_apk\HU-05\`, con `SHA256SUMS`.
3. **Sesión corta, parte 1, sin las fotos del TESTER:** del guion, 0, H0, la escritura en la carpeta de la cámara de prueba (F.1 con un archivo cualquiera que no sea un rostro, y se borra después), la resolución real de la cámara y R6. Antes de recrear `api` o `motor`, avisas al TESTER.
4. **Parte 2:** F.1 y F.2 con `dispositivo\`, R1 a R5, R7, R7b, R8 y las bandas con el motor real y la galería del TESTER. Arranca **solo con mi aviso**, cuando el TESTER tenga listos los puntos 1 a 4 de la M-4.
5. Un `ROJO` me lo avisas en el momento y no se arregla en la sesión. Si hay que tocar el teléfono, me avisas.

**TESTER:** en el guion, H6 suma lo que el UX dejó para la S23: la precisión 5 (con TalkBack, el foco va al título al abrir y vuelve al ⓘ al cerrar), la precisión 6 (el tooltip al dejar presionado el ⓘ) y que los símbolos ✕ ◉ 📷 se vean bien. Si ya cubres alguno en `flutter_test`, lo anotas y no se repite.

### M-8 (2026-11-30): el recorte de las fotos de las 2 personas y la parte 2 de la sesión corta

**Corrección del LEAD.** El plan del ARCH (`docs/arch/evaluaciones/HU-05-plan-calibracion-demo.md`, sección de roles) le da al **DEV** la resolución de la app y el script del recorte de la opción (b). La M-4, punto 4, se lo pasó al TESTER por error. El script del TESTER (`cb96984`, `pruebas/datos/procesar_fotos_consentidas.py`) **se queda**, porque ya existe y está en sus rutas. Lo que no puede salir de una suposición es **cómo recorta la app**: eso lo sabe solo el DEV.

**DEV** (después de la parte 1 de la M-7):
1. En `informes/DEV-HU-05.md` dejas una sección "Recorte de la app" con lo que hace el código, sin interpretar nada:
   - el detector y sobre qué caja se aplica el margen;
   - cómo se calcula el margen (porcentaje y base: el ancho, el alto o los dos, y si va a cada lado);
   - qué pasa en los bordes de la foto;
   - el tamaño final y la calidad JPEG;
   - la resolución real de la cámara medida en el S23 (M-7, punto 3).
2. Me avisas con `ESTADO DEV`.

**TESTER:** con esa sección, ajustas `procesar_fotos_consentidas.py` a lo que diga el informe del DEV, **antes del piloto**. Que la caja salga de YuNet en la PC y no de ML Kit queda como diferencia conocida (NO VERIFICADO), y el piloto la mide. Hasta entonces, el script no se usa con fotos reales.

**Parte 2 de la sesión corta (M-7, punto 4): autorizada** cuando termine la parte 1. El TESTER ya tiene `dispositivo\` (8 fotos) y la galería SIM-P-0001 a 0018 (0019 y 0020 reservados). En la parte 2, el DEV además intenta conseguir con el motor real **`r2_no_concluyente`** y un **`r3_borrosa`** que el motor rechace de verdad. Lo que encuentra va al registro y al informe, y yo se lo paso al TESTER. Si no los consigue, quedan `NO HECHO`.

### M-9 (2026-11-30): arbitraje del ROJO R6 y de lo demás de la parte 1 (vuelta 1)

| Hallazgo | Qué dice el contrato | Desenlace | Quién |
|---|---|---|---|
| R6 no ve ROS-09: después de `pm revoke`, Android muestra su diálogo de permiso y la app espera | §9.1 R6 da por hecho que con `revoke` solo se llega a ROS-09. La app, que vuelve a pedir el permiso, hace lo correcto (E6 y H3) | **El contrato no lo decía bien** → CONTRATO-HU-05 **v1.8 PROPUESTA**: `revoke` más `set-permission-flags … user-fixed`, y al final se limpia. El diálogo queda en H3. **Nadie corrige** hasta la aprobación | — |
| Corrida (1), rojo en el login, sin mensaje ni versión | — | No se arbitra: no hay evidencia. Si vuelve a pasar en la parte 2, se guarda el mensaje y el commit | DEV |
| F.1 y la resolución | — | OK. La resolución real es **1280 × 720** JPEG, con la cámara trasera, en OCR-01 y en ROS-02. Va también en la sección "Recorte de la app" (M-8) | DEV |
| Incidente: la clave sintética de los usuarios de prueba salió en un volcado de pantalla, dentro de la sesión del DEV | Regla 8 (ningún secreto versionado; no se versionó) | Se lo escalo al PM: cambiar la clave lo decide el humano. **Regla desde ahora:** ningún volcado ni captura de pantalla mientras haya una clave a la vista | DEV |

**DEV, mientras se aprueba la v1.8:**
1. Como **diagnóstico**, sin tocar código, pruebas una vez la receta de la v1.8 (`revoke` + `user-fixed` → R6 → limpiar) y anotas si se ve ROS-09. Ese dato va con la propuesta al humano. El veredicto de R6 sale después de la aprobación.
2. Sigues con la M-8 y con la **parte 2**: R1 a R5, R7, R7b, R8 y las bandas. Antes de recrear `api`, por R7b, avisas al TESTER.

**M-9, adenda (2026-11-30): decisiones del humano vía PM.**
1. **CONTRATO-HU-05 v1.8 aprobada.** R6 se corre con `revoke` más `user-fixed`, y al final se limpia.
   - **TESTER:** pasa la fila R6 del guion a la v1.8. La prueba `hu05_r6_sin_permiso_test.dart` no cambia: lo que cambia es la preparación del teléfono.
   - **DEV:** corre R6 con la receta de la v1.8 y deja el resultado en el registro. Ese resultado es el de R6 en el veredicto.
2. **La clave sintética no se cambia** (es sintética y local). La regla sigue: ningún volcado ni captura con una clave a la vista.

### M-10 (2026-11-30): ROJO de la parte 2, la cámara de prueba no puede leer su carpeta (vuelta 1)

| Hallazgo | Qué dice el contrato | Desenlace | Quién |
|---|---|---|---|
| R1 y R2 dan ROS-08: la app (uid sin `ext_data_rw`) no puede leer `Android/data/…/files/rostros-prueba`, que creó `adb` (shell, 2770) | Decisión 17 (§9.1): *"Si el S23 no deja leer esa carpeta, el DEV lo dice en su entrega y se busca otra con el LEAD"* | **Previsto por el contrato.** No hay cambio de contrato: el LEAD elige la carpeta (abajo). La app no se corrige: mostrar ROS-08 ante una falla de la cámara es lo que pide la regla 7 | DEV |
| F.1 de la parte 1 dado por OK con `run-as cat` | `run-as` hereda los grupos del shell y no representa a la app | **F.1 pasa a ROJO / NO VÁLIDO** (bien que el DEV lo corrigiera). **Regla desde ahora:** que la app lea un archivo se comprueba **solo** con la app (la propia prueba), nunca con `run-as` ni con `adb shell` | DEV |
| R3 da "0 widgets Ingresar"; R5 y R8 no terminan | — | No se arbitran: pueden venir en cascada. Se repiten con la carpeta nueva | DEV |

**Carpeta nueva, la alternativa que ya traía el guion (opción c):**
1. Fotos: `adb push PRUEBAS_ROSTROS_DIR\dispositivo\. /data/local/tmp/rostros-prueba/`. Después, **con la app ya instalada**, `run-as pe.prototipo.movilbuscador mkdir -p files/rostros-prueba` y `run-as … cp /data/local/tmp/rostros-prueba/* files/rostros-prueba/`. Así los archivos quedan con el uid de la app. Al terminar la copia se borra `/data/local/tmp/rostros-prueba`.
2. Pruebas con `--dart-define=CARPETA_ROSTROS=/data/user/0/pe.prototipo.movilbuscador/files/rostros-prueba`. **Sin código nuevo.**
3. Si `flutter test` reinstala o desinstala la app y borra la carpeta, el DEV arma el orden de los pasos (o usa la opción de `flutter` que conserve la app) **sin tocar `lib/` ni las pruebas**, y lo anota en el registro. Si sin código no hay manera, me avisa con `ESTADO DEV` antes de cambiar nada.
4. **R8:** primero `run-as … rm -r files/rostros-prueba`, que solo borra la carpeta de la cámara de prueba. Después, la búsqueda de `.jpg`, `.jpeg` y `.png` en toda la app tiene que dar **cero**. En el registro quedan los dos pasos.
5. La opción (b) (`chmod`) y la (a) (que la app cree la carpeta) quedan descartadas por ahora: la (b) no se puede comprobar sin `run-as`, y la (a) necesita código.

**DEV:** repites F.1 con la comprobación por la app (R1 con `r1_sin_rostro.jpg` alcanza como prueba de lectura), y después R1, R2, R3, R5, R4, R6 (v1.8), R7, R7b, R8 y las bandas. Avisas los ROJOS en el momento.
**TESTER:** cuando el DEV confirme que la opción (c) funciona, pasas el guion a esa carpeta (F.1, F.2, el `--dart-define` y R8 en dos pasos). Te aviso yo.

### M-11 (2026-11-30): "did not complete" con la carpeta nueva. Diagnóstico antes de arbitrar (vuelta 1)

**Lo que hay:** la opción (c) funciona en el teléfono. Las 8 fotos son de la app y `flutter test` no las borra. Pero `hu05_rostro_test.dart` (`61e1640`), con `CARPETA_ROSTROS` interna, termina dos veces igual: R1, R2, R3, R5, R8 y `tearDownAll` quedan "did not complete" a los ~11 s de R1, sin excepción ni aserción, y en `logcat` no hay FATAL, señal ni ANR.
**Lectura del LEAD:** sin `CARPETA_ROSTROS`, la lectura fallaba **antes** de ML Kit. Ahora es la primera vez que ML Kit Face Detection corre de verdad dentro de `integration_test`. No hay evidencia para decir si se apartó la app o la prueba, así que **no se arbitra todavía y nadie cambia código**.

**DEV, solo comandos y sin tocar código:**
1. Justo después de una corrida: `adb shell dumpsys activity exit-info pe.prototipo.movilbuscador`, solo las primeras entradas. Anotas el motivo de salida (`reason`, `status`, `description`) y la hora.
2. `adb logcat -b crash -d` y `adb logcat -d` filtrado por el pid de la app, **sin** filtro de etiqueta, alrededor de la hora de R1. Se guarda **fuera del repositorio**. Al registro van solo las líneas relevantes, sin claves.
3. Una corrida de **solo el primer caso de R1** (`--plain-name` con el nombre que muestra la salida) y `--reporter expanded`. **No uses `-v`**: imprime los `--dart-define`, y con ellos la clave.
4. `ESTADO DEV` con los tres datos. No sigues con R4, R7, R7b, R8 ni las bandas.

**TESTER, solo lectura, sin cambios hasta el arbitraje:** revisas si algo de `soporte_hu05.dart` o de R1 en `hu05_rostro_test.dart` puede terminar la corrida sin excepción ni aserción a los ~11 s del primer "Capturar": un `Future` que no se espera, una salida del proceso, un `tearDown` o un límite de tiempo propio. Lo que encuentres va en un `ESTADO TESTER`, como hipótesis y con la línea.

### M-12 (2026-11-30): arbitraje del "did not complete" (M-11)

| Hallazgo | Desenlace |
|---|---|
| `exit-info`: solo cierres `USER REQUESTED` / `FORCE STOP` de `flutter test`. `logcat -b crash` vacío. La actividad queda detrás de la pantalla de bloqueo (`Dozing`, `isKeyguardShowing=true`), con `Activity stop timeout` a los 11 s del arranque | **No se apartó nadie: es el entorno.** El teléfono estaba bloqueado y en reposo. La app y la prueba no cambian, y la opción (c) de la M-10 sigue en pie |

**Desde ahora, en el guion (TESTER) y en cada sesión (DEV):**
1. Al empezar, el humano **desbloquea** el S23, siempre vía PM.
2. Con el OK del humano: `adb shell svc power stayon usb` al empezar, para que la pantalla no se apague con el USB conectado, y `adb shell svc power stayon false` en la limpieza, **siempre**, aunque la sesión se corte. Si el humano no lo autoriza, el DEV le pide desbloquear de nuevo cuando haga falta.
3. Antes de cada corrida: `adb shell dumpsys power | Select-String mWakefulness` tiene que dar `Awake`, y `isKeyguardShowing=false`. Si no, no se corre.

**DEV:** con el teléfono desbloqueado, repites R1, R2, R3 y R5, y sigues con R4, R6 (v1.8), R7, R7b, R8 (dos pasos) y las bandas. Los ROJOS, en el momento.
**TESTER:** pasas al guion la opción (c) de la M-10 (F.1, F.2, `--dart-define=CARPETA_ROSTROS` y R8 en dos pasos) y los puntos 1 a 3 de arriba.

### M-13 (2026-11-30): arbitraje de la parte 2 (vuelta 1)

| Hallazgo | Qué dice el contrato | Desenlace | Corrige |
|---|---|---|---|
| (a) F.3: R1 solo, en VERDE. `flutter test` desinstala la app al terminar, así que F.1 se repite antes de cada corrida | Decisión 17 | **OK.** La opción (c) queda validada con la app | — |
| (b) R2, R3, R5 y R8 (almacén) no encuentran "Ingresar" | CONTRATO-MIGRACION-FLUTTER §1.2: con una sesión guardada, la app la **retoma** (`refresh` y después `/v1/me`) sin mostrar AUTH-01. R1 (`hu05_rostro_test.dart:29-55`) termina sin "Salir", y el caso siguiente encuentra la sesión de R1 | **Se apartó la prueba.** La app hace lo que pide el contrato | TESTER: cada caso que entra con `entrarComoAgente` termina con `salirDeLaSesion`, también si falla (`addTearDown` o algo equivalente). Es mecánica: no cambia ningún texto ni ninguna aserción tomada del contrato |
| (c) R.L = 5: `face_detector_v2_jni.cc … Loading models_bundled/contours.tfl` | §5 (v1.2/v1.4): en `logcat` no tiene que haber **resultados de la detección** (coordenadas, ángulos ni probabilidades) | **Se apartó el guion.** La carga de un archivo de modelo no es un resultado. El patrón `contour` cuenta texto que el contrato no prohíbe | TESTER: el filtro de R.L excluye **solo** las líneas `Loading models_bundled/` y sigue contando todo lo demás. El dato (la librería carga el modelo de contornos aunque `enableContours=false`) se lo paso al ARCH para H7 |
| (d) R8 (disco) después de `flutter test` | §9.1 R8: el disco **real** después de R1 a R7 | **Hueco del armado:** si la app se desinstala al final, buscar en el disco no prueba nada. **No vale** hacer R8.b después de una desinstalación | DEV: propone, **sin código**, cómo correr R1 a R7 sin que la app se desinstale al final (por ejemplo, el APK de `integration_test` instalado y lanzado con `adb shell am instrument`, u otra opción de `flutter`). Me la manda antes de usarla. Después, el TESTER la pasa al guion |

**Resultados que valen:** el DEV puede correr R2, R3, R5 y R8 (almacén) **de a uno** (`--plain-name`, cada uno sobre una instalación limpia). Ese resultado vale para el veredicto de cada caso. La corrección (b) del TESTER igual hace falta para la corrida completa.

### M-14 (2026-11-30): arbitraje de R2, R8 (almacén) y el armado de R8 (disco) (vuelta 1)

**En VERDE en el S23** (de a uno, `3f0a5b4`): R1, R3 (ROS-03 "Imagen borrosa" con el motor real), R5 (explicación a pedido) y R.L con el filtro de la M-13 (0).

| Hallazgo | Qué dice el contrato | Desenlace | Corrige |
|---|---|---|---|
| R2: `r2_sin_coincidencia.jpg` da ROS-06 "No concluyente" con el motor real | §9.1 R2 pide "una que **no está** (sin coincidencia)". Las bandas salen de los umbrales de demo (0,28 a 0,363, NO CALIBRADOS): un impostor en la banda da ROS-06, y eso es lo correcto | **Se apartó el dato de la prueba**: la foto elegida no sirve para ROS-07 con estos umbrales | TESTER: (1) **esa misma foto pasa a ser `r2_no_concluyente.jpg`**, el caso opcional que faltaba. (2) Eliges otra cara de SFHQ fuera de la galería y fuera del set de sanidad cuyo score, con el motor real y tu recorte alineado al de la app, quede **por debajo de 0,28 con margen**. Anotas el score en el informe como dato y no como tasa. (3) El impostor que cayó en la banda va como dato a la sanidad (plan del ARCH, sección 3) |
| R8 (almacén): después de "Salir" queda `sesion.token_renovacion` | HU-05 §5: "sin claves nuevas en el almacenamiento seguro"; HU-01 AUTH-03: al cerrarse la sesión, `leerTodo()` vacío | **Se apartó el código.** Sea cual sea la causa (la carrera entre `_guardarTokens` y `_borrarTokens` es una hipótesis del DEV), después de "Salir" no puede quedar ninguna clave | DEV: lo corriges en `lib/`. "Salir" deja el almacén sin claves aunque un login o una renovación estén en curso. Una escritura que llega tarde no puede volver a guardar una clave borrada. R8 (almacén) en verde, corrido **dos veces** en limpio. Después, **APK nuevo** (el `a2b9c8e7…` queda obsoleto) y `SHA256SUMS` |
| Repeticiones de R8 que fallaron antes de "Verificar rostro" (app con estado; `adb uninstall` dio `DELETE_FAILED_INTERNAL_ERROR`) | — | No valen | — |
| (d) Propuesta del DEV: `flutter test --no-uninstall` | §9.1 R8: el disco real después de R1 a R7 | **Aprobada.** R1 a R7 se corren con `--no-uninstall`, con F.1 una sola vez, y después R8.a y R8.b sobre esa misma instalación | TESTER: lo pasas al guion. DEV: lo usas |

**Orden:**
1. DEV, la corrección de R8 y `flutter test` de lo tocado. TESTER, las fotos de R2, en paralelo.
2. Con los dos listos, la corrida completa en el S23 con `--no-uninstall`: R1, R2 (con ROS-06 y ROS-07 reales), R3, R5, R4, R6 (v1.8), R7, R7b, R8.a, R8.b y las bandas. Esa corrida va con el APK nuevo.
3. Los ROJOS, en el momento.

### M-15 (2026-11-30): decisiones del humano sobre la entrega del ARCH (`a1e2533`, rama `arch-sanidad-sfhq`)

Documento: `docs/arch/evaluaciones/HU-05-impostores-sfhq.md`, que se lee con `git show a1e2533:docs/arch/evaluaciones/HU-05-impostores-sfhq.md`. Decisiones del humano vía PM:
1. La sanidad con las 2 personas **se adelanta** y va antes de decidir el umbral alto. **Nadie toca los umbrales.**
2. El TESTER corre **ya** las 3 pruebas de PC, sin fotos nuevas.
3. Mientras tanto, **la demo no usa caras de SFHQ como persona que no está en la lista**: ese papel lo hace una persona real. **Lectura del LEAD:** vale para la demo y para los pasos del humano (H1 a H9), no para R2 automatizado. R2 usa SFHQ como dato de prueba y su `r2_sin_coincidencia` da 0,19, así que no cambia. Si el PM lo lee de otra forma, sale una M-n nueva.
4. El mensaje (d) del ARCH **no** se incorpora por ahora a ningún guion.

**TESTER**, las pruebas de PC de la sección "Cómo separar las causas" del ARCH. Son con el motor real, por la red interna, y el recorte se alinea con el de la app (la caja de YuNet queda NO VERIFICADO):
1. **La matriz completa** de 60 × 18 comparaciones sueltas, no solo el máximo: la distribución por comparación y qué caras de la galería "atraen" a cuántas de las de afuera.
2. **Los 153 pares** de la galería de 18 entre sí: cuántos pasan 0,28 y cuántos 0,363.
3. **El set de sanidad de 70** (`sanidad\sfhq\`) contra la galería: el mismo informe.

Todo va a `informes/TESTER-HU-05.md` como **dato**, nunca como tasa (ni FMR ni porcentaje del sistema), con el encabezado de "NO CALIBRADOS" del plan. No se guarda ninguna imagen en el repositorio. Me avisas con `ESTADO TESTER`, y yo se lo paso al ARCH y al humano por el PM.
**Las fotos de las 2 personas:** el piloto, cuando el humano lo deje en `consentidas\`. Te aviso yo.

### M-16 (2026-11-30): R1 y R8 no llegan al caso después del login ("0 widgets 'Verificar rostro'"). Diagnóstico (vuelta 1)

**Recibido:** la corrección de R8 (`c21467d`, solo `lib/sesion/controlador_sesion.dart`). El DEV reproduce el rojo con el código anterior y lo ve resuelto con el nuevo, fuera del teléfono. El APK nuevo es `d769b9af…79d5`; el `a2b9c8e7…` queda reemplazado. **R8 en el S23 sigue pendiente**: todavía no es verde.
**El rojo nuevo:** R1 (verde en `3f0a5b4`) y R8 fallan **antes** del caso, en `entrarComoAgente`, también con el controlador anterior. Entre el verde y el rojo cambiaron: `8db4d44` (el envoltorio `conAgente`, que no cambia cómo se ingresa), `66c0777` (las fotos), `--no-uninstall` y el orden de instalación. No hay evidencia para arbitrar, así que **nadie cambia código ni pruebas**.

**DEV, solo datos y sin ninguna clave a la vista:**
1. En una corrida de R1 sola: los logs de `api` y de `proxy` de esos minutos, **solo** las líneas de `/v1/auth/login` y `/v1/me` con su código HTTP. Si el login no llega, o llega con `401` o con `200`, se separan tres causas distintas.
2. Cómo instalaste y en qué orden en esa corrida: APK `d769…` sí o no, `--no-uninstall` sí o no, y si había una sesión anterior en la app.
3. Que en esa consola esté definida la variable de la clave, mirando **solo su largo** y nunca el valor (por ejemplo, `$env:CLAVE_USUARIOS_PRUEBA.Length`).

**TESTER, solo lectura:** con lo que mande el DEV, me dices qué ve la prueba entre `ingresar` y la espera de "Verificar rostro", y si algo de `8db4d44` o de la ejecución con `--no-uninstall` (una sesión que queda viva entre corridas o una app ya abierta) cambia el arranque. Va como hipótesis, con la línea.

### M-17 (2026-11-30): arbitraje de la M-16

| Hallazgo | Desenlace |
|---|---|
| En la corrida del rojo, ningún `/v1/auth/login` llega a `proxy` ni a `api`: `adb reverse --list` estaba **vacío** (se perdió `tcp:8443`). Con el túnel repuesto, R1 sola vuelve a **VERDE** y el `proxy` registra `login 200` y `me 200` | **No se apartó nadie: es el entorno.** `8db4d44` y `c21467d` no tienen que ver |

**Desde ahora, en el guion (TESTER) y en cada corrida (DEV):** el chequeo 0.10 suma `adb reverse --list`. Si falta `tcp:8443 tcp:8443`, se repone (paso 0.5) y se anota en el registro. Se mira **antes de cada corrida**, porque la desinstalación y la reinstalación pueden tirar el túnel.

**DEV:** R8 (almacén) dos veces en limpio, por la M-14. Después, la corrida completa con `--no-uninstall` en este orden: R1, R2, R3, R5, R4, R6 (v1.8), R7, R7b, R8.a y R8.b, y las bandas. Los ROJOS, en el momento.
**TESTER:** sumas `adb reverse --list` al 0.10 del guion.

### M-18 (2026-11-30): pedido del ARCH para la sanidad con las 2 personas (`e0bcfac`, rama `arch-sanidad-sfhq`)

Se lee con `git show e0bcfac:docs/arch/evaluaciones/HU-05-impostores-sfhq.md`, sección "Revisión 2026-11-30". No cambia el contrato ni los umbrales: es una medición que se agrega.

**TESTER:** el script y el informe de la sanidad (M-4, punto 5) suman **A contra cada una de las 18 caras SFHQ de la galería y B contra cada una, comparación por comparación** (no solo el máximo), con el recorte alineado al de la app. Se reportan junto al dato de SFHQ contra SFHQ (~4 % de las comparaciones sueltas en 0,363 o más, M-15), para compararlos. Va **como dato, sin conclusión**: si queda muy por debajo o parecido lo lee el ARCH, y con lo parecido vuelve al humano junto con los genuinos. Sigue corriendo **solo con mi aviso**, cuando estén las fotos de los dos días.

### M-19 (2026-11-30): la corrida completa y R6, mismo desacuerdo que la M-13 (b) (vuelta 2)

**VERDES en el S23** (`0ebbbe7`, `--no-uninstall`): `hu05_rostro_test` completo, 5/5 (R1; R2 con ROS-05, ROS-06 y ROS-07 reales; R3; R5; R8 almacén), R.L en 0 y R4 (motor detenido; el motor vuelve *healthy* con la misma galería y el mismo umbral).

| Hallazgo | Qué dice el contrato | Desenlace | Corrige |
|---|---|---|---|
| R6 (v1.8) no encuentra "Ingresar": R4 (`hu05_r4_motor_caido_test.dart:15`) termina sin "Salir", y con `--no-uninstall` la app retoma la sesión | CONTRATO-MIGRACION-FLUTTER §1.2 (la sesión se retoma) | **Se apartó la prueba**: es el **mismo desacuerdo** de la M-13 (b), y esta es la **vuelta 2**. Si vuelve a pasar, se lo escalo al humano | TESTER |
| Opción (b) del DEV: `pm clear` antes de R6 | §9.1 R8: el disco real después de R1 a R7 | **Descartada**: borra el disco que R8.b tiene que revisar | — |

**TESTER, la corrección completa y esta vez en todos los archivos de `integration_test/`, no solo en uno.** Todo caso que entra (`entrarComoAgente` o `ingresar`):
1. **Al empezar**, llama a `salirSiHaySesion`, por si un archivo anterior dejó una sesión.
2. **Al terminar**, también si falla, sale de la sesión: el envoltorio `conAgente` o `try/finally`.

Vale para R4, R6, R7 (los dos casos), R7b y lo que venga. Es mecánica: **no cambia ningún texto ni ninguna aserción del contrato** (comprobable con `git diff -w`). Corres `flutter analyze` y avisas con `ESTADO TESTER`.

**DEV, después:** en la **misma instalación**, sin reinstalar y sin `pm clear`, con la app actualizada por `flutter test --no-uninstall`: R6 (v1.8), R7, R7b (avisas al TESTER antes de recrear `api`), R8.a y R8.b, y las bandas. R4 ya es verde y no se repite. Si `flutter test` reinstala la app y se pierde el disco, R8 vuelve a empezar con R1 a R7 sobre una instalación nueva.

### M-20 (2026-11-30): R6 en VERDE y la precondición de R7

**R6 (v1.8): VERDE** en la misma instalación (`6715fa1`, `--no-uninstall`), con la limpieza hecha (`grant` y sin `user-fixed`).
**La precondición de R7** ("la cola de revisor1 sin otras revisiones de agente1") no se cumple: quedan 2 pendientes de las corridas de R2. **Opción (b) del DEV, aprobada:**
1. Primero R7b, con `api` recreada con un `CAPTURA_RETENCION_S` corto, avisando antes al TESTER. La purga vence también las 2 pendientes, que quedan como `REVISION_VENCIDA`, un comportamiento del contrato (§4). No se inventa ninguna decisión.
2. Se comprueba por la API que la cola de revisor1 quede vacía.
3. `api` vuelve a `infra/.env` y se confirma `/v1/salud` en 200, con el motor *healthy* y la misma galería y el mismo umbral. **Siempre**, aunque algo falle en el medio.
4. Después, R7, R8.a, R8.b y las bandas.

Descartadas: la (a), descartar las revisiones por la API, porque inventa decisiones en la bitácora; y la (c), correr R7 igual, porque no cumple la precondición del guion.

### M-21 (2026-11-30): el piloto de las fotos de las 2 personas (TESTER)

El humano dejó **6 fotos del piloto** en `C:\Willy\Trabajo\MININTER\pruebas-rostros\consentidas\`, por USB: `P1_1` a `P1_3` y `P2_1` a `P2_3`, en JPEG de 1,6 a 1,9 MB y sin procesar. Los nombres solo llevan el código P1/P2. **El piloto no cuenta** para el día 1 ni para la sanidad.

**TESTER:**
1. Corres `procesar_fotos_consentidas.py` sobre las 6 y dejas la salida en una subcarpeta de `consentidas\` (por ejemplo, `consentidas\piloto-procesadas\`), fuera del repositorio.
2. **Mides el recorte**, con números y nunca con imágenes:
   - cuántas pasan y cuántas se rechazan, y por qué (rostro chico, sin rostro, más de uno);
   - la proporción del rostro en el ancho de la foto original (el instructivo pide entre 1/4 y 1/3);
   - el tamaño y los bytes de la salida, y que no quede EXIF;
   - si la caja de YuNet queda razonable frente a la regla de la app (margen 0,35 × lado mayor).
3. **Opcional, si el motor está arriba:** las 3 de P1 entre sí y las 3 de P2 entre sí, más P1 contra P2. Es solo para ver que el recorte sirve. Va como dato del piloto y no entra en la sanidad. El DEV puede estar recreando `api` por R7b: si el motor no responde, esperas su aviso y no tocas el compose.
4. En el informe, la sección "Piloto" con los códigos P1/P2 y nunca nombres. **Ninguna de estas fotos ni de sus recortes va al repositorio, al chat ni a una captura.** Avisas con `ESTADO TESTER` y una recomendación: el instructivo sirve tal cual para los días 1 y 2, o qué hay que ajustar (distancia, luz, encuadre).

### M-22 (2026-11-30): arbitraje de la M-20 y resultado del piloto

**Corrección del LEAD:** la opción (b) de la M-20 daba por hecho que, al bajar `CAPTURA_RETENCION_S`, vencían las revisiones que ya existían. No es así: `revision.vence_en` se fija **al crear** la revisión, y eso es coherente con §4 (24 h desde la captura). **No se apartó nadie.** `api` ya está de vuelta en `infra/.env`.

| Hallazgo | Qué dice el contrato | Desenlace | Corrige |
|---|---|---|---|
| R7b, `hu06_r7b_vencida_test.dart:45`: `expect(txc(V.revisada), findsNothing)` falla por dos "Revisada" de corridas anteriores | HU-06 y HU-05 §4: **esa** consulta vencida sale en VER-01 como "No concluyente — verifique por otros medios" y revisor1 no la ve. El contrato no dice nada de las demás filas | **Se apartó la prueba** (vuelta 1): mira la lista entera en lugar de su fila | TESTER: las aserciones de VER-01 en R7b (`V.vencida` y `V.revisada`) se acotan a **la fila de su `V-xxxx`**. La de REV-01 ya lo está. Es el mismo contrato, solo con el alcance correcto |
| La precondición de R7 ("cola de revisor1 sin otras revisiones de agente1") | R7 busca su tarjeta por "V-xxxx" (`hu06_r7_test.dart:8`) | Si R7 está acotado a su fila, la precondición sobra | TESTER: lo confirmas leyendo R7. Si está acotado, sacas la precondición del guion; si no, lo acotas igual que R7b |
| Limpiar la base (opción c) o descartar por la API (a) | — | **Descartadas**: borrar o inventar datos de bitácora no corresponde. Las pruebas no deben depender de una base vacía | — |

**DEV, después de la entrega del TESTER:** R7, R7b (con `api` en retención corta, avisando al TESTER, y de vuelta en `infra/.env` **siempre**), R8.a, R8.b y las bandas, en la misma instalación.

**Piloto (TESTER, `66dced6`):** 6 de 6 pasan, sin EXIF. P1-P1 da de 0,946 a 0,974, P2-P2 de 0,954 a 0,968 y P1-P2 de 0,068 a 0,109: el recorte sirve. Hay problemas de toma: las fotos salieron en 4:3 y la app saca 16:9, el rostro ocupa del 47 al 53 % del ancho cuando el instructivo pide del 25 al 33 %, P2 queda recortada al borde y su nitidez es la mitad. La recomendación del TESTER va al humano por el PM. La caja de YuNet frente a la de ML Kit sigue NO VERIFICADA.

**M-22, adenda (2026-11-30): decisiones del humano sobre el piloto.**
1. Se aprueban los ajustes del TESTER, con un **mini piloto antes del día 1**:
   - la cámara del S23 en 9:16 vertical;
   - más o menos el doble de distancia (el rostro en 1/4 a 1/3 del ancho);
   - para P2, revisar el foco o sumar luz de frente;
   - de 2 a 3 fotos por persona en `consentidas\`, por USB. Te aviso cuando estén.

   El PM actualiza el instructivo.
2. **Fechas:** día 1 el lunes 1-dic y día 2 el miércoles 3-dic. El humano avisa si se adelantan.

**TESTER:** con el mini piloto, el mismo procesado y la misma medición de la M-21, en una subcarpeta aparte (por ejemplo, `consentidas\minipiloto-procesadas\`). Lo que más importa es que el rostro quede en 1/4 a 1/3 del ancho, que el recorte no llegue al borde, la nitidez de P2 y la proporción 16:9. Me avisas con `ESTADO TESTER` y me dices si los días 1 y 2 pueden ir con ese ajuste.

### M-23 (2026-11-30): R7 en VERDE; el ROJO nuevo de R7b, que se diagnostica antes de arbitrar

**VERDES:** R7 y R8 ampliado (almacén), `hu06_r7_test` 2/2 (`e71f50d`).
**R7b:** no llega a ROS-01 ("0 widgets '1 de 2'"). En el `proxy`: `/v1/motivos 401`, después `login 200`, `/v1/me 200` y nada más. El motivo del `401` se perdió con la `api` recreada. La hipótesis del DEV es una carrera entre el cierre de sesión por el `401` y el login nuevo. Si se confirma, sería un **apartamiento del código** frente a CONTRATO-MIGRACION-FLUTTER, "Segundo login". **Todavía no hay evidencia, así que no se arbitra y nadie cambia código.**

**DEV:**
1. Repites R7b **una vez** con el mismo armado. **Antes** de devolver `api` a `infra/.env` guardas, fuera del repositorio, sus logs de esa ventana. Al registro van **solo** las líneas de `/v1/` con su código y el código de error (`SESION_VENCIDA`, `TOKEN_INVALIDO` u otro), **sin tokens ni cabeceras**. También el `proxy` de la misma ventana.
2. Anotas en qué paso de R7b sale el `401` (después de la espera, al volver revisor1 o agente1) y si en ese momento había una sesión retomada.
3. `api` vuelve a `infra/.env` **siempre**.
4. `ESTADO DEV` con eso. Si se reproduce y los logs muestran la carrera, me propones la corrección y no la aplicas: la decido yo. Si no se reproduce, también me avisas.

**M-23, cierre (2026-11-30):** R7b repetido en **VERDE** (1/1). No hubo ningún `401`, y los logs quedaron fuera del repositorio, en `Movil_Buscador_capturas\HU05-HU06\logs-r7b\`. El rojo anterior venía de una sesión previa que la `api` recreada no aceptó, **antes** del login de la prueba. La carrera "el cierre por `401` pisa un login nuevo" queda **NO VERIFICADA** y va así al veredicto, como riesgo anotado y **sin cambio de código** (no hay ningún rojo que la muestre). Si aparece en la sesión del humano o en la suite completa, se arbitra entonces. **DEV:** sigues con R8.a, R8.b y las bandas.

### M-24 (2026-11-30): días de fotos con foto de control (decisión del humano sobre el mini piloto, `2fccecf`)

El **día 1 es el lunes 1-dic**, con la cámara en 9:16, la misma luz y **la distancia de P1_7 a P1_9 para las dos personas** (P2 se aleja de 1,5 a 2 veces). **Antes de cada día va 1 foto de control por persona**, que llega a `consentidas\` por USB y te aviso yo.

**TESTER:**
1. **Foto de control:** la mides en minutos (rostro en el ancho, recorte contra el borde, nitidez) y me respondes `CONTROL OK` o `CONTROL: alejarse` por persona. Si el rostro pasa de 1/3 del ancho, la persona se aleja antes de seguir. Las fotos de control **no** cuentan para la sanidad.
2. **Fotos de cada día:** las procesas en subcarpetas separadas por día (por ejemplo, `consentidas\dia1-procesadas\`), con la misma medición. Se reportan aparte las que no cumplan 1/4 a 1/3: no se descartan, pero se marcan.
3. La foto de galería de cada persona (SIM-P-0019 y SIM-P-0020) se carga en `SIM_FOTOS_ORIGEN` cuando el humano la tome. Te aviso.
4. La sanidad (`sanidad_personas.py`, con los códigos por argumento) corre **solo con mi aviso**, después del día 2 (miércoles 3-dic).

### M-25 (2026-11-30): plan hacia atrás desde la sesión del bloque, el viernes 4-dic

> **Corrección (2026-12-02, decisión del humano; PRD `0ecd0da`):** la sesión del bloque es el **viernes 4-dic** (no el 5-dic, que es sábado). La preparación del DEV y el guion del TESTER pasan al **jueves 3-dic**. Las fechas de esta M-25 y de las M-n siguientes ya están corregidas.

| Día | Quién | Qué | Sale |
|---|---|---|---|
| **Lun 1-dic** | Humano → TESTER | Foto de control por persona y `CONTROL OK` (M-24). Después las 12 fotos del día 1 por persona y **la foto de galería tipo ficha de P1 y P2** | `consentidas\` por USB |
| Lun 1-dic | TESTER | Procesa el día 1 (`dia1-procesadas\`, las marcadas aparte). Carga SIM-P-0019 y SIM-P-0020 en `SIM_FOTOS_ORIGEN` (galería de 20) y confirma en `GET motor/salud` que hay 20 personas y el mismo `version_umbral`. Avisa al DEV antes de recargar el motor | `ESTADO TESTER` |
| **Mié 3-dic** | Humano → TESTER | Control y día 2 | `consentidas\` |
| Mié 3-dic | TESTER | Procesa el día 2 y, **con mi aviso**, corre la sanidad (`sanidad_personas.py`, M-4 p.5 + M-18) con los códigos por argumento. Informe con el encabezado NO CALIBRADOS | `ESTADO TESTER` el 3-dic a la noche |
| **Jue 3-dic, mañana** | ARCH | Lee la sanidad: el 0,28, el 0,363, y A y B contra las 18 SFHQ frente al ~4 % | `ENTREGA ARCH` |
| **Jue 3-dic** | Humano (vía PM) | Decide los umbrales de la demo | Decisión |
| Jue 3-dic, tarde | DEV | **Solo si cambian los umbrales:** `.env` con el `MOTOR_UMBRAL_*` y el `MOTOR_UMBRAL_VERSION` nuevos, recrear `motor` (avisando al TESTER) y **R2 otra vez en el S23** para ver las bandas con las fotos de `dispositivo\`. Si no cambian, nada | `ESTADO DEV` |
| Jue 3-dic | TESTER | Guion del bloque al día: H1 con P1 o P2 en vivo, que tienen que estar presentes el viernes; H2 a H9; H6 con B1-B6 y H6.1-H6.3 para el UX | Commit `[TESTER]` |
| Jue 3-dic | DEV | Preparación, sin el humano: compose desde `-hu05` con el motor (galería de 20), APK `07ca9f28…` (o uno nuevo si hubo código), y que PCAPdroid y la CA de NGINX sigan en el teléfono para H8. Lo que falte se pide vía LEAD → PM | `ESTADO DEV` |
| **Vie 4-dic** | Humano + DEV (adb) + LEAD/PM | **Sesión del bloque**: H1 a H9, unos 80 a 95 min más H9. El DEV corre los `adb` y me avisa antes de cada paso del humano | Registro `resultados-sesion.md` |
| Después | TESTER → UX → LEAD | Resultados al informe y `ENTREGA TESTER`. El UX revisa las capturas de H6. **Una sola suite completa, sobre el commit definitivo, con mi orden.** Veredicto, y PR con el push **solo con el OK del humano** | Veredicto y PR |

**Si la decisión de los umbrales no llega el 3-dic:** la sesión del 4-dic va con los umbrales vigentes (`demo-nocal-2026-11-26`) y H1 se registra con ellos. La decisión entra después y, si cambia algo, R2 se repite.
**Ruta crítica:** el día 2 el 3-dic → la sanidad esa misma noche → el ARCH el 4-dic a la mañana. Si el día 2 se atrasa, se lo aviso al PM ese mismo día.

**M-25, adenda (2026-11-30): el día 1 se adelanta a HOY, domingo 30-nov** (pedido del humano vía PM). La foto de control y el día 1 van hoy. **La foto de galería tipo ficha de P1 y P2 va el lunes 1-dic**: la carga de SIM-P-0019 y SIM-P-0020 y la galería de 20 pasan a ese día. **El día 2 va el martes 2-dic** (recomendación del LEAD: es otro día y da un día de margen; si el humano prefiere, sigue el 3-dic). Con el 2-dic: la sanidad el 2-dic a la noche, el ARCH el 3-dic y la decisión de los umbrales el 3 o el 4-dic. La sesión del bloque sigue el viernes 4-dic (corregido el 2-dic).
**Confirmado por el humano vía PM (2026-11-30):**
- **Fechas:** día 1 hoy, 30-nov; galería tipo ficha el lunes 1-dic; día 2 el martes 2-dic; sanidad el 2-dic a la noche; ARCH el 3-dic; umbrales el 4-dic; sesión del bloque el viernes 4-dic.
- **Nombres:** `P1_C1` y `P2_C1` para el control; `D1_P1_01` a `D1_P1_12` y `D1_P2_01` a `D1_P2_12` para el día 1.

## Registro de borrado: teléfonos (para el acta)

**Corrección (2026-11-30, humano vía PM):** las fotos de las 2 personas (el piloto, el mini piloto, los controles y el día 1) se tomaron con un **Samsung S26 Ultra**, no con el S23. El S23 es el teléfono de desarrollo. Esta sección se llamaba "teléfono S23"; es la misma fuente para el acta FR-10.

| Fecha | Quién | Qué | Método y verificación | Fuente |
|---|---|---|---|---|
| 2026-11-30 | Humano | **Todas** las tomas de las 2 personas en el **S26 Ultra** (**corregido**: decía S23; confirmado por el humano vía PM, 2026-11-30): el piloto, el mini piloto, los controles C1 y C2 y el día 1, también las que no se usaron | Borradas de la Galería y **Papelera de la Galería vaciada**. La copia automática a la nube (Google Fotos y Samsung Cloud/OneDrive) está **apagada**: **ninguna** foto se subió. Verificación por `adb`: **no se hizo** (el humano no la pidió) | Confirmación del humano vía PM, 2026-11-30 |
| 2026-11-30 15:48 | PM | Los 6 originales del primer piloto en `consentidas\` (`P1_1` a `P1_3` y `P2_1` a `P2_3`) | `rm` definitivo, sin Papelera | PM |
| 2026-11-30 15:49:20 -05:00 | TESTER | `consentidas\piloto-procesadas\` (6 recortes) | `Remove-Item` definitivo. Listado de verificación: 0 archivos del primer piloto | `informes/TESTER-HU-05.md`, "Registro de borrado" (`6fe8876`) |
| 2026-12-01 | Humano | Las 2 tomas de galería del **S26 Ultra** (`P1_GAL` y `P2_GAL`, 1-dic 21:39-21:40) | Borradas de la Galería y **Papelera de la Galería vaciada**. La copia automática a la nube sigue **apagada**. Verificación por `adb`: **no se hizo** | Confirmación del humano vía PM, 2026-12-01 |
| 2026-12-01 (noche) | Humano | Las **36 tomas del día 2** en el **S26 Ultra** (`D2_P1_01` a `D2_P1_16` y `D2_P2_01` a `D2_P2_20`, 1-dic de 22:53 a 22:57) | Borradas de la Galería y **Papelera de la Galería vaciada**. La copia automática a la nube sigue **apagada**. Verificación por `adb`: **no se hizo** | Confirmación del humano vía PM, 2026-12-01 (noche) |
| 2026-12-01 23:16:28 -05:00 | TESTER | Mini piloto y controles (M-33): en `consentidas\` los 16 originales (`P1_4` a `P1_9`, `P2_4` a `P2_9`, `P1_C1`, `P1_C2`, `P2_C1` y `P2_C2`), y las carpetas `minipiloto-entrada` (12), `minipiloto-procesadas` (12), `control-dia1-entrada` (4), `control-dia1-procesadas` (2) y `control-dia1-procesadas-c2` (4). **50 archivos** | Borrado definitivo, sin Papelera. Verificación: las 5 carpetas ya no existen y una búsqueda recursiva de los nombres da 0 | `informes/TESTER-HU-05.md`, "Registro de borrado" (`5d59e13`) |

**Pendiente de borrar (con acta, cuando corresponda):** el mini piloto y los controles ya se borraron (2026-12-01, ver la tabla). Quedan las fotos de los días 1 y 2 y la galería de P1/P2 al cierre del proyecto, según el instructivo.
**Galería (M-30, 2026-12-01):** al cierre se borran los originales `P1_GAL.jpg` y `P2_GAL.jpg`, la copia en `consentidas\galeria-entrada\`, `consentidas\galeria-procesadas\` y `SIM-P-0019__1.jpg` y `SIM-P-0020__1.jpg` de `SIM_FOTOS_ORIGEN` (y después se recarga el motor). En el **S26 Ultra** ya se borraron el 2026-12-01 (ver la tabla).

**Foto de P2 en el VPS (2026-12-16; CONTRATO-DESPLIEGUE-01 v3.14 y v3.16). Todavía NO se borra:** la borra el PM al terminar la validación y, a más tardar, al borrar el VPS. Si P2 retira su consentimiento, ese mismo día.

| Copia | Dónde | Estado |
|---|---|---|
| `SIM-P-0020__1.jpg.enc` | Volumen `fotos-galeria` del VPS, cifrada | Cargada por el PM, por SSH, el 2026-12-16 a las 18:09:27 hora de Lima (23:09:27 UTC, fecha del archivo cifrado). `simuladores` y `motor` recreados y verificados a las 18:10 |
| Datos del rostro | Memoria del `motor` en el VPS | Se eliminan al reiniciarlo, después de borrar el archivo |
| Copia temporal de la carga | VPS | **Borrada** el 2026-12-16, informado por el PM |
| Respaldos y *snapshots* | Proveedor del VPS | No hay, confirmado por el humano el 2026-12-16 |
| `carga-vps\SIM-P-0020__1.jpg` y `carga-vps.sha256` | `Consentidas\`, en la PC | Pendientes de borrar al cierre |
| `P2_VPS_1.jpg` a `P2_VPS_3.jpg` | `Consentidas\`, en la PC | Pendientes de borrar al cierre |
| Tomas en el teléfono y su papelera | Teléfono con el que se tomaron | **Borradas**, informado por el humano vía PM el 2026-12-16. Verificación por `adb`: no se hizo. **PENDIENTE:** qué teléfono fue |
| Copia automática a la nube | Cuenta del teléfono | **PENDIENTE:** si estaba apagada al tomarlas |
| Capturas de P2 de la prueba en vivo | Base de São Paulo, cifradas | Todavía no existen. Se borran al decidir la revisión o a las 24 h; se comprueba antes del acta |

**Decisión del humano (2026-11-30):** el acta formal de borrado se arma **al cierre**, sobre la plantilla OSIGP **FR-10** (Acta de Conformidad), y la hace el PM con todos los borrados juntos. Las fuentes son esta sección y `informes/TESTER-HU-05.md`, "Registro de borrado". **Las dos se siguen llenando** con cada borrado: fecha y hora, quién, qué (nombres y cantidades), método, verificación y fuente.

### M-26 (2026-11-30): medición adelantada del día 1 contra las 18 SFHQ (aprobada por el humano; **no** es la sanidad)

**TESTER:** las **22 fotos válidas del día 1** (`dia1-procesadas\`: 12 de P1 y 10 de P2) contra **cada una de las 18 caras SFHQ** de la galería (`g-4b11b1f52ea7e2b7`), comparación por comparación, como pidió el ARCH (M-18, `e0bcfac`). Usas la misma cadena validada de la M-15 (en la PC; motor real solo para validar los máximos, si está arriba).
- **P1 y P2 por separado:** el porcentaje de comparaciones sueltas en 0,363 o más y en la banda (0,28 a 0,363), el **máximo por búsqueda** (cada foto contra las 18) y cuántas búsquedas darían candidato, no concluyente o sin coincidencia. Al lado, el dato de SFHQ contra SFHQ de la M-15 (41/1080, 51/1260 y 7/153).
- **Solo números y P1/P2.** Encabezado NO CALIBRADOS. Sin conclusión, sin FMR y sin tocar umbrales. Va al informe en su propia sección ("Día 1 contra SFHQ") y **no** reemplaza a la sanidad del día 2.
- Me avisas con `ESTADO TESTER`.

### M-27 (2026-11-30): corrección del equipo de las fotos, S26 Ultra y no S23

**Corrección del humano vía PM:** **todas** las fotos de las 2 personas (el piloto, el mini piloto, los controles C1 y C2 y el día 1) se tomaron con un **Samsung S26 Ultra**. El **S23** es el teléfono de desarrollo (la app, `adb` y la sesión del bloque). El S26 Ultra es el de la demo cuando haya un APK descargable. **El día 2 y la galería (`P1_GAL` y `P2_GAL`) también van con el S26 Ultra.** Donde la M-22 (adenda), la M-24 y la M-25 dicen "cámara del S23" para las fotos, vale **S26 Ultra**. El registro de borrado ya está corregido.

**TESTER:**
1. Confirmas el modelo leyendo **solo el campo `Model` del EXIF** de los originales que quedan (el mini piloto, los controles y `D1_*`), sin abrir imágenes ni leer otros campos. Reportas cantidades por modelo.
2. Corriges el equipo en tu informe (Piloto, Mini piloto, Día 1, M-26 y donde diga S23 para las fotos), con una nota de corrección fechada y sin reescribir números.
3. `ESTADO TESTER`.

**Para el ARCH (no lo decido yo):** la resolución de la cámara de la app (1280 × 720) y el recorte se midieron en el **S23**. El procesado de las fotos imita la app del S23 sobre fotos del S26 Ultra (4000 × 2252). La app en el S26 Ultra queda **NO VERIFICADA**. Los umbrales no se tocan.

### M-28 (2026-11-30): K2 en la sesión del bloque y la propuesta de K3 en el S26 Ultra (entrega del ARCH `f83956d`)

**K2, aprobado por el humano:** en la sesión del bloque del 4-dic, en el **S23**, unas **5 capturas por la app de P1 y otras 5 de P2**, que estarán presentes (15 a 20 min). Se anotan solo el `score_max` y la banda de cada una, **sin imágenes**. Las capturas se borran como siempre (ADR-0008). **Un genuino en la banda no es una falla del contrato ni un dato para el umbral**: el bloque prueba el flujo.
- **TESTER:** suma **H10 · K2** al guion del bloque. El `score_max` no lo ve el agente ni el supervisor (HU-05 §6, HU-07 v7), así que el DEV lo lee de la base, **solo lectura**: la fila de cada `consulta` (el `score_max` o el campo que guarde el score, y la banda), sin ningún dato de imagen. P1 y P2 tienen que estar en la galería (SIM-P-0019 y SIM-P-0020, cargadas el 1-dic). Cada captura que dé candidato deja una revisión pendiente que vence sola: no se decide nada por la API.
- **DEV:** en la preparación del 3-dic confirmas **dónde** está el score de cada consulta en la base y con qué consulta de solo lectura se ve, y lo anotas en el registro.

**K3 en el S26 Ultra:** aprobado por el humano para después del 4-dic y antes de la demo al MININTER. La fecha y un punto técnico van al humano, abajo. Sin K3, los umbrales no se usan frente al MININTER.

### M-29 (2026-11-30): K3, la verificación en el S26 Ultra antes de la demo (decisión del humano, opción A)

**Fecha:** el **lunes 8-dic**, medio día con el S26 Ultra y P1 y P2 presentes. El informe del TESTER va el **martes 9-dic**, y la demo al MININTER, después. Fuente: ARCH `f83956d`, sección (c). **Sin K3, los umbrales no se usan frente al MININTER.**

**Antes del 8-dic:**
- **DEV:** pasos numerados, en español simple, para el humano, que le llegan por el LEAD y el PM a más tardar el **sábado 6-dic**:
  1. activar las opciones de desarrollador y la depuración USB en el S26 Ultra;
  2. autorizar la PC;
  3. instalar la CA de NGINX (huella `14:74:99:F3…98:D2`) como certificado de usuario;
  4. cómo se deshace cada cosa al final.
- **DEV:** dos APK **del mismo commit**, el definitivo del bloque después del 4-dic, en `Movil_Buscador_apk\HU-05\K3\`, con `SHA256SUMS`: el de **release** (firmado con la llave de fuera del repositorio) y el de **depuración**.
- **TESTER:** el guion de K3 en `pruebas/datos/` (sin fotos) y la plantilla de resultados que pone K3 al lado de K1 (la sanidad) y de K2 (H10).

**El 8-dic (el DEV corre los `adb` y avisa antes de cada paso del humano; nada de volcados con una clave a la vista):**

| Paso | APK | Qué | Se espera / se anota |
|---|---|---|---|
| 1 | **Release** | Instalación limpia y modo avión **antes** del primer uso. ROS-02 detecta un rostro sin red y OCR-01 lee una placa `ZZ…` impresa. Sin API: la consulta da el error de red de siempre, nunca un negativo | Funciona sin red (variante empaquetada) |
| — | — | Se desinstala el release (la firma es otra) y se instala el de **depuración**. `adb reverse tcp:8443 tcp:8443` y el chequeo 0.10 | — |
| 2 | Depuración | **Resolución real** de la captura que llega a la API: solo el ancho y el alto, nunca la imagen | Si no es 1280 × 720, se anota: cambia el recorte |
| 3 | Depuración | Unas **10 capturas por la app de P1 y otras 10 de P2**, con la luz y el encuadre del lugar de la demo si se conoce. `score_max` y banda de cada una, desde la base en solo lectura (como H10) | Cuántas caen en la banda o debajo de 0,28 |
| 4 | Depuración | Unas **5 capturas por persona contra una galería sin ella**. El TESTER saca `SIM-P-0019` de `SIM_FOTOS_ORIGEN` (a una carpeta fuera del repositorio) y el DEV recarga el motor. Se captura a P1 y después se repone, y lo mismo con `SIM-P-0020` y P2. Al final, `motor/salud` tiene que dar 20 personas | El `score_max` de cada búsqueda: un impostor real en 0,363 o más **vuelve al humano** |
| 5 | — | El TESTER pone K3 al lado de K1 y K2 en el informe (**NO CALIBRADOS**) | Si los genuinos bajan mucho o algún impostor llega a 0,363, **vuelve al humano antes de la demo** |
| 6 | — | La etiqueta del umbral: sigue `demo-nocal-2026-11-26` o una versión que nombre al S26 (ADR-0019, punto 5) | **Lo decide el humano** |

**Limpieza del S26 Ultra al terminar (siempre, aunque la sesión se corte), con registro:**
1. Se borra la carpeta de pruebas, si la hubo, y se comprueba que la app no deje imágenes (como R8.b).
2. Se desinstala el APK de depuración.
3. **Se quita la CA de NGINX** de las credenciales de usuario.
4. `adb reverse --remove-all` y **se desactiva la depuración USB** (y las opciones de desarrollador, si el humano quiere).
5. Va a "Registro de borrado: teléfonos": fecha, quién y qué se quitó.

El S26 queda listo para el APK descargable de la demo.

**No incluido:** la corrida opcional de PCAPdroid en el S26 (ARCH (c), "Opcional"). El humano no la pidió; si la quiere, sale otra M-n.

**M-29, hueco del paso 1 (2026-11-30, lo detectó el TESTER en `98b25a8`).** Con el APK de **release** y sin red **no hay login**: el release no confía en la CA de usuario y la API local no es alcanzable. Por eso OCR-01 y ROS-02, que están detrás del login, **no se pueden ver**. El error es del LEAD: el paso 1 se escribió sin tenerlo en cuenta. **Ajuste propuesto, pendiente del humano vía PM:**
- **1a · Release:** la instalación limpia y la primera apertura en modo avión muestran AUTH-01. Un ingreso sin red da el error de red de siempre, nunca un negativo. Además se hace la **revisión estática del APK de release**, como H0: `libface_detector_v2_jni.so` y el modelo de texto empaquetados, y el manifest sin `com.google.mlkit.vision.DEPENDENCIES`. Así se prueba que el release trae ML Kit dentro.
- **1b · Depuración, como H9 del bloque:** instalación limpia, **modo avión antes del primer uso**, `adb reverse` activo (la API llega por USB y Google no es alcanzable). ROS-02 detecta un rostro y OCR-01 lee una placa `ZZ…` sin red. Después de forzar el job, la cola `datatransport` sigue pendiente. Es el mismo código y la misma variante de ML Kit que el release: la variante sale de las dependencias de Gradle, que son las mismas en los dos tipos de build.

**TESTER:** hasta la decisión, el paso 1.2 queda como lo dejaste.

**M-29, decisiones del humano sobre la escala de K3 (2026-11-30). Reemplazan el plan de la M-29 y el ajuste 1a/1b.**
1. **Regla de equipos:**
   - el **S23** es el de **depuración**: APK debug, CA de NGINX, `adb` y las sesiones por `adb`;
   - el **S26 Ultra** es el de las **fotos de muestra, las sesiones y el despliegue que no sean de depuración**.

   **El S26 no recibe nada de depuración**: ni APK debug, ni la CA de NGINX, ni depuración USB.
2. **K3 completo espera el VPS** (DESPLIEGUE-01, B2) y se hace con el **APK de release descargado del VPS**. **La sesión del lunes 8-dic queda CANCELADA.**
   - `Movil_Buscador_capturas\HU05-HU06\K3\PASOS-HUMANO-S26-ULTRA.md` queda **sin uso**: se reescribe para el release cuando exista el VPS.
   - Los APK de K3 en `Movil_Buscador_apk\HU-05\K3\` **no se compilan** por ahora.
   - El guion `pruebas/datos/GUION-K3-S26.md` y la plantilla K1-K2-K3 (`98b25a8`) se conservan y se ajustan al release del VPS cuando haya fecha.
3. **La sesión del bloque del viernes 4-dic sigue en el S23**, con el APK de depuración y con H10 (K2, 5 capturas por persona).

**Sigue en pie:** sin K3, los umbrales de la demo **no se usan frente al MININTER** (ARCH `f83956d`).

**M-29, criterios del ARCH para reescribir K3 con el release del VPS (2026-11-30). Se aplican cuando haya VPS y fecha; hoy no se hace nada.**
1. **Paso 1:** login **con red** al VPS y **después** modo avión. Sin red, ROS-02 detecta un rostro y OCR-01 lee una placa. La variante empaquetada se prueba con la revisión estática del **APK descargado** (con el SHA igual al publicado en el VPS: `libface_detector_v2_jni.so`, el modelo de texto y sin `vision.DEPENDENCIES`) y con H9 del bloque en el S23, sobre el mismo commit.
2. **Paso 2, resolución real:** sale **del lado del servidor** (API o motor en el VPS, solo ancho × alto, nunca la imagen). Si hoy no se registra en ningún lado, **es un cambio de la API que va por contrato** (versión nueva con gate humano), no por `adb`. El LEAD lo revisa cuando se arme K3.
3. **Pasos 3 y 4:** el `score_max` y la banda salen de la bitácora o la base del VPS en solo lectura. La galería sin SIM-P-0019 y sin SIM-P-0020 se arma en el motor del VPS.
4. Se comprueba que `version_modelo` y `version_umbral` del VPS sean **los mismos que en K1 y K2**. Si no lo son, la comparación no vale.

**Riesgo, ya avisado al PM:** la demo frente al MININTER con umbrales depende ahora de DESPLIEGUE-01 B2 (el VPS). Sin VPS no hay K3, y sin K3 no se muestran umbrales.

### M-30 (2026-12-01): galería de 20 con P1_GAL y P2_GAL (TESTER y DEV)

Es el paso del lunes 1-dic de la M-25. No reemplaza nada. Contratos sin cambio: HU-04 v9, HU-05 v1.8 y HU-06 v1.2.

**Insumo:** `P1_GAL.jpg` y `P2_GAL.jpg` en `C:\Willy\Trabajo\MININTER\pruebas-rostros\consentidas\`. Las tomó el humano con la cámara nativa del **S26 Ultra** el 1-dic entre las 21:39 y las 21:40. Ninguna imagen va al repositorio, al chat ni al correo. Mapeo: **P1 = SIM-P-0019**, **P2 = SIM-P-0020**.

**Entorno al 1-dic:** Docker está apagado y el motor no corre. Hoy no se usa ningún teléfono ni `adb`, y no se escribe código.

**DEV:**
1. Levanta Docker y el compose desde `-hu05` con el motor y `infra/.env` (la clave no se imprime en la consola). Me confirmas `GET motor/salud` con **18 personas** y el `version_modelo` y el `version_umbral` vigentes (`demo-nocal-2026-11-26`). Esa es la línea base.
2. Esperas el aviso del TESTER. Con las 2 fotos ya en `SIM_FOTOS_ORIGEN`, recargas el motor (recrear el servicio) y le avisas al TESTER.
3. `ESTADO DEV` con la salud de antes y la de después.

**TESTER:**
1. Procesa `P1_GAL` y `P2_GAL` con tu script de procesado (el mismo recorte de la app: `3b0a987` y `49c26b0`) en `consentidas\galeria-procesadas\`. Comprueba que haya **un solo rostro**, que no quede EXIF ni metadatos y la medición de siempre (rostro en el ancho, recorte, nitidez). Si una foto no cumple, **no la cargas**: me lo reportas y lo escalo.
2. **Chequeo de identidad**, solo scores: P1_GAL contra las válidas del día 1 de P1, P2_GAL contra las de P2, y cada una contra la otra persona. Reportas sin reasignar nada.
3. **Antes de copiar, le avisas al DEV.** Copias a `SIM_FOTOS_ORIGEN` como `SIM-P-0019__1.jpg` (P1) y `SIM-P-0020__1.jpg` (P2).
4. Después de la recarga del DEV, confirmas que `GET motor/salud` dé **20 personas** con el **mismo** `version_modelo` y `version_umbral` que la línea base.
5. En el informe (`informes/TESTER-HU-05.md`): solo los nombres de archivo, la medición, los scores de identidad y la salud de antes y después. Los originales `P1_GAL` y `P2_GAL` se conservan hasta el cierre del bloque y se borran con registro.
6. Al terminar, `ESTADO TESTER`.

**Mañana, martes 2-dic:** control, día 2 (S26 Ultra), procesado con chequeo de identidad y, **con mi aviso**, la sanidad (M-25).

### M-31 (2026-12-01): brechas B2 (prueba de carga) y B3 (formato del informe de la sanidad) del PRD (`f4c9a16`)

Encargo del PM aprobado por el humano. **Reemplaza en parte la M-4 punto 5:** donde dice "sin FMR ni FNMR", ahora rige el punto B3 de abajo. El resto de la M-4 punto 5 y de la M-18 sigue igual. Contratos sin cambio.

**B2 · Prueba de carga chica (TESTER).**
1. **Qué se mide:** login, consulta de placa y verificación de rostro contra el compose local de `-hu05`, por la misma entrada que usa la app (NGINX/proxy), con **Locust** (Python, en `venv-pruebas`) o k6. El código va en `pruebas/carga/` y el informe en `informes/TESTER-CARGA.md`.
2. **Datos:** solo sintéticos.
   - **Placas:** las `ZZ…` de los simuladores.
   - **Rostros:** caras **SFHQ de fuera de la galería** que den `sin_coincidencia` o `no_concluyente`, por ejemplo las de `dispositivo\` o las de `sanidad\sfhq\`. **Nunca** las fotos de P1 o P2, y nunca una cara que dé `candidato`: un candidato deja una revisión pendiente y una captura cifrada hasta 24 h. Si aparece uno, se cuenta, se reporta y se deja vencer, sin decidirlo por la API.
   - **Agentes:** las cuentas sintéticas que ya existen, sin crear ni cambiar usuarios. Ojo con el bloqueo por intentos fallidos (HU-01): un login que falla no se reintenta en bucle.
3. **Umbrales:** no existen (PA #4). El informe declara como **SUPUESTO (PA #4)**:
   - los usuarios concurrentes (propuesta: rampa de 1 a 10 agentes en unos 5 minutos);
   - el p95 objetivo de cada operación (propuesta: placa ≤ 2 s y rostro ≤ 5 s).

   Reporta p50, p95, p99, máximo, rendimiento y errores por código HTTP. **Regla 7 de AGENTS.md:** comprueba que ningún error, timeout ni 5xx bajo carga se convierta en "sin requisitoria" o "sin coincidencia", y lo reporta.
4. **No se toca:** la galería (`motor/salud` = 20, `g-99503df178596f0b`), `version_umbral`, `infra/.env` ni la configuración del compose. Nada de "config de prueba" (ni límites apagados ni retenciones cortas): se mide el sistema tal como está.
5. **Fechas:** el script se puede escribir **desde ya**, con una corrida de humo de muy pocas iteraciones solo si no choca con nada. **La corrida medida va el miércoles 3-dic**, **después** de que la sanidad esté entregada y sin cruzarse con el DEV. Antes de correr me avisas, y yo confirmo que el motor está libre.
6. **Al terminar:** el compose queda limpio, es decir:
   - `motor/salud` igual a la línea base (20 personas, la misma galería y las mismas versiones);
   - ningún contenedor recreado con otra configuración;
   - las revisiones pendientes que dejó la carga contadas, o 0.

   Las filas de bitácora y de consulta de la carga **no se borran** (la bitácora es solo de agregado). Se identifican en el informe por agente y ventana de hora, para que el DEV las excluya en H10 del 4-dic.
7. Commit solo de tus rutas con `[TESTER]` y `ESTADO TESTER` al LEAD.

**B3 · El informe de la sanidad (TESTER + ARCH).** El informe de `sanidad_personas.py` (2-dic a la noche) suma, **por persona (P1 y P2) y por día**:
- **Falla de captura:** fotos rechazadas al procesar o por calidad sobre fotos tomadas (por ejemplo, el día 1 dio P1 1 de 13 y P2 1 de 11).
- **Falso rechazo:** genuinos por debajo del umbral alto 0,363, contra la propia foto de galería y en la búsqueda 1:N con el motor real, sobre los genuinos válidos.
- **Falsa aceptación:** comparaciones de impostores en 0,363 o más, sobre el total de comparaciones de impostores: la otra persona y las SFHQ contra cada persona, y la búsqueda 1:N que daría un candidato que no es la persona.

Todo va como **k/n con el denominador a la vista**, más la cota superior por la regla de 3 cuando k = 0. El encabezado dice, literal: **"Tasas observadas en una muestra de 2 personas. No son FMR ni FNMR calibrados. Los umbrales de la demo NO ESTÁN CALIBRADOS."** El **ARCH** confirma o ajusta estas definiciones y el encabezado **antes del 2-dic a la tarde**. Si las cambia, el TESTER aplica lo que diga el ARCH. Si el ARCH no responde a tiempo, la sanidad corre con estas definiciones y el ARCH las revisa el 3-dic.

**M-31, adenda (2026-12-01): el ARCH confirma B3 con ajustes** (plan §6.1, `2918cc4`, rama `arch-sanidad-sfhq`). **Reemplaza las definiciones de B3 de arriba.** El TESTER aplica esto:
1. **Encabezado literal:** "Tasas observadas en una muestra de 2 personas. No son FMR ni FNMR calibrados. Los umbrales de la demo NO ESTÁN CALIBRADOS. El alto (0,363) es la referencia de OpenCV y el bajo (0,28) es arbitrario. Fotos del S26 Ultra con la cámara nativa, procesadas en la PC (K1): no miden la app ni otros teléfonos, y no valen fuera de esta demo."
2. **Falla de captura:** rechazos **del motor** por calidad sobre fotos tomadas. Lo que se pierde en el procesado de la PC (el recorte b o el EXIF; por ejemplo D1_P1_10 y D1_P2_11) va en una fila aparte, "pérdida del procesamiento K1".
3. **Falso rechazo:** por debajo de 0,363, por separado contra su propia foto de galería y en la búsqueda 1:N. **Se suma el "falso negativo":** por debajo de 0,28, el caso que daría "Sin coincidencia".
4. **Falsa aceptación:** en filas separadas que **nunca se suman**:
   - por par entre las personas reales: P1 contra la galería de P2 y al revés;
   - por par contra SFHQ, con la leyenda "los sintéticos sesgan al alza";
   - por búsqueda 1:N: algún candidato, de hasta 3, con 0,363 o más que no es la persona. Se hace con la galería completa, sin A y sin B.
5. **Se suma el "no concluyente de persona ausente":** búsquedas sin esa persona en la galería cuyo máximo cae entre 0,28 y 0,363.
6. **Regla de 3:** solo cuando k = 0, marcada "nominal: comparaciones no independientes". Con k > 0, solo k/n.
7. Todo va como k/n **por persona, por día y en total**. Lo demás de la M-31 y del plan §6 (mínimo, máximo, mediana y bandas) sigue igual.

**M-31, adenda 2 (2026-12-01): el ARCH resuelve las dos dudas del TESTER sobre `d3baae2`** (plan §6.1, `c9a1806`, rama `arch-sanidad-sfhq`):
1. **CORRIGE la falla de captura.** El denominador son las fotos que **llegaron al motor**, es decir, las tomadas **menos** las perdidas en el procesado K1. Las perdidas K1 no entran en esa tasa, ni arriba ni abajo: van en su propia fila, "pérdida del procesamiento K1", como k/tomadas.
2. **CONFIRMA lo de la galería "sin A" y "sin B".** Es la galería sin la persona que se busca: las búsquedas de A van contra la galería sin A y las de B contra la galería sin B, nunca sin las dos a la vez. Ahí, cualquier candidato de 0,363 o más es falso. Con la galería completa (20), cuenta como falso un candidato, de los hasta 3, que no sea la persona.

**M-31, adenda 3 (2026-12-01): el LEAD autoriza la corrida de humo de B2** (script `2ea4620`). Hoy no choca con nada: el compose está arriba y quieto, el DEV no tiene encargo y el día 2 y la sanidad son mañana.
- **Solo `--humo`:** 2 agentes, unos 30 s y entre 20 y 30 consultas de `agente1` y `agente2`. No es la corrida medida, y sus números no van como resultado de B2, solo como ensayo.
- **`estado_carga.py` antes y después:** `motor/salud` igual a la línea base, 0 revisiones nuevas y los contenedores sin recrear.
- **En el informe:** la ventana de hora exacta y la cantidad de consultas, para que el DEV las excluya en H10.
- **Si aparece un 401 o un 423, un candidato o una violación de la regla 7:** se detiene, no se reintenta y me avisas.
- La corrida medida sigue el **miércoles 3-dic**, después de la sanidad y con mi aviso.

**M-31, adenda 4 (2026-12-01): humo de B2 hecho, sin incidentes** (TESTER `3cbef21`). **Para H10 del 4-dic (DEV):** se excluyen las filas de la ventana **2026-12-02 03:46:17 a 03:46:50 UTC** (22:46:17 a 22:46:50 de Lima, 1-dic), de `agente1` y `agente2`: 28 consultas y 6 `LOGIN_OK`. También los 2 `LOGIN_OK` de `revisor1` justo antes y justo después de esa ventana. Además, las ventanas que deje la corrida medida del 3-dic, que el TESTER anota en `informes/TESTER-CARGA.md`.

### M-32 (2026-12-01, noche): llegó el día 2, adelantado por el humano

**Insumo:** en `consentidas\`, renombradas por el PM por orden de hora: `D2_P1_01` a `D2_P1_16` (16 fotos, 1-dic de 22:53:31 a 22:54:07) y `D2_P2_01` a `D2_P2_20` (20 fotos, de 22:55:06 a 22:57:38). Son del S26 Ultra con la cámara nativa.

**Condiciones, que se registran en el informe y en la sanidad:**
- interior, de noche y con luz artificial;
- es el **mismo día que la galería** (`P1_GAL` y `P2_GAL`, de 21:39 a 21:40);
- P1 tiene el **pelo suelto**;
- P2 lleva **lentes** en `D2_P2_11` a `D2_P2_16` (6 de 20) y en el resto no;
- **no hubo foto de control:** la distancia (28 a 30 %) se verifica con todas.

**Decisión del LEAD sobre las fechas:**
- El día 2 se **procesa esta noche**.
- La sanidad **se adelanta** y corre **en cuanto el ARCH responda** cómo tratar "mismo día que la galería" y "con y sin lentes", siempre con mi aviso. Si el ARCH responde esta noche, corre esta noche; si no, el **martes 2-dic a la mañana**.
- La corrida medida de B2 va **después** de la sanidad, con mi aviso (puede ser el 2-dic).

**TESTER (ahora):**
1. Procesa el día 2 en `consentidas\dia2-procesadas\`, con las marcadas aparte, como en el día 1. Mide la distancia en todas, porque no hubo control, y reporta cuáles quedan fuera de 1/4 a 1/3.
2. **Chequeo de identidad**, solo scores: cada foto contra las válidas del día 1 de su persona, contra su foto de galería y contra la otra persona. **Separa P2 con lentes (11 a 16) de P2 sin lentes.** No reasignas nada.
3. Agrega `--tomadas` del día 2 (`consentidas\` filtrado por `D2_`, o una carpeta de entrada) para la fila K1.
4. **No corras la sanidad** hasta mi aviso. `ESTADO TESTER` al terminar.

**ARCH:** decide si las genuinas del día 2 se reportan aparte o con una marca, dado que se tomaron el mismo día que la galería (un sesgo optimista posible). También decide cómo se separan con y sin lentes en las filas de la §6.1 (un subgrupo de P2 con k/n propio). Responde con `ESTADO ARCH`.

**M-32, adenda (2026-12-01): el ARCH define cómo entra el día 2 en la sanidad** (plan §6.2, `1579392`, rama `arch-sanidad-sfhq`). Se suma a la §6.1 y a las adendas de la M-31.
1. **Mismo día que la galería:**
   - Las genuinas del día 2 van en **su propia columna**, con la marca "mismo día que la galería (unos 75 min después): posible sesgo optimista", más "noche, luz artificial; P1 con el pelo suelto". El total de los 2 días lleva la misma marca.
   - **Para el umbral bajo manda el día 1.** Un genuino del día 2 por debajo de 0,28 cuenta igual, pero un día 2 mejor no justifica el 0,28.
   - Las filas de impostores no llevan marca.
2. **Lentes:**
   - En **todas** las filas de la §6.1 donde entra P2 del día 2, la columna se parte en "P2 sin lentes" (14) y "P2 con lentes" (6, `D2_P2_11` a `D2_P2_16`), cada una con su k/n, más el total de P2 del día 2. P1 no se parte.
   - El informe dice si `P2_GAL` tiene lentes o no.
   - Para las 6 con lentes van k/6, el score mínimo y el máximo, y la nota "n < 30, sin cota".
3. **Ajuste general de la §6.1:** la regla de 3 va **solo con k = 0 y n ≥ 30**. Con n < 30 va solo k/n, con la nota "n < 30, sin cota".

**Autorización del LEAD:** con el procesado del día 2 terminado y el chequeo de identidad **sin anomalías**, el TESTER ajusta `sanidad_personas.py` a esta adenda y **corre la sanidad esta noche** con los dos días, los códigos por argumento y `--tomadas` de cada día. Si el chequeo de identidad muestra algo raro (una foto que se parece más a la otra persona, o genuinos muy bajos), **no corre** y me avisa.

**M-32, adenda 2 (2026-12-01, noche): sanidad corrida y aviso para la carga medida.**
- **La sanidad corrió** (TESTER `9a88ba8`): 58 de 58 genuinos en 0,363 o más y como candidato correcto en el 1:N, 0 falsas aceptaciones en todas las filas y una pérdida K1 de 2 de 60. **Dato para el ARCH:** el "no concluyente de persona ausente" de P1 da 19 de 28 (16 de 16 en el día 2), y P2 da 0 de 30. **Pendiente del humano, vía PM:** si `P2_GAL` tiene lentes.
- **B2, la corrida medida:** la sanidad ya terminó y el motor está libre, así que el **TESTER la corre ahora**. Va con la rampa y los supuestos declarados, y con `estado_carga.py` antes y después, como dicen la M-31 y la adenda 3. Las ventanas van al informe para excluirlas en H10. Ante un 401 o un 423, un candidato o una violación de la regla 7, se detiene y me avisa.

**M-32, adenda 3 (2026-12-01, noche):** el humano, vía PM, dice que **`P2_GAL` no tiene lentes**. P2 usó lentes solo en `D2_P2_11` a `D2_P2_16`. El TESTER lo pone en el informe de la sanidad, en la sección de lentes. La recomendación de umbrales del ARCH (`c2c750e`, opción A: mantener 0,363 y 0,28) está con el humano, que decide el 3 o el 4-dic.

### M-33 (2026-12-01, noche): decisiones del humano sobre los umbrales y el borrado

1. **Umbrales: opción A** (ENTREGA ARCH `c2c750e`). Se **mantienen el alto en 0,363 y el bajo en 0,28**, los dos **NO CALIBRADOS** (`demo-nocal-2026-11-26`). **No cambia nada:** ni `.env`, ni el motor, ni se repite R2. La fila "Jue 3-dic, tarde · DEV" de la M-25 **no aplica**.
   - **Guion del bloque (TESTER):** una persona ausente de la galería puede dar "No concluyente — verifique por otros medios". Eso se presenta como **comportamiento prudente** y no como falla.
   - **Se revisa otra vez** si K2 (H10, el 4-dic) o K3 dan un genuino por debajo de 0,363 o de 0,28, o un candidato falso.
2. **Borrado autorizado del mini piloto y de las fotos de control** (TESTER, **después** de cerrar la corrida medida de B2):
   - en `consentidas\`, los originales del mini piloto (`P1_4` a `P1_9` y `P2_4` a `P2_9`) y todos los controles (`P1_C*` y `P2_C*`);
   - sus derivados: `minipiloto-entrada\`, `minipiloto-procesadas\` y los controles procesados que haya.

   Se borran de forma definitiva, sin Papelera. Antes y después va un listado de verificación con nombres y cantidades, que no muestre otros archivos. Se anota la fecha y la hora en "Registro de borrado" de `informes/TESTER-HU-05.md`. **No se toca** nada del día 1, del día 2, de la galería, de `sanidad-2026-12-01\` ni de `SIM_FOTOS_ORIGEN`. Si una salida de la sanidad depende de algún archivo a borrar, me avisas antes de borrar.
3. **`P2_GAL` no tiene lentes** (adenda 3 de la M-32).

**M-33, adenda (2026-12-01, noche): la corrida medida de B2 está hecha** (TESTER `934124b`).
- **Resultado:** 1093 pedidos, todos 200. p95: placa 71 ms, rostro 140 ms y login 190 ms, muy por debajo de los supuestos de la PA #4 (es la PC local, no el VPS). La regla 7 tiene 0 violaciones, y hubo 0 candidatos y 0 respuestas 401 o 423. El compose quedó limpio.
- **Arbitraje de las 9 discrepancias de `carga_026`:** dio `captura_rechazada` donde se esperaba `sin_coincidencia`. **Se apartó el dato de la prueba**, no el código: la API llama a `/calidad` antes de comparar y la rechaza por exposición, que es la regla 3 de AGENTS.md. Ya está corregido en `preparar_rostros_carga.py`. **No se repite la corrida:** el resultado vale y en el informe se aclara que 9 de las 358 consultas de rostro siguieron el camino de rechazo.
- **Para H10 del 4-dic (DEV):** se excluye además la ventana **2026-12-02 de 04:08:23 a 04:14:28 UTC** (de 23:08:23 a 23:14:28 de Lima, 1-dic), de `agente1` y `agente2`: 908 consultas y 192 `LOGIN_OK`, más 2 de `revisor1`.

### M-34 (2026-12-02): requisitos del bloque registrados y umbral bajo por defecto del motor (DEV y TESTER; punto 3 aprobado por el humano el 2-dic)

**Reemplaza:** la fila de preparación del DEV de la M-25 en lo que toca a la CA y a PCAPdroid. La fila del DEV sobre umbrales sigue **sin aplicar** (M-33).

**Fecha del bloque (decisión del humano, 2-dic; PRD `0ecd0da`):** la sesión del bloque HU-05 + HU-06 en el S23 es el **viernes 4-dic**. La preparación (DEV) y el guion (TESTER) van el **jueves 3-dic**.

1. **Requisitos del bloque que ya dio por hechos el humano (2-dic, vía PM):**
   - **CA de NGINX en el S23:** verificada por el humano, huella `14:74:99:F3…98:D2`, la única en "Usuario".
   - **PCAPdroid en el S23:** reinstalado por el humano, **sin verificación por adb** (el S23 no estaba conectado).
   - **P1 y P2 avisadas** para la sesión del bloque.
   - **Sin hacer todavía:** el VPS. No hace falta para el bloque: el bloque va en el S23 con el compose local (K3 sigue esperando el VPS).
2. **Preparación (DEV), además de lo de la M-25:**
   - Confirmar por adb, con el S23 conectado, que PCAPdroid está instalado (`pm list packages`, solo el nombre del paquete) y que hay una CA de usuario. **No** se lee ni se copia nada más del teléfono. Lo anotas en `resultados-sesion.md`.
   - Confirmar los umbrales que de verdad usa el motor: `docker inspect` del contenedor `motor` con solo `MOTOR_UMBRAL_ALTO`, `MOTOR_UMBRAL_BAJO` y `MOTOR_UMBRAL_VERSION` (0.363, 0.28 y `demo-nocal-2026-11-26`). Además, `GET /salud` del motor con 20 personas, `g-99503df178596f0b` y la misma `version_umbral`.
   - **sslip.io** está aprobado para las pruebas y K3 (PRD B1, `2e133a6`). Lo anotas en `docs/despliegue/DOMINIO.md` **cuando exista el VPS**, no ahora.
3. **Hallazgo del ARCH: el umbral bajo por defecto del motor es 0,25** (`services/motor/app/config.py:45`). El 0,28 llega solo por `MOTOR_UMBRAL_BAJO` del `.env`, y si la variable falta, el compose pasa un valor vacío. **APROBADO por el humano (2-dic, vía PM), tal como se propuso:**
   - **DEV, en la preparación:** dejar por defecto `MOTOR_UMBRAL_BAJO` en 0.28 **y también** `MOTOR_UMBRAL_VERSION` en `demo-nocal-2026-11-26` (hoy es `provisional-1`). **Por qué cambian los dos:** si solo cambia el bajo, la etiqueta `provisional-1`, que hasta hoy quiere decir 0,363/0,25, pasaría a nombrar también 0,363/0,28, y `version_umbral` en la bitácora dejaría de decir qué umbrales se usaron (ADR-0019, punto 5). El alto sigue en 0.363. **No se cambia nada más.**
   - **Controles:** se reconstruye solo el motor. Antes y después, `GET /salud` y `docker inspect` deben dar lo mismo: 20 personas, `g-99503df178596f0b`, `demo-nocal-2026-11-26`. Como el `.env` ya pasa esos valores, la sesión ve exactamente el mismo motor.
   - **TESTER:** corre `services/motor/tests` contra el motor reconstruido y agrega una prueba de que, sin las tres variables, el motor arranca con 0.363, 0.28 y `demo-nocal-2026-11-26`. Si hay rojo, el cambio se revierte y el bloque sigue con el motor de hoy.
   - **Por qué antes del bloque y no después:** así el bloque prueba el código que se entrega y no hace falta otra vuelta de motor después del veredicto. **Salida alternativa** (si el humano no quiere tocar el motor en la víspera): solo los controles de `docker inspect` del punto 2, y el cambio entra como arreglo del bloque antes de la suite completa.

### M-35 (2026-12-02, noche): arranque en w5 para el bloque del viernes 4-dic (DEV y TESTER)

**Reemplaza:** nada; ordena la M-25 (filas del 3 y el 4-dic) y la M-34.

- **Equipo en herdr w5:** pm `w5:p1`, arch `w5:p2`, lead `w5:p3`, más dev (DEV-A), tester y dev-b en paneles nuevos. **DEV-B** es un segundo DEV, solo para la API en Java, en la rama `api-java` (worktree `-java`) y solo en `services/api-java/` (`CONTRATO-API-JAVA.md` v1, aprobado). DEV-A y el TESTER **no** trabajan para API-JAVA hasta mi aviso. DEV-B no toca el compose del proyecto, y el 4-dic tampoco corre contenedores.
- **DEV (DEV-A), jueves 3-dic:** la preparación de la M-25 y la M-34, puntos 2 y 3. Empiezas por el motor por defecto (0.28 y `demo-nocal-2026-11-26`), con `GET /salud` y `docker inspect` antes y después, y después avisas al TESTER. Para el adb, me pides por `ESTADO DEV` que el humano conecte el S23. Si en tus archivos de la sesión (`resultados-sesion.md`, notas de preparación) aparece "viernes 5-dic", lo corriges a **viernes 4-dic**.
- **TESTER, jueves 3-dic:** el guion del bloque con la fecha **viernes 4-dic** (corriges cualquier "5-dic" en tus archivos) y la prueba de la M-34 punto 3 (sin las tres variables, el motor arranca con 0.363, 0.28 y `demo-nocal-2026-11-26`), más `services/motor/tests` contra el motor reconstruido, después del aviso de DEV-A.
- **Viernes 4-dic:** la sesión del bloque (H1 a H10), como dicen la M-25 y la M-28/M-29. El DEV corre los adb y excluye en H10 las ventanas de carga (M-31 adenda 4 y M-33 adenda).
- Aviso de vuelta, como siempre: `ESTADO <ROL>` o `ENTREGA <ROL>` a `lead`.

**M-34, adenda (2026-12-02): punto 3 en VERDE.** DEV-A `75948c6` (solo `services/motor/app/config.py`; `/salud` y `docker inspect` iguales antes y después). TESTER `f1d280e`: `services/motor/tests --integracion` dio 13/13 contra `75948c6` (2-dic, de 16:20:01 a 16:20:38 UTC). Sin las tres variables, el motor arranca con 0.363, 0.28 y `demo-nocal-2026-11-26` y la misma galería. **El 0,28 queda demostrado:** al menos un score cayó entre 0,25 y 0,28 y dio `sin_coincidencia`. `test_arranque_cargando` pasó de NO VERIFICADO a VERDE. El motor quedó restaurado con `infra/.env`. Para la matriz del veredicto. Pendiente para después del veredicto: los ejemplos `provisional-1` de `contratos/motor/motor.yaml` (DEV-A).

**M-34, adenda 2 (2026-12-02): punto 2 hecho** (DEV-A, adb hacia las 16:21 UTC, 3 lecturas; queda en `resultados-sesion.md`, "Preparación del bloque"). `adb devices` muestra un solo equipo, el S23 (`SM_S918B`). **PCAPdroid está instalado** (`com.emanuelef.remote_capture`). **La CA de usuario no se puede verificar por adb** (`cacerts-added` no se lee sin root; ya pasó el 30-nov). Vale la verificación del humano del 2-dic (huella `14:74:99:F3…98:D2`, la única en "Usuario"). En la sesión, el primer login con el APK de depuración la confirma de hecho. Motor sin cambios.

### M-36 (2026-12-02): el guion del bloque se adelanta a HOY (TESTER; aprobado por el humano vía PM)

**Reemplaza:** en la M-25 y la M-35, la fila "Jue 3-dic · TESTER" (guion del bloque).

- **TESTER:** el guion del bloque del **viernes 4-dic** se escribe **hoy, 2-dic**, para que DEV-A y el humano lo revisen el jueves 3-dic. Va todo lo que ya pedían la M-25, la M-28/M-29 (H10/K2), la M-31 adenda 4 y la M-33 adenda (ventanas que H10 excluye), la M-33 punto 1 (ausente con "No concluyente" = comportamiento prudente) y la M-34 (requisitos: CA de NGINX, PCAPdroid y P1/P2 avisadas). **No toques el compose del proyecto ni el S23.** Al terminar: `ESTADO TESTER` con el commit.
- **DEV-A:** el jueves 3-dic revisa el guion y me pasa sus observaciones con `ESTADO DEV`. Hasta entonces, nada.

**Adenda M-36 (2026-12-02, noche; decisión del humano vía PM).** **Reemplaza:** en la viñeta DEV-A de arriba, "el jueves 3-dic" pasa a **hoy, miércoles 2-dic por la noche**. La sesión del **viernes 4-dic no se mueve**.

- **DEV-A, qué revisas:** `pruebas/datos/GUION-HU05-HU06-dispositivo.md` en `hu-05` (worktree `-hu05`), commit del TESTER **`445536a`**, lo que da por hecho de tu lado y lo que pide la M-37 al final. Para cada paso, contesta tres preguntas:
  1. **¿Lo puedo correr como está escrito?** Revisa los comandos `adb`, el `--dart-define`, la carpeta `files/rostros-prueba` (opción c), `stayon` y su reversión, `adb reverse`, el orden de instalación y el APK que nombra. Señala cualquier comando, ruta o nombre que no coincida con el código o con tu informe `informes/DEV-HU-05.md`.
  2. **¿Falta algo de lo que exigen las M-25, M-28/M-29 (H10/K2), M-31 adenda 4, M-33 (punto 1 y adenda), M-34 y M-35?** Lo comparas contra este encargo, no de memoria.
  3. **¿Hay algún riesgo para el viernes?** Por ejemplo un orden que deje la sesión retomada o sin `adb reverse`, un paso que necesite un APK que no existe o algo que choque con la M-37 o con la regla de no guardar coordenadas ni la clave sintética.
- **Forma de la respuesta:** observaciones numeradas **O-1, O-2, …**. Cada una lleva el paso del guion (y su línea), qué falla, la fuente que lo respalda (código, informe o M-n) y una propuesta. Marca **BLOQUEA** solo lo que impide correr el paso el viernes. Si no tienes observaciones, dilo. Me avisas con `ESTADO DEV: guion M-36 — <n> observaciones (<k> BLOQUEA)` y las observaciones en el mismo mensaje. Si son largas, las escribes en `informes/DEV-HU-05.md`, sección "Revisión del guion del bloque (M-36)", con `git commit -- informes/DEV-HU-05.md`, y me pasas el commit.
- **Prohibido en esta revisión:** contenedores (compose, `docker`), `adb`, APK, compilar o tocar el S23. Tampoco editas el guion: es del TESTER. Arbitro yo, y lo que haya que corregir le llega al TESTER por mi M-n.

### M-37 (2026-12-02): DEV-A, chequeo de 5 min de la ubicación al FINAL de la sesión del viernes 4-dic (HU-09, decisión del humano)

**Reemplaza:** nada. **No toca el bloque:** va después de H1 a H10 y de la limpieza del guion, con el S23 todavía conectado. Si la sesión se alarga o el humano tiene que irse, se omite y se avisa.

- **Por qué:** el humano decide la opción O2 de HU-09 (la lectura por GPS propio) **después** de ver si en el S23 el proveedor `fused` es de Google Play services. Fuente: `docs/arch/evaluaciones/HU-09-ubicacion-proveedor-fused.md` §4, punto 1 (rama `arch-viabilidad`, `9c06db1`).
- **Qué hace el DEV-A (los `adb` los corres tú):** `adb shell dumpsys location`, **filtrado antes de mostrarlo o guardarlo**. Solo quedan las líneas que nombran a los proveedores (`fused`, `network`, `gps`) y el paquete que implementa cada uno. **Ninguna línea con una ubicación** (`Location[`, latitud o longitud, "last location"): son datos reales del teléfono y no se imprimen, no se guardan y no van a ningún archivo. Si el filtro no deja ver el paquete sin coordenadas, no se insiste y se anota "no determinado".
- **Orden (adenda del PM, 2-dic; evaluación §7, `arch-viabilidad` `ce9c2ae`):**
  1. **ANTES de O4:** `dumpsys location` filtrado. Anotas el paquete de `fused` y el de `network`, y el estado de "Precisión de la ubicación de Google". Ese estado lo mira el humano en Ajustes y te lo dicta.
  2. **El humano aplica O4 en el S23:** apaga "Precisión de la ubicación de Google" y la búsqueda de Wi-Fi y de Bluetooth. Hasta este momento, el S23 **no** tiene O4; los demás teléfonos del piloto sí.
  3. **DESPUÉS de O4:** repites el mismo `dumpsys location` filtrado y anotas lo mismo.
- **Dónde va:** en `informes/DEV-HU-09.md` (rama `hu-09`, worktree `-hu09`, con `git commit -- informes/DEV-HU-09.md`): fecha y hora, y una tabla **antes / después de O4** con el paquete de `fused`, el de `network` y el estado de la precisión de Google. Me avisas con `ESTADO DEV: dumpsys location <commit>`. Yo lo paso al PM y al ARCH. No es tráfico ni PCAPdroid: eso va en la sesión de HU-09, después del *endpoint*.
- **Después del viernes, sin urgencia (DEV-A):** O4 entra en `docs/despliegue/MANUAL-DESPLIEGUE.md` (instalación de los teléfonos) y en la guía de los probadores si corresponde: "Precisión de la ubicación de Google", la búsqueda de Wi-Fi y la de Bluetooth, apagadas; en producción, por MDM. Fuente: evaluación §7. Va en la rama que te indique, después del veredicto de HU-05/06, con un aviso `ESTADO DEV: O4 en el manual <commit>`.

### M-38 (2026-12-02, noche): arbitraje de la revisión del guion del DEV-A (`c488edb`) — correcciones al guion (TESTER) y H10.0 (DEV-A)

**Reemplaza:** en el guion `pruebas/datos/GUION-HU05-HU06-dispositivo.md` (`445536a`), los pasos que se nombran abajo. **No cambia ningún contrato**: las 8 observaciones son "se apartó el guion" del encargo, del código o del registro. Verifiqué las fuentes que cita el DEV-A: registro `resultados-sesion.md` ("App en el teléfono": build de `flutter test` de `0ebbbe7`); §9.1 del guion (R.0 no se corre); `services/api/app/rostro.py:271-275` (`score_max` → `bitacora.score`, evento `CONSULTA_ROSTRO`). Fuente de la revisión: `informes/DEV-HU-05.md`, sección "Revisión del guion del bloque (M-36)".

**TESTER: corrige el guion con esto, en un solo commit, y nada más:**

| Obs. | Paso | Corrección (literal de la propuesta del DEV-A salvo lo que se precisa) |
|---|---|---|
| O-1 **BLOQUEA** | 0.4 / 0.7 / Orden 1 | Paso nuevo **0.6b** entre 0.6 y 0.7: `adb uninstall pe.prototipo.movilbuscador` y `adb install <APK de 0.4>` (`Success`). En 0.7, se quita "`flutter test` la instala"; va **después** de 0.6b. Después de 0.6b se repite 0.10. Así H1 a H10 corren sobre el APK `07ca9f28…` anotado en 0.4 (M-25), no sobre la build de `flutter test` |
| O-2 **BLOQUEA** | e.5 / e.1 | Paso nuevo **0.11** antes de H1: `adb shell touch /data/local/tmp/marca-bloque`. e.5: `-newer /data/local/tmp/marca-bloque`. e.1: borrarla al final (`adb shell rm -f /data/local/tmp/marca-bloque`), **después** de e.5 |
| O-3 | H10.0 / H10.4 | El score está en `bitacora.score` (evento `CONSULTA_ROSTRO`), la banda en `bitacora.resultado` y el rechazo del motor es `CAPTURA_RECHAZADA` (`parametros->>'rechazo'`), no en la fila de `consulta`. H10.0 apunta a la consulta del DEV-A en `informes/DEV-HU-05.md` y queda "verificada el viernes" (ver DEV-A abajo) |
| O-4 | H10 | Paso nuevo **H10.3a** entre H10.2 y H10.3: hora del servidor (`Date`, como H10.1) al pasar de P1 a P2. H10.4 separa P1/P2 por esa hora. Los rechazos **locales** de ML Kit (ROS-03 sin llegar a la API) se anotan desde la pantalla, uno por captura, sin fila de base |
| O-5 | H3 | Comandos: `adb uninstall …`; `adb install <APK de 0.4>` **sin** `pm grant`; 0.10; después actúa el humano. Si se elige `pm clear`, anotar que quita también los permisos. Al terminar H3, el permiso queda concedido por el humano (no hace falta 0.7 de nuevo) |
| O-6 | Orden / (e) | Fila **12**: "M-37 (DEV-A, fuera del bloque): `dumpsys location` filtrado antes y después de O4; se omite si la sesión se alarga". En (e), nota: **no desconectar el S23 hasta terminar la M-37**; e.6 (`adb reverse --remove-all`) y e.8 (`stayon false`) no impiden la M-37 |
| O-7 | H8.1 | "PCAPdroid ya instalado (M-34 adenda 2); el humano confirma la versión en *Acerca de* y se anota" |
| O-8 | 0.3 | Comando de `motor/salud`: `$C exec -T motor python -c "import urllib.request;print(urllib.request.urlopen('http://localhost:8002/salud').read().decode())"` (el mismo de la M-30/M-34) |

Sin contenedores, `adb` ni S23. Al terminar: `ESTADO TESTER: guion M-38 <commit>`.

**DEV-A:** H10.0 es tuyo. La consulta de solo lectura de tu O-3 queda **aprobada en su forma**. Se verifica contra la base **el viernes 4-dic, en la preparación (después de 0.3 y antes de H1)**: se corre una vez y debe devolver 0 filas o filas sin ninguna columna de imagen. Si un nombre de tabla o columna no existe, lo corriges ahí y lo anotas. Hoy no se corre. Nada más hasta el viernes.

### M-39 (2026-12-02, noche): orden del bloque para que P1 y P2 estén el menor tiempo posible (TESTER; pedido del humano vía PM)

**Reemplaza:** en el guion `pruebas/datos/GUION-HU05-HU06-dispositivo.md` (`9f87dba`), la tabla "Orden propuesto", la línea "Personas" y "Duración" de la "Sesión del bloque", y los pasos que se nombran abajo. **No cambia ningún contrato** ni ningún "Esperado": solo el orden y quién está presente. Antes, P1 y P2 estaban de H1 a H9.3 (~1,5-2 h) y solo actuaban en H1, H8, H10 y H9.3.

**Dependencias que se mantienen:** H7.1 va después de H1 y H2 y **antes del primer `run -f`** (H8.1), porque forzar el job vacía la cola. H10 se acota con las horas de H10.1, H10.3a y H10.6, así que el orden con H8 y H9 no lo afecta. H9 reinstala y va después de H10 (H10.6 cierra antes de la captura de H9.3). H3 reinstala y va al final. H5 solo necesita el candidato de H1, que vive 24 h; no necesita a P1 ni a P2.

**Orden nuevo** (T = inicio de 0.1):

| # | Paso | Presentes | Tiempo estimado |
|---|---|---|---|
| 1 | 0.1 a 0.11 y H10.0 | Nadie | T+0:00 a T+0:35 |
| 2 | H1 con **P1**. **Nuevo:** al salir ROS-05, se anota el ID "V-xxxx" de la consulta (VER-01), para encontrar la tarjeta en H5 | P1 | T+0:35 a T+0:45 |
| 3 | H2 con P1 | P1 | T+0:45 a T+0:50 |
| 4 | H7.1 (solo la copia de la cola; H7.2 a H7.4 van después en la PC) | P1 espera; **P2 llega** | T+0:50 a T+0:55 |
| 5 | H10 completo con H10.1, H10.2, H10.3a, H10.3 y H10.6 (H10.4, H10.5 y H10.7 van después, sin ellas) | P1 y P2. **P2 se va** al terminar | T+0:55 a T+1:15 |
| 6 | H8.1 a H8.4 (la captura de cada corrida es de P1) | P1 | T+1:15 a T+1:40 |
| 6b | H8.5, **solo si H8.4 dice que se corre el nivel 2**: P1 hace la captura que genera los eventos | P1 | T+1:40 a T+2:00 |
| 7 | H9.1 a H9.3 (la captura de H9.3 es de P1). **P1 se va** al terminar H9.3 | P1 | T+1:40 a T+1:50 (o T+2:00 a T+2:10 con nivel 2) |
| 8 | H9.4 y H9.5 | Nadie | |
| 9 | H5 con la tarjeta "V-xxxx" anotada en H1 (en REV-01 puede haber otras tarjetas, las de H8, H9.3 y H10; **solo se decide la de H1**, H10.5 sigue igual) | Nadie | |
| 10 | H7.2 a H7.4, H10.4, H10.5 y H10.7 | Nadie | |
| 11 | H6 y H6.1 a H6.3 | Nadie | |
| 12 | H3 y H4 | Nadie | |
| 13 | (e) Limpieza | Nadie | |
| 14 | M-37 (DEV-A), igual que la fila 12 de la M-38 | Nadie | |

**Horas para P1 y P2** (los tiempos son estimados; la hora real la da el aviso del PM):
- **P1:** llega cuando 0.x y H10.0 están en verde (~T+0:35) y se va al terminar H9.3 (~T+1:50, o ~T+2:10 si se corre el nivel 2). Son unos 75 min, o 95 con el nivel 2.
- **P2:** llega en H7.1 (~T+0:50) y se va al terminar H10 (~T+1:15). Son unos 25 min.
- Si H1 necesita los 3 intentos, todo corre unos 10 min.

**TESTER: corrige el guion con esto, en un solo commit, y nada más:**
1. La tabla "Orden propuesto" pasa a ser la tabla de arriba, con la columna de tiempo y las horas de P1 y P2.
2. La línea "Personas": P1 desde H1 hasta H9.3 y P2 solo en H10, con las horas de arriba. "Duración": la de la tabla.
3. H1: agregar "se anota el ID V-xxxx de la consulta que dio ROS-05" (en el registro va solo ese ID, sin el código de galería).
4. H5: "Con el candidato en vivo de H1" pasa a "Con el candidato de H1 (tarjeta V-xxxx anotada en H1), después de H9; en REV-01 se decide **solo** esa tarjeta". Se quita "antes de seguir capturando" de la fila 3 del orden.
5. H7.1: "Después de H1 y H2" pasa a "Después de H1 y H2 y antes de H10 y del primer `run -f` (H8.1)".
6. H8.1, H8.2 y H9.3: la captura es de **P1**.

Sin contenedores, `adb` ni S23. Al terminar: `ESTADO TESTER: guion M-39 <commit>`.

**DEV-A:** nada nuevo. El viernes sigue el orden de esta M-39.

### M-40 (2026-12-03, noche): el bloque se ADELANTA A HOY, acelerado y empezando por las personas (decisión del humano vía PM)

**Reemplaza:** la fecha (viernes 4-dic → **hoy jueves 3-dic**) y la tabla "Orden propuesto" de la M-39 y del guion `ea39e0c`. **No cambia ningún contrato ni ningún "Esperado"** del guion: cambia el orden, quién está presente y se agregan capturas de dato (C, abajo). El guion **no se reescribe** ahora; cada paso se ejecuta como está escrito en `ea39e0c`, en el orden de esta M-40. Registro: sección nueva "Sesión adelantada, jueves 3-dic (M-40)" en `Movil_Buscador_capturas\HU05-HU06\resultados-sesion.md`.

**Idea del orden:** 0.6b ya reinstala la app, así que esa instalación limpia se usa para H9 (primer uso sin red). **Todo el bloque con personas corre en modo avión** (la API va por `adb reverse`; ML Kit va en el APK). La primera captura de P1 es a la vez **H9.3 y H1**. Así P1 no vuelve para H9, y H9.4 se hace cuando ya se fueron. H8 (PCAPdroid) va después y **sin persona**: la captura que genera los eventos se hace apuntando la cámara a un rostro **sintético SFHQ** mostrado en el monitor de la PC (`dispositivo\r2_candidato.jpg`); en H8 el resultado de esa captura no tiene "Esperado" (vale cualquiera de ROS-03 a ROS-07; ROS-08 no).

**A. Preparación mínima (DEV-A; nadie presente; objetivo 15 a 20 min)**

| # | Paso | Nota |
|---|---|---|
| A1 | Docker Desktop arriba (hoy está apagado) y compose desde `-hu05`; 0.1, 0.2 y 0.3 | Si 0.3 difiere de la línea base: no se empieza, aviso al LEAD |
| A2 | 0.4 (SHA `07ca9f28…`), 0.5 | El S23 ya figura en `adb devices` |
| A3 | H10.0 (la consulta de solo lectura, una vez) | En paralelo con A4 |
| A4 | **Pedido al humano (vía LEAD → PM):** 0.6 (CA de NGINX en Usuario), 0.8 (desbloquear) y OK de 0.9 (`stayon usb`, con `stayon false` en e.8) | |
| A5 | 0.6b = **H9.1** (`uninstall`, `install` del APK de 0.4, `pm grant CAMERA`); 0.9 si hay OK; 0.10; 0.11 | **Nadie abre la app todavía** |
| A6 | **H9.2:** el humano activa el **modo avión** (Wi-Fi y datos apagados) **antes** de abrir la app; `adb reverse --list` sigue con `tcp:8443` | |
| A7 | `ESTADO DEV: listo para personas` → el LEAD avisa al PM | |

**B. Bloque con P1 y P2 juntas (25 a 30 min; en modo avión; el humano opera el S23)**

El humano sigue la lista en este orden fijo y anota en papel, por captura, la pantalla (ROS-0x) y el motivo si es ROS-03. **No se espera "hecho" por captura:** el DEV-A toma las horas del servidor en los cortes marcados ⏱ (`curl … /v1/salud`, cabecera `Date`), que el PM avisa con una palabra ("corte"). Cada captura es una consulta nueva con motivo "Operativo". Ninguna captura de pantalla en este bloque.

| # | Paso | Quién posa | Esperado (el del guion) |
|---|---|---|---|
| B1 | **H9.3 + H1:** abrir la app por primera vez, `agente1`, motivo, ROS-02, captura en vivo. Anotar el **V-xxxx** | P1 | ROS-05 sin red. Hasta 3 intentos (H1). ROS-03 "No se detectó un rostro" con el rostro de frente: `ROJO` (variante *thin*) |
| B2 | **H2:** (a) de perfil; (b) a contraluz; (c) **P1 y P2 juntas en el encuadre** | P1 (y P2 en c) | ROS-03 con su motivo. (c) es dato: se anota el motivo que salga (se espera "Hay más de una persona en la foto") |
| ⏱ | H10.1 (hora + `motor/salud` como en 0.3) | | |
| B3 | **H10.2:** 5 capturas de frente | P1 | ROS-03/05/06/07; ROS-08 = `ROJO` |
| ⏱ | H10.3a | | |
| B4 | **H10.3:** 5 capturas de frente | P2 | Igual |
| ⏱ | H10.6 (cierra H10) = C.0 | | |
| B5 | **C de P2** (lista de abajo, en orden) | P2 | Dato, sin "Esperado" |
| ⏱ | C.1 | | |
| B6 | **C de P1** (misma lista, mismo orden) | P1 | Dato, sin "Esperado" |
| ⏱ | C.2. **P1 y P2 se pueden ir** | | |
| B7 | **H5** con la tarjeta V-xxxx de B1: `revisor1` confirma con motivo; `agente1` ve VER-01 y VER-02. En REV-01 se decide **solo** esa tarjeta | Nadie | El de H5 |

**C. Capturas por la aplicación para el informe biométrico §3.4** (`docs/arch/evaluaciones/B1-B3-informe-biometrico.md`, rama `arch-viabilidad`). Una captura por condición y por persona, en este orden; si la persona no tiene el accesorio, se salta y se anota `NO HECHO`:

1. Poca luz (apagar la luz principal). 2. Con lentes de medida. 3. Con lentes de sol. 4. Con gorra. 5. Con capucha. 6. Girado unos 15°. 7. Girado unos 30°. 8. Mirando hacia abajo. 9. Lejos: el límite que la app todavía acepta.

La condición base (interior, de frente, sin accesorios) son las 5 de H10. **No se cubren hoy** (van como `NO HECHO` con su causa): calle de día y de noche, otros modelos de teléfono, antigüedad de la foto de referencia, población. Es **dato del flujo, NO CALIBRADO, n = 2 personas**: no dice nada de los umbrales ni reemplaza la prueba del §3. Los candidatos que salgan quedan pendientes y vencen solos (como H10.5). Regla M-33 igual que en H10.7.

**D. Después, sin P1 ni P2 (DEV-A y el humano)**

| # | Paso |
|---|---|
| D1 | **H9.4** todavía en modo avión. Su primera copia de la cola es a la vez **H7.1** (después de H1 y H2 y antes del primer `run -f`). Después **H9.5** (fuera el modo avión) |
| D2 | H7.2 a H7.4; H10.4, H10.5 y H10.7 (ventana H10.1 a H10.6); y la **tabla C** con la misma consulta de H10.0 en las ventanas C.0–C.1 (P2) y C.1–C.2 (P1): orden, persona, condición (por el orden de la lista y el papel del humano), `score`, banda o rechazo. Rechazos locales, desde el papel |
| D3 | **H8.1 a H8.4** con el rostro sintético en el monitor (H8.5 solo si H8.4 lo pide) |
| D4 | **H6 y H6.1 a H6.3** (botón ⓘ de ML Kit, TalkBack, símbolos; cámara contra una pared) |
| D5 | "Que no quede ninguna imagen": el comando de R8.b (`run-as … find` de `*.jpg`, `*.jpeg`, `*.png`) **antes** de H3, solo lectura; esperado, cero |
| D6 | **H3 y H4** (permisos) |
| D7 | **(e) Limpieza** completa, con e.5 y e.8 |
| D8 | **M-37** (dumpsys antes y después de O4). El S23 no se desconecta hasta terminarla |

**DEV-A:** empieza por A ahora. Un `ROJO` se avisa al LEAD en el momento y no se arregla en la sesión. Reglas de siempre: S23 solo depuración, capturas y pcap solo por `adb pull` y fuera del repo, ninguna foto en el repo, la clave nunca en la consola, sin push.

**TESTER:** sin `adb` ni contenedores. (1) Ahora, en 5 min: lee esta M-40 contra el guion y avisa **solo** si hay algo que BLOQUEA (una dependencia rota); no edites el guion antes de la sesión. (2) Después de la sesión: una sección corta en el guion ("Sesión adelantada 3-dic, M-40": el orden y la lista C) y los resultados al informe `informes/TESTER-HU-05.md` → `ENTREGA TESTER`.

**Adenda M-40 (3-dic, nota del TESTER, no bloqueante):** si B1 da `ROJO` *thin* (ROS-03 "No se detectó un rostro" con el rostro de frente y buena luz, en los 3 intentos, sin red), **H9 queda `ROJO`** en el registro, el humano **sale del modo avión** (Wi-Fi o datos encendidos), se anota la hora, y el bloque B **sigue con red** desde H1 (hasta 3 intentos nuevos), con P1 y P2 presentes. No se arregla nada en la sesión; D1 pasa a ser solo H7.1 (H9.4 `NO HECHO: H9 en ROJO`). El DEV-A avisa al LEAD en el momento.

### M-41 (2026-12-03, noche): cierre de la sesión del bloque (M-40) — arbitrajes, decisiones y lo que sigue

**Reemplaza:** nada. Cierra la M-40. La sesión se hizo completa el 3-dic (B con P1 y P2 de ~20:47 a 21:15 hora local; D1 a D8 después). Registro completo, fuera del repo: `Movil_Buscador_capturas\HU05-HU06\resultados-sesion.md`, sección "Sesión adelantada, jueves 3-dic (M-40)".

**Resultado por paso (dicho por el DEV-A y el humano; el detalle y las horas están en el registro):**

| Paso | Resultado |
|---|---|
| H9.1 a H9.5 | `OK`. H9.2: sin red verificado por adb **antes** de abrir la app (20:42:10); la app se abrió 20:43:00 y el interruptor de modo avión se activó 20:44:37; vale, porque el Esperado es "Sin red". H9.4: 208 eventos en la cola antes y después del `run -f` |
| H1 | `OK` al primer intento: ROS-05, tarjeta **V-295e** |
| H2 | a (perfil) `OK` "Mire de frente". **b (contraluz) `NO VERIFICADO`:** dio ROS-05 con la persona correcta (V-c949); el contraluz de la sesión no llegó al rechazo. c: la repetición con P1 y P2 juntas de frente dio el rechazo por más de una persona, `OK` (la primera toma juntas no quedó anotada) |
| H10 | `OK`. De frente: P1 5 de 5 candidato (0,63 a 0,71), P2 10 de 10 (0,68 a 0,76). Ningún ROS-08 |
| C (§3.4) | Dato, NO CALIBRADO, n = 2. P1 posó dentro de la ventana de P2, así que **la tabla va por persona candidata y por hora, no por ventana**; sin conteo por condición en el papel, la condición queda "no asignable". 46 `CONSULTA_ROSTRO` en la sesión: 45 candidato y 1 `no_concluyente` (0,3410; P1 con gorra y lentes de sol, **por contexto y por dicho del humano**: la fila no guarda persona) → `REVISAR UMBRALES` como dato. Ningún candidato a otra persona. Mínimo de un candidato: 0,3747 (P2). Giro de más de ~15°, lejos y gorra + lentes: rechazos locales con motivo, sin conteo (memoria del humano) |
| H5 | `OK`: decisión 21:23:35, `CAPTURA_ELIMINADA` por `decision`, 44 tarjetas más sin decidir; VER-01 "Revisada", VER-02 sin motivo ni nombre del revisor |
| H7 | `OK`: sin imagen ni `ZZ`; único identificador, el UUID de instalación (dentro de la carga del evento, no en los metadatos: dato para el ARCH); ningún identificador del dispositivo |
| H8.1 a H8.4 | `OK`, con el rostro sintético en el monitor. Corrida B con el filtro en las dos apps (anotado; no se repite) |
| H8.5 | `OK` (decisión del humano: se corre): 2 POST a `firebaselogging`, JSON gzip, sin imagen ni `ZZ` |
| H6, H6.2, H6.3, B1 a B6 | `OK`. **H6.1 (TalkBack) `NO VERIFICADO`** → pasa a la vuelta del S23 con TalkBack de HU-09. ROS-08 en captura `NO HECHO` (R4 lo cubre) |
| R8.b (find) | `OK`: 0 imágenes |
| H3, H4 | `OK`. Un primer intento de H3 no valió (el permiso apareció concedido 2,5 s después del diálogo; causa no determinada; rehecho) |
| (e) | `OK`: e.1 a e.8; `stayon` no se usó |
| M-37 | Hecho: `informes/DEV-HU-09.md` §6 (rama hu-09, `f16a452`) |

**Incidentes (para el acta):**
1. **Clave sintética a la vista:** en un reingreso por adb la clave de los usuarios de prueba cayó en el campo de usuario; se vio en la pantalla del S23 unos segundos (con P1 y P2 presentes) y quedó en la consola del DEV-A. No está en el registro ni en el repo. **Decisión del humano (3-dic): NO se rota `CLAVE_USUARIOS_PRUEBA`.**
2. **Túnel `adb reverse`:** 6 caídas por reenumeración del USB (cable o puerto flojo), repuestas por el DEV-A; una dejó a la app sin API unos minutos. Para la próxima sesión: otro cable o puerto y el teléfono apoyado.
3. **Vuelta al ingreso a las ~20:52:** ni inactividad, ni 401, ni caída del proceso; por el código queda "Salir" (inferencia del DEV-A, **sin confirmar** por el humano). Se suma al riesgo `NO VERIFICADO` del cierre por 401.
4. Los ingresos de `agente1` y `revisor1` los escribió el DEV-A por adb, a pedido del humano.

**DEV-A:** pasa los resultados de la sesión a `informes/DEV-HU-05.md` (sección "Sesión del bloque, 3-dic, M-40"; sin valores de identificadores, sin códigos de galería, sin la clave) en un commit de tus rutas, y deja las capturas de `pantallas\` listas para el UX. Compose: queda arriba hasta mi aviso. `ESTADO DEV: informe M-41 <commit>`.

**TESTER (tarea 2 de la M-40):** (1) sección corta en el guion, "Sesión adelantada 3-dic (M-40)": el orden que se usó y la lista C; (2) resultados al informe `informes/TESTER-HU-05.md`, a partir del registro y de esta tabla, con H2.b y H6.1 como `NO VERIFICADO`, la tabla C por persona y NO CALIBRADA, y el "Registro de borrado" al día. Sin `adb` ni contenedores. `ENTREGA TESTER: <commit + ruta del informe>`.

**Después (LEAD):** UX revisa las capturas de H6; suite completa una sola vez con mi orden; veredicto; PR (push solo con el OK del humano).

### M-42 (2026-12-03, noche): borrado por vencimiento de las capturas de la sesión (DEV-A) y una precisión para el TESTER

**Reemplaza:** nada. Sale de la ENTREGA TESTER `c75fb23`.

1. **DEV-A, viernes 4-dic después de las 21:15 (hora local):** las 44 capturas de P1 y P2 con candidato sin decidir vencen solas (24 h, ADR-0008). Una consulta de **solo lectura**: cuántas `CAPTURA_ELIMINADA` con causa de vencimiento hay para las consultas de la sesión del 3-dic, cuántas capturas de esa sesión siguen guardadas (esperado: **0**) y el estado de esas consultas en VER-01 (esperado: "No concluyente — verifique por otros medios", como R7b). Sin columnas de imagen. Resultado a `informes/DEV-HU-05.md` y `ESTADO DEV: M-42`. **El compose de `-hu05` queda arriba hasta entonces** (la purga corre en la `api`); nadie lo baja ni lo recrea sin mi aviso.
2. **TESTER:** REV-04 en pantalla **no** es `NO VERIFICADO`: el humano confirmó por el PM (3-dic, ~21:26) que al guardar salió "Decisión registrada". Corrígelo en el informe cuando anotes el resultado de la M-42; el borrado por vencimiento sigue `NO VERIFICADO` hasta el punto 1.
3. La suite completa espera mi orden en otra M-n (después del UX y de la M-42).

**Adenda M-42 (3-dic, medianoche; decisión del humano vía PM). Reemplaza** "el compose de `-hu05` queda arriba hasta entonces": la PC **se apaga esta noche**. El DEV-A detiene el compose con `stop` (sin `down`, **sin `-v`; nadie borra volúmenes a mano**) antes del apagado. El viernes 4-dic, **antes de las 21:00**, el DEV-A lo levanta de nuevo desde `-hu05` con el aviso del PM y comprueba 0.1 a 0.3 (motor con 20 personas y la línea base). La purga corre a su hora, o al arrancar si ya vencieron. La consulta de solo lectura va **después de las 22:30** (44 capturas de P1 y P2 y, aparte, las 11 del rostro sintético).

**Adenda 2 M-42 (5-dic; decisión del humano vía PM). Reemplaza** las ventanas horarias del viernes 4-dic ("antes de las 21:00" y "después de las 22:30"), que quedan sin efecto. El resto de la M-42 y de su adenda sigue igual.

- **Hechos (PM, 5-dic):** Docker Desktop está arriba. Los contenedores `movil-buscador-*` están `Exited` desde hace unas 43 h (se usó `stop`; los volúmenes están intactos). Las 44 capturas de P1 y P2 y las 11 del rostro sintético ya pasaron las 24 h (ADR-0008), así que la purga tiene que correr cuando arranque la `api`.
- **DEV-A, ahora:**
  1. Levanta el compose desde `C:\Willy\Trabajo\MININTER\Movil_Buscador-hu05` **sin `down` y sin `-v`**. Primero intenta `docker compose start`. Si no alcanza, usa `up -d` **sin recrear volúmenes** (sin `--force-recreate`, `--renew-anon-volumes` ni `-V`). Antes de usar `up -d`, avísame con el comando exacto. Nadie borra volúmenes a mano.
  2. Comprueba 0.1 a 0.3: salud, motor con 20 personas y la línea base.
  3. **Espera a que la `api` ejecute la purga** y anota la evidencia: la línea del log o el evento, con su hora. Si no ves que la purga corrió, no la fuerces: avísame.
  4. Haz la consulta de **solo lectura** del punto 1, **sin columnas de imagen**, con la línea de P1 y P2 (44) separada de la del rostro sintético (11). Se mide cuántas `CAPTURA_ELIMINADA` con causa de vencimiento hay y cuántas capturas de la sesión del 3-dic siguen guardadas (esperado: **0**). En VER-01 esas consultas tienen que mostrar "No concluyente — verifique por otros medios".
  5. Pasa el resultado a `informes/DEV-HU-05.md` en un commit de tus rutas y avisa con `ESTADO DEV: M-42 <commit>`.
- **Si queda alguna captura sin borrar, o si VER-01 muestra otra cosa:** **nadie la borra a mano** ni toca la base. El DEV-A se detiene y me avisa de inmediato con la cantidad y los IDs de consulta, sin imagen. Yo aviso al PM. Ningún error se registra como resultado negativo (regla 7).
- **TESTER (punto 2), después del `ESTADO DEV: M-42` y con mi aviso:** corrige REV-04 y anota el resultado del borrado en un solo commit.
- Después de la M-42, la suite completa, el UX y el veredicto esperan mi orden en otra M-n.

### M-43 (2026-12-05): revisión del UX de las 25 capturas de pantalla del bloque (UX; decisión del humano vía PM)

**Reemplaza:** nada. Es el paso "UX revisa las capturas" de la M-41. La suite completa espera otra M-n con mi orden, después del aviso del PM.

1. **Insumo:** las 25 capturas de `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU05-HU06\pantallas\` y su `INDICE.md`, tomadas en el S23 el 3-dic con el APK `07ca9f28…03cb3`. Los resultados por paso están en `informes/DEV-HU-05.md` (M-41) y en `informes/TESTER-HU-05.md`, y los contratos vigentes son HU-04 v9, HU-05 v1.8 y HU-06 v1.2. Cada captura se revisa contra el contrato, la HU y el diseño de `docs/ux/`.
2. **Qué se mira:** textos literales (la palabra "identificado" no aparece; se usan los tres estados permitidos), jerarquía, contraste, letra al máximo, recortes y desbordes, y los símbolos ✕ ◉ 📷. También el botón ⓘ, su tarjeta y la pista H6.2. El DEV-A anotó que **la pista del ⓘ tapa texto vecino**: decide si eso BLOQUEA o no.
3. **VER-01 después del vencimiento (M-42):** las 55 consultas vencidas tendrían que verse como "No concluyente — verifique por otros medios". Las capturas de VER-01 son del 3-dic, anteriores al vencimiento. Si alguna permite verlo, revísalo. Si no, queda **`NO VERIFICADO`** y no se pide ninguna captura nueva.
4. **Lo que no haces:** no tocas el compose, el S23, `adb`, la base ni los datos, y no corres pruebas. Las capturas no se copian al repo ni se editan.
5. **Salida:** una revisión en `docs/ux/revisiones/` con cada observación numerada, marcada `BLOQUEA` o no, con la captura y la regla o el contrato que la sostiene. Cierra con el veredicto: conforme, o conforme con observaciones. Un commit `[UX]` solo de tu ruta, con pathspec, sin push y sin Co-Authored-By. Aviso: `herdr agent prompt lead "ENTREGA UX: M-43 <commit> <n.º de BLOQUEA>"`.

### M-44 (2026-12-05): la suite completa de HU-05/06, una sola vez (TESTER; decisión del humano vía PM)

**Reemplaza:** nada. Es la "suite completa una sola vez, con mi orden" de la M-41, la M-42 y la M-43.

1. **Base:** el commit definitivo es `9bdb022` (HEAD de `hu-05`). Antes de empezar, confirma que el HEAD sigue ahí y que el árbol está limpio. Si no lo está, no corras nada y avísame.
2. **Alcance:** todo lo tuyo que corre sin teléfono:
   - `services/api/tests` con `--integracion`;
   - las pruebas del motor (`services/motor/tests`);
   - `services/simuladores/tests`;
   - `flutter test` completo de `apps/movil`.

   `integration_test` y el guion del S23 **no** entran, porque ya corrieron en la sesión del 3-dic (M-40 y M-41). Usa el venv `C:\Willy\Trabajo\MININTER\venv-pruebas`.
3. **Cómo:** la parte contra el sistema va **en segundo plano** (`run_in_background`, sin `timeout` corto, unos 10 min). Si una corrida se corta, la `api` puede quedar con una configuración de prueba: **avísame antes de tocar nada** y no la repitas por tu cuenta.
4. **Compose:** usa el de `-hu05`, que ya está arriba. Tu arnés puede recrear la `api` con sus configuraciones de prueba, como siempre, pero **nadie hace `down`, nadie usa `-v` y nadie borra volúmenes**. Al terminar, la `api` vuelve a `infra/.env`: compruébalo con la salud y 0.2/0.3 y anótalo.
5. **Rojos:** **no se corrige nada durante la corrida.** Cada rojo va al informe con su ID, el error resumido y tu lectura: se apartó el código, la prueba o el contrato no lo decía. Si aparecen los 2 rojos ya conocidos de `test_aislamiento` (Caddy/app) de simuladores, sepáralos como "previos". Sin valores de la clave ni códigos de galería en el informe.
6. **Salida:** una sección "Suite completa M-44" en `informes/TESTER-HU-05.md`, con el conteo por suite (pasaron / fallaron / omitidas), la duración, el commit base y el estado final de la `api`. Un commit `[TESTER]` solo de tus rutas, con pathspec, sin push y sin Co-Authored-By. Aviso: `herdr agent prompt lead "ENTREGA TESTER: M-44 <commit> <totales y n.º de rojos>"`.
