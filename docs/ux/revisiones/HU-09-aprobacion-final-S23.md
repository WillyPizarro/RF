# Revisión UX — Aprobación final de HU-09 con las capturas del S23 (M-13)

**Encargo:** LEAD, M-13 (2026-12-15), `docs/contratos/ENCARGO-HU-09.md` (commit `22917ae`). Reemplaza la aprobación final pendiente de la M-8 y la M-9.
**Material:** las 15 capturas de `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU09\pantallas\`, tomadas en el S23 el 15-dic. Están fuera del repositorio y no se copiaron ni se editaron. Para AVI-01, las capturas de `flutter_test` y lo que vio el humano en la sesión (no hay captura del teléfono, para no guardar coordenadas).
**Base:** CONTRATO-HU-09 v1.7 (§2, §3, §4.1 y §7), `../wireframes/HU-09-aviso-simulado-105.md` y la adenda 6 de la M-12.
**No hice:** nada con el código, el compose ni el teléfono, y no corrí pruebas. Leí código solo para las obs. 2 y 3 y para el PA 24.

## Resultado

**HU-09 APROBADA por UX. Conforme con observaciones, 0 BLOQUEA** (1 MEJORA, 3 OPCIONAL).

- TalkBack queda **`NO VERIFICADO`** en el teléfono por decisión del humano: A13, A15, ⓘ y ←. La aprobación no lo cubre.
- **"Comprobando…":** "Reintentar" baja **99 px = 33 dp**. **Se acepta.**
- **"PA 24" en BIT-01:** mi opinión es quitarla de la app. Mientras escribía esta revisión, el humano decidió quitarla (M-14, `090722c`). Aquí no cambié nada; mi visto y los documentos de HU-07 van con la M-14.
- Ninguna captura muestra la palabra prohibida, coordenadas ni un rostro.

## 1. Pantallas

| Pantalla | Capturas | Resultado |
|---|---|---|
| Placa sin requisitoria, sin botón (A2) | `PLA-04-sin-boton` | ✔ Solo "Nueva consulta". Sin botón del aviso ni hueco en su lugar. En mis wireframes esta pantalla es **PLA-06**; PLA-04 es "Consultando". Es solo el nombre del archivo |
| PLA-05 con el botón (A1) | `PLA-05-boton` | ✔ "Avisar al 105 (simulado)" con borde azul, no rojo, encima de "Nueva consulta". Contraste del texto 8,4:1 |
| PLA-05 con el aviso ya registrado (A3) | `PLA-05-desactivado` | ✔ "Aviso simulado registrado · 11:17", en gris. Contraste 4,83:1. Es la misma hora de AVI-02 y de BIT-02 |
| AVI-00, permiso (A4) | `AVI-00` | ✔ Es el diálogo de Android, sobre el resultado, con las tres opciones del wireframe. Ver obs. 2 |
| AVI-01, vista previa (A5 a A8) | Sin captura del S23 | ✔ Vale lo de `flutter_test`: "SIMULACIÓN" arriba, placa sin código, rostro con todos los candidatos, "No incluye fotos." En el teléfono lo vio el humano |
| AVI-02, registrado (A10, A18) | `AVI-02`, `AVI-02-P7`, `AVI-02-R3` | ✔ Textos exactos. `C-9650 · 11:17`, `C-2f9d · 11:29` y `V-bf93 · 11:44`, con el prefijo que corresponde. Azul, sin rojo. ✕ a la izquierda. Ver obs. 4 |
| AVI-03, no se pudo registrar (A12) | Sin captura del S23 | Conforme en `flutter_test`. No hay captura de esta pantalla en el teléfono |
| VER-02, error al preparar el aviso (A13) | `VER-02-A13-bloque` | ✔ Bloque gris, no ámbar ni rojo, con el texto exacto y "Reintentar". El resultado y la revisión siguen a la vista |
| VER-02, reintentando (A13) | `VER-02-A13-comprobando` | ✔ El bloque se mantiene, aparece "Comprobando…" y "Reintentar" queda desactivado. Ver el punto 2 |
| VER-02, reintento que sale bien (A13) | `VER-02-A13-reintento-bien` | ✔ El botón reemplaza al bloque, en el mismo lugar. Ver obs. 1 |
| VER-02 con el aviso ya registrado (A3) | `VER-02-desactivado` | ✔ "Aviso simulado registrado · 11:44" |
| BIT-01 | `BIT-01` | ✔ "Aviso simulado al 105" con fecha, hora, usuario y "SINTÉTICO", como los demás eventos. Para "PA 24", ver el punto 3. La opción nueva del filtro por tipo no sale en la captura, porque el panel está plegado |
| BIT-02 | `BIT-02`, `BIT-02-C-2f9d`, `BIT-02-C-9650` | ✔ "Ubicación disponible: sí" en `V-bf93` y `C-2f9d`, y "no" en `C-9650`. Con el ID de la consulta y sin coordenadas |

Símbolos que se ven bien en estas capturas: ✕, ←, ✓, ▾ y 🔒. El ⓘ de AVI-01 no tiene captura; lo cubre el paso U4, que la adenda 6 da por OK.

## 2. "Comprobando…" empuja "Reintentar"

Medí el borde superior del botón en las dos capturas (1080 × 2316, 3 px por dp), antes de leer la cifra de la adenda 6.

| | `VER-02-A13-bloque` | `VER-02-A13-comprobando` | Diferencia |
|---|---|---|---|
| Borde superior de "Reintentar" | y = 1417 | y = 1516 | **99 px = 33 dp** |
| Alto de "Reintentar" | 144 px = 48 dp | 144 px = 48 dp | 0 |

Coincide con la adenda 6.

**Decisión UX: se acepta, sin cambios.**
- El botón se mueve cuando ya se pulsó y está desactivado: un segundo toque no hace nada.
- El texto, el resultado y la revisión no se mueven.
- "Comprobando…" queda entre el bloque y el botón, cerca de donde el usuario acaba de tocar, así que se nota que la app respondió.
- Cumple el contrato: el bloque se mantiene y el botón mide 48 dp.

## 3. "PA 24" en Filtros de BIT-01

**Opinión UX: quitarla de la app, y antes de la demo.** No es de HU-09 y no bloquea esta aprobación.

- "PA 24" es el número de una pregunta nuestra al MININTER. Al supervisor no le dice nada y parece un código del sistema o un dato del filtro.
- Es la única marca de PA que se ve en la app: busqué en `apps/movil/lib/` y las demás menciones son comentarios. El prototipo para el cliente ya las lleva apagadas desde `f57b997`.
- Quitarla **no cierra la pregunta**: el PA 24 sigue abierto en el PRD y en los documentos. Los filtros no cambian.

**Qué cambia en mis documentos (lo hago en la M-14, no aquí):**
- `../wireframes/HU-07-bitacora-consultas.md`: quitar `[PA 24]` de los dibujos de BIT-01 (encabezado, filtros plegados y filtros desplegados) y aclarar en "Elementos no solicitados" que la marca vive solo en los documentos. La pregunta se queda en "Puntos abiertos".
- `../README.md`, fila del PA 24: hoy dice que los filtros y toda la pantalla llevan la marca.
- `../bolt-prompt.md`, línea de BIT-01.
- Las revisiones ya hechas (`HU-03-07.md`, `MIGRACION-FLUTTER.md`) no se tocan: cuentan lo que se vio ese día.

**Fuera de mis rutas, para que el LEAD lo tenga en cuenta:** CONTRATO-HU-07 nombra "PA 24" como texto de la app (líneas 27, 93 y 111), así que hace falta una versión nueva. En la app es `pantalla_bitacora.dart:334`. La prueba `hu03_hu07_test.dart:470` espera ver el texto y daría rojo; la constante está en `test/soporte/pantalla.dart:61`.

## 4. Observaciones

1. **MEJORA — En PLA-05, "Nueva consulta" puede quedar donde estaba "Reintentar".** Es un **cálculo** con las medidas de PLA-05 y del bloque de VER-02; no hay captura del S23 de PLA-05 con el bloque. "Reintentar" iría de y = 1381 a 1525. Si el reintento sale bien, el bloque desaparece y "Nueva consulta" sube a y = 1285 a 1462, encima del centro de donde estaba "Reintentar" (1453). Quien toque otra vez por impaciencia, justo al llegar la respuesta, pulsaría "Nueva consulta" y saldría del resultado. No registra nada ni cambia un resultado, y exige un toque en ese instante, por eso no bloquea. No viene de "Comprobando…", sino de que el bloque es más alto que el botón. En VER-02 no pasa, porque no hay nada debajo. No pido el cambio para este cierre. Si se toca esa pantalla, basta con que el espacio del aviso conserve su alto tras el reintento.
2. **OPCIONAL — Android ofrece "Precisa" o "Aproximada" y el contrato no dice qué pasa con "Aproximada".** Captura: `AVI-00`. Mi wireframe tampoco lo dibujaba. Por el código, la app trata las dos como permiso concedido (`dispositivo.dart:417`). Con "Aproximada", AVI-01 mostraría la lectura que entregue Android con su "± N m", o "Ubicación no disponible." si no entrega ninguna. Lo que se vería en el teléfono está **`NO VERIFICADO`**. No contradice la regla 7, porque el margen de error va escrito. Propongo sumarlo a lo pendiente antes de un piloto, junto con el PA 32.
3. **OPCIONAL — "Reintentar" desactivado se lee poco.** Captura: `VER-02-A13-comprobando`. Contraste 2,51:1, contra 4,83:1 del botón "Aviso simulado registrado". Se acepta: es un botón desactivado por un momento y "Comprobando…", en negro, dice lo que pasa. El otro botón sí lleva más contraste, porque su texto es información.
4. **OPCIONAL — Detalles de los símbolos.** El ✓ de AVI-02 tiene los bordes algo dentados, y la "←" se ve más fina y un poco más abajo que el título (ya era la obs. 5 de la M-43). Los dos se entienden.

## 5. Lo que esta aprobación no cubre

- **TalkBack en el teléfono, `NO VERIFICADO`** (decisión del humano, contrato §4.1 punto 1): anuncios y foco de A13, orden de lectura de A15, el ⓘ y la ←. Valen las pruebas de `flutter_test`.
- **AVI-01 y AVI-03 en captura del S23:** no hay. Arriba digo en qué me apoyo.
- **PLA-05 con el bloque de A13 en el S23:** no hay captura; la sesión lo vio en VER-02.
- **De la M-43 siguen sin captura:** las filas "Revisada" y vencida de VER-01, y REV-01 a REV-04.

## Veredicto

**Aprobación final de UX para HU-09: conforme con observaciones, 0 BLOQUEA.** Ninguna observación exige cambios antes de la suite completa. Quitar "PA 24" va aparte, en la M-14.
