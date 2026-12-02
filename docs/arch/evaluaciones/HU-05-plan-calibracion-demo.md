# Plan ARCH + TESTER — Umbrales faciales de la demo: no calibrados, con verificación de sanidad (HU-05)

- **Fecha:** 2026-11-26. Reemplaza la versión del 2026-11-25 (calibración de demo con 5 personas), que está en el historial de git.
- **Pedido por:** LEAD, a pedido del PM. Las decisiones salen de CONTRATO-HU-05 v1.5 (`ffa1af0`, punto 9 de las respuestas), aprobadas por el humano el 2026-11-26.
- **Por qué cambió:** solo hay **2 integrantes del equipo** cerca para fotografiar. Con 2 personas no se puede calibrar: hay una sola pareja de identidades para los impostores reales y los genuinos son de 2 personas (respuesta conjunta del TESTER y el ARCH, 25-nov).
- **Tipo:** plan, sin código. **No cambia el ADR-0004.** La calibración del ADR-0004 §3 (unas 20 personas) y la recalibración de producción (TECH-DESIGN, brecha 6) siguen pendientes.

## 1. Lo que decidió el humano (v1.5, punto 9)

| Tema | Decisión |
|---|---|
| Umbral alto | **0,363, NO CALIBRADO**: la referencia que publica OpenCV para SFace |
| Umbral bajo | Lo propone el ARCH con una justificación desde lo publicado para SFace, declarado **arbitrario**. Se revisa con la sanidad y vuelve al humano (sección 3) |
| Sanidad, no calibración | Solo hechos: scores genuinos, A contra B, contra SFHQ y cuántas búsquedas darían un candidato falso. **Ni FMR ni FNMR.** Nunca se presenta como calibración |
| Galería de la demo | Al menos 5 personas: las 2 con consentimiento y caras sintéticas de SFHQ. La cantidad la proponen el TESTER y el ARCH (sección 4) |
| Voluntarios que no son del equipo | Quedan como **mejora**. La precisión del ADR-0008 §2 que hace falta para ellos **no se redacta** hasta que el humano la pida |

**Consecuencia para TECH-DESIGN:** el criterio "Umbrales" (FMR ≤ 0,1 % y FNMR ≤ 5 % en el set de calibración) queda **sin cumplir** en la demo. Los umbrales de la demo son de referencia y arbitrarios, no medidos.

## 2. Lo que está publicado para SFace (consultado el 2026-11-26)

| Fuente | Qué dice |
|---|---|
| `opencv_zoo`, `models/face_recognition_sface/sface.py` (Apache 2.0) | `self._threshold_cosine = 0.363` y `self._threshold_norml2 = 1.128`. Mismo rostro si `cosine_score >= 0.363` o si `norml2_distance <= 1.128`. **No** dice de qué datos salen ni a qué tasa de falsos aceptados corresponden |
| `opencv_zoo`, README de `face_recognition_sface` | Exactitud de 0,9940 (SFace), 0,9942 (*block*) y 0,9932 (*quant*) con su herramienta de evaluación. **No nombra el conjunto de datos** ni da umbrales. Modelo `face_recognition_sface_2021dec.onnx`, Apache 2.0 |
| Tutorial de OpenCV, `tutorial_dnn_face` | **No se pudo leer** (403). Lo que diga queda NO VERIFICADO |
| Artículo de SFace (Zhong et al., IEEE TIP 2021, enlazado desde el README) | No se consultó |

**Lo que se deduce:** los dos umbrales publicados son **el mismo punto de operación**. Con vectores normalizados, la distancia L2 y el coseno cumplen d² = 2 − 2·cos. Entonces d = 1,128 equivale a cos = 1 − 1,128²/2 ≈ 0,364. **No hay un segundo punto publicado** que sirva de umbral bajo, ni una tasa de error asociada al primero. Cualquier umbral bajo es **arbitrario**, y por eso se declara así.

## 3. Umbral bajo propuesto (ARCH)

**Propuesta: `MOTOR_UMBRAL_BAJO` = 0,28, arbitrario.** Equivale a una distancia L2 de 1,20 entre vectores normalizados. La banda "No concluyente" queda entre 0,28 y 0,363.

**Por qué ese valor:**

1. **Qué error se evita.** Con un umbral alto sin calibrar, el error más caro es mostrar "Sin coincidencia en la lista consultada" a una persona que **sí** está en la lista pero con una captura difícil (luz, ángulo, lentes). Es un resultado negativo falso, el que más se acerca a lo que prohíbe la regla 7. Por eso conviene una banda **ancha**, que mande los casos dudosos a "No concluyente — verifique por otros medios".
2. **Qué error se tolera.** Una banda demasiado ancha haría que muchas búsquedas de personas que no están en la lista terminen en "No concluyente". Eso es molesto para el agente, pero no es un falso negativo.
3. **El número:** 0,08 debajo del umbral publicado (más o menos un 22 % de 0,363). Es un margen **elegido**, no derivado de ningún dato. Lo que lo confirma o lo corrige es la sanidad.

**Cómo se revisa con la sanidad** (2 personas, 2 días, de 10 a 12 fotos por día) **antes de volver al humano:**

| Si en la sanidad… | Entonces |
|---|---|
| Algún genuino (foto de prueba contra la galería de la misma persona) da **menos de 0,28** | Esa persona habría visto "Sin coincidencia". Se propone **bajar** el umbral bajo por debajo del genuino mínimo observado y se reporta cuántas fotos fueron |
| Algún genuino da entre 0,28 y 0,363 | Habría visto "No concluyente". Se reporta cuántas fotos fueron. No cambia nada, porque es el comportamiento buscado |
| Muchas búsquedas sin la persona correcta en la galería (sección 4, galerías sin A o sin B) o muchas comparaciones contra SFHQ caen **en la banda** | Habría demasiados "No concluyente". Se reporta la proporción y se considera **subir** el umbral bajo |
| Alguna comparación de una persona contra otra (A contra B, o contra SFHQ) da **0,363 o más** | Sería un candidato falso. Se reporta. El umbral alto no se toca, porque lo fijó el humano: vuelve al humano con el dato |

## 4. Galería de la demo (acordada por el TESTER y el ARCH, 26-nov)

- **20 personas: las 2 reales y 18 de SFHQ.** Es el tamaño que asume el ADR-0004 ("unas 20 personas") y su advertencia de N × FMR.
- **Aparte**, otras 60 o más caras de SFHQ que **no** entran a la galería se usan solo en la sanidad, como impostores por comparación. Se reportan como "contra sintéticos" y nunca como FMR, porque los sintéticos sesgan a la baja. **Corrección (2026-11-30):** el dato del TESTER (`66c0777`) mostró lo contrario para SFHQ contra SFHQ: 27 de 60 búsquedas en 0,363 o más. Los sintéticos de un mismo generador sesgan **al alza** ([evaluación](HU-05-impostores-sfhq.md)); siguen sin ser un FMR.
- **Fuera de línea, para la sanidad:** se corre también con una galería **sin B**, para probar a B como persona que no está en la lista, y otra **sin A**. Es el único caso con caras reales de "alguien que no está en la lista da un candidato". La galería de la demo lleva a las dos.
- **Licencia de SFHQ: VERIFICADA solo para la parte 1, que es CC0.** La vio el humano en la página de Kaggle el 2026-11-26 (dato del LEAD). Solo se usa la parte 1. Cualquier otra parte necesita su propia verificación antes de bajarla, con la misma regla del LEAD: solo CC0, MIT o dominio público. El ADR-0008 descartó en su momento los rostros generados por las licencias no comerciales de muchos generadores. Ninguna imagen va al repositorio.

## 5. Fotos y toma (se mantiene de la versión del 25-nov)

- **Por persona:** de 10 a 12 fotos por día en **2 días**, más **1 foto de galería** tipo ficha, que no entra en la sanidad. Ya no hay un set de calibración y otro de evaluación: los dos días son de **sanidad**, y se reportan por separado y juntos.
- **Piloto** de 2 o 3 fotos: un set aparte para comprobar el recorte de la opción (b). No cuenta para la sanidad.
- **Variación, encuadre, ajustes del S23, recortes en la PC (opción b, con la a de respaldo) y custodia:** igual que en la versión del 25-nov. Es decir: cámara trasera en 1x; rostro entre un cuarto y un tercio del ancho de la foto; JPEG; sin optimizador, HDR, fotos en movimiento ni ubicación; en la PC, rotar por EXIF, borrar el EXIF, reducir a la resolución de la app y recortar; las fotos salen solo por USB a `PRUEBAS_ROSTROS_DIR`, fuera del repositorio, y se borran con acta.
- **Sin consentimiento firmado no se toma ninguna foto**, ni siquiera las del piloto (ADR-0008 §2).
- **Corrección (2026-11-30, dato del humano):** las fotos reales **no** se tomaron con el S23 sino con la **cámara nativa de un Samsung S26 Ultra**, y la demo correrá en el S26 Ultra con captura por la app. Qué vale de la sanidad y qué falta antes de la demo está en la [evaluación de impostores](HU-05-impostores-sfhq.md), nota del 2026-11-30 (ADR-0019, punto 5).

## 6. Qué se reporta (informe de sanidad del TESTER)

- Por persona y por día: el mínimo, el máximo y la mediana de los genuinos contra su galería, y cuántas fotos quedan debajo de 0,28, entre 0,28 y 0,363, y por encima.
- A contra B: el score máximo.
- Contra SFHQ (las de fuera de la galería): el máximo, la mediana y cuántas comparaciones caen en la banda o por encima.
- Búsquedas contra la galería de la demo (1:N): cuántas darían un candidato que no es la persona, con la galería completa y con las galerías sin A y sin B.
- **Encabezado obligatorio:** "Umbrales de demo NO CALIBRADOS: el alto es la referencia de OpenCV y el bajo es arbitrario. Sanidad con 2 personas: no es una tasa de error ni vale fuera de esta demo." *(Reemplazado por el encabezado de la sección 6.1.)*

### 6.1 Tasas observadas por persona y día (M-31 B3, 2026-12-01)

La M-31 del LEAD (`8d2a96c`, encargo del PM aprobado por el humano) reemplaza el "ni FMR ni FNMR" de la sección 1: el informe suma **tasas observadas** como k/n. El ARCH confirma las definiciones de la M-31 con los ajustes de la tabla. Todo lo de arriba (mínimo, máximo, mediana y bandas) se sigue reportando.

**Encabezado literal** (las tres primeras oraciones son las de la M-31, sin cambios; se agregan dos):

> "Tasas observadas en una muestra de 2 personas. No son FMR ni FNMR calibrados. Los umbrales de la demo NO ESTÁN CALIBRADOS. El alto (0,363) es la referencia de OpenCV y el bajo (0,28) es arbitrario. Fotos del S26 Ultra con la cámara nativa, procesadas en la PC (K1): no miden la app ni otros teléfonos, y no valen fuera de esta demo."

**Reglas comunes:**

- Siempre **k/n** con el denominador a la vista, **por persona (P1, P2) y por día**, y además el total de los 2 días.
- **Regla de 3** solo cuando k = 0 **y n ≥ 30**: cota ≈ 3/n (95 %), marcada **"nominal: las comparaciones no son independientes (las mismas 2 personas)"**. Con k > 0 va solo k/n, sin intervalo. Con n < 30 va solo k/n con la nota "n < 30, sin cota" (precisado el 2026-12-01, M-32: con n = 6 la cota sería 50 % y no dice nada).
- **Nunca se suman** en una misma tasa comparaciones contra personas reales y contra SFHQ, ni comparaciones por par con búsquedas 1:N: cada una es su propia fila.

**Definiciones:**

| Tasa | Numerador k | Denominador n | Ajuste del ARCH a la M-31 |
|---|---|---|---|
| **Falla de captura** | Fotos que el **motor** rechaza por calidad (YuNet distinto de 1 rostro, nitidez, tamaño) | Fotos que **llegaron al motor**: las tomadas de esa persona ese día **menos** las perdidas en el procesamiento K1 (precisado el 2026-12-01, pedido del LEAD sobre `d3baae2`). La pérdida K1 va en su fila como k/tomadas | Las fotos que se pierden por el **procesamiento en la PC** (recorte de la opción b, EXIF, lectura) van en una **fila aparte**, "pérdida del procesamiento K1": no son una falla del sistema. La calidad de ML Kit en el teléfono no se mide aquí (K1 no usa la app) |
| **Falso rechazo — no llega a candidato** | Genuinos con score **< 0,363** | Genuinos válidos (los que pasaron la calidad) | Igual que la M-31. Se reporta **por separado** (a) contra la propia foto de galería y (b) en la búsqueda 1:N con el motor real (la persona no sale como candidato) |
| **Falso negativo — daría "Sin coincidencia"** | Genuinos con score **< 0,28** | Ídem | **Agregado.** Es el error que más se acerca a la regla 7 y el que decide si baja el 0,28 (sección 3). Es un subconjunto del anterior |
| **Falsa aceptación por par — reales** | Comparaciones de P1 contra la foto de galería de P2, y al revés, con score **≥ 0,363** | Esas comparaciones | Separada de las SFHQ |
| **Falsa aceptación por par — sintéticos** | Comparaciones de P1 o P2 contra cada SFHQ de fuera de la galería con **≥ 0,363** | Esas comparaciones | Fila aparte, con la leyenda "contra sintéticos; los sintéticos de un mismo generador sesgan al alza (sección 4)" |
| **Falsa aceptación por búsqueda 1:N** | Búsquedas en las que **alguno de los hasta 3 candidatos** (score ≥ 0,363) **no es la persona** | Búsquedas hechas | Por galería: completa (20), y **sin la persona que se busca** (las búsquedas de A, contra la galería sin A; las de B, contra la galería sin B; nunca sin las dos a la vez). En la galería sin la persona, **cualquier** candidato es falso |
| **No concluyente de una persona ausente** | Búsquedas con la galería sin esa persona cuyo máximo cae entre 0,28 y 0,363 | Ídem | **Agregado.** Es el dato que dice si conviene subir el 0,28 (sección 3, fila 3) |

### 6.2 Día 2 y subgrupo con lentes (M-32, 2026-12-01)

Hechos (M-32 del LEAD, `b0a2c16`): el día 2 se tomó el 1-dic de 22:53 a 22:57, **el mismo día que la galería** (`P1_GAL` y `P2_GAL`, 21:39 a 21:40), de noche y con luz artificial. P1, con el pelo suelto. P2, con **lentes** en `D2_P2_11` a `D2_P2_16` (6 de 20).

**(a) Mismo día que la galería: aparte y marcado.**

- Las genuinas del día 2 van en **su propia columna** (ya se reporta por día) con la marca **"mismo día que la galería (unos 75 min después): posible sesgo optimista"**. Cuando difieran, la columna lleva también las condiciones: "noche, luz artificial; P1 con el pelo suelto".
- El **total de los 2 días** se sigue mostrando, con la misma marca.
- **Para decidir el umbral bajo (sección 3) manda el día 1**, que es de otro día que la galería. El día 2 solo **suma** casos: si un genuino del día 2 da menos de 0,28, cuenta igual (un falso negativo con sesgo optimista es todavía más fuerte como señal). Si el día 2 sale mejor que el día 1, **no** se usa para justificar el 0,28.
- Las filas de impostores (por par y 1:N) no llevan esta marca: el sesgo de mismo día es de los genuinos.

**(b) Con y sin lentes: subgrupo de P2 con k/n propio.**

- En **todas** las filas de la §6.1 donde entra P2 del día 2 (falla de captura, falso rechazo, falso negativo, falsa aceptación por par reales y SFHQ, y 1:N), la columna "P2, día 2" se parte en **"P2 sin lentes" (14)** y **"P2 con lentes" (6, `D2_P2_11` a `D2_P2_16`)**, cada una con su k/n, y además el total de P2 del día 2.
- Las de P1 no se parten.
- El informe dice si la foto de galería `P2_GAL` es **con o sin lentes**: cambia la lectura (con lentes contra una galería sin lentes es el caso difícil).
- Con 6 fotos no se saca ninguna tasa: se reporta k/6, el score mínimo y el máximo, con la nota "n < 30, sin cota". Es un dato para la recomendación, no una conclusión.

## 7. Quién hace qué

| Rol | Tarea |
|---|---|
| Humano | Los consentimientos, la toma de las fotos, la custodia de la lista de códigos y la aprobación final del umbral bajo |
| DEV | La resolución de la app, la extracción por USB, el script del recorte de la (b) y los umbrales en `MOTOR_UMBRAL_ALTO`, `MOTOR_UMBRAL_BAJO` y `MOTOR_UMBRAL_VERSION`, marcados como de demo |
| TESTER | La galería con SFHQ, los scores y el informe de sanidad de la sección 6 |
| ARCH | Revisar el informe contra la sección 3, proponer el ajuste del umbral bajo y llevarlo al humano |
| PM | El instructivo de fotos, ajustado a 2 personas y 2 días |
