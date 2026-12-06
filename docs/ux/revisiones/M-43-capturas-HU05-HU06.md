# Revisión UX — Capturas del bloque HU-05 + HU-06 en el S23 (M-43)

**Encargo:** LEAD, M-43 (2026-12-05), `docs/contratos/ENCARGO-HU-05.md` (commit `32496f0`). Es el paso "UX revisa las capturas" de la M-41.
**Material:** las 25 capturas de `C:\Willy\Trabajo\MININTER\Movil_Buscador_capturas\HU05-HU06\pantallas\` y su `INDICE.md`, tomadas en el S23 (SM-S918B) el 3-dic con el APK `07ca9f28…03cb3`, por adb. Están fuera del repositorio y no se copiaron ni se editaron. Ninguna muestra un rostro: las de cámara muestran una pared.
**Base:** CONTRATO-HU-04 v9 (§3 y textos de OCR-04), CONTRATO-HU-05 v1.8 (§6), CONTRATO-HU-06 v1.2 (§6), wireframes de `../wireframes/` y las precisiones de `PA-31-boton-ml-kit.md`.
**No hice:** nada con el compose, el S23, `adb`, la base ni los datos, y no corrí pruebas.

## Resultado

**Conforme con observaciones. 0 BLOQUEA.**

- La palabra "identificado" no aparece en ninguna captura. ROS-05 dice "Esto no es una identificación.", que es el texto literal del contrato (HU-05 §6).
- Los tres estados aparecen con su texto exacto: "Posible coincidencia — requiere revisión" (ROS-05 y VER-02), "No concluyente — verifique por otros medios" (ROS-06) y "Sin coincidencia en la lista consultada" (ROS-07). ROS-07 no lleva verde ni ✓.
- Los símbolos se ven en el teléfono y ninguno sale como cuadro: ✕, ←, ◉ (en "Capturar" y en el motivo elegido), ○, 📷 (PLA-01 y ROS-09), 📷✕ (OCR-04), ⚠, ⏳ y el ⓘ.
- El botón ⓘ y su tarjeta cumplen las precisiones 1 a 4 de `PA-31-boton-ml-kit.md`, también con la letra al máximo (detalle abajo).
- **VER-01 después del vencimiento (M-42): `NO VERIFICADO`.** Todas las capturas son del 3-dic, entre las 21:53 y las 22:32, antes de que vencieran las 55 consultas. Ninguna muestra el estado "⌛ … No concluyente — verifique por otros medios". Como dice la M-43, no se pide una captura nueva.

## Revisión por captura

| Captura | Contrato / wireframe | Resultado |
|---|---|---|
| `B1-OCR-01-recien-abierto` | HU-04 v9 §3 | ✔ Sin tarjeta. "Capturar" activo. El ⓘ está a su izquierda, en la misma fila y del mismo alto, sin tapar el visor. "Ingresar manualmente" se ve |
| `B2-OCR-01-con-tarjeta` | HU-04 v9 §3 | ✔ Título "Antes de leer la placa", el texto de la v8 completo y "Entendido". "Capturar" y el ⓘ en gris, "Ingresar manualmente" activo |
| `B3a-OCR-01-letra-maxima` | Precisiones 1 y 2 | ✔ El ⓘ no crece y "Capturar" se lee entero. La franja "DATOS SINTÉTICOS · PROTOTIPO" pasa a dos líneas, que es lo esperado con la letra al máximo |
| `B3b` / `B3c` (tarjeta con letra al máximo) | Precisión 3 | ✔ La tarjeta se recorta, la barra de desplazamiento se ve a la derecha y "Entendido" se alcanza en dos deslizamientos |
| `B4a-ROS-02-recien-abierto` | HU-05 v1.8 §6 | ✔ "Verificar rostro", "2 de 2", el óvalo, "Rostro de frente, buena luz." y el ⓘ a la izquierda de "Capturar" |
| `B4b-ROS-02-con-tarjeta` | HU-05 v1.8 §6, decisión 12 | ✔ "Antes de capturar el rostro" y el texto de la decisión 12 completo. "Capturar" en gris |
| `B5a-ROS-02-letra-maxima` | Precisiones 1 y 2 | ✔ El título ocupa dos líneas sin chocar con "2 de 2". El ⓘ y "Capturar" no cambian de forma |
| `B5b` / `B5c` (tarjeta con letra al máximo) | Precisión 3 | ✔ La barra se ve y "Entendido" se alcanza en tres deslizamientos. Era la observación de la ROS-02 en PA-31 y ya está cerrada |
| `B6-OCR-04-permiso-denegado` | HU-04 v9 OCR-04 | ✔ 📷✕ y los textos y botones exactos. Sin ⓘ y sin tarjeta |
| `B6-ROS-09-permiso-denegado` | HU-05 v1.8 §6 ROS-09 (E6) | ✔ 📷, los tres textos del contrato, "Abrir ajustes" y "Volver al inicio". Sin ⓘ, sin galería ni otra forma de capturar. Que ROS-09 lleve 📷 y OCR-04 lleve 📷✕ viene así de los contratos |
| `H4-ROS-09-permiso-retirado` | HU-05 v1.8 §6 ROS-09 (E7) | ✔ Es la misma ROS-09 |
| `H6.2-OCR-01-pista-al-dejar-presionado` | Precisión 6 | ✔ con la obs. 1. La pista dice "Datos que usa ML Kit" y la tarjeta no se abre |
| `H6.2-ROS-02-pista-al-dejar-presionado` | Precisión 6 | ✔ con la obs. 1 |
| `PLA-01-consultar-placa` | HU-04 (botón 📷 de PLA-01) | ✔ El 📷 está a la derecha del campo "Placa". "Motivo de consulta *" tiene los cinco motivos del catálogo |
| `ROS-01-motivo` | HU-05 v1.8 §6 | ✔ "1 de 2", el motivo elegido con ◉ y fondo claro, "Continuar a cámara" |
| `ROS-01-letra-maxima` | HU-05 v1.8 §6 | ✔ "Intervención policial" y "Continuar a cámara" se leen enteros y no se recortan |
| `ROS-03-rechazo-sin-rostro` | HU-05 v1.8 §6 ROS-03 | ✔ ⚠, "No se detectó un rostro", "La captura no se envió a comparar." y "Repetir captura". No muestra la foto |
| `ROS-05-posible-coincidencia` | HU-05 v1.8 §6 ROS-05 y HU-06 v1.2 | ✔ Bloque ámbar, los textos exactos y "Ver en mis verificaciones" (HU-06). Sin puntaje, sin datos del candidato y sin "Revisar ahora" |
| `ROS-06-no-concluyente` | HU-05 v1.8 §6 ROS-06 | ✔ Bloque gris azulado, el texto exacto y "Nueva verificación" |
| `ROS-07-sin-coincidencia` | HU-05 v1.8 §6 ROS-07 | ✔ Bloque gris neutro, sin verde ni ✓, y "La comparación se hizo solo contra la lista disponible." |
| `VER-01-mis-verificaciones` | HU-06 v1.2 §6 VER-01 | ✔ "Mis verificaciones" y filas "⏳ V-xxxx · Pendiente de revisión", de la más nueva a la más antigua |
| `VER-01-con-V-295e-revisada` | HU-06 v1.2 §6 VER-01 | Ver obs. 2: la fila de V-295e no se ve en la captura |
| `VER-02-V-295e-confirmada` | HU-06 v1.2 §6 VER-02 (revisada) | ✔ "V-295e · 03/12 20:47", "Resultado inicial: Posible coincidencia — requiere revisión", "Revisión: coincidencia confirmada por el revisor" y la hora de la decisión (03/12 21:23). Sin el motivo ni el nombre del revisor (PA #27) |

## Observaciones

1. **La pista del ⓘ tapa texto vecino — no BLOQUEA.** Capturas: `H6.2-OCR-01-pista-al-dejar-presionado` (tapa parte de "Ingresar manualmente") y `H6.2-ROS-02-pista-al-dejar-presionado` (tapa parte de "Rostro de frente, buena luz."). Base: precisión 6 de `PA-31-boton-ml-kit.md`. **Decisión UX:** no bloquea. Es el *tooltip* estándar de Android: solo aparece mientras el usuario mantiene presionado el ⓘ y se va unos segundos después de soltarlo. No tapa el ⓘ ni "Capturar", no queda nada tapado de forma fija, y en ese momento el usuario está mirando la pista, no el texto de al lado. Tampoco toca ninguna regla de negocio ni ningún texto del contrato. No pido un cambio para este bloque. Si más adelante se toca esa pantalla por otro motivo, se puede mover la pista a un costado para que no tape la instrucción. Es una mejora opcional.
2. **En `VER-01-con-V-295e-revisada` no se ve la fila de V-295e — no BLOQUEA.** Base: HU-06 v1.2 §6 VER-01 ("● V-xxxx · Revisada"). La captura muestra la lista desplazada, con nueve filas "Pendiente de revisión", y la última tarjeta queda cortada en el borde inferior sin texto legible. Por eso esta captura no muestra cómo se ve la fila "● … Revisada": queda **`NO VERIFICADO` en captura**. No bloquea, porque el H5 ya está `OK` por el registro y el humano (M-41) y `VER-02-V-295e-confirmada` muestra la revisión con el texto correcto. No pido una captura nueva para este bloque. El "●" de "Revisada" y el "⌛" de "vencida" quedan para la próxima sesión que pase por VER-01.
3. **VER-01 después del vencimiento — `NO VERIFICADO`, no BLOQUEA.** Base: M-43 punto 3 y HU-06 v1.2 §6 VER-01/VER-02 (vencida). Todas las capturas son anteriores al vencimiento (3-dic, 21:53 a 22:32) y no muestran el estado "No concluyente — verifique por otros medios" de las 55 consultas. El borrado está verificado por la M-42 (DEV `501abed`, TESTER `b32aac7`). Lo único que falta es verlo en pantalla, y la M-43 dice que no se pide una captura nueva.
4. **El ◉ de "Capturar" activo casi no se ve — no BLOQUEA.** Capturas: `B1`, `B3a`, `B4a` y `B5a`. Es un ◉ azul sobre el azul del botón principal. Es decorativo y está oculto para el lector de pantalla (`HU-04.md`, Accesibilidad), y el texto "Capturar", blanco sobre azul, contrasta bien. Así que no afecta la tarea. Es una mejora opcional: dibujar el ◉ en blanco, como el texto. Con "Capturar" en gris, el ◉ se ve bien.
5. **La "←" se ve más fina y chica que el "✕" — no BLOQUEA.** Capturas: `B4a`, `ROS-0x`, `VER-0x` y `PLA-01` frente a `B1`. La "←" es un carácter de texto y la "✕" de OCR-01 se ve como un ícono, más grueso. Las dos se entienden y la "←" crece con la letra al máximo (`B5a`, `ROS-01-letra-maxima`). Las capturas no permiten medir el área táctil, así que esa parte queda para la sesión con TalkBack. Es una mejora de coherencia visual y no pido cambio.

## Lo que esta revisión no cubre

- **REV-01 a REV-04** (revisor): no hay capturas (`INDICE.md`). La revisión UX de esas pantallas en el teléfono queda **`NO VERIFICADO`**. REV-04 en pantalla lo confirmó el humano (M-42, punto 2).
- **ROS-04 y ROS-08**: no hay capturas. ROS-08 está `NO HECHO` porque exige parar el motor (R4 lo cubre).
- **H6.1 (TalkBack)**, el foco al abrir y cerrar la tarjeta (precisión 5) y el área táctil de la "←": `NO VERIFICADO`. Pasan a la vuelta del S23 con TalkBack de HU-09, junto con mi aprobación pendiente de HU-09.

## Veredicto

**Conforme con observaciones. 0 BLOQUEA.** Las obs. 1, 4 y 5 son mejoras opcionales que no hace falta hacer en este bloque. Las obs. 2 y 3 son verificaciones de pantalla que quedan `NO VERIFICADO`, sin pedir capturas nuevas.
