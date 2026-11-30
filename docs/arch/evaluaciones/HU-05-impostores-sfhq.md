# Evaluación ARCH: impostores de SFHQ por encima del umbral alto de la demo (HU-05)

- **Fecha:** 2026-11-30
- **Pedido por:** PM (ESCALA del LEAD), por el dato del TESTER en `66c0777` (`informes/TESTER-HU-05.md`, rama `hu-05`).
- **Rama:** `arch-sanidad-sfhq`, creada desde `hu-05` (`fe08414`). Sin push.
- **Tipo:** evaluación corta, sin código. **No toca los umbrales** (0,363 y 0,28 los fijó el humano, CONTRATO-HU-05 v1.5) ni ningún ADR. Las opciones las decide el humano.
- **Antecedente:** [plan de la demo no calibrada](HU-05-plan-calibracion-demo.md), sección 3: "Alguna comparación de una persona contra otra (A contra B, o contra SFHQ) da 0,363 o más → vuelve al humano con el dato". Este documento es esa vuelta.

## Decisión (humano, 2026-11-30, informada por el PM)

**Aprobados los puntos abiertos 1, 2 y 3:** se adelanta la sanidad con las 2 personas antes de decidir sobre el umbral alto; el TESTER corre las tres pruebas de PC; y mientras tanto la demo no usa caras de SFHQ como "persona que no está en la lista". **El punto 4** (mensaje de la sección d en el guion de la demo) **queda pendiente, sin aprobar.** Los umbrales no cambian.

## El dato

60 caras de SFHQ parte 1 que no están en la galería ni en ningún set, cada una recortada con YuNet en la PC (no con ML Kit) y puesta en un lienzo de 720 × 1280, comparadas con el **motor real** contra la galería de la demo de **18 caras de SFHQ** (`g-4b11b1f52ea7e2b7`, umbrales `demo-nocal-2026-11-26`). El score de cada búsqueda es el **máximo** contra las 18 (`services/motor/app/main.py:161-163`).

| Mínimo | Mediana | Máximo | Debajo de 0,28 | En la banda (0,28 a 0,363) | En 0,363 o más |
|---|---|---|---|---|---|
| 0,1847 | 0,3513 | 0,5306 | 13 | 20 | **27 (45 %)** |

Con los umbrales de la demo, **27 de 60 búsquedas de alguien que no está en la lista darían "Posible coincidencia — requiere revisión"**, y solo 13 darían "Sin coincidencia en la lista consultada". El único genuino medido (`r2_candidato.jpg`, otra toma de `SIM-P-0001`) dio 0,9655.

**Corrección a mi plan:** en la sección 4 del plan escribí que los sintéticos "sesgan a la baja" la tasa de candidatos falsos. **El dato dice lo contrario** para SFHQ contra SFHQ: la sesgan **al alza**, y mucho. Lo corrijo aquí y lo anoto en el plan cuando el humano decida.

## (a) Por qué salen tan altos

Ordenado de lo que más pesa a lo que menos, según la evidencia que hay. Ninguna causa está aislada todavía: la sección "Cómo separar las causas" dice cómo hacerlo en la PC, sin fotos nuevas.

| Causa | Qué tanto explica | Evidencia |
|---|---|---|
| **1. Es una búsqueda 1:18, no una comparación 1:1.** El score es el máximo de 18 comparaciones, y el máximo de 18 valores es mucho más alto que uno típico | Mucho, pero no todo | `main.py:161-163`. Si cada comparación suelta tuviera una probabilidad *p* de pasar 0,363 y fueran independientes, 45 % por búsqueda equivaldría a *p* ≈ 3 % por comparación (1 − 0,55^(1/18)). No son independientes (son las mismas 18 caras), así que es solo un orden de magnitud. **Aun así, 3 % por comparación es alto** para un punto de operación de verificación |
| **2. SFHQ contra SFHQ: caras del mismo generador, parecidas entre sí.** SFHQ se generó con un modelo de la familia StyleGAN. Las caras de un mismo generador comparten estilo (encuadre, pose frontal, iluminación pareja, piel y fondo limpios, el "promedio" del espacio latente), y un reconocedor entrenado con fotos reales las ve más parecidas entre sí que a dos personas reales cualesquiera | Probablemente la causa principal del exceso sobre lo esperable | **Hipótesis, NO VERIFICADA aquí.** Es coherente con que un genuino dé 0,97 y los impostores una mediana de 0,35: la separación existe, pero los impostores están corridos hacia arriba. Se separa con la prueba 2 de abajo |
| **3. 0,363 no es un umbral de baja tasa de falsos aceptados.** Es el punto de operación que publica `opencv_zoo` sin decir de qué datos sale ni a qué tasa corresponde; viene acompañado de una exactitud de 0,994 en una herramienta de evaluación que no nombra el conjunto. Un umbral elegido por exactitud equilibra falsos aceptados y falsos rechazos, no los minimiza | Medio: hace que cualquier población "difícil" lo cruce | Plan, sección 2 |
| **4. SFace es un modelo chico.** Pensado para correr rápido, separa peor que los modelos grandes cuando las caras se parecen | Bajo a medio | Modelo `face_recognition_sface_2021dec.onnx` (ADR-0004). Sin una medición propia |
| **5. Recorte con YuNet en lugar de ML Kit y lienzo de 720 × 1280** | Bajo | El motor vuelve a detectar con YuNet y **alinea** con los 5 puntos (`alignCrop` a 112 × 112, `services/motor/app/vision.py:80`), el mismo preprocesamiento con el que se entrenó SFace. El recorte de la app solo cambia cuánto margen hay alrededor. El genuino de 0,9655 muestra que la cadena funciona. Que con la caja de ML Kit dé lo mismo es NO VERIFICADO, pero no explicaría un 45 % |
| **6. JPEG** | Despreciable | 0,1847 antes de guardar como JPEG y 0,1921 después (informe del TESTER) |

**No es un error del motor:** la alineación es la de SFace, el coseno es el de OpenCV (`FR_COSINE`) y el genuino da 0,97.

## (b) ¿Es representativo para personas reales?

**No como tasa, y en las dos direcciones hay que tener cuidado:**

1. **Para la población real, probablemente exagera.** Si la causa 2 pesa lo que parece, dos personas reales distintas se parecerán menos entre sí, para SFace, que dos caras de SFHQ. Pero **no hay ningún dato real** que lo confirme (la única pareja real es A contra B, todavía sin medir).
2. **Para la demo, sí es representativo de una parte.** La galería de la demo es 18 SFHQ + 2 reales. Si en la demo alguien muestra a la cámara una cara de SFHQ que no está en la lista (impresa o en una pantalla), **le pasaría esto mismo**.
3. **Lo que la demo va a vivir de verdad no está medido:** una persona real que **no** está en la lista (por ejemplo, un asistente del MININTER) contra 18 SFHQ + 2 reales. Esa es la pregunta que importa, y su respuesta puede estar en cualquier lado: más baja (las caras reales no tienen el estilo de SFHQ) o igual de alta.
4. **Nunca es un FMR** (plan, sección 1): 60 búsquedas, caras sintéticas, una sola galería.

## (c) Opciones para la demo

Ninguna toca los umbrales sin la decisión del humano. Los tiempos son estimados.

| Opción | Qué es | A favor | En contra | Costo |
|---|---|---|---|---|
| **1. Mantener 0,363** | Nada cambia | Es la referencia publicada; no se ajusta un umbral sobre caras sintéticas (eso sería calibrar con el conjunto equivocado) | Con caras de SFHQ como "persona que no está", casi la mitad da "Posible coincidencia". Si una persona real que no está da algo parecido, la demo muestra falsas alarmas. Las salva la revisión humana (regla 4), pero se ven | 0 |
| **2. Subir el umbral alto** | Por ejemplo, a **0,55**: por encima del máximo observado (0,5306) con un margen chico | Ninguna de las 60 daría candidato; pasarían a "No concluyente" o "Sin coincidencia", nunca a un negativo por error (regla 7) | **El costo en falsos rechazos no se puede estimar**: solo hay un genuino, y es la misma foto recortada (0,97, trivial). Fotos reales de otro día, con otra luz o contra una foto tipo ficha suelen dar scores bastante más bajos que eso (NO VERIFICADO con SFace en este proyecto). Las 2 personas reales podrían quedar en "No concluyente" frente al MININTER, que es justo lo que la demo quiere mostrar como "Posible coincidencia". Además, sería **calibrar sobre sintéticos**, contra el ADR-0004 §3. Con 60 búsquedas y 0 casos por encima, la cota de la regla de 3 sigue siendo de hasta un 5 % por búsqueda | Un cambio de `.env` (DEV), pero **solo** después de la opción 4 |
| **3a. Galería con menos SFHQ** | Por ejemplo, 8 en lugar de 18 | Menos comparaciones por búsqueda: con ~3 % por comparación, de ~45 % bajaría a ~22 % (estimación gruesa) | Sigue alto. Se aleja del tamaño que asume el ADR-0004 ("unas 20 personas"); la demo se ve más chica | 1 a 2 h del TESTER (rehacer la galería y la sanidad en la PC) |
| **3b. Galería de otro generador** | Caras sintéticas de otra fuente | Si la causa 2 es "parecidas entre sí dentro de SFHQ", mezclar fuentes la reduce | Licencia: solo CC0, MIT o dominio público, que el humano verifica (plan, sección 4). Otro generador de la familia StyleGAN probablemente tenga el mismo problema. No resuelve la pregunta de las personas reales | 0,5 a 1 día del TESTER + la verificación de licencia del humano |
| **3c. Galería de SFHQ elegida para ser diversa** | Elegir las 18 de SFHQ que más se diferencian entre sí (por ejemplo, ningún par de la galería por encima de 0,25) | Sin licencias nuevas; reduce los "parecidos" dentro de la galería | Que reduzca los candidatos falsos de una cara de fuera es NO VERIFICADO: lo dice la sanidad de nuevo | 1 a 2 h del TESTER |
| **4. Adelantar la sanidad con las 2 personas** | Correr ya la parte de personas reales del plan (sección 6): genuinos de A y B en 2 días, A contra B, A y B contra las 18 SFHQ, y las búsquedas con las galerías sin A y sin B | **Es lo único que mide lo que la demo va a vivir**: cuánto dan los genuinos reales (el costo de subir el umbral) y cuánto dan las personas reales contra SFHQ (el riesgo de falsas alarmas con asistentes reales) | Necesita la sesión de fotos con las 2 personas (consentimientos ya firmados, según el estado del PM) y el S23 | Medio día de sesión + 2 h del TESTER para el informe |

**Recomendación ARCH:** la **opción 4 primero, y ninguna decisión de umbral antes**, más dos pruebas de PC del TESTER que no necesitan fotos nuevas (abajo). Con esos datos:

- Si las personas reales contra SFHQ quedan **bajo 0,28** y los genuinos reales **sobre 0,363**: se **mantiene 0,363** (opción 1) y en la demo **no se usan caras de SFHQ como "persona que no está"**: ese papel lo hace una persona real.
- Si las personas reales contra SFHQ **también cruzan 0,363**: se vuelve al humano con los genuinos reales en la mano para decidir entre subir el alto (2), achicar o diversificar la galería (3a o 3c), o aceptar las falsas alarmas y mostrarlas como lo que son (sección d).

### Cómo separar las causas (PC, sin fotos nuevas, 1 a 2 h del TESTER)

1. **La matriz completa:** las 60 × 18 comparaciones sueltas, no solo el máximo. Da la distribución por comparación (causa 1 frente a las demás) y si hay caras de la galería que "atraen" a muchas de fuera (si 2 o 3 de las 18 explican la mayoría de los 27, la opción 3c sirve).
2. **Dentro de la galería:** los 153 pares de las 18 caras entre sí. Si muchos pasan 0,363, SFHQ es parecida entre sí (causa 2).
3. **Con el set de sanidad de 70** (`sanidad\sfhq\`), el que pide el plan, y no solo con las 60 de búsqueda: el mismo informe con el script del TESTER.

En el repositorio van solo números y nombres de archivo, como hasta ahora.

## (d) Qué diría la demo frente al MININTER

La demo **no** tiene que esconder este dato: es el mejor argumento de por qué el sistema está diseñado como está. Propuesta de mensaje (lo ajustan el PM y el humano):

1. **"Los umbrales de esta demo no están calibrados."** Son la referencia pública del modelo y un margen arbitrario. Se dice en voz alta y figura en la pantalla de versión o en la bitácora (`version_umbral = demo-nocal-2026-11-26`).
2. **"Con caras sintéticas muy parecidas entre sí, el sistema da muchas posibles coincidencias falsas."** Por eso la app nunca dice "identificado": dice "Posible coincidencia — requiere revisión", y **nada pasa sin que una persona distinta lo revise** (regla 4, ADR-0003). Un candidato falso en la demo se puede mostrar como el caso para el que existe la revisión.
3. **Por eso producción necesita una calibración real** con las fotos de referencia del MININTER (PA #40): cuántas fotos hay de cada persona, de qué fuente y con qué calidad. Lo que se vea en la demo no vale como tasa de error.
4. **Lo que la demo no puede decir:** ninguna cifra de "precisión" ni de "falsos positivos" como si fuera una medida del sistema. El 45 % es un dato de sanidad con caras sintéticas, no una tasa.

**Riesgo si no se hace nada:** que en la demo un asistente que no está en la lista vea "Posible coincidencia" con una cara sintética, sin que nadie lo haya anticipado. Contado antes, es una prueba del diseño; descubierto en vivo, es una mala impresión.

## Revisión 2026-11-30: las tres pruebas de PC (M-15, TESTER `a6fb126`)

**Fuente:** `informes/TESTER-HU-05.md`, sección M-15 (rama `hu-05`). Las bandas por búsqueda salen del motor real; las comparaciones sueltas se calcularon en la PC con la misma cadena y los mismos modelos, con una desviación de hasta 0,025 frente al motor (mediana 0,0055). Son datos contra sintéticos, no tasas.

| Prueba | Comparaciones sueltas en 0,363 o más | Búsquedas (motor real): candidato / banda / sin coincidencia | Máximo |
|---|---|---|---|
| 1. 60 de fuera × 18 | 41 de 1 080 (**3,8 %**) | 26 / 23 / 11 (**43 %** con candidato falso) | 0,5324 |
| 2. Pares dentro de la galería (153) | 7 de 153 (**4,6 %**) | — | 0,4710 |
| 3. Sanidad de 70 × 18 | 51 de 1 260 (**4,0 %**) | 30 / 28 / 12 (**43 %**) | 0,5085 |

### Contra las causas de la sección (a)

1. **Causa 1 (máximo de 18): confirmada, y explica el paso de "pocas" a "casi la mitad".** Con 3,8 a 4,0 % por comparación suelta, 18 comparaciones independientes darían de 50 a 53 % de búsquedas con candidato; se observa 43 %, algo menos porque las comparaciones no son independientes. Mi estimación de "~3 % por comparación" quedó corta por poco: es **~4 %**.
2. **Causa 2 (SFHQ parecida entre sí): reforzada, pero no aislada.** Los pares **dentro** de la galería (4,6 %) cruzan 0,363 en la misma proporción que las caras de fuera contra la galería (3,8 a 4,0 %). El fenómeno es de la población SFHQ entera, no de las caras de búsqueda ni de un recorte. Lo que **no** se puede separar con sintéticos es la causa 3 (0,363 es un umbral permisivo para SFace en cualquier población): para eso hace falta el mismo número con personas reales (abajo).
3. **Las dos tandas coinciden** (60 y 70 caras distintas: 43 % y 43 %; 3,8 % y 4,0 %). El dato es estable: no es una muestra desafortunada.
4. **Concentración: parcial.** Tres caras (`SIM-P-0008`, `0013` y `0018` en la prueba 1; `0001`, `0008` y `0018` en la 3) ganan cerca de la mitad de las búsquedas con candidato, y son también las de los pares internos más altos. Pero 13 y 15 de las 18 caras ganan alguna.

### Contra el plan, sección 3

| Fila del plan | ¿Se cumple? | Qué corresponde |
|---|---|---|
| Comparación contra SFHQ en 0,363 o más → vuelve al humano | **Sí** (41 y 51 sueltas; 26 y 30 búsquedas) | Ya volvió al humano (puntos 1 a 3 aprobados). **El umbral alto no se toca hasta la sanidad con las 2 personas** |
| Muchas comparaciones contra SFHQ en la banda → considerar **subir** el bajo | **Sí, por búsqueda** (23 de 60 y 28 de 70, ~40 %); por comparación suelta, 7,5 a 9,5 % | **No propongo subir el 0,28 ahora.** Subirlo convierte "No concluyente" en "Sin coincidencia", que es la salida más peligrosa si se equivoca, y no hay genuinos reales para saber cuánto margen hay por abajo. Se revisa con la sanidad de las 2 personas |
| Genuinos bajo 0,28 o en la banda | Sin datos (falta la sanidad real) | — |

### Contra las opciones de la sección (c)

- **3a (galería con menos SFHQ):** con ~4 % por comparación, 8 caras darían del orden de 27 % de búsquedas con candidato falso. **Sigue alto; no la recomiendo.**
- **3c (galería diversa):** sacar las 3 caras que más atraen y las de los 7 pares internos bajaría algo, pero con 13 a 15 caras que ganan alguna búsqueda y ~4 % por comparación en todas, quedaría del orden de 40 %. **No resuelve.** Si el humano la quiere ver con números, el TESTER la simula sobre las matrices que ya tiene, sin correr nada nuevo (unos 30 minutos).
- **2 (subir el alto):** el máximo suelto de las 130 búsquedas es 0,5324, así que 0,55 seguiría limpiando todas las observadas. El costo en genuinos sigue sin saberse.
- **4 (sanidad con las 2 personas):** sigue siendo la que decide. Las pruebas de PC le agregan **una medición concreta** que conviene que la sesión deje: **A y B contra cada una de las 18 SFHQ, comparación por comparación** (36 por foto de prueba), para compararla con el ~4 % de SFHQ contra SFHQ:
  - Si las personas reales contra SFHQ dan muy por debajo de 4 % por comparación (y ninguna búsqueda con candidato), la causa 2 queda confirmada, y 0,363 con personas reales delante de la cámara es razonable para la demo (opción 1, sin SFHQ como persona ausente, como ya decidió el humano).
  - Si dan parecido a 4 %, el problema es el umbral (causa 3), no SFHQ, y vuelve al humano con los genuinos reales para la opción 2.

**Una nota para la demo, sin cambio de decisión:** como hay pares internos de la galería en 0,363 o más (por ejemplo, `SIM-P-0008` con `0018`), una búsqueda de una de esas caras puede mostrar más de un candidato (el motor lista hasta 3 sobre el umbral). Es el comportamiento del contrato, y es otro ejemplo de por qué la revisión humana es obligatoria. No afecta a las 2 personas reales salvo que la sanidad diga otra cosa.

**Conclusión:** las pruebas confirman la evaluación y **no cambian la recomendación**: ninguna decisión de umbral hasta la sanidad con las 2 personas, que tiene que reportar también las comparaciones sueltas de A y B contra las 18 SFHQ.

## Nota preliminar 2026-11-30: día 1 de las 2 personas contra SFHQ (M-26, TESTER `cb6c203`)

**No es la sanidad** (falta el día 2, los genuinos de los dos días y A contra B) y **no decide ningún umbral**: la recomendación final va con la sanidad, el 3-dic. Fuente: `informes/TESTER-HU-05.md`, sección "Día 1 contra SFHQ" (rama `hu-05`). Las bandas salen del motor real; las comparaciones sueltas, de la PC (desviación de hasta 0,014 frente al motor).

| | Comparaciones sueltas en 0,363 o más | En la banda | Máximo suelto | Búsquedas (motor): candidato / banda / sin coincidencia |
|---|---|---|---|---|
| P1 (12 fotos × 18 SFHQ) | **0 de 216** | 4 (1,9 %) | 0,2938 | **0** / 2 / 10 |
| P2 (10 fotos × 18 SFHQ) | **0 de 180** | 0 | 0,2692 | **0** / 0 / 10 |
| *SFHQ contra SFHQ (M-15)* | *3,8 a 4,6 %* | *7 a 9,5 %* | *0,5324* | *~43 % con candidato* |

**Lectura preliminar del ARCH:**

1. **Va en la dirección de la primera rama de la revisión anterior:** las personas reales contra SFHQ quedan **muy por debajo** de SFHQ contra SFHQ. Con la proporción de SFHQ (~4 %) se habrían esperado unas 16 comparaciones sueltas en 0,363 o más entre las 396, y hubo 0; ninguna pasa siquiera 0,30. Esto **apoya la causa 2** (SFHQ es parecida entre sí) por encima de la causa 3 (0,363 permisivo en general) **para estas dos personas**.
2. **Por qué no alcanza todavía:**
   - **Son 2 identidades.** Las 22 fotos y las 396 comparaciones no son independientes: la unidad real es la persona. No dice cómo le iría a un asistente cualquiera del MININTER, y nunca es un FMR.
   - **Es un solo día.** El día 2 puede cambiar la luz, la ropa o el peinado.
   - **Falta el otro lado:** los genuinos de A y B contra su propia galería. Sin ellos no se sabe si 0,363 deja pasar a las personas que sí están en la lista (falsos rechazos), que es la otra mitad de la decisión.
   - Falta A contra B, la única pareja real.
3. **P1 se acerca más que P2** (2 de 12 búsquedas en la banda, máximo 0,294). Para una persona que no está en la lista, "No concluyente — verifique por otros medios" es una salida admisible (no es un negativo por error ni un candidato falso), así que no pide nada por ahora. Se mira de nuevo con el día 2.
4. **Si el día 2 y los genuinos acompañan,** la recomendación del 3-dic se inclinaría por **mantener 0,363 en la demo** (opción 1), con personas reales delante de la cámara y sin caras de SFHQ como "persona que no está" (como ya decidió el humano). Esto es una tendencia, **no una recomendación**.

## Nota 2026-11-30: las fotos reales son del S26 Ultra con su cámara nativa (corrección del humano)

**El hecho (humano, vía PM):** todas las fotos reales (piloto, mini piloto, controles y día 1, y las que vienen: galería `P1_GAL` y `P2_GAL` y día 2) se tomaron con la **cámara nativa de un Samsung S26 Ultra**, no con el S23. El S23 es el teléfono de desarrollo (app y sesión por `adb`, capturas de 1280 × 720). **La demo, con el APK descargable, correrá en el S26 Ultra.** El plan (sección 5) decía "ajustes del S23": queda corregido allí.

**La regla (ADR-0019, punto 5):** los umbrales valen solo para la configuración con la que se fijaron; un cambio de **cámara o resolución de captura** o de **preprocesamiento** (detección, alineación o recorte, en la app o en el motor) obliga a recalibrar antes de usarlos. En la demo no hay calibración (0,363 es la referencia de OpenCV y 0,28 es arbitrario), así que lo que la regla protege aquí es **la sanidad**: dice si esos dos números son razonables **para una configuración concreta**. Hay tres configuraciones distintas:

| | Cámara y captura | Resolución | Recorte | Para qué |
|---|---|---|---|---|
| **K1. Sanidad** (M-26 y lo que viene) | S26 Ultra, **app de cámara nativa** (con todo su procesamiento de imagen) | La del S26, **reducida en la PC** a la de la app | Regla de la app, con la caja de **YuNet** en la PC | Datos de sanidad |
| **K2. Bloque del 5-dic** | S23, **captura en vivo por la app** (plugin `camera`) | 1280 × 720 | Regla de la app, con la caja de **ML Kit** en el teléfono | Prueba del flujo |
| **K3. Demo** | S26 Ultra, **captura en vivo por la app** | La que dé el plugin en el S26 (NO VERIFICADA) | Regla de la app, con ML Kit en el S26 | Lo que verá el MININTER |

Ninguna de las tres es igual a otra. La galería (`P1_GAL`, `P2_GAL`, con la cámara nativa) es otro factor: es la "foto de referencia", y que sea de mejor calidad que la consulta es lo esperable (en producción serán fotos de DNI o de fichas, PA #40). **Se mantiene igual en las tres**, y está bien que así sea.

### (a) Qué vale del dato M-26 y de la sanidad que viene

1. **Vale como dato de K1, con su etiqueta.** El informe de sanidad tiene que decir en el encabezado "cámara nativa del S26 Ultra, reducida en la PC, recorte con YuNet", además del "NO CALIBRADOS" de siempre.
2. **El lado de los impostores probablemente se transfiere; NO VERIFICADO.** Que las personas reales queden muy por debajo de SFHQ contra SFHQ (0 de 396 contra ~4 %) depende sobre todo del modelo y de las caras de SFHQ, no de la cámara. Una captura peor suele bajar los scores de la misma persona mucho más de lo que sube los de dos personas distintas. La conclusión de la M-26 (el problema es SFHQ parecida entre sí, no 0,363 en general) **sigue en pie como tendencia**.
3. **El lado de los genuinos es optimista para la demo.** La cámara nativa del S26 hace procesamiento de varios cuadros, enfoque y nitidez que el plugin de la app no hace, y reducir una foto grande en la PC da una imagen más limpia que una captura de 1280 × 720. Lo más probable es que, con captura por la app, **los scores de la misma persona salgan más bajos que en la sanidad**. Entonces la sanidad responde "¿hay falsos rechazos con buenas fotos?", **no** "¿los habrá en la demo?". Si la sanidad ya muestra genuinos en la banda, en la demo habrá más.
4. **Lo que no cambia:** el método, los scripts, la galería y las comparaciones contra SFHQ (ADR-0019, punto 5: "se rehacen las fotos y los números, no el método").

### (b) Qué implica para el bloque del 5-dic (S23, captura en vivo)

1. **El bloque prueba el flujo, no los umbrales.** K2 no está cubierta por la sanidad. Un resultado de P1 o P2 en la banda durante el bloque **no** es una falla del contrato ni un dato para cambiar el umbral: es un dato de K2.
2. **Propuesta (la decide el LEAD con el TESTER): sumar al bloque un registro corto de K2**, sin guardar imágenes: unas 5 capturas por la app de P1 y de P2, y anotar el `score_max` y la banda de cada una desde la respuesta o la bitácora (las capturas se borran como siempre, ADR-0008). Unos 15 a 20 minutos. Sirve para ver, antes del S26, **cuánto bajan los genuinos con captura por la app** frente a K1.
3. **Nada más cambia en el bloque:** H7 y H8 (telemetría) y las pruebas R siguen igual.

### (c) Qué hace falta antes de mostrar la demo en el S26 Ultra

**Una verificación de K3 en el S26, con captura por la app**, después del bloque y antes de la demo. Por la regla del ADR-0019, **los umbrales de la demo no se usan frente al MININTER sin este paso**.

| Paso | Qué | Se espera |
|---|---|---|
| 1. Instalación | El **APK de release** descargable, instalación limpia. Primer uso en modo avión: ML Kit detecta el rostro y lee una placa `ZZ…` | Funciona (variante empaquetada) |
| 2. Resolución real | Ancho y alto de la captura que llega a la API (solo los números, sin la imagen) | Saber qué da el plugin en el S26 (¿1280 × 720 u otra?). Si cambia la resolución, también cambia el recorte |
| 3. Genuinos por la app | P1 y P2: unas 10 capturas cada uno, con la luz y el encuadre del lugar de la demo si se conoce | `score_max` y banda de cada una. Ver cuántas caen en la banda o debajo de 0,28 |
| 4. Persona que no está | P1 contra una galería sin P1 y P2 contra una sin P2 (una versión de galería aparte, que arma el TESTER), unas 5 capturas cada uno | Ningún candidato. Banda o sin coincidencia |
| 5. Comparar con K1 | El TESTER pone los números de K3 al lado de los de la sanidad | Si los genuinos de K3 bajan mucho, o algún impostor llega a 0,363, **vuelve al humano** antes de la demo |
| 6. Etiqueta | Que la versión de umbral y la bitácora digan con qué configuración se verificó | Lo decide el humano: seguir con `demo-nocal-2026-11-26` o una versión nueva que nombre al S26 (ADR-0019, punto 5, trazabilidad) |

- **Quién:** el humano y las 2 personas con consentimiento (ADR-0008), el DEV para la instalación y la galería aparte, y el TESTER para el registro y la comparación. El ARCH revisa el resultado.
- **Costo estimado:** medio día con el S26 y las 2 personas, más 1 a 2 horas del TESTER.
- **Opcional:** una corrida corta de PCAPdroid en el S26 con el APK de release, para confirmar que el único destino de Google sigue siendo `firebaselogging.googleapis.com`. Lo del 25-nov se verificó en el S23 con el APK de depuración, y la información por escrito a los agentes (PA #31) describe ese envío.

**Sin decisión de umbrales:** la recomendación final sigue yendo con la sanidad (K1), y ahora se le suma una condición: **antes de la demo se confirma en K3.**

## Puntos abiertos (deciden el humano y el PM)

1. ¿Se adelanta la sanidad con las 2 personas (opción 4) antes de decidir sobre el umbral alto?
2. ¿El TESTER corre ya las tres pruebas de PC (matriz completa, pares dentro de la galería y set de sanidad de 70)?
3. Mientras tanto, ¿la demo evita usar caras de SFHQ como "persona que no está en la lista"?
4. ¿Se incorpora el mensaje de la sección (d) al guion de la demo?
