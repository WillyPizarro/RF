# Informe TESTER — HU-05 (y HU-06 en el mismo bloque)

**Contrato:** CONTRATO-HU-05 v1.7 y CONTRATO-HU-06 v1.2 (con CONTRATO-HU-04 v9 para OCR-01). **Encargo:** `docs/contratos/ENCARGO-HU-05.md`, M-4, M-5 y M-7. **Rama:** `hu-05`, worktree `Movil_Buscador-hu05`.

> Informe en construcción. Esta versión cubre la **M-4, puntos 1 a 4** (rostros de prueba y procesado). Las corridas anteriores (§7 JPEG, API, motor y HU-06) están en los mensajes de commit del TESTER y se pasan acá en la entrega del bloque.

## M-4 · Rostros de prueba (2026-11-30)

**Origen y licencia:** todos los rostros sintéticos salen de **SFHQ parte 1**, licencia **CC0**, verificada por el humano en la página de Kaggle el 2026-11-26. No se usó ninguna otra parte de SFHQ. Ninguna imagen está en el repositorio, en un chat ni en un correo. En este informe van **solo nombres de archivo**.

**Cómo se generaron:** `pruebas/datos/preparar_rostros_sfhq.py`, con selección determinista (semilla `20261130`). Cada cara elegida tiene exactamente 1 rostro según YuNet (`face_detection_yunet_2026may.onnx`, score ≥ 0,9) y los ojos abiertos según sus landmarks (EAR ≥ 0,2), salvo la de ojos cerrados. Los archivos se reescriben como JPEG nuevos, sin EXIF. El manifiesto completo, con el set, el archivo, el origen y la licencia, está fuera del repositorio en `PRUEBAS_ROSTROS_DIR\MANIFIESTO-SFHQ.csv`. Los modelos para la PC (YuNet y SFace de `opencv_zoo`) están en `PRUEBAS_ROSTROS_DIR\modelos\`.

| Set | Dónde | Cantidad |
|---|---|---|
| Cámara de prueba (§9.1) | `PRUEBAS_ROSTROS_DIR\dispositivo\` | 9 archivos desde la M-14: se sumó `r2_no_concluyente.jpg` y se reemplazó `r2_sin_coincidencia.jpg` (ver "M-14") |
| Galería de la demo | `SIM_FOTOS_ORIGEN` (`C:\Willy\Trabajo\MININTER\hu08-fotos-origen`, el valor de `infra/.env` de `-hu05`) | 18 personas de SFHQ, `SIM-P-0001__1.jpg` a `SIM-P-0018__1.jpg`. **`SIM-P-0019` y `SIM-P-0020` quedan reservados para las 2 personas reales.** La relación entre esos códigos y las personas la custodia el humano y no se escribe acá |
| Sanidad | `PRUEBAS_ROSTROS_DIR\sanidad\sfhq\` | 70 caras (se piden 60 o más), solo como impostores, "contra sintéticos" |

Los tres sets son **disjuntos**: 95 caras distintas de SFHQ. La única repetición es buscada: `r2_candidato.jpg` es otra toma de la persona de `SIM-P-0001`.

### Cámara de prueba (`dispositivo\`)

Lienzo vertical de 720 × 1280 con fondo gris, como una foto de la app.

| Archivo | Origen | YuNet en la PC (rostros, ancho de la caja) |
|---|---|---|
| `r1_sin_rostro.jpg` | Generada (degradado y ruido) | 0 |
| `r1_dos_rostros.jpg` | `SFHQ_pt1_00056199.jpg` + `SFHQ_pt1_00005932.jpg` | 2 (24 %, 23 %) |
| `r1_inclinado.jpg` | `SFHQ_pt1_00044600.jpg`, rotada 30° | 1 (54 %) |
| `r1_ojos_cerrados.jpg` | `SFHQ_pt1_00004925.jpg` (EAR < 0,12 según sus landmarks de SFHQ) | 1 (45 %) |
| `r1_pequeno.jpg` | `SFHQ_pt1_00083799.jpg`, reducida | 1 (14 %, debajo del 20 %) |
| `r2_candidato.jpg` | `SFHQ_pt1_00055264.jpg` (la de `SIM-P-0001`), recortada y al 85 % de brillo | 1 (51 %) |
| `r2_sin_coincidencia.jpg` | `SFHQ_pt1_00013668.jpg`, fuera de la galería y de sanidad | 1 (45 %) |
| `r3_borrosa.jpg` | `SFHQ_pt1_00053281.jpg`, desenfoque gaussiano de radio 9 | 1 (50 %), nitidez Laplaciana 1 |
| `r2_no_concluyente.jpg` | No se generó: hace falta el motor real para encontrar una cara en la banda | `NO HECHO` (opcional, el guion lo permite) |

**NO VERIFICADO hasta la sesión corta:** YuNet no es ML Kit. Que ML Kit dé el motivo esperado de R1 (sobre todo "Abra los ojos", elegida solo por landmarks, y "Mire de frente" a 30°), que el motor acepte la nitidez de `r2_*` y rechace `r3_borrosa.jpg` (los umbrales de nitidez son variables del motor que no están en el contrato) y que `r2_candidato.jpg` dé banda alta con el motor real.

### Galería de la demo

| Código | Origen |
|---|---|
| `SIM-P-0001__1.jpg` | `SFHQ_pt1_00055264.jpg` |
| `SIM-P-0002__1.jpg` | `SFHQ_pt1_00084865.jpg` |
| `SIM-P-0003__1.jpg` | `SFHQ_pt1_00048399.jpg` |
| `SIM-P-0004__1.jpg` | `SFHQ_pt1_00043434.jpg` |
| `SIM-P-0005__1.jpg` | `SFHQ_pt1_00068198.jpg` |
| `SIM-P-0006__1.jpg` | `SFHQ_pt1_00019048.jpg` |
| `SIM-P-0007__1.jpg` | `SFHQ_pt1_00041056.jpg` |
| `SIM-P-0008__1.jpg` | `SFHQ_pt1_00038543.jpg` |
| `SIM-P-0009__1.jpg` | `SFHQ_pt1_00053633.jpg` |
| `SIM-P-0010__1.jpg` | `SFHQ_pt1_00063537.jpg` |
| `SIM-P-0011__1.jpg` | `SFHQ_pt1_00073344.jpg` |
| `SIM-P-0012__1.jpg` | `SFHQ_pt1_00008641.jpg` |
| `SIM-P-0013__1.jpg` | `SFHQ_pt1_00046595.jpg` |
| `SIM-P-0014__1.jpg` | `SFHQ_pt1_00041103.jpg` |
| `SIM-P-0015__1.jpg` | `SFHQ_pt1_00014524.jpg` |
| `SIM-P-0016__1.jpg` | `SFHQ_pt1_00039230.jpg` |
| `SIM-P-0017__1.jpg` | `SFHQ_pt1_00008279.jpg` |
| `SIM-P-0018__1.jpg` | `SFHQ_pt1_00073417.jpg` |
| `SIM-P-0019`, `SIM-P-0020` | Reservados (personas reales; sin archivo hasta la foto de galería) |

### Sanidad (`sanidad\sfhq\`, 70)

Archivos `SFHQ_pt1_<n>.jpg` con estos `<n>`: 00076688, 00000242, 00066776, 00012892, 00040158, 00011005, 00006949, 00087730, 00008548, 00047708, 00066676, 00059927, 00009627, 00076324, 00026444, 00036528, 00067747, 00043628, 00012929, 00064587, 00023542, 00085085, 00087956, 00079885, 00051735, 00048686, 00013845, 00083869, 00089012, 00033084, 00076130, 00043425, 00043265, 00057900, 00080461, 00079860, 00002412, 00049474, 00050959, 00087469, 00027678, 00021981, 00082518, 00080805, 00020022, 00054759, 00000498, 00068760, 00024925, 00033207, 00007736, 00030682, 00044428, 00058202, 00005889, 00027815, 00017259, 00064558, 00063343, 00063531, 00075089, 00089605, 00072603, 00059320, 00063388, 00083974, 00018271, 00048722, 00030668, 00003238.

### Procesado de las fotos consentidas (M-4 punto 4)

`pruebas/datos/procesar_fotos_consentidas.py`. Lee y escribe solo dentro de `PRUEBAS_ROSTROS_DIR\consentidas\` (M-5), en dos carpetas separadas (por ejemplo `consentidas\crudas\dia1` → `consentidas\procesadas\dia1`). Se niega a correr dentro del repositorio o sobre una carpeta de salida que no esté vacía. Pasos:

1. Rota según el EXIF.
2. Borra el EXIF y los demás metadatos, incluida la ubicación.
3. Reduce la foto a 1280 px de lado mayor (`--lado-app`).
4. Recorta como la app, según `informes/DEV-HU-05.md`: la caja del rostro más un margen del 35 %, 720 px como máximo y JPEG de 1 MB o menos.

Una foto sin exactamente 1 rostro no genera recorte y se informa por nombre. Con `--piloto` imprime las medidas de cada foto: tamaño, caja, recorte, bytes y nitidez.

**Probado en la PC** con una foto sintética que se armó a partir de SFHQ y se borró después. Venía guardada acostada, con `Orientation = 6` y un GPS falso.
- Salió vertical, de 960 × 1280.
- El recorte no tiene EXIF.
- Una foto sin rostro se rechaza.
- Una ruta dentro del repositorio se rechaza.

**Diferencias con la app (NO VERIFICADO, se miden con el piloto):**

1. La caja sale de **YuNet**, no de ML Kit.
2. El informe del DEV dice "margen del 35 %" sin decir sobre qué. El script agrega el 35 % del ancho de la caja a cada lado y el 35 % del alto arriba y abajo (`--margen`).
3. La resolución de la app (720p, `ResolutionPreset.high`) es la supuesta hasta que el DEV la mida en el S23.

Si con el piloto la diferencia no alcanza, se pasa a la opción (a) del plan del ARCH.

## M-5 y M-7 · Explicación de ML Kit a pedido (HU-04 v9, HU-05 v1.7) (2026-11-30)

Pruebas del aviso pasadas al botón ⓘ. Ya no queda ninguna prueba que dependa de la marca de "visto" ni del aviso automático.

| Caso del contrato (HU-04 v9 §3, "Qué se prueba dónde"; HU-05 v1.7 §6 y R5) | Prueba | Estado |
|---|---|---|
| Ninguna tarjeta ni texto fijo al abrir OCR-01; "Capturar" activo y funciona sin abrirla | `hu04_ocr_test.dart` §3 (v9), "al abrir OCR-01…" | VERDE |
| ⓘ con la etiqueta "Datos que usa ML Kit", a la izquierda de "Capturar" y en la misma fila | "botón ⓘ con la etiqueta…" | VERDE |
| El botón abre la tarjeta (título, texto de la v8 y "Entendido"); "Capturar" no responde; "Ingresar manualmente" activo | "el botón abre la tarjeta…" | VERDE |
| Tocar fuera no la cierra | "tocar fuera de la tarjeta…" | VERDE |
| "Entendido" y "atrás" la cierran y la app sigue en OCR-01 con el visor y "Capturar" activos | "\"Entendido\" cierra…", "\"atrás\" cierra…" | VERDE |
| Se abre cada vez y nunca sola: varias veces, al volver a OCR-01, en otra sesión y tras el cierre por inactividad | "se abre cada vez…", "tras el cierre por inactividad…" | VERDE |
| Nada en el almacén ni en la API (ni en la bitácora) | "sin marca ni registro…" | VERDE |
| Ni botón ni tarjeta en OCR-04 | "sin permiso: OCR-04…" | VERDE |
| Pista al dejar presionado el ⓘ (precisión 6 del UX, se queda por la M-6) | "pista al dejar presionado…" (OCR-01) | VERDE |
| R5 en ROS-02 (v1.7): igual que OCR-01, en la pantalla real | `integration_test/hu05_rostro_test.dart` R5 | Lo corre el DEV en el S23. `flutter analyze` limpio |
| ROS-09 sin botón ni tarjeta | `integration_test/hu05_r6_sin_permiso_test.dart` R6 | Lo corre el DEV en el S23 |
| Foco con TalkBack (precisión 5), pista en ROS-02 y símbolos ✕ ← ◉ 📷 | Guion, H6.1 a H6.3 | En la sesión con el humano |

**Corrida (solo lo que toqué), sobre `cb96984` con el botón del DEV (`ade821d`):** `flutter test test/hu04_ocr_test.dart` dio **44/44**, con 11 pruebas nuevas en §3 (v9). `flutter analyze` sobre los archivos de prueba tocados: sin problemas.

## M-4 punto 7 · R7, R7b y R8 ampliado (HU-06 v1.2 §9) y H5 (2026-11-30)

| Caso | Prueba | Estado |
|---|---|---|
| R7: candidato de `agente1`; `revisor1` ve la tarjeta, REV-02 con las dos imágenes y sin score, REV-03 sin enviar nada, "Descartar" con motivo (REV-04) y la tarjeta desaparece; `agente1` ve "Revisada" y VER-02 descartada, sin el motivo ni el nombre del revisor | `integration_test/hu06_r7_test.dart` | Lo corre el DEV en el S23. `flutter analyze` limpio |
| R8 ampliado (almacén) | `hu06_r7_test.dart`, segunda prueba | Ídem |
| R8 ampliado (disco: ninguna imagen de REV-02 en `cache/` ni en el disco de la app) | Guion, fila R8 (`run-as find` con `.jpg`, `.jpeg` y `.png`) | Ídem |
| R7b: vencida (VER-01 "No concluyente — verifique por otros medios"; `revisor1` no la ve) | `integration_test/hu06_r7b_vencida_test.dart`, con `ESPERA_VENCIDA_S` y la `api` recreada con `CAPTURA_RETENCION_S` corto (lo hace el DEV y avisa al TESTER) | Ídem |
| H5: confirmar en vivo y VER-02 | Guion H5 | En la sesión con el humano |

El "V-xxxx" del candidato sale del `consulta_id` del evento `CONSULTA_ROSTRO` de la bitácora, leído como `supervisor1`, sin otro login de `agente1`.

## M-8 · Recorte ajustado a la sección "Recorte de la app" del DEV (`3b0a987`) (2026-11-30)

`procesar_fotos_consentidas.py` sigue ahora la descripción del DEV, sin interpretaciones propias:
- foto derecha de 720 × 1280 (lado mayor 1280; si la proporción no es 16:9, avisa);
- rechazo por rostro pequeño si la caja mide menos de 0,2 × el ancho;
- margen de 0,35 × max(ancho, alto) en los 4 lados;
- bordes cortados con `floor`/`ceil`, sin relleno;
- lado mayor de 720 como máximo, reducido por promedio y nunca agrandado;
- JPEG con calidad 90 que baja de 10 en 10 hasta 50; si no entra en 1 MB, error y no se escribe.

La salida nunca lleva EXIF. Probado con fotos sintéticas (16:9 con EXIF de rotación y GPS, 4:3, cara en el borde, cara chica) en el scratchpad, borradas después.

**NO VERIFICADO (lo mide el piloto):**
- La caja sale de **YuNet** y no de ML Kit.
- No se reproducen los rechazos de ML Kit por giro, inclinación ni ojos cerrados.
- Del lado de la app no se sabe si el JPEG final lleva EXIF (lo dice el DEV).

## M-14 · Fotos de R2 con el motor real (2026-11-30)

Los scores salen de `POST http://motor:8002/comparar`, llamado por la red interna desde el contenedor `api` del compose de `-hu05` (que ya estaba arriba; no guarda nada).
- **Recorte:** el de `procesar_fotos_consentidas.py`, alineado al de la app, con la caja de **YuNet** en lugar de ML Kit (NO VERIFICADO).
- **Motor:** galería `g-4b11b1f52ea7e2b7` (las 18 de SFHQ), umbrales `demo-nocal-2026-11-26` (0,28 y 0,363, NO CALIBRADOS) y `opencv-5.1.0.95+yunet-2026may+sface-2021dec`.

**Los scores son datos, no tasas.**

| Archivo | Origen | Score con el motor real | Banda |
|---|---|---|---|
| `r2_candidato.jpg` | `SFHQ_pt1_00055264.jpg` (`SIM-P-0001`) | 0,9655 | candidato |
| `r2_no_concluyente.jpg` | `SFHQ_pt1_00013668.jpg`, la anterior `r2_sin_coincidencia.jpg`, renombrada (M-14) | 0,2939 | no concluyente. Margen chico: 0,014 sobre 0,28; con la caja de ML Kit podría caer en la banda de abajo |
| `r2_sin_coincidencia.jpg` | `SFHQ_pt1_00067945.jpg`, nueva, fuera de la galería, de sanidad y de `dispositivo\` | 0,1921 (0,1847 antes de guardarla como JPEG) | sin coincidencia, unos 0,09 debajo de 0,28 |

**Dato para la sanidad (plan del ARCH, sección 3; no es una tasa):**
- **Cómo se buscó la foto nueva:** se compararon **60 caras de SFHQ** que no están en la galería ni en ningún set, cada una con su recorte en un lienzo de 720 × 1280, contra la galería de 18 caras de SFHQ.
- **Resultados:** mínimo 0,1847, mediana 0,3513, máximo 0,5306.
  - 13 por debajo de 0,28.
  - 20 en la banda.
  - **27 en 0,363 o más**: con estos umbrales darían un **candidato falso**.
- Junto con el impostor que cayó en la banda (`SFHQ_pt1_00013668.jpg`, 0,2939), esto va al ARCH. Contra caras sintéticas de SFHQ, el umbral alto de referencia deja pasar muchos impostores. **El umbral no se toca: lo fijó el humano.** Las 60 no son el set de sanidad (`sanidad\sfhq\`), que se corre aparte con su script.


## M-15 · Pruebas de PC del ARCH sobre los impostores de SFHQ (2026-11-30)

> **Umbrales de demo NO CALIBRADOS: el alto es la referencia de OpenCV y el bajo es arbitrario. Sanidad con 2 personas: no es una tasa de error ni vale fuera de esta demo.** Estas tres pruebas son con caras sintéticas de SFHQ y se reportan "contra sintéticos": son **datos**, no una tasa (ni FMR ni porcentaje del sistema). Nadie tocó los umbrales.

**Cómo se midió.** `pruebas/datos/impostores_sfhq.py` (las matrices en CSV y los resúmenes quedan fuera del repositorio, en `pruebas-rostros\impostores\`).

- **Recorte de cada consulta:** el de `procesar_fotos_consentidas.py` (alineado al de la app; caja de YuNet, NO VERIFICADO frente a ML Kit), con la cara a 600 px sobre un lienzo de 720 × 1280, como las fotos de `dispositivo\`.
- **Motor real:** cada consulta va a `POST http://motor:8002/comparar` por la red interna, desde el contenedor `api`. Galería `g-4b11b1f52ea7e2b7` (las 18 de SFHQ), umbral `demo-nocal-2026-11-26`. **Las bandas y el máximo por búsqueda salen del motor real.**
- **Comparaciones sueltas (matriz y pares):** el motor solo devuelve el máximo, así que se calculan en la PC con la cadena de `contratos/motor/motor.yaml`: YuNet, `alignCrop`, SFace y coseno `FR_COSINE`, con OpenCV 5.1.0.95 y los dos modelos con el mismo SHA-256 que el motor.
- **Validación local contra motor:** el máximo local de cada fila difiere del `score_max` del motor en **0,0055 de mediana y 0,025 como máximo** (60 y 70 consultas). En 4 de las 130 búsquedas cambia el orden de los candidatos cercanos. **La matriz local es una aproximación con esa desviación**, no el número del motor.

### Prueba 1: matriz 60 × 18 (las 60 caras de búsqueda de la M-14, `busqueda-60.txt`)

| Qué | Mín | p5 | Mediana | p95 | Máx | < 0,28 | En la banda | ≥ 0,363 |
|---|---|---|---|---|---|---|---|---|
| Comparaciones sueltas (1 080) | −0,2093 | −0,0032 | 0,1524 | 0,3481 | 0,5324 | 936 | 103 | **41** |
| Máximo por búsqueda (60, local) | 0,1890 | 0,2230 | 0,3457 | 0,5119 | 0,5324 | 12 | 22 | 26 |

Bandas del **motor real** en las 60 búsquedas: 26 candidato, 23 no concluyente, 11 sin coincidencia. En la M-14 se contaron 27 con 0,363 o más; la diferencia es una búsqueda pegada al umbral.

**Caras de la galería que "atraen"** (consultas con 0,363 o más contra esa cara; búsquedas que gana con 0,363 o más):
- `SIM-P-0008`: 11 consultas; gana 6.
- `SIM-P-0013`: 7 consultas; gana 5.
- `SIM-P-0018`: 4 consultas; gana 2.
- `SIM-P-0006` y `SIM-P-0014`: ganan 3 cada una.
- Otras 8 caras ganan 1 cada una; 5 no ganan ninguna.

Las 3 que más ganan suman 13 de las 26 búsquedas con candidato. **Concentrado en parte, pero repartido entre 13 de las 18 caras.**

### Prueba 2: los 153 pares de la galería de 18 entre sí (local)

| Mín | p5 | Mediana | p95 | Máx | < 0,28 | En la banda | ≥ 0,363 |
|---|---|---|---|---|---|---|---|
| −0,0765 | 0,0173 | 0,1531 | 0,3461 | 0,4710 | 135 | 11 | **7** |

Los 7 pares con 0,363 o más son `SIM-P-0008 ~ 0018` (0,4710), `0005 ~ 0013` (0,4261), `0003 ~ 0014` (0,4229), `0008 ~ 0013` (0,4061), `0014 ~ 0018` (0,3948), `0006 ~ 0015` (0,3769) y `0013 ~ 0015` (0,3720). Las caras que más atraen en la prueba 1 (`0008`, `0013`, `0018`) son también las de los pares más altos.

### Prueba 3: el set de sanidad de 70 (`sanidad\sfhq\`) contra la galería

| Qué | Mín | p5 | Mediana | p95 | Máx | < 0,28 | En la banda | ≥ 0,363 |
|---|---|---|---|---|---|---|---|---|
| Comparaciones sueltas (1 260) | −0,1055 | −0,0010 | 0,1491 | 0,3460 | 0,5085 | 1 114 | 95 | **51** |
| Máximo por búsqueda (70, local) | 0,1793 | 0,2270 | 0,3499 | 0,4794 | 0,5085 | 12 | 26 | 32 |

Bandas del **motor real** en las 70 búsquedas: **30 candidato**, 28 no concluyente, 12 sin coincidencia.

**Caras que atraen** (consultas con 0,363 o más; búsquedas que gana):
- `SIM-P-0008`: 8 consultas; gana 3.
- `SIM-P-0001`: 7 consultas; gana 6.
- `SIM-P-0018`: 7 consultas; gana 6.
- `SIM-P-0006`: 5 consultas; gana 3.
- El resto, 4 consultas o menos cada una.

Las 3 que más ganan suman 15 de las 32 búsquedas con 0,363 o más (máximo local); 15 de las 18 caras ganan alguna.

**Lectura de datos, sin conclusión de umbral (la saca el ARCH):**
- Las comparaciones sueltas con 0,363 o más son pocas frente al total (41 de 1 080 y 51 de 1 260), pero el máximo de 18 las vuelve frecuentes por búsqueda (causa 1 del ARCH).
- Hay pares **dentro** de la galería de SFHQ con 0,363 o más (7 de 153), algo que no debería pasar entre personas distintas si el umbral separara bien estas caras (causa 2).
- Ninguna cara de la galería, ni dos ni tres, explica la mayoría de los candidatos falsos por sí sola.

## M-4 punto 5 y M-18 · Sanidad con las 2 personas: script preparado, SIN CORRER (2026-11-30)

`pruebas/datos/sanidad_personas.py`. Corre **solo con el aviso del LEAD**, con las fotos de los dos días ya procesadas por `procesar_fotos_consentidas.py`. Recibe las carpetas por persona y día (`--fotos A dia1 <carpeta>`) y el código de galería de cada persona (`--codigo A=SIM-P-00NN`). Ese código se pasa al correrlo y nunca se escribe en el repositorio; en el CSV de salida, las columnas reales van como "A" y "B".

Reporta, con el encabezado de "NO CALIBRADOS", lo de la §6 del plan del ARCH más la M-18:
1. Genuinos por persona y día, y juntos.
2. A contra B.
3. Las 70 SFHQ de sanidad contra la foto de galería de cada persona.
4. **Cada foto de A y de B contra cada una de las 18 SFHQ de la galería, comparación por comparación**, junto al dato SFHQ contra SFHQ de la M-15, sin conclusión.
5. Búsquedas 1:N: con el motor real, galería completa; en la PC, sin A y sin B.

El motor real da la banda y el máximo de cada búsqueda. Las comparaciones sueltas y las galerías sin una persona salen de la PC, con la cadena validada de la M-15, y la desviación contra el motor se informa en cada corrida.

Se probó con un ensayo **sin personas reales**: dos caras SFHQ de la galería hicieron de A y B. Salieron las cinco secciones y la validación contra el motor (mediana 0,0054, máximo 0,0083). Esos números no son la sanidad y no se informan.

### M-31 B3 y su adenda (2026-12-01): tasas por persona y día, SIN CORRER

La adenda de la M-31 (definiciones del ARCH, `2918cc4`) reemplaza el "sin FMR ni FNMR" de la M-4 punto 5 y las definiciones B3 de la M-31. `sanidad_personas.py` suma la **sección 6** y el **encabezado literal** del ARCH (también como primera línea de la salida). Las filas van **por persona, por día y en total** (por persona y de las dos juntas), cada una por separado y sin sumarse entre ellas:
- **Pérdida del procesamiento K1:** las tomadas que no salen del procesado de la PC (necesita `--tomadas P dia <carpeta de entrada>`).
- **Falla de captura:** rechazos del motor por calidad (`422 CAPTURA_NO_COMPARABLE`) **sobre las fotos que llegaron al motor**, es decir, las tomadas menos las perdidas K1 (adenda 2, `a20f5dd`). Las perdidas K1 van solo en su fila, como k/tomadas. Cualquier otro error del motor no entra en ninguna tasa y se lista aparte (regla 7).
- **Falso rechazo (< 0,363) y falso negativo (< 0,28):** contra la propia foto de galería (PC) y en la búsqueda 1:N (motor real: la persona no está entre los candidatos / banda `sin_coincidencia`).
- **Falsa aceptación:**
  - por par entre las personas reales;
  - por par contra SFHQ (sus fotos contra las 18 de la galería, y las 70 de fuera contra su galería), con la leyenda "los sintéticos sesgan al alza";
  - por búsqueda 1:N con la galería completa (motor real) y sin la persona (PC; alguno de los 3 primeros ≥ 0,363).
- **No concluyente de persona ausente:** galería sin la persona (PC), con el máximo en [0,28; 0,363).
- **Regla de 3:** solo con k = 0, marcada "nominal: comparaciones no independientes". Con k > 0 va solo k/n.

**Adenda 2 de la M-31 (`a20f5dd`):**
- Corrige el denominador de la falla de captura: son las fotos que llegaron al motor, no las tomadas.
- Confirma que "sin A y sin B" es la galería **sin la persona que se busca**.

Se ensayó **sin el motor real y sin personas reales**: un motor falso con la cadena local y caras SFHQ de `dispositivo\` hicieron de A y B, en dos días. Esos números no se informan.

## Piloto de las fotos de las 2 personas (M-21, 2026-11-30)

> **Corrección 2026-11-30 (M-27):** las fotos de esta sección se tomaron con un **Samsung Galaxy S26 Ultra**, no con el S23. El campo `Model` del EXIF de los originales que quedan lo confirma. El S23 es el teléfono de desarrollo, donde el DEV midió la resolución (1280 × 720) y el recorte de la app. El procesado imita la app del S23 sobre fotos del S26 Ultra (4000 × 2252); la app en el S26 Ultra queda **NO VERIFICADA**. Los números de esta sección no cambian.

**No cuenta para la sanidad.** Solo códigos P1 y P2; ninguna foto ni recorte salió de `consentidas\`. Recortes en `consentidas\piloto-procesadas\`, fuera del repositorio.

**Entrada:** 6 JPEG (`P1_1` a `P1_3`, `P2_1` a `P2_3`), de 4000 × 3000 (**4:3**), con orientación EXIF 6 y sin GPS, de 1,59 a 1,93 MB.

**Procesado** (`procesar_fotos_consentidas.py`, con la regla de la app de `3b0a987`): **6 pasan, 0 rechazos.**

| Foto | Ancho del rostro / ancho de la foto | Caja YuNet (ancho × alto) | Recorte de la foto | Salida | Bytes | EXIF |
|---|---|---|---|---|---|---|
| P1_1 | 47 % | 447 × 620 | (43, 55) a (925, 1110) | 602 × 720 | 91 063 | no |
| P1_2 | 48 % | 461 × 664 | (19, 19) a (945, 1148) | 591 × 720 | 87 937 | no |
| P1_3 | 49 % | 471 × 663 | (12, 69) a (948, 1197) | 597 × 720 | 93 594 | no |
| P2_1 | 53 % | 505 × 687 | (**0**, 68) a (958, 1237) | 590 × 720 | 80 154 | no |
| P2_2 | 52 % | 501 × 719 | (**0**, **0**) a (**960**, 1220) | 567 × 720 | 74 247 | no |
| P2_3 | 50 % | 483 × 661 | (**0**, 75) a (929, 1200) | 595 × 720 | 79 982 | no |

(Foto derecha llevada a 960 × 1280: lado mayor 1280, como la app, pero con la proporción 4:3 de la toma.)

**Hallazgos:**
1. **Proporción de la toma:** 4:3. La app saca **16:9** (1280 × 720, derecha 720 × 1280). El script avisa en las 6 fotos.
2. **Rostro demasiado grande:** de **47 a 53 %** del ancho; el instructivo pide de 1/4 a 1/3 (25 a 33 %). Con el margen de la app (0,35 × lado mayor de la caja), el recorte **llega al borde** en las 3 de P2: en P2_2 ocupa casi toda la foto. Queda cortado y no centrado, como haría la app, pero el encuadre no es el de una captura real.
3. **Caja de YuNet:** alta (alto / ancho de 1,37 a 1,44), porque incluye frente y mentón. Que la de ML Kit tenga otra forma sigue **NO VERIFICADO**. El piloto no puede medir la diferencia con la app sin un recorte de la app; eso sería la opción (a) del plan.
4. **Nitidez** (varianza del Laplaciano en el recorte): P1 de 827 a 933, P2 de 496 a 539. Ninguna se rechaza. P2 sale con la mitad de nitidez, a revisar con la luz o el foco.

**Scores del piloto**, en la PC con la cadena del motor validada en la M-15 (desviación de hasta 0,025). No es la sanidad: es solo para ver que el recorte sirve.

| Pares | Scores |
|---|---|
| P1 con P1 (3) | 0,9458 · 0,9538 · 0,9738 |
| P2 con P2 (3) | 0,9544 · 0,9598 · 0,9678 |
| P1 con P2 (9) | de 0,0681 a 0,1086 |

**Recomendación para los días 1 y 2 (la decide el humano vía PM):**
- **Cámara del S23 en 16:9 (9:16 en vertical)**, igual que la app, en lugar de 4:3. *(Corrección 2026-11-30, M-27: la cámara de las fotos es la del **S26 Ultra**, no la del S23.)*
- **Más distancia**: que el rostro quede entre 1/4 y 1/3 del ancho, más o menos el doble de distancia que en el piloto. Así el margen de la app no choca con el borde.
- La luz sirve. Para P2, mirar el foco o sumar luz de frente.
- Con esos dos ajustes, repetir un piloto corto (2 o 3 fotos) antes del día 1, si el humano puede.

## Mini piloto (adenda M-22, 2026-11-30)

> **Corrección 2026-11-30 (M-27):** las fotos de esta sección se tomaron con un **Samsung Galaxy S26 Ultra**, no con el S23. El campo `Model` del EXIF de los originales que quedan lo confirma. El S23 es el teléfono de desarrollo, donde el DEV midió la resolución (1280 × 720) y el recorte de la app. El procesado imita la app del S23 sobre fotos del S26 Ultra (4000 × 2252); la app en el S26 Ultra queda **NO VERIFICADA**. Los números de esta sección no cambian.

**No cuenta para la sanidad.** Solo códigos P1 y P2. Las 12 fotos (`P1_4` a `P1_9`, `P2_4` a `P2_9`) se **copiaron** a `consentidas\minipiloto-entrada\` para no mezclarlas con las del primer piloto, y los recortes quedaron en `consentidas\minipiloto-procesadas\`. Nada salió de `consentidas\`. `P2_9` llegó como `P_9.jpg`; el humano confirmó que era P2 y lo renombró, y se sumó a la misma medición.

**Entrada:** 4000 × 2252, es decir **9:16**, la proporción de la app; con orientación EXIF 6, sin GPS, de 1,66 a 2,15 MB (P2_9 incluida).

**Procesado:** **12 pasan, 0 rechazos.** Las salidas no tienen EXIF y van de 40 a 81 KB. La foto derecha queda de 721 × 1280: el píxel de más es redondeo de 2252 y no importa.

| Foto | Ancho del rostro / ancho de la foto | Recorte de la foto | ¿Toca el borde? | Salida | Nitidez |
|---|---|---|---|---|---|
| P1_4 | 48 % | (0, 256) a (667, 1048) | **sí** | 606 × 720 | 235 |
| P1_5 | 47 % | (3, 250) a (670, 1051) | casi | 600 × 720 | 276 |
| P1_6 | 47 % | (11, 257) a (673, 1034) | casi | 613 × 720 | 294 |
| P1_7 | **28 %** | (165, 350) a (572, 837) | no | 407 × 487 | 399 |
| P1_8 | **30 %** | (141, 307) a (567, 819) | no | 426 × 512 | 415 |
| P1_9 | **31 %** | (142, 276) a (584, 806) | no | 442 × 530 | 395 |
| P2_4 | 39 % | (71, 146) a (614, 782) | no | 543 × 636 | 214 |
| P2_5 | 42 % | (53, 122) a (649, 826) | no | 596 × 704 | 262 |
| P2_6 | 53 % | (0, 124) a (721, 990) | **sí** | 599 × 720 | 300 |
| P2_7 | 59 % | (0, 38) a (721, 1020) | **sí** | 529 × 720 | 308 |
| P2_8 | 58 % | (0, 45) a (721, 998) | **sí** | 545 × 720 | 299 |
| P2_9 | 43 % | (40, 114) a (641, 819) | no | 601 × 705 | 263 |

**Hallazgos:**
1. **Proporción: resuelta (9:16).**
2. **Distancia: resuelta solo en P1_7 a P1_9** (28 a 31 %, dentro de 1/4 a 1/3, sin tocar el borde).
   - P1_4 a P1_6 siguen cerca (47 a 48 %).
   - **Todas las de P2** siguen cerca (39 a 59 %, P2_9 incluida con 43 %), y en tres el recorte toca el borde.
3. **Nitidez:** a distancia parecida, P2 ya no queda en la mitad que P1. P2_6 a P2_8 (53 a 59 %) dan 299 a 308, y P1_4 a P1_6 (47 a 48 %) dan 235 a 294. La recomendación de foco y luz para P2 funcionó.
   - Ojo: la nitidez de esta tabla no se compara con la del primer piloto, porque cambian el tamaño del recorte y la escala.
4. La caja de YuNet frente a la de ML Kit sigue **NO VERIFICADA**.

**Scores del mini piloto**, en la PC con la cadena validada en la M-15. Son datos del piloto, no de la sanidad.

| Pares | Cantidad | Mín | Máx |
|---|---|---|---|
| P1 con P1 | 15 | 0,9060 | 0,9808 |
| P2 con P2 | 15 | 0,8894 | 0,9722 |
| P1 con P2 | 36 | −0,0244 | 0,0981 |

## Día 1 · Fotos de control (M-24, 2026-11-30; el día 1 se adelantó al domingo 30-nov)

> **Corrección 2026-11-30 (M-27):** las fotos de esta sección se tomaron con un **Samsung Galaxy S26 Ultra**, no con el S23. El campo `Model` del EXIF de los originales que quedan lo confirma. El S23 es el teléfono de desarrollo, donde el DEV midió la resolución (1280 × 720) y el recorte de la app. El procesado imita la app del S23 sobre fotos del S26 Ultra (4000 × 2252); la app en el S26 Ultra queda **NO VERIFICADA**. Los números de esta sección no cambian.

**No cuentan para la sanidad.** Copias en `consentidas\control-dia1-entrada\` (P1_C1, P2_C1, P1_C2, P2_C2) y recortes en `control-dia1-procesadas\` (C1) y `control-dia1-procesadas-c2\`. Esta segunda carpeta tiene además **duplicados de los recortes de C1**, porque el script procesa toda la carpeta de entrada. No se borra nada hasta que haya una orden de borrado.

Todas las fotos: 9:16 (4000 × 2252), sin GPS, con el recorte sin tocar el borde.

| Foto | Rostro / ancho | Nitidez | Resultado |
|---|---|---|---|
| P1_C1 | 24,7 % | 565 | acercarse (apenas debajo de 1/4) |
| P2_C1 | 25,1 % | 187 | OK en el límite; nitidez un tercio de la de P1 |
| P1_C2 | 23,4 % | 460 | acercarse (quedó más lejos que en C1) |
| P2_C2 | 26,9 % | 207 | OK; nitidez menos de la mitad de la de P1 |

**Decisión del humano (vía LEAD):** el día 1 empieza sin un tercer control. P1 da un paso real hacia la cámara y P2 usa foco y luz. Las fotos fuera de 1/4 a 1/3 se procesan y se marcan.

## Día 1 · Fotos de las 2 personas (M-24 y M-25, domingo 30-nov)

> **Corrección 2026-11-30 (M-27):** las fotos de esta sección se tomaron con un **Samsung Galaxy S26 Ultra**, no con el S23. El campo `Model` del EXIF de los originales que quedan lo confirma. El S23 es el teléfono de desarrollo, donde el DEV midió la resolución (1280 × 720) y el recorte de la app. El procesado imita la app del S23 sobre fotos del S26 Ultra (4000 × 2252); la app en el S26 Ultra queda **NO VERIFICADA**. Los números de esta sección no cambian.

Solo códigos P1 y P2, y números. Las fotos se renombraron por orden de hora (PM): D1_P1_01 a D1_P1_13 (13, con D1_P1_13 como EXTRA) y D1_P2_01 a D1_P2_11 (11). **El número no dice nada de las condiciones de la toma** (luz, giro, lentes) y aquí no se infiere. Copias en `consentidas\dia1-entrada\` (24) y recortes en `consentidas\dia1-procesadas\` (22). No se borró nada.

**Entrada:** las 24 en 9:16 (4000 × 2252), con orientación EXIF 6 y sin GPS.

**Procesado:**
- **22 pasan y 2 se rechazan** por la regla de rostro pequeño de la app (la caja mide menos de 0,2 del ancho): **D1_P1_10** (17 %) y **D1_P2_11** (19,9 %). La app también las rechazaría ("Acérquese más"), así que no tienen recorte y **no entran en la sanidad**.
- Ninguna toca el borde. Las salidas no tienen EXIF.

| Grupo | Pasan | Dentro de 1/4 a 1/3 | Marcadas "acercarse" (no se descartan) | Rechazadas | Rostro / ancho | Nitidez |
|---|---|---|---|---|---|---|
| P1 | 12 de 13 | 6: `_01`, `_02`, `_03`, `_11`, `_12`, `_13` | 6: `_04` a `_09` (20 a 23 %) | `_10` | 20 a 27 % | 354 a 958 |
| P2 | 10 de 11 | 5: `_01`, `_02`, `_03`, `_06`, `_08` | 5: `_04`, `_05`, `_07`, `_09`, `_10` (20 a 24 %) | `_11` | 20 a 30 % | 182 a 348 |

Ninguna foto quedó demasiado cerca: todas las marcadas lo están por la distancia, más lejos de 1/4. La nitidez de P2 sigue más baja que la de P1, como en los controles.

**Chequeo de identidad** (M-25 punto 3; scores de la PC con la cadena validada en la M-15).
- **Qué se comparó:** cada foto contra las demás de su grupo, contra los recortes del mini piloto de su persona (P1_7 a P1_9 y P2_4 a P2_9) y contra el otro grupo.
- **Las 2 rechazadas también entran**, con el rostro sacado de la foto completa, solo para este chequeo.

| | P1 (13) | P2 (11) |
|---|---|---|
| Mínimo contra su grupo | 0,667 | 0,642 |
| Mínimo contra su mini piloto | 0,664 | 0,551 |
| Máximo contra el otro grupo | 0,182 | 0,174 |
| Máximo contra el mini piloto de la otra persona | 0,092 | 0,158 |

**Ninguna foto queda baja con su grupo ni alta con el otro.** Las más bajas con lo suyo son D1_P2_10 (0,551 contra el mini piloto de P2, mediana 0,677 con su grupo), D1_P1_05 y D1_P1_06 (de 0,66 a 0,68), y aun así están muy por encima del máximo cruzado (0,182). **No se reasignó nada.**

## Día 2 · Fotos de las 2 personas (M-32, lunes 1-dic a la noche)

Solo códigos P1 y P2, y números. Son del S26 Ultra con la cámara nativa, renombradas por el PM en orden de hora: `D2_P1_01` a `D2_P1_16` (16, de 22:53:31 a 22:54:07) y `D2_P2_01` a `D2_P2_20` (20, de 22:55:06 a 22:57:38).

**Condiciones (las da el encargo; aquí no se infieren):**
- interior, de noche, con luz artificial;
- **mismo día que la galería** (`P1_GAL` y `P2_GAL`, de 21:39 a 21:40): posible sesgo optimista; cómo se reporta lo decide el ARCH;
- P1 con el pelo suelto;
- **P2 con lentes en `_11` a `_16`** (6 de 20) y sin lentes en las otras 14;
- **sin foto de control**: la distancia se midió en todas.

Copias en `consentidas\dia2-entrada\` (36) y recortes en `consentidas\dia2-procesadas\` (36). No se borró nada.

**Entrada (leída del EXIF):** las 36 tienen `Model` Galaxy S26 Ultra, miden 4000 × 2252 (9:16), vienen con orientación EXIF 6 y ninguna tiene GPS. Las salidas no llevan EXIF y quedan de 721 × 1280, como la galería.

**Procesado:** **pasan las 36 y no se rechaza ninguna.** Ninguna toca el borde ni queda más cerca de 1/3.

| Grupo | Pasan | Dentro de 1/4 a 1/3 | Marcadas "acercarse" (no se descartan) | Rostro / ancho | Nitidez |
|---|---|---|---|---|---|
| P1 | 16 de 16 | 12 | 4: `_11`, `_13`, `_15`, `_16` (22 a 24 %) | 22 a 32 % | 323 a 535 |
| P2 sin lentes | 14 de 14 | 11 | 3: `_02`, `_09`, `_17` (22 a 25 %) | 22 a 31 % | 265 a 344 |
| P2 con lentes | 6 de 6 | 4 | 2: `_15`, `_16` (22 a 25 %) | 22 a 30 % | 361 a 498 |

La distancia pedida (28 a 30 %) se cumplió en la mayoría. Las 9 marcadas quedan entre el 22 y el 25 %, por encima del mínimo de la app (20 %).

**Chequeo de identidad** (M-32 punto 2; solo scores de la PC, con la cadena validada en la M-15). Cada foto se comparó contra las válidas del día 1 de su persona, contra su foto de galería (el recorte de `galeria-procesadas\`), contra el resto del día 2 de su persona y contra la otra persona (día 1, galería y día 2). **No se reasignó nada.**

| | P1 (16) | P2 sin lentes (14) | P2 con lentes (6) |
|---|---|---|---|
| Contra el día 1 de su persona (mín / mediana) | 0,635 / 0,798 | 0,636 / 0,817 | 0,589 / 0,767 |
| Contra su foto de galería (mín / mediana / máx) | 0,781 / 0,828 / 0,845 | 0,753 / 0,781 / 0,811 | 0,696 / 0,745 / 0,755 |
| Contra el resto de su día 2 (mín) | 0,842 | 0,761 | 0,761 |
| Contra la otra persona (máx; ≥ 0,363) | 0,184; 0 | 0,150; 0 | 0,162; 0 |

- Las más bajas contra su galería son `D2_P1_06` (0,781), `D2_P2_04` (0,753) y `D2_P2_13`, con lentes (0,696). Las tres quedan lejos del máximo cruzado (0,184).
- Con lentes, P2 da scores algo más bajos contra su galería que sin lentes. Es solo un dato, sin conclusión: la muestra es de 6 fotos.

**Para la sanidad (no se corrió; espera el aviso del LEAD y la respuesta del ARCH sobre "mismo día" y lentes):**
- Se agrega `--fotos A dia2 Consentidas/dia2-procesadas --tomadas A dia2 Consentidas/dia2-entrada`, y lo mismo para B, con los prefijos `_P1_` y `_P2_`. En el día 2, K1 da 0/16 y 0/20.
- Hoy el script no separa los subgrupos (P2 con y sin lentes). Si el ARCH pide k/n propio para P2 con lentes, eso se agrega antes de correr.

## Sanidad con las 2 personas (M-4 p.5, M-18, M-31 B3 con sus adendas y M-32 con su adenda), corrida el 2026-12-02 de 04:06:35 a 04:07:05 UTC

**Tasas observadas en una muestra de 2 personas. No son FMR ni FNMR calibrados. Los umbrales de la demo NO ESTÁN CALIBRADOS. El alto (0,363) es la referencia de OpenCV y el bajo (0,28) es arbitrario. Fotos del S26 Ultra con la cámara nativa, procesadas en la PC (K1): no miden la app ni otros teléfonos, y no valen fuera de esta demo.**

**Cómo se corrió** (`sanidad_personas.py` al día con la adenda de la M-32; autorización del LEAD tras el chequeo de identidad del día 2 sin anomalías):
- Días 1 y 2 de P1 y de P2, con `--tomadas` de `dia1-entrada\` y `dia2-entrada\`. Los códigos de galería se pasaron por argumento (los fija la M-30).
- `--marca dia2`: "mismo día que la galería (unos 75 min después): posible sesgo optimista; noche, luz artificial; P1 con el pelo suelto".
- `--subgrupo P2 dia2` con lentes (`D2_P2_11` a `_16`) y sin lentes (las otras 14).
- Galería de 20 (`g-99503df178596f0b`) y umbral `demo-nocal-2026-11-26`.
- **Validación de la PC contra el motor:** diferencia de 0,0000 en las 58 búsquedas.

La salida completa (`sanidad-salida.txt`) y el CSV por comparación están en `consentidas\sanidad-2026-12-01\`, fuera del repositorio. En el CSV, las columnas de las personas reales van como P1 y P2.

**`P2_GAL` no tiene lentes:** lo confirmó el humano (M-32 adenda 3, `87a41b2`). Ver la sección de lentes más abajo.

### Genuinos (cada foto contra su propia foto de galería; PC)

| | n | mín | mediana | máx | < 0,28 | en la banda | ≥ 0,363 |
|---|---|---|---|---|---|---|---|
| P1 día 1 | 12 | 0,6432 | 0,7247 | 0,8291 | 0 | 0 | 12 |
| P1 día 2 *(mismo día que la galería)* | 16 | 0,7811 | 0,8283 | 0,8454 | 0 | 0 | 16 |
| P2 día 1 | 10 | 0,5803 | 0,7207 | 0,7515 | 0 | 0 | 10 |
| P2 día 2, sin lentes *(mismo día)* | 14 | 0,7527 | — | 0,8107 | 0 | 0 | 14 |
| P2 día 2, con lentes *(mismo día)* | 6 | 0,6959 | — | 0,7553 | 0 | 0 | 6 |

En la búsqueda 1:N con el motor real y la galería completa, las 58 dan `candidato`. **0 búsquedas** dan un candidato que no es la persona.

### Tasas k/n (§6.1 y §6.2)

**Regla de 3:** solo con k = 0 y n ≥ 30 (nominal: comparaciones no independientes). Con n < 30 no hay cota. Cada fila va por separado y nunca se suman entre ellas.

| Fila | P1 d1 | P1 d2* | P1 total* | P2 d1 | P2 d2 sin lentes* | P2 d2 con lentes* | P2 d2* | P2 total* | Total* |
|---|---|---|---|---|---|---|---|---|---|
| Pérdida del procesamiento K1 (sobre las tomadas) | 1/13 | 0/16 | 1/29 | 1/11 | 0/14 | 0/6 | 0/20 | 1/31 | 2/60 |
| Falla de captura (rechazo del motor, sobre las que llegaron) | 0/12 | 0/16 | 0/28 | 0/10 | 0/14 | 0/6 | 0/20 | 0/30 (≤ 10 %) | 0/58 (≤ 5,2 %) |
| Falso rechazo, contra su galería (< 0,363) | 0/12 | 0/16 | 0/28 | 0/10 | 0/14 | 0/6 | 0/20 | 0/30 (≤ 10 %) | 0/58 (≤ 5,2 %) |
| Falso rechazo, 1:N (motor real) | 0/12 | 0/16 | 0/28 | 0/10 | 0/14 | 0/6 | 0/20 | 0/30 (≤ 10 %) | 0/58 (≤ 5,2 %) |
| Falso negativo, contra su galería (< 0,28) | 0/12 | 0/16 | 0/28 | 0/10 | 0/14 | 0/6 | 0/20 | 0/30 (≤ 10 %) | 0/58 (≤ 5,2 %) |
| Falso negativo, 1:N (`sin_coincidencia`, motor real) | 0/12 | 0/16 | 0/28 | 0/10 | 0/14 | 0/6 | 0/20 | 0/30 (≤ 10 %) | 0/58 (≤ 5,2 %) |
| Falsa aceptación por par real (la otra persona contra esta galería) | 0/10 | 0/20 (sin lentes 0/14, máx 0,142; con lentes 0/6, máx 0,097) | 0/30 (≤ 10 %) | 0/12 | 0/16 | 0/16 | 0/16 | 0/28 | 0/58 (≤ 5,2 %) |
| Falsa aceptación por par contra SFHQ: sus fotos contra las 18 de la galería (los sintéticos sesgan al alza) | 0/216 (≤ 1,4 %) | 0/288 (≤ 1,0 %) | 0/504 (≤ 0,6 %) | 0/180 (≤ 1,7 %) | 0/252 (≤ 1,2 %) | 0/108 (≤ 2,8 %) | 0/360 (≤ 0,8 %) | 0/540 (≤ 0,6 %) | 0/1044 (≤ 0,3 %) |
| Falsa aceptación por par contra SFHQ: las 70 de fuera contra su galería (sesgan al alza) | — | — | 0/70 (≤ 4,3 %) | — | — | — | — | 0/70 (≤ 4,3 %) | 0/140 (≤ 2,1 %) |
| Falsa aceptación 1:N, galería completa (motor real) | 0/12 | 0/16 | 0/28 | 0/10 | 0/14 | 0/6 | 0/20 | 0/30 (≤ 10 %) | 0/58 (≤ 5,2 %) |
| Falsa aceptación 1:N, galería sin la persona (PC; alguno de los 3 primeros ≥ 0,363) | 0/12 | 0/16 | 0/28 | 0/10 | 0/14 | 0/6 | 0/20 | 0/30 (≤ 10 %) | 0/58 (≤ 5,2 %) |
| **No concluyente de persona ausente** (galería sin la persona; máximo en [0,28; 0,363)) | **3/12** | **16/16** | **19/28** | 0/10 | 0/14 | 0/6 | 0/20 | 0/30 (≤ 10 %) | **19/58** |

\* Las columnas con asterisco llevan la marca "mismo día que la galería (unos 75 min después): posible sesgo optimista; noche, luz artificial; P1 con el pelo suelto". La marca va solo en las filas de genuinos (K1, falla de captura, falso rechazo y falso negativo). **Para el umbral bajo manda el día 1.** Las cotas entre paréntesis salen de la regla de 3. Donde no hay cota, n < 30.

### Datos, sin conclusión (las conclusiones son del ARCH)

- **P1 sin P1 en la galería:** el máximo sobre las otras 19 (las 18 SFHQ y P2) cae en la banda en 19 de 28 búsquedas: 3 de 12 del día 1 y **16 de 16 del día 2**. El rango va de 0,2159 a 0,3464, con mediana 0,3036. Con P1 ausente, esas búsquedas darían "No concluyente" y no "Sin coincidencia". En la M-18 se ve lo mismo: las fotos de P1 contra las 18 SFHQ de la galería dan 20 de 504 comparaciones en la banda, con un máximo de 0,3464. Con P2 no pasa: 0 de 30 en la banda (máximo 0,2792) y 0 de 540 contra las SFHQ.
- **SFHQ de fuera contra la galería:** contra P1, 1 de 70 en la banda (máximo 0,3107); contra P2, 0 de 70 (máximo 0,1913).
- **A contra B:** máximo 0,1421 en 58 comparaciones; galería contra galería, 0,0952.
- **P2 con lentes:** k/6 en todas las filas. Contra su galería, mínimo 0,6959 y máximo 0,7553 (n < 30, sin cota). Sin lentes, de 0,7527 a 0,8107.
- **`P2_GAL` no tiene lentes:** lo confirmó el humano (M-32 adenda 3, `87a41b2`; M-33 punto 3). Así que las 6 fotos con lentes del día 2 se comparan contra una galería sin lentes. Las 14 sin lentes coinciden con la galería en eso.

## Registro de borrado (para el acta)

| Fecha y hora | Quién | Qué | Método | Verificación |
|---|---|---|---|---|
| 2026-11-30 15:48 (dato del LEAD) | PM | Los 6 originales del **primer piloto**: P1_1, P1_2, P1_3, P2_1, P2_2 y P2_3, en `pruebas-rostros\consentidas\` | Lo informa el PM | Al empezar el borrado del TESTER, el listado del nivel 1 de `consentidas\` ya no los tenía (0 de 6) |
| 2026-11-30 15:49:20 −05:00 | TESTER | Los 6 recortes del primer piloto: la carpeta `consentidas\piloto-procesadas\` entera (P1_1 a P1_3 y P2_1 a P2_3) | `Remove-Item -Recurse -Force`, definitivo y **sin Papelera** | `Test-Path` da `False`. Una búsqueda en todo `consentidas\` de P1_1 a P1_3 y P2_1 a P2_3 da **0 archivos** |
| 2026-12-01 23:16:28 −05:00 (2026-12-02 04:16:28 UTC) | TESTER | **Mini piloto y controles** (M-33 punto 2, orden del humano vía LEAD). En el nivel 1 de `consentidas\`, 16 originales: P1_4 a P1_9, P2_4 a P2_9, P1_C1, P1_C2, P2_C1 y P2_C2. Además, 5 carpetas enteras: `minipiloto-entrada\` (12: P1_4 a P1_9 y P2_4 a P2_9), `minipiloto-procesadas\` (12, los mismos nombres), `control-dia1-entrada\` (4: P1_C1, P1_C2, P2_C1 y P2_C2), `control-dia1-procesadas\` (2: P1_C1 y P2_C1) y `control-dia1-procesadas-c2\` (4: P1_C1, P1_C2, P2_C1 y P2_C2). **En total, 50 archivos** | `Remove-Item -Force` para los originales y `Remove-Item -Recurse -Force` para las carpetas; definitivo y **sin Papelera** | `Test-Path` da `False` en las 5 carpetas. Los originales que quedan en el nivel 1 son 0, y una búsqueda recursiva en `consentidas\` de esos nombres da **0 archivos** |
| 2026-12-03 21:23:35 −05:00 (2026-12-04 02:23:35 UTC) | La `api`, al registrar la decisión de `revisor1` (H5) | La captura facial de la consulta **V-295e** (P1, en vivo, S23) | Borrado automático del servidor tras la decisión (ADR-0008): evento `CAPTURA_ELIMINADA` con `causa = "decision"` | Lo informa el registro del DEV-A (base, solo lectura): 0 capturas pendientes de V-295e |
| 2026-12-03, ~22:17 −05:00 | DEV-A | Las 2 capturas de pantalla del intento de TalkBack (H6.1; pantallas del instructivo de TalkBack, sin rostro ni datos) | Lo informa el registro del DEV-A | La carpeta `pantallas\` no las tiene (dato del DEV-A) |
| 2026-12-03, ~22:32 −05:00 | DEV-A | `flutter-capturas\red\` entera: 23 archivos (las 2 copias de la cola de telemetría, los 2 pcap, los cuerpos del nivel 2, las salidas de la revisión y `mitm-conf` con la llave de la CA de mitmproxy). En el S23: los 2 pcap de `Download/PCAPdroid/` y el archivo de la CA en `Download/`. **Ninguno es una imagen de rostro** | Lo informa el registro del DEV-A (e.3 y e.4) | El TESTER comprobó en la PC, el 3-dic, que `flutter-capturas\red\` no existe. En el S23 (dato del DEV-A): `find /sdcard -name '*pcap*'` da 0 |
| 2026-12-03 22:34:32 −05:00 | Humano | La CA de mitmproxy de la sesión (en "Usuario" queda solo la de NGINX) y la app PCAPdroid | A mano, en el S23 | Dicho por el humano vía PM; por adb (dato del DEV-A), PCAPdroid no está instalado y no hay proxy ni VPN |
| 2026-12-05 18:14:37 −05:00 (2026-12-05 23:14:37 UTC; eventos de 23:14:37.40Z a 23:14:37.51Z) | La `api`, en la primera pasada de la purga al arrancar (compose de `-hu05` levantado con `start` a las 23:14:22Z, tras ~43 h detenido con `stop`; M-42 adenda 2) | Las capturas faciales de las consultas de la sesión del 3-dic con candidato sin decidir: **44 de P1 y P2** y, aparte, **11 del rostro sintético** del monitor. 55 revisiones vencidas en total. No incluye V-295e (decidida en H5; ver su fila) | Borrado automático del servidor por vencimiento (24 h, ADR-0008): log `capturas_vencidas` con `revisiones: 55` y un evento `CAPTURA_ELIMINADA` por vencimiento para cada una. Nadie borró a mano | Registro del DEV-A (M-42, `501abed`), consulta de solo lectura (`READ ONLY` + `ROLLBACK`, sin columnas de imagen): P1 y P2, 44 revisiones vencidas, 44 consultas `vencida` y 44 `CAPTURA_ELIMINADA`; sintético, 11, 11 y 11; capturas guardadas **0** en cada grupo y `captura_pendiente` con **0** filas en toda la base. El TESTER no corrió la consulta |

**Sesión del bloque del 3-dic: lo que quedaba por borrar.**
- **Capturas faciales en el servidor: borradas por vencimiento, `VERIFICADO` (M-42).** Eran las de las consultas con candidato sin decidir: **44 de P1 y P2 en vivo** (las 15 de H10, V-c949 y las 28 de la lista C) y **11 del rostro sintético** del monitor (7 de H8, 2 de H6 y 2 de H8.5). Vencían el viernes 4-dic hacia las 21:14, pero la PC se apagó el 3-dic y el compose quedó detenido con `stop` (volúmenes intactos), así que la purga corrió al volver a arrancar la `api`: **sábado 5-dic, 18:14:37 −05:00** (23:14:37 UTC), unas 45 h después de la última captura de una persona real. Resultado según el registro del DEV-A (`501abed`, base, solo lectura): 44 + 11 `CAPTURA_ELIMINADA` por vencimiento y **0 capturas guardadas** (ver la fila de esta tabla). El plazo máximo de 24 h de ADR-0008 se pasó porque el sistema estuvo apagado y la purga solo corre con la `api` arriba (dato para el acta). VER-01 en pantalla para esas consultas queda `NO VERIFICADO` (ver la tabla de `NO VERIFICADO` de la sesión).
- **En el S23:** ninguna imagen. `find` de `*.jpg`, `*.jpeg` y `*.png` en la app da 0 (R8.b, antes de H3), y no hay fotos nuevas en DCIM ni en Pictures (e.5).
- **Capturas de pantalla de H6:** 26 archivos en `Movil_Buscador_capturas\HU05-HU06\pantallas\`, fuera del repositorio. Según el DEV-A, que las miró una por una, ninguna tiene un rostro ni es de REV-02. Se quedan para el UX.
- **Fotos de las 2 personas en la PC** (contado por el TESTER el 3-dic, solo nombres y cantidades): igual que el 1-dic. Nivel 1 de `consentidas\`: 64 archivos (13 `D1_P1_*`, 11 `D1_P2_*`, 16 `D2_P1_*`, 20 `D2_P2_*`, `P1_GAL`, `P2_GAL` y los 2 CSV de la M-26). Carpetas: `dia1-entrada\` (24), `dia1-procesadas\` (22), `dia2-entrada\` (36), `dia2-procesadas\` (36), `galeria-entrada\` (2), `galeria-procesadas\` (2) y `sanidad-2026-12-01\` (2). `SIM_FOTOS_ORIGEN`: 20. Nada de eso se tocó en la sesión; se borra al cierre, con orden y registro.

- **Motivo:** el primer piloto no cuenta para la sanidad (plan del ARCH, sección 5: el piloto es un set aparte). Sus números ya están en este informe, y lo que no se usa se borra con acta (ADR-0008). La orden de borrado la aprobó el humano y la pasó el LEAD.
- **Qué quedó** (listado del 2026-11-30, solo nombres y cantidades):
  - Nivel 1 de `consentidas\`: 40 archivos. Son el mini piloto (P1_4 a P1_9 y P2_4 a P2_9), los controles (P1_C1, P1_C2, P2_C1 y P2_C2) y el día 1 (24 `D1_*`).
  - Carpetas: `minipiloto-entrada\` (12), `minipiloto-procesadas\` (12), `control-dia1-entrada\` (4), `control-dia1-procesadas\` (2), `control-dia1-procesadas-c2\` (4, con los duplicados de C1), `dia1-entrada\` (24) y `dia1-procesadas\` (22).
  - Nada de eso se tocó.
- **Otras copias del primer piloto:** ninguna. No está en el repositorio, el scratchpad del TESTER no tiene imágenes, y las fotos del piloto nunca se mandaron al motor ni a la `api` (los scores se calcularon en la PC, en memoria).

**Borrado del 2026-12-01 (M-33):**
- **Antes de borrar:** se comprobó que ninguna salida de la sanidad depende de estos archivos. La sanidad usó solo `dia1-procesadas\`, `dia2-procesadas\`, la galería y las SFHQ. Los números del mini piloto y de los controles que ya están en este informe se conservan.
- **Qué quedó** (listado del 2026-12-01 a las 23:16, solo nombres y cantidades):
  - Nivel 1 de `consentidas\`: 64 archivos. Son el día 1 (13 `D1_P1_*` y 11 `D1_P2_*`), el día 2 (16 `D2_P1_*` y 20 `D2_P2_*`), `P1_GAL` y `P2_GAL`, y los 2 CSV de la M-26.
  - Carpetas: `dia1-entrada\` (24), `dia1-procesadas\` (22), `dia2-entrada\` (36), `dia2-procesadas\` (36), `galeria-entrada\` (2), `galeria-procesadas\` (2) y `sanidad-2026-12-01\` (2).
  - `SIM_FOTOS_ORIGEN` sigue con 20 archivos.
  - **No se tocó** nada del día 1, del día 2, de la galería, de la sanidad ni de `SIM_FOTOS_ORIGEN`.
- **Otras copias:** ninguna. No están en el repositorio y el scratchpad del TESTER no tiene imágenes.

## Día 1 contra SFHQ (M-26, 2026-11-30; NO es la sanidad)

> **Corrección 2026-11-30 (M-27):** las fotos de esta sección se tomaron con un **Samsung Galaxy S26 Ultra**, no con el S23. El campo `Model` del EXIF de los originales que quedan lo confirma. El S23 es el teléfono de desarrollo, donde el DEV midió la resolución (1280 × 720) y el recorte de la app. El procesado imita la app del S23 sobre fotos del S26 Ultra (4000 × 2252); la app en el S26 Ultra queda **NO VERIFICADA**. Los números de esta sección no cambian.

> **Umbrales de demo NO CALIBRADOS: el alto es la referencia de OpenCV y el bajo es arbitrario. Sanidad con 2 personas: no es una tasa de error ni vale fuera de esta demo.** Esto es solo dato: sin conclusión, sin FMR y sin tocar umbrales. No reemplaza a la sanidad del día 2.

**Qué se comparó:** las **22 fotos válidas del día 1** (`dia1-procesadas\`: 12 de P1 y 10 de P2, ya recortadas con la regla de la app) contra **cada una de las 18 caras SFHQ** de la galería `g-4b11b1f52ea7e2b7`, comparación por comparación.
- Las comparaciones sueltas salen de la PC, con la cadena validada en la M-15 (`impostores_sfhq.py --recortes --filtro _P1_` y lo mismo con `_P2_`).
- El **motor real** valida los máximos y da la banda de cada búsqueda (umbral `demo-nocal-2026-11-26`).
- Diferencia entre el máximo de la PC y el `score_max` del motor: P1, mediana 0,0039 y máximo 0,0093; P2, mediana 0,0081 y máximo 0,0139.
- Las matrices en CSV quedan fuera del repositorio, en `pruebas-rostros\Consentidas\`.

| | Comparaciones sueltas | En 0,363 o más | En la banda (0,28 a 0,363) | Máximo suelto |
|---|---|---|---|---|
| **P1** contra las 18 SFHQ | 216 (12 × 18) | **0** (0 %) | 4 (1,9 %) | 0,2938 |
| **P2** contra las 18 SFHQ | 180 (10 × 18) | **0** (0 %) | 0 (0 %) | 0,2692 |
| *M-15, SFHQ contra SFHQ: 60 de fuera × 18* | *1 080* | *41 (3,8 %)* | *103 (9,5 %)* | *0,5324* |
| *M-15: sanidad de 70 × 18* | *1 260* | *51 (4,0 %)* | *95 (7,5 %)* | *0,5085* |
| *M-15: pares dentro de la galería* | *153* | *7 (4,6 %)* | *11 (7,2 %)* | *0,4710* |

**Por búsqueda** (cada foto contra las 18):

| | Búsquedas | Máximo por búsqueda: mín / mediana / máx | Motor real: candidato / no concluyente / sin coincidencia |
|---|---|---|---|
| **P1** | 12 | 0,2159 / 0,2616 / 0,2938 | **0** / 2 / 10 |
| **P2** | 10 | 0,1273 / 0,1919 / 0,2692 | **0** / 0 / 10 |
| *M-15, 60 de fuera* | *60* | *0,1890 / 0,3457 / 0,5324* | *26 / 23 / 11* |
| *M-15, sanidad de 70* | *70* | *0,1793 / 0,3499 / 0,5085* | *30 / 28 / 12* |

En P1, con los máximos de la PC, 3 búsquedas quedan en la banda y 9 por debajo; el motor da 2 y 10. Uno de los máximos está pegado a 0,28 y la desviación local llega a 0,009. **Lo que cuenta es lo del motor.**

## M-27 · Equipo de las fotos de las 2 personas (2026-11-30)

**Corrección del humano vía PM:** todas las fotos de las 2 personas (piloto, mini piloto, controles y día 1) son de un **Samsung S26 Ultra**, no del S23. El día 2 y la galería (`P1_GAL` y `P2_GAL`) también van con el S26 Ultra.

**Verificación del TESTER:** se leyó **solo el campo `Model` del EXIF** (etiqueta 0x0110) de los originales que quedan en `consentidas\`, sin abrir las imágenes ni leer otros campos.

| Originales | Cantidad | `Model` |
|---|---|---|
| Mini piloto (P1_4 a P1_9, P2_4 a P2_9) | 12 | Galaxy S26 Ultra |
| Controles (P1_C1, P1_C2, P2_C1, P2_C2) | 4 | Galaxy S26 Ultra |
| Día 1 (`D1_*`) | 24 | Galaxy S26 Ultra |
| **Total** | **40** | **Galaxy S26 Ultra (40 de 40)** |

Los 6 originales del primer piloto ya se habían borrado (ver "Registro de borrado"), así que no se pudieron leer.

Las secciones Piloto, Mini piloto, Día 1 (controles y fotos) y M-26 llevan una nota de corrección; los números no cambian.

**Para el ARCH (lo decide él):** la resolución de la app y el recorte se midieron en el S23. Todo lo del S26 Ultra queda **NO VERIFICADO** del lado de la app.


## M-30 · Galería de 20 con P1_GAL y P2_GAL (2026-12-01)

**Insumo:** `P1_GAL.jpg` y `P2_GAL.jpg` (cámara nativa del Galaxy S26 Ultra, 1-dic 21:39 y 21:40; `Model` del EXIF leído: Galaxy S26 Ultra, 4000 x 2252). Se copiaron a `consentidas\galeria-entrada\` y se procesaron con `procesar_fotos_consentidas.py --piloto` (el recorte de la app, `3b0a987` / `49c26b0`) a `consentidas\galeria-procesadas\`. Los originales se conservan en `consentidas\` hasta el cierre del bloque y se borran con registro.

| Archivo | Foto derecha | Caja YuNet (rostro en el ancho) | Recorte | JPEG | Nitidez (var. Laplaciano) | Rostros | EXIF / metadatos | Marca |
|---|---|---|---|---|---|---|---|---|
| P1_GAL.jpg | 721 x 1280 | 178 x 246 (24,7 %) | (195, 305, 546, 723) → 351 x 418 | calidad 90, 26.357 B | 307 | 1 | ninguno | acercarse (24,7 % < 25 %) |
| P2_GAL.jpg | 721 x 1280 | 181 x 253 (25 %) | (177, 191, 535, 621) → 358 x 430 | calidad 90, 27.143 B | 379 | 1 | ninguno | CONTROL OK |

- Las dos quedan en 721 x 1280 y no en 720 x 1280, porque el original de 4000 x 2252 no es 16:9 exacto. Es solo un aviso.
- P1_GAL **cumple**: el mínimo de la app es el 20 % del ancho (`ROSTRO_ANCHO_MIN`) y la marca "acercarse" no la descarta (M-24). Se le avisó al LEAD.

**Chequeo de identidad (solo scores; cadena local YuNet → alignCrop → SFace → coseno, con los SHA-256 del motor).** Umbrales de demo NO CALIBRADOS (0,28 / 0,363). No se reasignó nada.

| Galería | Contra | n | mín | mediana | máx | ≥ 0,363 | en banda |
|---|---|---|---|---|---|---|---|
| P1_GAL | día 1 de P1 (válidas) | 12 | 0,6432 | 0,7247 | 0,8291 | 12 | 0 |
| P1_GAL | día 1 de P2 (válidas) | 10 | 0,0559 | 0,0964 | 0,1369 | 0 | 0 |
| P2_GAL | día 1 de P2 (válidas) | 10 | 0,5803 | 0,7207 | 0,7515 | 10 | 0 |
| P2_GAL | día 1 de P1 (válidas) | 12 | −0,0017 | 0,0633 | 0,0864 | 0 | 0 |
| P1_GAL | P2_GAL | 1 | | 0,0952 | | 0 | 0 |

**Salud del motor** (`GET http://motor:8002/salud` desde el contenedor api):

| Momento | personas | version_galeria | version_modelo | version_umbral |
|---|---|---|---|---|
| Antes (línea base, 1-dic) | 18 | g-4b11b1f52ea7e2b7 | opencv-5.1.0.95+yunet-2026may+sface-2021dec | demo-nocal-2026-11-26 |
| Después (motor recreado por el DEV, 1-dic) | 20 | g-99503df178596f0b | opencv-5.1.0.95+yunet-2026may+sface-2021dec | demo-nocal-2026-11-26 |

`version_modelo` y `version_umbral` iguales a la línea base; solo cambia `version_galeria`. Copia en `SIM_FOTOS_ORIGEN` (20 archivos): `SIM-P-0019__1.jpg` = recorte de P1_GAL y `SIM-P-0020__1.jpg` = recorte de P2_GAL, con el mismo SHA-256 que el recorte en `galeria-procesadas\`. Ojo: las mediciones de M-14, M-15 y M-26 se hicieron con la galería de 18 (`g-4b11b1f52ea7e2b7`). Ninguna imagen va al repositorio.

## M-34 punto 3 · El motor arranca con los umbrales por defecto (2026-12-02)

`services/motor/tests` con `--integracion`, corrida el 2-dic a las 16:20 UTC contra `75948c6`: **13 de 13 en verde**. Incluye `test_motor_umbral_por_defecto.py` (`f1d280e`): sin las tres variables `MOTOR_UMBRAL_*` en el entorno, el motor arranca con 0,363 / 0,28 / `demo-nocal-2026-11-26`, y el umbral bajo quedó demostrado con las 70 SFHQ de sanidad. `arranque_cargando` dio verde por primera vez. El motor se dejó restaurado con `infra/.env` y verificado; DEV-A y LEAD avisados antes y después.

## Sesión del bloque en el S23 (M-40 y M-41), jueves 3-dic

**Contratos:** CONTRATO-HU-05 v1.8, CONTRATO-HU-06 v1.2 y CONTRATO-HU-04 v9. **Guion:** `pruebas/datos/GUION-HU05-HU06-dispositivo.md` (`ea39e0c`), en el orden de la M-40 (`d5967a1`, con su adenda `1f22710`). **Cierre y arbitrajes del LEAD:** M-41 (`feaced5`).

**De dónde sale cada dato.** El TESTER no estuvo en la sesión ni usó `adb`: no vio ninguna pantalla. Todo lo de esta sección sale del registro del DEV-A (`Movil_Buscador_capturas\HU05-HU06\resultados-sesion.md`, sección "Sesión adelantada, jueves 3-dic (M-40)", fuera del repositorio) y de la tabla de la M-41. Lo que se vio en pantalla lo dijo el humano; lo de la base y el teléfono lo leyó el DEV-A por adb, en solo lectura. Donde un resultado descansa solo en el dicho del humano, se indica.

**Condiciones:**
- **Equipo:** el S23 (`SM_S918B`), con el APK de depuración `07ca9f28…` (SHA-256 igual al de `SHA256SUMS.txt`), instalado limpio en la preparación. El S26 Ultra no se usó.
- **Cuándo:** jueves 3-dic, de 20:36 a 22:39 hora local (01:36 a 03:39 UTC del 4-dic). Las horas de abajo son UTC, del servidor.
- **Personas:** P1 y P2, las dos juntas, de 20:47 a 21:15 hora local. Las dos están en la galería y firmaron el consentimiento.
- **Motor:** igual a la línea base antes y durante: `listo`, 20 personas, `g-99503df178596f0b`, `demo-nocal-2026-11-26`, OpenCV `5.1.0.95`; `docker inspect` 0,363 / 0,28. **Umbrales NO CALIBRADOS (opción A, M-33); en la sesión no se cambiaron.**
- **Red:** todo el bloque con las personas corrió sin red en el S23 (la API por `adb reverse`).

### Resultado por paso

| Paso | Resultado | Lo que se vio |
|---|---|---|
| 0.1 a 0.11 | `OK`, salvo 0.9 `NO HECHO` | 0.9 (`stayon`) no se usó: no hubo OK del humano y no hizo falta |
| H10.0 | `OK` | La consulta de solo lectura corre sin corrección y no trae ninguna columna de imagen |
| H9.1 | `OK` | Desinstalar, instalar y `pm grant`: `Success` |
| H9.2 | `OK`, **arbitrado por el LEAD** | Ver "Desvíos" más abajo: el S23 estaba sin red al abrir la app, pero el interruptor de modo avión se activó después |
| H9.3 | `OK` | Primer uso de ROS-02 sin red: ML Kit detectó el rostro de P1 y la consulta terminó en ROS-05. No es la variante *thin* |
| H9.4 | `OK` | En modo avión: 208 eventos en la cola antes del `run -f` y 208 después. No hubo salida a Internet |
| H9.5 | `OK` | Red de vuelta (Wi-Fi) |
| H1 | `OK` al primer intento | ROS-05 "Posible coincidencia — requiere revisión" (dicho por el humano). Consulta **V-295e**, `candidato` en la base. Es la misma captura de H9.3 |
| H2 (a) perfil | `OK` | ROS-03 "Mire de frente" (dicho por el humano) |
| H2 (b) contraluz | **`NO VERIFICADO`** | Dio ROS-05 con la persona correcta (consulta V-c949): el contraluz que se logró en la sesión no llegó al rechazo. No es `ROJO` |
| H2 (c) P1 y P2 juntas (dato) | `OK` en la repetición | La repetición, de frente, dio ROS-03 por más de una persona, sin fila en la base (rechazo en el teléfono). El texto exacto quedó en el papel del humano y no llegó al registro. La primera toma juntas no quedó anotada |
| H10.1 a H10.7 | `OK` | Ver "H10" más abajo. Ningún ROS-08 y ningún `ERROR_FUENTE` |
| Lista C (§3.4) | Dato, sin "Esperado" | Ver "Lista C" más abajo |
| H5 | `OK` | `revisor1` decidió solo V-295e: `CAPTURA_VISTA` 02:22:57, `DECISION_REVISION` 02:23:35 con `confirmar`, `CAPTURA_ELIMINADA` 02:23:35 con `causa = "decision"`. Ninguna otra tarjeta decidida. `agente1`: VER-01 "Revisada" y VER-02 "coincidencia confirmada por el revisor", sin el motivo ni el nombre del revisor (dicho por el humano). REV-04 en pantalla: al guardar salió "Decisión registrada", confirmado por el humano vía PM (3-dic, ~21:26; M-42 punto 2); la decisión consta además en la base. Sin capturas de REV-02 |
| H7.1 a H7.4 | `OK` | Cola de 208 eventos, todos `FIREBASE_ML_SDK`, cargas de 110 a 157 bytes. `revisar_datatransport.py`: código 0, ninguna imagen ni texto `ZZ`. Ningún identificador del dispositivo. Ver "Para el ARCH" |
| H8.1 a H8.4 | `OK` | Con el rostro sintético en el monitor. Corrida A: desde la app, solo `firebaselogging.googleapis.com`, y solo con el job; ningún paquete de la app durante las 5 capturas de rostro. Corrida B: `spot-pa.googleapis.com`, `mtalk.google.com` y `firebaselogging.googleapis.com`; ningún `*.gstatic.com` ni descarga grande: Google Play services no bajó nada de Face Detection. H8.4: la corrida A muestra la subida del job, así que el nivel 2 tocaba |
| H8.5 | `OK` | 2 POST a `firebaselogging.googleapis.com` al forzar el job, ninguno antes. `revisar_datatransport.py --cuerpos`: código 0, ninguna imagen ni `ZZ`. Los cuerpos son JSON con gzip; ningún campo tiene tamaño para una imagen |
| H6 y B1 a B6 | `OK` para el TESTER; **las mira el UX** | 26 capturas en `pantallas\`, ninguna con rostro ni de REV-02. OCR-01 y ROS-02 abren sin tarjeta; ⓘ a la izquierda de "Capturar"; con la letra al máximo la tarjeta se desplaza y "Entendido" se alcanza; OCR-04 y ROS-09 sin ⓘ. ROS-08 `NO HECHO` (exige parar el motor; R4 lo cubre). ROS-04 no se capturó |
| H6 · textos de resultado | `OK` | Con los tres rostros sintéticos de `dispositivo\` en el monitor: "Posible coincidencia — requiere revisión" (0,9401), "No concluyente — verifique por otros medios" (0,2816) y "Sin coincidencia en la lista consultada" (0,2245). Los tres, literales |
| H6.1 (TalkBack) | **`NO VERIFICADO`** | El humano no logró navegar con TalkBack, y por adb el instructivo de TalkBack se interpone. El foco al abrir y al cerrar la tarjeta quedó sin leer. Pasa a la vuelta del S23 con TalkBack de HU-09 |
| H6.2 | `OK` | Al dejar presionado el ⓘ sale la pista "Datos que usa ML Kit" y la tarjeta no se abre, en ROS-02 y en OCR-01. Para el UX: la pista tapa parte de un texto en las dos pantallas |
| H6.3 | `OK` | ✕, ← y 📷 se ven como símbolos; ◉ se ve, tenue sobre el azul |
| R8.b (`find`, antes de H3) | `OK` | 0 imágenes en la app; `cache/` sin archivos |
| H3 | `OK` en el segundo intento | Denegado: ROS-09 con sus tres textos, "Abrir ajustes" y "Volver al inicio". Tras dar el permiso en Ajustes, la app siguió en memoria y volvió a ROS-02. El primer intento no valió (ver "Desvíos") |
| H4 | `OK` | Al retirar el permiso, Android terminó el proceso; la app volvió con la sesión retomada (sin `LOGIN_OK` nuevo) y mostró ROS-09 al intentar capturar |
| (e) Limpieza | `OK` | e.1 a e.8. Detalle en "Registro de borrado" |

**Ningún `ROJO` en la sesión.**

### H10 · capturas en vivo de frente (dato del flujo, NO CALIBRADO)

Ventana de 01:51:55 a 02:02:58 UTC; P1 antes de las 01:58:42 y P2 después.

| Persona | Capturas que llegaron a la API | `candidato` (a la persona correcta) | Score mínimo | Score máximo |
|---|---|---|---|---|
| P1 | 5 | 5 | 0,6288 | 0,7141 |
| P2 | 10 | 10 | 0,6808 | 0,7589 |

- H10.7: ningún genuino por debajo de 0,363. Ningún candidato apunta a otra persona. 0 `CAPTURA_RECHAZADA`, 0 `ERROR_FUENTE`.
- H10.5: las 15 quedaron pendientes y vencen solas.
- **P2 tiene 10 filas y el humano contó 5** en el papel. La diferencia no se cruzó: pueden ser capturas de más o condiciones de la lista C empezadas antes del corte. El LEAD dejó H10 como 10 de 10.
- Los rechazos locales de ML Kit no dejan fila y no hay conteo de ellos en el papel.

### Lista C · condiciones del §3.4 (dato del flujo, NO CALIBRADO, n = 2)

**No dice nada de los umbrales y no reemplaza la prueba del §3 del informe biométrico.** 29 consultas entre las 02:03:33 y las 02:13:01 UTC.

**La condición de cada fila no se puede asignar.** El papel del humano no tiene el conteo por captura, y P1 posó dentro de la ventana de P2. Por decisión del LEAD la tabla se lee **por la persona del candidato y por la hora**, no por ventana. La base guarda la persona solo cuando la banda es `candidato`.

| Tramo (UTC) | Persona del candidato | Filas | `candidato` | Score mínimo | Score máximo |
|---|---|---|---|---|---|
| 02:03:33 a 02:04:22 | P1 | 6 | 6 | 0,5552 | 0,7020 |
| 02:04:50 a 02:05:42 | P2 | 6 | 6 | 0,4599 | 0,5492 |
| 02:07:46 a 02:09:11 | P1 | 5 | 4 | 0,4240 | 0,6517 |
| 02:09:51 a 02:10:58 | P2 | 7 | 7 | 0,3747 | 0,5322 |
| 02:12:14 a 02:13:01 | P1 | 5 | 5 | 0,5981 | 0,6603 |

| Persona | Filas | `candidato` | `no_concluyente` | Mínimo de un candidato | Máximo |
|---|---|---|---|---|---|
| P1 | 16 | 15 | 1 (atribuida, ver abajo) | 0,4240 | 0,7020 |
| P2 | 13 | 13 | 0 | 0,3747 | 0,5492 |

- **Una fila `no_concluyente`: 0,3410, a las 02:08:47.** Se marca **`REVISAR UMBRALES` como dato** (regla de la M-33; no es un `ROJO` de la app) y el LEAD fue avisado en el momento. La fila no guarda persona: se atribuye a P1 por sus filas vecinas y porque el humano dice que fue P1 con gorra y lentes de sol a la vez, una combinación que no está en la lista.
- **Ningún candidato apunta a otra persona**, ni a la otra de las dos ni a una sintética.
- El candidato más bajo es de P2: 0,3747, a 0,012 del umbral alto.
- En las condiciones, los scores bajan respecto de H10: de frente, P1 no bajó de 0,63 ni P2 de 0,68.
- **Rechazos locales, sin conteo y de memoria del humano:** giro de más de unos 15° (las dos personas), de lejos y gorra con lentes. No dejan fila en la base.
- En todo el bloque con las personas hubo 46 `CONSULTA_ROSTRO` de `agente1`: 45 `candidato` y 1 `no_concluyente`; 0 `CAPTURA_RECHAZADA` y 0 `ERROR_FUENTE`.

### Desvíos respecto del guion

1. **H9.2, orden real:** la app se abrió a las 20:43:00 hora local y el interruptor de modo avión se activó a las 20:44:37. A las 20:42:10, antes de abrir la app, el S23 ya estaba sin red (Wi-Fi apagado, sin red activa, telefonía sin servicio; leído por adb). El guion pide el modo avión antes de abrir la app. El LEAD arbitró que vale, porque el Esperado es "Sin red". El humano dice que no abrió la app antes; el registro del sistema muestra un toque en el ícono.
2. **Ingresos por adb:** los de `agente1` y `revisor1` los escribió el DEV-A por adb, a pedido del humano. El guion dice que el humano opera el teléfono. En H6, la navegación para las capturas también fue por adb.
3. **H2 (c) y lista C:** no hubo anotación por captura (ver arriba).
4. **H8.2:** el filtro de la corrida B quedó con las dos apps (la del prototipo y Google Play services), no solo con la segunda. No se repitió, por decisión del LEAD. Explica que `firebaselogging` aparezca en la corrida B.
5. **H3, primer intento:** el permiso apareció concedido 2,5 s después de abrirse el diálogo de Android, sin que nadie dijera haberlo tocado. Causa no determinada. Se rehízo con `pm clear` y ese es el intento que vale.
6. **Coordinación:** desde H8, los pasos del humano los coordinó el DEV-A directo con el PM.

### Incidentes (para el acta; decididos en la M-41)

1. **Clave de los usuarios de prueba a la vista:** en un reingreso por adb cayó en el campo de usuario, se vio unos segundos en la pantalla del S23, con P1 y P2 presentes, y quedó en la consola del DEV-A. No está en el registro ni en el repositorio. **El humano decidió no rotarla.**
2. **Túnel `adb reverse`:** 6 caídas por reenumeración del USB, todas entre las 01:51 y las 02:08 UTC, repuestas por el DEV-A. Una captura hecha en esos segundos pudo dar ROS-08 por el túnel; no dejó `ERROR_FUENTE` y no cuenta como falla de la app ni del motor.
3. **Vuelta al ingreso hacia las 20:52 hora local, sin mensaje:** no fue por inactividad ni por un 401, y el proceso no se cayó. El DEV-A infiere, por el código, que se tocó "Salir". **Sin confirmar por el humano.**

### `NO VERIFICADO` y `NO HECHO` de la sesión

| Qué | Estado | Por qué |
|---|---|---|
| H2 (b), rechazo a contraluz | `NO VERIFICADO` | El contraluz de la sesión no llegó al rechazo |
| H6.1, foco de TalkBack al abrir y cerrar la tarjeta | `NO VERIFICADO` | No se pudo navegar con TalkBack; pasa a la vuelta del S23 de HU-09 |
| Condición de cada fila de la lista C y conteo de rechazos locales | `NO VERIFICADO` | Sin anotación por captura |
| Texto exacto del rechazo con dos personas en el encuadre | `NO VERIFICADO` por el TESTER | Quedó en el papel del humano; no está en el registro |
| VER-01 "No concluyente — verifique por otros medios" en pantalla para las 55 consultas vencidas (M-42) | `NO VERIFICADO` | El DEV-A lo dedujo del estado `vencida` que devuelve la `api` y del código de la app; no se miró en el S23 |
| Causa de la vuelta al ingreso (incidente 3) | `NO VERIFICADO` | Inferencia del DEV-A |
| ROS-08 en captura de pantalla | `NO HECHO` | Exige parar el motor; lo cubre R4 en el automatizado |
| ROS-04 en captura de pantalla | `NO HECHO` | No se capturó |
| 0.9 (`stayon`) | `NO HECHO` | Sin OK del humano; no hizo falta |
| La app en el S26 Ultra (K3) | `NO VERIFICADO` | Espera el VPS y el APK de release |

### Para el ARCH (solo dato)

- **H7.4:** el Esperado del guion dice que en las claves de los metadatos aparece solo el UUID de instalación. Lo observado: en las 15 claves de los metadatos no hay ningún identificador, tampoco ese. Un texto con forma de UUID va **dentro de la carga** de cada evento, el mismo en los 208 de la cola y en los 46 subidos. No hay número de serie, IMEI, Android ID, MAC ni id de publicidad. La huella que viaja es la de compilación, que depende del modelo y la versión, no del equipo. La M-41 lo da por `OK`.
- **H8.5:** con el proxy, 4 conexiones TLS de otras apps rechazaron la CA de mitmproxy (1 a `us-auth2.samsungosp.com` y 3 a `geller-pa.googleapis.com`). No son de la app del prototipo; no se ve su contenido ni quién las abrió.
- **Lista C:** la fila de 0,3410 y el candidato de 0,3747, con las salvedades de arriba.

### Lo que sigue

- ~~El UX revisa las capturas de H6.~~ Hecho en la M-43 (`9bdb022`).
- ~~La suite completa, una sola vez y solo con la orden del LEAD en una M-n.~~ Hecha en la M-44 (sección siguiente).

## Suite completa M-44 (2026-12-05)

**Base.** El commit definitivo es `9bdb022`. Al empezar, el HEAD de `hu-05` era `1620d6b` ([LEAD] M-44), que solo suma la M-44 a `docs/contratos/ENCARGO-HU-05.md`: `git diff --stat 9bdb022 1620d6b` da ese único archivo, así que el código es idéntico a `9bdb022` y la base vale igual (precisión del LEAD). Árbol limpio. Una sola corrida, sin repetir nada.

**Cómo.** Compose de `-hu05`, que ya estaba arriba (`/v1/salud` → `200`, motor `listo` con 20 personas). venv `C:\Willy\Trabajo\MININTER\venv-pruebas`, desde la raíz del worktree, con `PROXY_DISPONIBLE=1`. Las tres suites contra el sistema, una detrás de otra y en segundo plano: `python -m pytest services/<suite>/tests --integracion -p no:cacheprovider -rfEs -q` (la de la `api`, además, con `--url-base https://localhost:8443`; motor y simuladores no tienen esa opción). Simuladores sin `--reinicio`, como en las corridas anteriores. `flutter test` completo de `apps/movil` (Flutter 3.50.1) en paralelo, porque no toca el sistema. `integration_test` y el guion del S23 no entran (corrieron el 3-dic, M-40 y M-41). No se corrigió nada durante la corrida. Nadie hizo `down` ni usó `-v`; el arnés recreó la `api` y el motor con sus configuraciones de prueba, como siempre.

| Suite | Inicio y fin (UTC) | Duración | Pasaron | Fallaron | Omitidas |
|---|---|---|---|---|---|
| `services/api/tests` (`--integracion`) | 23:36:18 a 23:56:17 | 19 min 58 s | **352** | **0** | 23 |
| `services/motor/tests` (`--integracion`) | 23:56:17 a 23:57:05 | 48 s | **13** | **0** | 0 |
| `services/simuladores/tests` (`--integracion`) | 23:57:05 a 00:04:32 (6-dic) | 7 min 25 s | **134** | **2 (previos)** | 11 |
| `flutter test` (`apps/movil`) | 23:36:18 a 23:37:14 | 56 s | **173** | **0** | 0 |
| **Total** | 23:36:18 a 00:04:32 | 28 min 14 s | **672** | **2 (previos)** | **34** |

**Rojos.** Ninguno nuevo. Los dos de simuladores son los **previos** ya conocidos de `test_aislamiento`, que el LEAD arbitra aparte:
- `test_caddyfile_no_enruta_a_simuladores`: `FileNotFoundError` de `infra/Caddyfile`. Desde DESPLIEGUE-01 el proxy es NGINX y ese archivo no existe. Lectura: **se apartó la prueba** (quedó en el proxy anterior).
- `test_app_no_conoce_el_simulador`: "no existe apps/movil/src/". Desde la migración a Flutter el código de la app está en `apps/movil/lib/`. Lectura: **se apartó la prueba** (quedó en la app Expo).

**Omitidas (34), todas con su motivo y ninguna cuenta como verde:**
- `api`, 23: 21 de `test_despliegue_vps.py` ("Sin URL_VPS", K3 espera el VPS) y 2 esqueletos `NO VERIFICADO` de HU-01/02 cubiertos por otras pruebas desde HU-03/07.
- `simuladores`, 11: 3 de `test_contratos_yaml.py` (falta `openapi-spec-validator` en el venv), 4 de `test_herramientas.py` (se verifican dentro del contenedor), 3 de `test_hu05_carga_jpeg.py` (`SIM_FOTOS_ORIGEN` ya tiene la galería de la demo y la prueba no la pisa: `NO VERIFICADO`; el §7 JPEG ya estaba en verde en `bd788e2`) y 1 de `test_reinicio.py` (pide `--reinicio`).

**Estado final de la `api` (comprobado al terminar, 6-dic hacia las 00:06 UTC):**
- 0.1: `db`, `auth`, `simuladores`, `motor` y `api` *healthy*; `proxy` arriba.
- 0.2: `GET https://localhost:8443/v1/salud` → `200`.
- 0.3: `motor/salud` `listo`, 20 personas, `g-99503df178596f0b`, `demo-nocal-2026-11-26`, `opencv-5.1.0.95+yunet-2026may+sface-2021dec`. `docker inspect` del motor: `MOTOR_UMBRAL_ALTO` 0.363, `MOTOR_UMBRAL_BAJO` 0.28, `MOTOR_UMBRAL_VERSION` `demo-nocal-2026-11-26`. Igual a la línea base de la M-42.
- La `api` volvió a `infra/.env`: las 15 claves de `infra/.env` presentes en el entorno del contenedor tienen el mismo valor (comparadas por programa, sin imprimir valores). La `db` y `simuladores` también aparecen reiniciados por el arnés (volúmenes intactos: no hubo `down` ni `-v`).

Logs completos fuera del repositorio, en el scratchpad del TESTER (`m44\`).

### Lo que sigue

- El veredicto y el PR, con la orden del LEAD.
