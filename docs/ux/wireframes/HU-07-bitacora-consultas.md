# Wireframes — HU-07: Registrar cada consulta en una bitácora

## Proyecto / herramienta
- Herramienta: texto estructurado; prototipo vía `../bolt-prompt.md` (pendiente PA 14)
- Canal/formato: app móvil Android (referencia, ADR-0010), vertical. **Si se ve en app o en web está pendiente (PA 24).**

## Pantallas

| # | Pantalla / Estado | Escenario Gherkin | ID |
|---|---|---|---|
| 1 | Bitácora (lista, solo lectura) | E1 Una consulta queda registrada; E2 (sin controles de edición) | BIT-01 |
| 2 | Detalle de registro | E3 Datos sensibles; E2 | BIT-02 |

E1 y E2 se cumplen sobre todo en el backend: la bitácora solo admite inserciones. La UI acompaña sin ofrecer controles para editar o borrar.

### BIT-01 — Bitácora
```
┌──────────────────────────────┐
│ Bitácora               [Salir│
│ Rol: Supervisor              │
├──────────────────────────────┤
│ ┌ - - - - - - - - - - - - -┐ │
│ │ Filtros ▾                │ │  ← plegados; un toque los abre
│ └ - - - - - - - - - - - - -┘ │
│ 18/11 11:10 · revisor1       │
│  Decisión de revisión        │
│  Coincidencia descartada por │
│  el revisor                  │
│ 18/11 10:51 · jperez         │
│  Verificación de rostro      │
│  Posible coincidencia —      │
│  requiere revisión           │
│ 18/11 10:42 · jperez         │
│  Placa ABC-123 · Motivo… ·   │
│  Tiene requisitoria          │
│ 18/11 10:40 · jperez         │
│  Inicio de sesión            │
│ 18/11 10:39 · jperez         │
│  Intento fallido             │
│ 18/11 10:35 · jperez         │
│  Acceso denegado · Revisión  │
│ 18/11 10:30 · sistema        │
│  Error · Fuente de placas    │
│ 18/11 09:12 · sistema        │
│  Revisión vencida · V-0002 · │
│  24 h sin revisión  [PA 23]  │
│ 18/11 09:12 · sistema        │
│  Captura eliminada · V-0002 ·│
│  causa: vencimiento 24 h     │
│ [SINTÉTICO] en cada registro │
└──────────────────────────────┘
```
- Tipos que se ven en el prototipo: inicio de sesión, intento fallido, cuenta bloqueada, consulta de placa, verificación de rostro, decisión de revisión, revisión vencida, captura eliminada (`CAPTURA_ELIMINADA`, ADR-0008, con su causa: decisión del revisor o vencimiento de 24 h), acceso denegado, error.
- Desde CONTRATO-HU-07 v11 (HU-13, 2026-12-17) se suma "Foto de referencia vista por el agente" (`REFERENCIA_VISTA`), también en el filtro de tipo y en BIT-02. Nunca muestra la foto, el código ni el nombre.
- Las revisiones vencidas solo se ven aquí (HU-06 E4: salen de la cola del revisor). Llevan la marca PA 23.
- Sin botones de editar, borrar ni exportar.
- **Sin marcas internas en pantalla** (CONTRATO-HU-07 v8, decisión del humano del 2026-12-15): la app no muestra "PA 24". El PA 24 sigue abierto, solo en los documentos. La marca `[PA 23]` del dibujo es una nota de este documento; tampoco se ve en la app.

### BIT-01 · filtros desplegados (CONTRATO-HU-07 v3 y v4, 2026-11-19)
```
│ ┌ - - - - - - - - - - - - -┐ │
│ │ Filtros ▴                │ │
│ │ Usuario                  │ │
│ │ [______________________] │ │
│ │ Desde        Hasta       │ │
│ │ [dd/mm/aaaa] [dd/mm/aaaa]│ │
│ │ ⚠ Use fechas con el      │ │  ← solo si una fecha no es válida;
│ │   formato dd/mm/aaaa.    │ │    no se envía la solicitud
│ │ Tipo                     │ │
│ │ (Inicio de sesión) (…)   │ │  ← una opción por etiqueta de tipo
│ │ Resultado                │ │
│ │ (Tiene requisitoria) (…) │ │
│ │ [   Aplicar filtros    ] │ │
│ └ - - - - - - - - - - - - -┘ │
│ <lista de registros>         │
```
- **Plegados por defecto** (CONTRATO-HU-07 v4): "Filtros ▾" abre el panel con un toque y "Filtros ▴" lo cierra. Así la lista queda arriba en el teléfono.
- "Aplicar filtros" consulta con los filtros elegidos y pliega el panel.
- "Desde" y "Hasta" usan el teclado numérico. El selector de fecha queda para cuando se resuelva el PA 24.
- Con el panel plegado no se ve si hay filtros activos: el contador "Filtros (n)" no está en el contrato. Si el área usuaria lo pide al resolver el PA 24, hace falta una versión nueva del contrato.

### Textos de "Resultado" en BIT-01 y BIT-02 (CONTRATO-HU-07 v9, 2026-12-15)

| Valor de la API | Texto en pantalla |
|---|---|
| `con_requisitoria` | Tiene requisitoria |
| `sin_requisitoria` | Sin requisitoria registrada |
| `placa_no_registrada` | Placa no registrada |
| `error` | Error |
| `candidato` | Posible coincidencia — requiere revisión |
| `no_concluyente` | No concluyente — verifique por otros medios |
| `sin_coincidencia` | Sin coincidencia en la lista consultada |
| `captura_rechazada` | Captura rechazada |
| `confirmar` | Coincidencia confirmada por el revisor |
| `descartar` | Coincidencia descartada por el revisor |
| cualquier otro | Resultado no reconocido |

- `no_concluyente` se lee igual en "Verificación de rostro" y en "Decisión de revisión": el tipo de evento, arriba, dice cuál es.
- Nunca se muestra el valor de la API ni se convierte un valor desconocido en un resultado negativo (regla 7). Si el registro no trae resultado, no hay línea.
- Las decisiones usan los textos que VER-02 tenía al aprobarse la v9, no los de los botones del revisor. Desde HU-13, VER-02 confirmada muestra otro texto, dirigido al agente ("… Verifique la identidad con el DNI antes de actuar."); la bitácora no cambia. "Coincidencia confirmada por el revisor" sigue sujeta al PA 28.
- El filtro "Resultado" ofrece solo los cuatro primeros. Filtrar por resultado de rostro o por decisión queda para cuando se resuelva el PA 24.
- "Código de error" muestra el código de la API.

### BIT-02 — Detalle
```
│ ←  Registro #000123          │
│ 🔒 Registro de solo lectura   │
│ Usuario: jperez              │
│ Fecha y hora: 18/11/2026     │
│   10:51:22                   │
│ Tipo: Verificación de rostro │
│ Motivo: <texto>              │
│ Resultado: Posible           │
│   coincidencia — requiere    │
│   revisión                   │
│ ID de captura: CAP-7f3a…     │
│ Score: 0.71                  │
│ Imagen: no almacenada        │
│ Origen: datos sintéticos     │
```
- E3: se ven el ID de captura y el score. La imagen nunca aparece.
- En un registro de placa no hay ID de captura ni score.

## Decisiones de diseño
- Lista cronológica inversa con una tarjeta por registro, legible en el teléfono.
- El candado y el texto "solo lectura" hacen visible la regla de E2.

## Elementos no solicitados (aprobados el 2026-11-18)
- Toda la pantalla de consulta: HU-07 define qué se registra, no quién lo consulta (PA 24). Se diseñó porque el encargo pide "bitácora" en el prototipo navegable.
- Filtros (PA 24).

## Puntos abiertos que afectan el diseño
- PA 24: quién la consulta, desde dónde y con qué filtros.
- PA 9: resuelto por ADR-0003 (rol supervisor).
- PA 16: tiempo de conservación. Sin UI.

## Fuera de alcance respetado
- Firma y sellado de tiempo; exportación.
