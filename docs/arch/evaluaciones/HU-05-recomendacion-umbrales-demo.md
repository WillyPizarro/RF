# Recomendación ARCH — Umbrales de la demo después de la sanidad (HU-05)

- **Rol / fecha:** ARCH, 2026-12-02. Pedido del LEAD tras la sanidad (TESTER `9a88ba8`, `informes/TESTER-HU-05.md`, sección "Sanidad con las 2 personas"; LEAD `307a24d`).
- **Base:** [plan de la demo](HU-05-plan-calibracion-demo.md) §3 (reglas de revisión del umbral bajo), §6.1 y §6.2 (cómo se cuentan las tasas); [evaluación de impostores SFHQ](HU-05-impostores-sfhq.md) (nota K1, K2 y K3); ADR-0004, ADR-0019 punto 5.
- **Decisión del humano (2026-12-02, vía el LEAD, M-33 del ENCARGO-HU-05, `0609de1` en `hu-05`): OPCIÓN A.** Se mantienen 0,363 y 0,28, NO CALIBRADOS, sin cambios en el `.env`, el motor ni R2. En el guion, una persona ausente con "No concluyente" se presenta como comportamiento prudente. Se revisa si K2 (5-dic) o K3 dan un genuino menor que 0,363 o que 0,28, o un candidato falso (sección 5).
- **Encabezado que aplica a todo lo que sigue:** tasas observadas en una muestra de 2 personas. No son FMR ni FNMR calibrados. Los umbrales de la demo **NO ESTÁN CALIBRADOS**: el alto (0,363) es la referencia de OpenCV y el bajo (0,28) es arbitrario. Fotos del S26 Ultra con la cámara nativa, procesadas en la PC (K1): no miden la app ni otros teléfonos.

## 1. Recomendación

**Mantener los dos umbrales de la demo: alto 0,363 y bajo 0,28, los dos NO CALIBRADOS.** Se revisan otra vez con los datos de K2 (bloque del 5-dic en el S23, por la app) y de K3 (S26 con el APK de release del VPS), con los disparadores de la sección 5.

## 2. Qué mostró la sanidad

| Hecho | Dato (informe del TESTER) |
|---|---|
| Genuinos contra su galería | 58 de 58 en 0,363 o más. Mínimo 0,580 (P2, día 1); P1 día 1, mínimo 0,643 |
| Búsqueda 1:N con el motor real | 58 de 58 dan `candidato`, y es la persona correcta |
| Falso negativo (< 0,28) | 0/58 |
| Falsa aceptación | 0 en todas las filas: par real 0/58 (máximo 0,142), contra las SFHQ de la galería 0/1044, contra las 70 SFHQ de fuera 0/140, 1:N con la galería completa 0/58, 1:N sin la persona 0/58 |
| Falla de captura del motor | 0/58. Pérdida del procesamiento K1: 2/60 |
| **No concluyente de persona ausente** | **P1: 19/28** (día 1: 3/12; día 2: 16/16). P2: 0/30 |
| P2 con lentes | 6 de 6 en 0,363 o más (de 0,696 a 0,755). n < 30: sin tasa |

**Lo que aporta el ARCH** (cálculo sobre el CSV de scores del TESTER, `sanidad-comparaciones.csv`, fuera del repositorio; solo números):

- En las búsquedas de P1 con la galería sin P1, el máximo lo da **una misma cara sintética, `SIM-P-0017`, en 22 de 28** (y en las 16 del día 2). Es un "parecido" puntual de la galería, no algo general: P2 no lo tiene (máximo 0,279).
- Día 1 (el que manda, §6.2): el máximo de P1 ausente es **0,294**. Día 2 (de noche, luz artificial, pelo suelto, mismo día que la galería): de 0,300 a 0,346.
- Cuántas búsquedas de P1 ausente quedarían en "No concluyente" con cada umbral bajo:

| Umbral bajo | Día 1 | Día 2 | Total | Ancho de la banda |
|---|---|---|---|---|
| **0,28 (actual)** | 3/12 | 16/16 | 19/28 | 0,083 |
| 0,30 | 0/12 | 15/16 | 15/28 | 0,063 |
| 0,32 | 0/12 | 11/16 | 11/28 | 0,043 |
| 0,34 | 0/12 | 1/16 | 1/28 | 0,023 |
| 0,35 | 0/12 | 0/16 | 0/28 | 0,013 |

## 3. Por qué mantener el 0,28

1. **El error que se ve es el que el plan acepta.** Que una persona que no está en la lista dé "No concluyente — verifique por otros medios" es molesto, pero no es un falso negativo ni un candidato falso (plan §3, punto 2). No hubo ningún candidato falso ni ningún "Sin coincidencia" de una persona que sí está.
2. **Para limpiar el día 2 hay que subir hasta 0,35**, y la banda casi desaparece (0,013). Eso quita la red de seguridad justo cuando lo que falta medir es lo más incierto: la captura por la **app** (720p, ML Kit), en el S23 (K2) y en el S26 con release (K3). Los genuinos de K1 son optimistas: cámara nativa a resolución completa, buena luz y, en el día 2, el mismo día que la galería.
3. **Subir a 0,30** solo limpia el día 1 (que ya da 3/12) y deja el día 2 casi igual (15/16): poca ganancia.
4. **Lo que causa el 19/28 es la composición de la galería** (una cara parecida) **más las condiciones del día 2**, no el umbral. En producción tampoco se elige quién está en la lista, así que este comportamiento es realista.
5. **No se recomienda sacar `SIM-P-0017` de la galería** para que la demo "se vea mejor": escondería un comportamiento real e invalidaría la sanidad ya corrida, que se hizo con esta galería (M-30, `g-99503df178596f0b`).

**Umbral alto:** los datos no piden cambiarlo (0 falsos candidatos; el genuino mínimo es 0,58 y el impostor máximo, 0,346). Lo fijó el humano y se queda en 0,363.

## 4. Opciones para el humano

| Opción | Qué cambia | A favor | En contra |
|---|---|---|---|
| **A. Mantener 0,363 / 0,28** (recomendada) | Nada | Red de seguridad ancha mientras la app no está medida (K2, K3) | Una persona ausente parecida a alguien de la lista dará "No concluyente" a menudo (P1: 19/28) |
| B. Bajo a 0,30 | `MOTOR_UMBRAL_BAJO` y `MOTOR_UMBRAL_VERSION` (DEV, por contrato) | Día 1 de P1 ausente: 0/12 | Casi no cambia el día 2 (15/16); achica la banda sin dato de la app |
| C. Bajo a 0,35 | Ídem | P1 ausente: 0/28 | La banda casi no existe; una captura difícil por la app podría ir directo a "Sin coincidencia" (lo más cercano a la regla 7) |

## 5. Cuándo se vuelve a revisar

Vuelve al humano, vía el PM, si en **K2** (5-dic) o en **K3**:

- algún genuino da **menos de 0,363** (no llega a candidato) o **menos de 0,28** (daría "Sin coincidencia");
- aparece **cualquier candidato falso** (≥ 0,363 de otra persona);
- la proporción de "No concluyente" de una persona ausente es tan alta que la demo no se entiende.

## 6. Consecuencias para la demo y para los informes

- **Guion de la demo:** si se muestra una persona que no está en la lista, el resultado esperable puede ser **"No concluyente — verifique por otros medios"**, y hay que presentarlo como el comportamiento prudente del sistema, no como una falla. Lo ajustan el LEAD y el UX en el guion.
- **Informe de evaluación biométrica (B3):** debe decir que la demo no está calibrada, citar estas tasas con su encabezado y decir que el "No concluyente" de P1 ausente lo explica casi todo una cara de la galería.
- **Informe de viabilidad (B4, §5):** se completa con este documento después del 4-dic.
- **Pendiente del humano:** si `P2_GAL` tiene lentes. No cambia la recomendación (las 6 fotos con lentes dan de 0,696 a 0,755); solo cambia cómo se lee ese subgrupo.
