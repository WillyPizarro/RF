# Wireframes — HU-13: Ver la foto de referencia tras la confirmación del revisor

> **Estado: textos y estados fijados por UX el 2026-12-17** (CONTRATO-HU-13 v1, "El UX puede ajustarlos antes de que empiecen las pruebas"). Base: `docs/hus/HU-13-foto-referencia-agente.md` y `docs/contratos/CONTRATO-HU-13.md` §3, aprobados por el humano el 2026-12-17. El guion automático de la placa (parte B) está en [HU-03-consultar-placa.md](HU-03-consultar-placa.md), PLA-01.

## Proyecto / herramienta
- Herramienta: texto estructurado. No está en el prototipo navegable.
- Canal/formato: app móvil Android (referencia, ADR-0010), vertical. Todo ocurre dentro de VER-02: no hay pantallas nuevas.

## Pantallas

| # | Pantalla / Estado | Escenario Gherkin (HU-13) | ID |
|---|---|---|---|
| 1 | Confirmada, un candidato, foto sin abrir | E1 | VER-02 · confirmada |
| 2 | Cargando la foto | E1 (transición) | VER-02 · cargando foto |
| 3 | Foto abierta | E1 | VER-02 · foto |
| 4 | Confirmada, dos o tres candidatos | E7 | VER-02 · varios |
| 5 | No se pudo cargar la foto | E4 (los dos escenarios) | VER-02 · error de foto |
| 6 | No se pudieron cargar el código y el nombre | Regla 7 · CONTRATO-HU-13, decisión 4 | VER-02 · sin datos |
| 7 | Descartada, no concluyente, pendiente o vencida | E2 | VER-02, sin cambios (HU-06) |

E3, E5 y E6 no tienen pantalla nueva: son rechazos del servidor, o pantallas que no cambian (REV-01 a REV-04).

### VER-02 · confirmada — un candidato
```
┌──────────────────────────────┐
│ ←  V-0005                    │
├──────────────────────────────┤
│ V-0005 · 18/12 09:30         │
│ Resultado inicial:           │
│ Posible coincidencia —       │
│ requiere revisión            │
│                              │
│ Posible coincidencia         │  ← negrita
│ confirmada por el revisor.   │
│ Verifique la identidad con   │
│ el DNI antes de actuar.      │
│ 18/12 09:45                  │  ← hora de la decisión
│                              │
│ ┃ Código de requisitoria:    │
│ ┃ REQ-SINT-0051              │
│ ┃ Persona: Persona           │
│ ┃ Sintética 05-1             │
│ ┃ [ Ver foto de referencia ] │
│                              │
│ [ Avisar al 105 (simulado) ] │  ← HU-09, sin cambios
└──────────────────────────────┘
```
- Orden fijo: resultado inicial, texto de la confirmación con su hora, persona o personas, aviso al 105.
- El texto del DNI sale con el detalle y **no espera** al código, al nombre ni a la foto. Se ve en todos los estados de abajo.
- El texto del DNI va en negrita, con el mismo tamaño que "Posible coincidencia — requiere revisión". Si fuera más débil, lo primero que se leería es que falta revisar. Sin rojo, sin verde y sin ✓.
- Mientras llegan el código y el nombre se ve **un solo** indicador de carga, el que hoy tiene el aviso al 105.
- Con un candidato no se escribe "Candidato 1 de 1".
- Sin captura, score, motivo ni nombre del revisor.

### VER-02 · cargando foto
```
│ ┃ Persona: …                 │
│ ┃ [ Cargando foto de        ]│  ← el mismo botón, desactivado
│ ┃ [ referencia…             ]│
```
- El texto cambia dentro del botón, así nada se mueve mientras carga. Es texto legible sobre gris, como "Aviso simulado registrado", no el gris claro de los botones desactivados.
- Con varios candidatos solo cambia el que se tocó. Los demás siguen activos.

### VER-02 · foto
```
│ ┃ Código de requisitoria: …  │
│ ┃ Persona: …                 │
│ ┃ Foto de referencia         │  ← rótulo visible
│ ┃ ┌────────────────────────┐ │
│ ┃ │                        │ │
│ ┃ │         (foto)         │ │  ← ocupa el lugar del botón
│ ┃ │                        │ │
│ ┃ └────────────────────────┘ │
```
- La foto se ve **entera**, sin recortar ni deformar, al ancho disponible y con 360 dp de alto como máximo. Borde gris fino.
- El rótulo evita que el agente la tome por su propia captura, que ya no existe.
- Queda a la vista hasta salir del detalle. No hay botón para cerrarla, ampliarla, guardarla ni compartirla.
- Se suelta al salir de VER-02, también al abrir la vista previa del aviso al 105 (AVI-01). Al volver está otra vez "Ver foto de referencia", y tocarlo es otra apertura en la bitácora.
- Que VER-02 se actualice sola (HU-12) no abre, cierra ni vuelve a pedir ninguna foto.

### VER-02 · varios — dos o tres candidatos
```
│ Posible coincidencia         │
│ confirmada por el revisor.   │
│ Verifique la identidad con   │
│ el DNI antes de actuar.      │
│ 18/12 09:45                  │
│                              │
│ Hay varias posibles          │
│ coincidencias. El revisor no │
│ señaló cuál.                 │
│                              │
│ ┃ Candidato 1 de 3           │
│ ┃ Código de requisitoria: …  │
│ ┃ Persona: …                 │
│ ┃ [ Ver foto de referencia ] │
│                              │
│ ┃ Candidato 2 de 3           │
│ ┃ …                          │
│ ┃ Candidato 3 de 3           │
│ ┃ …                          │
│                              │
│ [ Avisar al 105 (simulado) ] │
```
- Los bloques son iguales entre sí: mismo borde, mismo tamaño, mismo orden que en el aviso al 105. El primero no se destaca.
- Cada foto se abre por separado. Puede haber más de una abierta, cada una bajo su código y su nombre.

### VER-02 · error de foto
```
│ ┃ Persona: …                 │
│ ┃ ┌────────────────────────┐ │
│ ┃ │ No se pudo cargar la   │ │  ← gris, como el error del 105
│ ┃ │ foto de referencia;    │ │
│ ┃ │ intente nuevamente     │ │
│ ┃ └────────────────────────┘ │
│ ┃ [       Reintentar       ] │
```
- Reemplaza al botón solo en ese candidato. El código, el nombre, el texto del DNI y los otros candidatos no cambian.
- Gris neutro, no ámbar ni rojo: no debe leerse como un resultado (regla 7).
- Al reintentar, el bloque se queda y "Reintentar" pasa a "Cargando foto de referencia…", desactivado. Si sale bien, la foto reemplaza al bloque y al botón.
- El mismo texto para toda falla (fuente, red, demora, bitácora caída o imagen que no abre). No se explica la causa.

### VER-02 · sin datos — falla la carga del código y el nombre
```
│ Posible coincidencia         │
│ confirmada por el revisor. … │
│ 18/12 09:45                  │
│ ┌──────────────────────────┐ │
│ │ No se pudieron cargar los│ │  ← bloque A13 de HU-09,
│ │ datos de la persona ni el│ │     con el texto de VER-02
│ │ aviso simulado al 105;   │ │
│ │ intente nuevamente       │ │
│ └──────────────────────────┘ │
│ [        Reintentar        ] │
```
- Un solo bloque y un solo "Reintentar", que recupera el código, el nombre y el aviso. Sin "Ver foto de referencia" (decisión 4).
- **Pausa tras recuperarse (CONTRATO-HU-13 v1.3):** durante los 500 ms siguientes a que aparecen, "Ver foto de referencia" y "Avisar al 105 (simulado)" ignoran los toques. No se ven ni se anuncian desactivados, y no se mueven. Así un doble toque en "Reintentar" no abre una foto ni el aviso.
- **Texto propio de VER-02, aprobado por el humano el 2026-12-17.** El de A13 habla solo del aviso al 105, y el agente podía creer que los datos de la persona no existen. PLA-05 sigue con el texto de A13.
- Solo cambia el texto visible. El estilo del bloque, "Comprobando…", la etiqueta del lector en "Reintentar" y el foco al recuperarse siguen como en HU-09 (A13).

## Textos fijados

| Texto en pantalla | Dónde | Origen |
|---|---|---|
| "Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar." | Confirmada | **Aprobado por el humano.** No se cambia |
| "Hay varias posibles coincidencias. El revisor no señaló cuál." | Dos o tres candidatos | **Aprobado por el humano.** No se cambia |
| "Candidato n de N" | Dos o tres candidatos | HU-13 E7 |
| "Código de requisitoria: …" y "Persona: …" | Cada candidato | Los mismos de AVI-01 (HU-09) |
| "Ver foto de referencia" | Botón | HU-13 E1 |
| "Cargando foto de referencia…" | El mismo botón, desactivado; también al reintentar | **UX** (el contrato no fijaba el texto) |
| "Foto de referencia" | Rótulo sobre la foto | **UX** (el contrato solo lo pedía para el lector) |
| "No se pudo cargar la foto de referencia; intente nuevamente" | Error de la foto, sin punto final | HU-13 E4 |
| "Reintentar" | Error de la foto y "sin datos" | HU-13 E4 · HU-09 A13 |
| "No se pudieron cargar los datos de la persona ni el aviso simulado al 105; intente nuevamente" | "Sin datos", solo en VER-02, sin punto final | **Aprobado por el humano** (2026-12-17, propuesta de UX). No se cambia |

## Accesibilidad

| Elemento | Qué anuncia el lector: un candidato | Dos o tres candidatos |
|---|---|---|
| Botón | "Ver foto de referencia" | "Ver foto de referencia, candidato 2 de 3" |
| Cargando | "Cargando foto de referencia…" | "Cargando foto de referencia…, candidato 2 de 3" |
| Foto | "Foto de referencia, código de requisitoria REQ-SINT-0051" | "Foto de referencia, candidato 2 de 3, código de requisitoria REQ-SINT-0051" |
| Reintentar | "Reintentar, foto de referencia" | "Reintentar, foto de referencia, candidato 2 de 3" |

- Orden de lectura: el mismo de la pantalla. El texto del DNI se lee antes que los datos de la persona.
- **Al tocar,** se anuncia que está cargando.
- **Si carga bien,** el foco pasa a la foto. El botón desaparece y, sin esto, el lector volvería al inicio de la pantalla. El rótulo visible no se lee aparte, para no repetir.
- **Si falla,** el error se anuncia, también cuando un reintento vuelve a fallar. El foco queda en "Reintentar".
- Nada de esto se anuncia ni mueve el foco si el agente no tocó nada.
- Botones de 48 dp de alto como mínimo. Con la letra del sistema al máximo, los textos pasan a otra línea y no se cortan.

## Decisiones de diseño aplicadas
- La foto se abre en el mismo lugar del botón, bajo su código y su nombre: no puede parecer de otra persona.
- El bloque de cada candidato es el de AVI-01, para que el agente lo reconozca.
- "Ver foto de referencia" es un botón secundario (borde), como el del aviso al 105. Ninguno de los dos es la acción esperada: lo principal es el texto del DNI.

## Elementos no solicitados por la HU (decididos por UX, a la vista del LEAD)
1. Rótulo visible "Foto de referencia" sobre la foto.
2. Texto "Cargando foto de referencia…" en el botón.

## Para mirar en las capturas y en el teléfono
- Que, al recuperar "sin datos", "Ver foto de referencia" no aparezca justo donde estaba "Reintentar": un segundo toque abriría la foto y dejaría un registro que nadie quiso. No es un riesgo medido. Es el mismo efecto anotado en PLA-05 (`../revisiones/HU-09-aprobacion-final-S23.md`, obs. 1).
- Foto vertical y foto horizontal, enteras.
- Tres candidatos con letra al máximo: "Avisar al 105 (simulado)" se alcanza desplazando.

## Puntos abiertos de negocio que afectan el diseño
- Para un piloto: si el revisor debe señalar a cuál de los candidatos confirma, hasta cuándo se ve la foto, y la opinión del área legal (HU-13, puntos abiertos 1 a 3).
- PA 28: redacción definitiva de la coincidencia confirmada.
- PA 27: el agente no ve el motivo del revisor.

## Fuera de alcance respetado
- Sin captura del agente, sin foto antes de la decisión, sin descargar ni compartir, sin foto en los avisos de HU-09 y HU-12, sin cambios en REV-01 a REV-04.
