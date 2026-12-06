# Revisión UX — Botón ⓘ de la explicación de ML Kit (OCR-01 y ROS-02)

**Encargo:** PM, 2026-11-30. PA #31: el MININTER no quiere el aviso automático y acepta un botón a la izquierda que muestre la explicación al pulsarlo.
**Base:** CONTRATO-HU-04 v9 §3 y decisiones 6 a 8; CONTRATO-HU-05 v1.7 §6 (fila "Explicación de ML Kit") y decisión 12; `PRD.md` PA #31 (`654f8b9`, decisión A). Las dos versiones las aprobó el humano (vía PM, 2026-11-30), sujetas a esta revisión.
**Material:** los contratos y el código actual de `pantalla_ocr.dart`, `pantalla_rostro.dart` y `comunes.dart` en `hu-05` (todavía con el aviso automático de la v5/v1.2). Aún no hay capturas del botón: esta revisión fija cómo se ve y qué miro en las capturas.
**Wireframes actualizados:** `../wireframes/HU-04-capturar-placa-ocr.md` (OCR-01 y OCR-01 · explicación) y `../wireframes/HU-05-verificar-rostro.md` (ROS-02 y ROS-02 · explicación).

## Resultado

**Conforme, sin cambios de contrato.** La posición, el ícono, la etiqueta y "Entendido" quedan como los aprobó el humano. No sale una versión nueva. Abajo van seis precisiones de interfaz para el DEV (no cambian el comportamiento del contrato) y lo que miro en las capturas.

## Lo que se revisó

| Punto | Contrato | Veredicto UX | Por qué |
|---|---|---|---|
| Posición | A la izquierda de "Capturar", en la misma fila (decisión 6) | **Conforme** | Arriba a la izquierda está "✕", y en la zona del pulgar el botón se ve justo cuando se va a usar ML Kit. Al quedar en el panel de abajo, sobre `Colores.fondo` y no sobre el visor, no tapa el marco de la placa ni el óvalo y su contraste no depende de lo que muestre la cámara |
| Ícono | ⓘ | **Conforme** | Es el símbolo de "información" que la gente ya conoce. No usar ⚠ ni rojo o ámbar: no es una alerta |
| Etiqueta accesible | "Datos que usa ML Kit" | **Conforme, se mantiene** | Dice de qué trata la tarjeta. "Qué datos envía ML Kit" sería más directa, pero no justifica una versión nueva y el texto de la tarjeta ya lo explica |
| Tamaño táctil | No lo fija | **Mismo alto que "Capturar" (56 × 56)** | Ver precisión 1 |
| Letra al máximo | No lo fija | **Ícono de tamaño fijo y tarjeta con desplazamiento visible** | Ver precisiones 2 y 3 |
| "Entendido" | Se mantiene (decisión 8) | **Se mantiene** | Sigue siendo la respuesta natural a una explicación, y es el texto que el MININTER ya vio. "Cerrar" no aporta y obligaría a cambiar el contrato y las pruebas |
| "Atrás" cierra la tarjeta | Decisión 7 | **Conforme** | Es lo que se espera de una ventana a pedido |
| Tocar fuera no cierra | Decisión 8 | **Conforme** | Evita que se cierre por un toque accidental sobre el visor |
| Sin botón en OCR-04 ni ROS-09 | §3 / §6 | **Conforme** | Sin cámara no se usa ML Kit |

## Precisiones de interfaz para el DEV

1. **Tamaño y forma.** Botón cuadrado de **56 × 56**, el mismo alto que "Capturar", con borde `Colores.primario` y fondo transparente (estilo del botón secundario), separado 12 de "Capturar". "Capturar" ocupa el resto de la fila (`Expanded`) y sigue siendo el botón principal. La fila centra los dos botones en vertical: si "Capturar" crece con la letra grande, el ⓘ no se estira.
2. **Ícono de tamaño fijo.** El ⓘ se dibuja con un ícono (por ejemplo `Icons.info_outline`, 28) y **no** con el carácter de texto en `BotonIcono`, porque el texto crece con la letra del sistema y al máximo achicaría "Capturar". El botón no baja de 56 × 56 con ninguna letra.
3. **Tarjeta con desplazamiento visible en las dos pantallas.** La tarjeta de OCR-01 ya tiene la barra de desplazamiento siempre visible (obs. 5 de la M-15). La de ROS-02 hoy no la tiene: con la letra al máximo hay que aplicar lo mismo, para que se vea que el texto sigue y "Entendido" se pueda alcanzar.
4. **Mientras la tarjeta está abierta:** "Capturar" se ve en gris y no responde (contrato). El ⓘ tampoco responde, porque la tarjeta ya está abierta. En OCR-01, "Ingresar manualmente" sigue activo (contrato).
5. **Foco del lector de pantalla.** Al abrir la tarjeta, el foco va al título ("Antes de leer la placa" / "Antes de capturar el rostro"). Al cerrarla con "Entendido" o "atrás", el foco vuelve al botón ⓘ, no al principio de la pantalla.
6. **Pista al dejar presionado.** Al mantener presionado el ⓘ aparece la misma etiqueta, "Datos que usa ML Kit" (el *tooltip* estándar de Android). Sirve a quien no sabe qué es el ⓘ y no agrega texto fijo en la pantalla, así que no contradice el PA #31. Es la única pieza nueva y, si el LEAD o el PM no la quieren, se quita sin tocar nada más.

## Qué miro en las capturas (sesión del bloque HU-05 + HU-06)

| # | Captura | Qué tiene que verse |
|---|---|---|
| B1 | OCR-01 recién abierto | Ninguna tarjeta, "Capturar" activo, ⓘ a su izquierda en la misma fila, del mismo alto, sin tapar el visor |
| B2 | OCR-01 con la tarjeta abierta | Título, texto de la v8 completo y "Entendido"; "Capturar" en gris; "Ingresar manualmente" activo |
| B3 | B1 y B2 con la letra al máximo | El ⓘ sigue de 56 × 56, "Capturar" se lee entero, la tarjeta se desplaza con la barra visible y "Entendido" se alcanza |
| B4 | ROS-02 recién abierto y con la tarjeta abierta | Lo mismo que B1 y B2, con "2 de 2", "Rostro de frente, buena luz." y el texto de la decisión 12 |
| B5 | ROS-02 con la tarjeta y la letra al máximo | Lo mismo que B3 |
| B6 | OCR-04 y ROS-09 | Sin ⓘ y sin tarjeta |

Si en alguna el ⓘ tapa el visor, achica "Capturar" hasta cortar el texto o la tarjeta no deja llegar a "Entendido", es **BLOQUEA**. El resto, **MEJORA**.

## Fuera de esta revisión

- La línea escrita para el acta de entrega del teléfono o la guía de uso (PA #31, decisión A) la redacta el PM. El UX puede revisarla si se la pasan.
- El prototipo navegable (`../prototipo/index.html`) nunca tuvo el aviso ni el botón. No se tocó en este encargo; se corrigió después, en el encargo del PM del 1-dic (sección siguiente).

## Confirmación con capturas (M-5, DEV `ade821d`, 2026-11-30)

**Material:** 12 PNG de `flutter_test` con dobles, sin emulador, 1080 × 2340, letra al máximo 2,0, fuera del repo (`C:\Willy\Trabajo\MININTER\flutter-capturas\hu05-boton\`). El visor es gris liso y los símbolos de texto ✕ ← ◉ 📷 salen como cuadro porque al arnés le falta la fuente. En el teléfono se ven, así que **no cuentan como observación**. El ⓘ es un ícono y sale bien.

**Resultado: CONFORME, 0 BLOQUEA.** El DEV puede compilar el APK.

| # | Captura | Resultado |
|---|---|---|
| B1 | `B1-OCR-01` | ✔ Sin tarjeta, "Capturar" activo, ⓘ a su izquierda en la misma fila, sin tapar el visor ni el marco |
| B2 | `B2-OCR-01-tarjeta` | ✔ Título y texto de la v8 completos, "Entendido"; "Capturar" y ⓘ en gris; "Ingresar manualmente" activo |
| B3 | `B3a`, `B3b`, `B3c` (OCR-01, letra máx.) | ✔ El ⓘ no crece y queda centrado; "Capturar" crece y se lee entero; la tarjeta se desplaza con la barra visible y "Entendido" se alcanza al final |
| B4 | `B4a-ROS-02`, `B4b-ROS-02-tarjeta` | ✔ "2 de 2", "Rostro de frente, buena luz." (sin "Si hay varias personas"), ⓘ + "Capturar"; tarjeta con el texto de la decisión 12 |
| B5 | `B5a`, `B5b`, `B5c` (ROS-02, letra máx.) | ✔ Igual que B3. La barra de desplazamiento ya está en ROS-02 (precisión 3 cumplida) |
| B6 | `B6a-OCR-04`, `B6b-ROS-09` | ✔ Sin ⓘ y sin tarjeta |

**Precisiones de la revisión:** la 1 a la 4 se ven cumplidas en las capturas (ícono fijo, estilo secundario, "Capturar" ocupando el resto de la fila, barra en las dos tarjetas, ⓘ inactivo con la tarjeta abierta). La 5 (foco al abrir y al cerrar) y la 6 (pista al dejar presionado) no se ven en una captura: las miro en la sesión del S23 con TalkBack, salvo que el TESTER ya las cubra en `flutter_test`.

**Notas (no bloquean ni piden cambio):**
- El ⓘ mide 56 de alto y "Capturar" algo más (su relleno interno), así que el ⓘ queda unos dp más bajo y centrado. Se acepta: cumple el mínimo táctil, y con la letra grande igual quedaría más bajo.
- La barra de desplazamiento gris sobre el fondo oscuro tiene poco contraste. Ya estaba anotado para la fase de pruebas desde la M-15.
- En el teléfono hay que confirmar que ✕, ← y ◉ se vean, porque aquí salen como cuadro por el arnés.

## Prototipo navegable con el botón ⓘ (encargo PM, 2026-12-01)

El humano pidió que el prototipo (`../prototipo/index.html`) muestre el botón de la decisión A. Se agregó solo eso; el resto del prototipo no cambió.

| Pantalla | Qué se agregó |
|---|---|
| OCR-01 | Botón ⓘ a la izquierda de Capturar, en la misma fila, 56 × 56, borde claro y fondo transparente, ícono de tamaño fijo. Etiqueta accesible y pista al pasar el puntero: "Datos que usa ML Kit". Sin aviso automático |
| OCR-01 · explicación | Al tocar ⓘ: tarjeta de información sobre el visor atenuado con el título, el texto de CONTRATO-HU-04 v9 y "Entendido". Capturar y ⓘ en gris y sin responder; "Ingresar manualmente" sigue activo. Cierra con "Entendido" o con "atrás" de la barra de Android; tocar fuera no la cierra. El foco va al título al abrir y vuelve al ⓘ al cerrar |
| ROS-02 y ROS-02 · explicación | Lo mismo, con el texto de CONTRATO-HU-05 v1.7, decisión 12 |
| OCR-04 y ROS-09 | Sin cambios: sin ⓘ y sin tarjeta |

**Diferencias con la app que se mantienen a propósito:** el prototipo sigue usando su obturador redondo, así que el ⓘ queda a la izquierda del obturador y no de un botón ancho; y la pista "Datos que usa ML Kit" aparece al pasar el puntero (en el navegador), no al dejar presionado. El texto de ROS-02 "Si hay varias personas, después elegirá una." y el espacio del PA 25 no se tocaron (el encargo pide no cambiar nada más del prototipo), aunque en la app ya no estén.

**Comprobado** en Chrome sin interfaz: las cuatro vistas y 22 verificaciones de comportamiento (sin tarjeta al abrir, posición y fila, etiqueta, tarjeta, gris, foco, cierre con "Entendido" y "atrás", tocar fuera, "Ingresar manualmente", OCR-04 y ROS-09 sin ⓘ). El archivo no tiene la palabra prohibida ni recursos externos. El guion de validación (`../prototipo/GUION-VALIDACION.md`, minutos 5–6 y 6–9) ahora incluye tocar ⓘ.
