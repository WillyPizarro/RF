# Wireframes — HU-11: Revisar coincidencias en una página web, con alarmas

> **POSTERGADO por el humano el 2026-12-16 (PRD f8204f4): sin desarrollo hasta nueva orden.** Se conserva como se entregó. Los avisos en la app (ALA-01 y ALA-02) pasan a [HU-12](HU-12-avisos-en-la-app.md), que es el que rige.

## Proyecto / herramienta
- Herramienta: texto estructurado. No está en el prototipo navegable (no se pidió).
- Canal/formato: **web de escritorio** para el revisor (desde 1024 px de ancho) y **app móvil Android** para el aviso al agente.
- Fuente: `docs/hus/HU-11-revisor-web-alarmas.md` (874fbf6, aprobada el 2026-12-16). Corte: 2026-12-23.
- Regla general: **lo que no se dice aquí es igual a la app** (HU-01, HU-02 y HU-06): mismos textos, mismas validaciones y mismos colores (`Colores` en `comunes.dart`).

## Pantallas

| # | Pantalla / Estado | Escenario Gherkin | ID | Reusa |
|---|---|---|---|---|
| 1 | Ingreso, con sus mensajes | E1 · E5 y E8 (sesión cerrada) | WEB-01 | AUTH-01 a AUTH-04 |
| 2 | Pendientes de revisión, con número | E1 · E2 · E6 | WEB-02 | REV-01 |
| 2a | Aviso de caso nuevo | E2 | WEB-02a | — |
| 2b | Sonido desactivado | E2 (punto 4) | WEB-02b | — |
| 2c | No se está actualizando | E4 (revisor) | WEB-02c | — |
| 3 | Comparación y decisión | E1 | WEB-03 | REV-02 y REV-03 |
| 4 | Decisión registrada | E1 | WEB-04 | REV-04 |
| 5 | ¿Sigue ahí? | E8 | WEB-05 | — |
| 6 | Rol sin acceso | E7 · E6 (por otra vía) | WEB-06 | ERR-01 |
| 7 | Aviso al agente: revisada o vencida | E3 | ALA-01 | abre VER-02 |
| 8 | App: no se está actualizando | E4 (agente) | ALA-02 | — |
| — | App: sesión inactiva | E5 (agente) | AUTH-03, sin cambios | AUTH-03 |

## Web del revisor

### WEB-01 — Ingreso
```
┌──────────────────────────────────────────────────────────────┐
│                 DATOS SINTÉTICOS · PROTOTIPO                 │
├──────────────────────────────────────────────────────────────┤
│                        Movil Buscador                        │
│             Acceso solo para personal autorizado             │
│         ┌──────────────────────────────────────────┐         │
│         │ ⓘ Su sesión se cerró por inactividad.    │         │ ← solo tras el cierre
│         │   No recibirá avisos hasta que ingrese   │         │   por inactividad
│         │   de nuevo.                              │         │
│         └──────────────────────────────────────────┘         │
│         Usuario  [________________________________]          │
│         Clave    [________________________________]          │
│         [                INGRESAR                 ]          │
└──────────────────────────────────────────────────────────────┘
```
- Formulario centrado, de unos 400 px. El foco empieza en "Usuario" y Enter envía.
- Los demás mensajes son los de HU-01, sin cambios: campos vacíos, "Usuario o clave incorrectos", cuenta bloqueada y error de red.
- Al cerrarse la sesión (E5 y E8) no queda nada de antes: ni casos, ni fotos, ni el motivo que se estaba escribiendo, ni el número en el título de la pestaña. El botón "atrás" del navegador no los recupera. La consulta automática se detiene.
- "Salir" lleva aquí sin ningún mensaje.

### WEB-02 — Pendientes de revisión
```
┌──────────────────────────────────────────────────────────────┐
│                 DATOS SINTÉTICOS · PROTOTIPO                 │
├──────────────────────────────────────────────────────────────┤
│ Movil Buscador        R. Gómez · Rol: Revisor        [Salir] │
├──────────────────────────────────────────────────────────────┤
│ ( zona de avisos: WEB-02a, 02b y 02c )                       │
│                                                              │
│ Pendientes de revisión (2)                                   │
│ ┌──────────────────────────────────────────────────────────┐ │
│ │ ⏳ V-0007 · 18/11 10:51                       [ REVISAR ]│ │
│ │ Usuario: J. Pérez                                        │ │
│ │ Motivo: <texto>                                          │ │
│ └──────────────────────────────────────────────────────────┘ │
│ ┌──────────────────────────────────────────────────────────┐ │
│ │ ⏳ V-0009 · 18/11 11:03                       [ REVISAR ]│ │
│ └──────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────┘
```
- Mismos datos que REV-01, las más antiguas primero. Un caso nuevo entra **al final**, así que no mueve lo que el revisor está mirando.
- El número sale en el título y en la pestaña del navegador: "(2) Pendientes de revisión — Movil Buscador". La pestaña nunca lleva nombres ni números de caso.
- Sin casos: "Pendientes de revisión (0)" y "No hay coincidencias pendientes". **Solo si el servidor lo confirmó.**
- Un caso de una consulta propia no aparece, no se cuenta y no suena (E6). No hay ningún texto que lo explique.
- Si falla la primera carga no hay hora que mostrar: se usa "No se pudo completar la operación; intente nuevamente" con "Reintentar", sin número.

### Zona de avisos (WEB-02 y WEB-03)
Va debajo del encabezado. Se ve también mientras se revisa un caso. Puede haber más de un aviso a la vez, en este orden:

```
WEB-02c │ ⚠ No se está actualizando. Última actualización: 11:04     │  ámbar
WEB-02b │ ⓘ El sonido está desactivado.      [ ACTIVAR SONIDO ]      │  gris
WEB-02a │ ⏳ Nuevo caso pendiente de revisión                    [✕] │  azul
```

**WEB-02a — Caso nuevo**
- Un sonido corto, una sola vez por actualización, aunque traiga varios casos. A la vez cambia el número.
- Con más de uno: "3 casos nuevos pendientes de revisión". Si llegan más sin haber cerrado el aviso, la cantidad se suma en el mismo aviso.
- Se queda hasta que el revisor pulse ✕ o cambie de pantalla. No desaparece solo: puede no estar mirando.
- No lleva nombres, fotos ni número de caso, y no abre nada.
- Los casos que ya estaban al ingresar solo se cuentan: sin sonido ni aviso.

**WEB-02b — Sonido desactivado**
- Sale solo si el navegador bloquea el sonido. El número y los avisos visibles siguen funcionando.
- "Activar sonido" reproduce el sonido una vez, como comprobación. Si suena, el aviso desaparece; si no, se queda.
- Tocar el sonido justo al pulsar "Ingresar", sin volumen, suele bastar para que el navegador lo permita (sugerencia para el DEV).

**WEB-02c — No se está actualizando**
- Sale desde el primer fallo. "Última actualización" es la última respuesta correcta, no la hora del fallo.
- Mientras dure, **se quita el número** del título y de la pestaña, y no se muestra "No hay coincidencias pendientes". Las tarjetas ya cargadas se quedan.
- Desaparece solo con la siguiente respuesta correcta; vuelve el número. Si durante la falla entraron casos, sale WEB-02a con su sonido. Los que ya se cerraron salen de la lista.

### WEB-03 — Revisar (y falta de decisión o motivo)
```
│ [← Volver a pendientes]                                      │
│ Revisar V-0007                                               │
│ Motivo de la consulta: <texto> · J. Pérez · 10:51            │
│                                                              │
│ ┌───────────────┐ ┌───────────────┐  Decisión *              │
│ │    CAPTURA    │ │  REFERENCIA   │  ( ) Confirmar           │
│ │               │ │               │      coincidencia        │
│ │   [imagen]    │ │   [imagen]    │  ( ) Descartar           │
│ │               │ │               │  ( ) No concluyente      │
│ │               │ │               │  ⚠ Elija una decisión    │ ← solo si falta
│ └───────────────┘ └───────────────┘                          │
│        Candidato ‹ 1 de 3 ›          Motivo de la decisión * │
│                                      [____________________]  │
│                                      [____________________]  │
│                                      ⚠ Escriba el motivo de  │ ← solo si falta
│                                        su decisión.          │
│                                      [  GUARDAR DECISIÓN  ]  │
```
- Es REV-02 en dos columnas: las fotos a la izquierda y la decisión a la derecha. Por debajo de 1024 px, la decisión pasa debajo de las fotos, que siguen lado a lado.
- Fotos del mismo tamaño, proporción 3:4, completas y sin recortar. El selector solo sale con más de un candidato.
- Sin score, sin datos de la referencia y sin decisión preseleccionada, como en la app.
- Si falta algo no se envía nada. El foco va al primer campo con error.
- "Guardar decisión" está inactivo hasta que estén las dos imágenes. Si una falla: "No se pudo cargar la imagen; intente nuevamente", con "Reintentar" y "Volver".
- Si entra un caso nuevo mientras revisa, suena y sale WEB-02a. **No cambia de caso, no borra lo escrito y no mueve el foco.**
- Si el caso dejó de estar pendiente (otro revisor lo decidió o venció), se quitan las fotos y se muestra "Esta revisión ya no está pendiente." con "Volver a pendientes". Pasa al guardar (409) o cuando una actualización correcta lo confirma; nunca por una consulta fallida ni mientras se guarda la decisión propia.
- Si falla el guardado: el error de HU-06, y la decisión y el motivo siguen escritos.

### WEB-04 — Decisión registrada
```
│                              ✓                               │
│                     Decisión registrada                      │
│                 V-0007 · Descartar · 11:10                   │
│                  [ VOLVER A PENDIENTES ]                     │
```
- Igual que REV-04. El foco queda en "Volver a pendientes". No abre el siguiente caso por su cuenta.

### WEB-05 — ¿Sigue ahí?
```
│        ┌────────────────────────────────────────────┐        │
│        │ ¿Sigue ahí?                                │        │
│        │                                            │        │
│        │ Su sesión se cerrará a las 10:58 por       │        │
│        │ inactividad y dejará de recibir avisos.    │        │
│        │                                            │        │
│        │              [   CONTINUAR   ]             │        │
│        └────────────────────────────────────────────┘        │
```
- Sale 1 minuto antes del cierre, encima de WEB-02, WEB-03 o WEB-04, con el mismo sonido, una vez. Si el sonido está desactivado, solo se ve.
- Da la hora del cierre en lugar de una cuenta regresiva: se lee una vez y no se repite en el lector de pantalla cada segundo.
- El foco va a "Continuar". Escape hace lo mismo. Un clic fuera del cuadro no hace nada.
- Al continuar, el cuadro se cierra y el foco vuelve a donde estaba; lo escrito en WEB-03 sigue ahí. El plazo empieza de nuevo **solo si el servidor lo confirma**.
- Si la confirmación falla, el cuadro se queda con "No se pudo completar la operación; intente nuevamente" y el botón activo. A la hora indicada la sesión se cierra igual.
- Sin respuesta: WEB-01 con el mensaje de sesión cerrada. Si el equipo estuvo suspendido y la hora ya pasó, se va directo a WEB-01, sin mostrar antes los casos.
- Solo en la web. La app no cambia.

### WEB-06 — Rol sin acceso
```
│                              ⛔                              │
│             Su rol no tiene acceso a esta página.            │
│                  El intento quedó registrado.                │
│                          [ SALIR ]                           │
```
- Sale al ingresar con un rol que no es revisor. No hay encabezado con nombre, número ni lista detrás. "Salir" vuelve a WEB-01.
- No dice qué rol hace falta (como ERR-01).
- Si un revisor abre por otra vía un caso de su propia consulta (E6): los textos de ERR-01, "No tiene permiso para usar esta función." y "El intento quedó registrado.", con "Volver a pendientes". Sin fotos.

## App del agente

### ALA-01 — Su verificación se cerró
```
┌──────────────────────────────┐
│ DATOS SINTÉTICOS · PROTOTIPO │
├──────────────────────────────┤
│ ● Su verificación V-0007  [✕]│  ← azul neutro
│   ya fue revisada          › │
├──────────────────────────────┤
│ (la pantalla en que estaba)  │

│ ⌛ Su verificación V-0002  [✕]│
│   venció sin revisión      › │
```
- Una vibración corta y el aviso, en cualquier pantalla de la app con la sesión activa. No sale en el login.
- **Mismo color y misma vibración siempre.** No dice ni deja adivinar la decisión. Los íconos son los de VER-01.
- Empuja el contenido hacia abajo: no tapa "←", el obturador ni ningún botón.
- Al tocarlo se abre VER-02 de esa verificación, con los textos de HU-06. VER-02 se abre **encima**: "←" vuelve a la pantalla en que estaba, con la placa, el motivo o la comparación en curso sin perderse.
- Se queda hasta que lo toque o pulse ✕. No desaparece solo.
- Si se cierran varias a la vez: una sola vibración, y los avisos salen de a uno, el más antiguo primero. Al cerrar o tocar uno, aparece el siguiente.
- Si VER-01 o VER-02 está abierta, su estado se actualiza también.
- App en segundo plano: al volver con la sesión activa, se avisa una vez. Si hay que ingresar de nuevo, no se avisa.

### ALA-02 — No se está actualizando
```
├──────────────────────────────┤
│ ⚠ El estado de sus           │  ← ámbar
│   verificaciones no se está  │
│   actualizando. Última       │
│   actualización: 11:04       │
├──────────────────────────────┤
```
- Mismo lugar que ALA-01; si salen los dos, este va arriba. No vibra y no tiene ✕: desaparece con la siguiente respuesta correcta.
- VER-01 y VER-02 siguen mostrando el último estado que confirmó el servidor.
- Los cierres ocurridos durante la falla se avisan al recuperarse, con ALA-01.
- Si aún no hubo ninguna respuesta correcta desde el ingreso, va sin la segunda frase.

## Textos nuevos (punto 5 de la HU)

| Texto | Estado | Nota |
|---|---|---|
| "Nuevo caso pendiente de revisión" | **Validado** | — |
| "N casos nuevos pendientes de revisión" | Agregado | Para dos o más |
| "Su verificación V-xxxx ya fue revisada" | **Validado** | No dice la decisión |
| "Su verificación V-xxxx venció sin revisión" | **Validado** | VER-02 sigue diciendo "No concluyente — verifique por otros medios" |
| "No se está actualizando. Última actualización: hh:mm" | **Validado, solo en la web** | — |
| "El estado de sus verificaciones no se está actualizando. Última actualización: hh:mm" | **Cambiado, en la app** | El aviso sale en cualquier pantalla. Sobre un resultado de placa, el texto corto se leería como si ese resultado estuviera desactualizado |
| "El sonido está desactivado." · "Activar sonido" | Agregado | Punto 4 |
| "¿Sigue ahí?" | **Validado** | — |
| "Su sesión se cerrará a las hh:mm por inactividad y dejará de recibir avisos." · "Continuar" | Agregado | E8 pide el botón, no su texto |
| "Su sesión se cerró por inactividad. No recibirá avisos hasta que ingrese de nuevo." | Agregado, solo en la web | E8. La app conserva "Su sesión se cerró por inactividad. Ingrese de nuevo." |
| "Su rol no tiene acceso a esta página." | Agregado | E7 |
| "← Volver a pendientes" | Reusado | El texto de REV-04, en WEB-03 |

Etiquetas solo para lector de pantalla: "Cerrar aviso" (✕) y "Revisar V-xxxx" (botón de cada tarjeta).

## Teclado y accesibilidad (web)
- Todo se hace con Tab, Mayús+Tab, Enter, Espacio y flechas (opciones de la decisión). Sin atajos propios. Enter dentro del motivo hace un salto de línea, no guarda.
- Orden del foco = orden visual: encabezado, avisos, contenido. En WEB-03: volver, candidatos, decisión, motivo, guardar.
- Controles nativos (`button`, `input`, `textarea`, `fieldset` con `legend`) y contorno de foco visible de 3 px en `Colores.primario`.
- Al cambiar de pantalla, el foco va al título. Una actualización automática **nunca** mueve el foco; si desaparece la tarjeta que lo tenía, va al título de la lista.
- Caso nuevo y "no se está actualizando": `role="status"`, sin interrumpir. Se anuncian al aparecer, no cada 15 segundos. ¿Sigue ahí?: `alertdialog`, con el foco dentro.
- Ningún aviso depende solo del sonido, la vibración o el color: siempre hay texto.
- Fotos con `alt` "Captura" y "Referencia", sin describir a la persona.
- Legible con el zoom del navegador al 200 %. `lang="es-PE"`.
- El campo del motivo va con `autocomplete="off"`, para que el navegador no guarde lo escrito.

## Decisiones de diseño
- Los avisos van en una zona fija dentro de la página, no en ventanas emergentes ni en notificaciones del navegador (fuera de alcance).
- Azul neutro para avisos de casos: informan que hay trabajo o que algo se cerró, no son una alerta sobre una persona. Ni rojo ni verde.
- El mismo sonido para el caso nuevo y para "¿Sigue ahí?": en los dos, el revisor tiene que mirar la pantalla.
- C8: estos avisos reemplazan, solo para HU-11, el "sin badges, sonidos ni notificaciones" de REV-01. La revisión en la app sigue sin ellos.

## Elementos no solicitados por la HU (pendientes de aprobación)
- Número en el título de la pestaña: permite verlo con otra pestaña delante.
- ✕ para cerrar los avisos.
- Quitar las fotos de WEB-03 cuando una actualización confirma que el caso ya no está pendiente, sin esperar a "Guardar".

## Puntos que afectan el diseño
1. **Qué cuenta como actividad en la web (LEAD/ARCH, C9).** Propuesta de UX, igual que en la app: cualquier clic o tecla en la página, y el servidor se entera aunque no se pida ningún dato. Si no, a quien tarda escribiendo un motivo se le cerraría la sesión. Mover el mouse no cuenta.
2. **E4, "se avisa de los casos que entraron o se cerraron durante la falla".** Se leyó así: los que entraron se avisan al revisor y los que se cerraron, al agente. Al revisor un caso cerrado solo le sale de la lista.
3. **Abrir VER-02 encima (DEV).** Hoy la app reemplaza una pantalla por otra y se perdería lo que el agente estaba haciendo. Si no entra antes del corte, avisar a UX antes de cambiarlo.
4. PA #18 (10 minutos), PA #2 (quién revisa) y PA #39 (tecnología) siguen abiertos para el MININTER. Ninguno cambia estas pantallas.

## Fuera de alcance respetado
- Sin push, correo ni SMS; sin consulta, bitácora ni administración en la web; sin filtros, búsqueda, historial, zoom de fotos ni control de volumen.
- Sin cambios en los textos de resultado aprobados ni en la revisión desde la app.
