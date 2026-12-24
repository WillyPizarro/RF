# Wireframes — HU-03: Consultar si una placa tiene requisitoria

## Proyecto / herramienta
- Herramienta: texto estructurado; prototipo vía `../bolt-prompt.md` (pendiente PA 14)
- Canal/formato: app móvil Android (referencia, ADR-0010), vertical

## Pantallas

| # | Pantalla / Estado | Escenario Gherkin | ID |
|---|---|---|---|
| 1 | Formulario placa + motivo | E1 (When) | PLA-01 |
| 2 | Falta motivo | E2 El usuario no indica el motivo | PLA-02 |
| 3 | Formato no válido | E4 La placa no tiene un formato válido | PLA-03 |
| 4 | Consultando | Transición | PLA-04 |
| 5 | Placa con requisitoria | E1 (Then) | PLA-05 |
| 6 | Sin requisitoria registrada | E5 La placa no tiene requisitoria en la fuente consultada | PLA-06 |
| 7 | No se pudo completar | E3 Fuente no disponible | PLA-07 |
| 8 | Placa no registrada | Sin escenario propio: CONTRATO-HU-03 decisión 3 (aprobada por el humano el 2026-11-19) y CONTRATO-HU-08 decisión 3 | PLA-08 |
| 9 | Guion automático al escribir | E6 Guion automático al escribir (CONTRATO-HU-13, parte B) | PLA-01 · guion |

### PLA-01 — Consultar placa
```
┌──────────────────────────────┐
│ ←  Consultar placa           │
├──────────────────────────────┤
│ Placa              [PA 20]   │
│ [ ABC-123            ] [📷]  │  ← 📷 = "Leer con cámara" (HU-04)
│                              │
│ Motivo de consulta * [PA 21] │
│ [Seleccione ▾]               │
│   Opción 1 (por definir)     │
│   Opción 2 (por definir)     │
│   Opción 3 (por definir)     │
│   Otro                       │
│ si elige "Otro":             │
│ Describa el motivo *         │
│ [texto, mín. 10 caracteres]  │
│                              │
│  [       CONSULTAR        ]  │
└──────────────────────────────┘
```
- La placa se muestra en mayúsculas y con fuente monoespaciada, para leerla bien.
- El componente de motivo es el mismo que en ROS-01: catálogo configurable más "Otro" (ADR-0011, provisional). Las opciones siguen "por definir": el catálogo inicial de ARCH se valida con el área usuaria y no se muestra como decidido.

### PLA-01 · guion — Guion automático al escribir (agregado el 2026-12-17, HU-03 E6, CONTRATO-HU-13 §4)
```
 escribe A B C 1 2             escribe el 3
│ Placa                  │    │ Placa                  │
│ [ ABC12|        ] [📷] │ →  │ [ ABC-123|      ] [📷] │
```
- El guion aparece **solo al completar la placa**, no después del tercer carácter. El cursor queda al final, o en el mismo punto del texto si se corrigió en medio.
- **Sin textos nuevos.** Ni aviso, ni color, ni animación: la persona ve la placa con guion en el campo antes de consultar, y otra vez en el resultado.
- El ejemplo gris del campo vacío sigue siendo `ABC-123`, y PLA-03 sigue pidiendo el formato con guion.
- Mientras se borra, el guion no reaparece. Si falta al pulsar "Consultar", el campo muestra `ABC-123` antes de pasar a PLA-04, y PLA-04 y el resultado también lo muestran.
- Si el texto no cumple el formato (`ABCDEF`, `ABC12`), no cambia nada en el campo y "Consultar" lleva a PLA-03, como hoy.
- **Accesibilidad:** la etiqueta del campo sigue siendo "Placa". No se agrega un anuncio propio por el guion, y el foco no sale del campo. Al recorrerlo, el lector lee el valor con guion.
- La placa que llega de la cámara no cambia (HU-04).

### PLA-01 · sin catálogo — No se pudo cargar el catálogo de motivos (agregado el 2026-11-19, CONTRATO-HU-03 v4)
```
┌──────────────────────────────┐
│ ←  Consultar placa           │
├──────────────────────────────┤
│            ⚠                 │
│ No se pudo completar la      │
│ consulta; intente nuevamente │
│                              │
│  [       REINTENTAR       ]  │  ← vuelve a pedir el catálogo
│  [ Volver ]                  │  ← al inicio
└──────────────────────────────┘
```
- Se muestra si `GET /v1/motivos` falla. Usa el mismo texto y el mismo estilo que PLA-07.
- No muestra el formulario: sin catálogo no se puede elegir el motivo, y sin motivo no hay consulta (regla 2). Tampoco dice nada que se lea como un resultado (regla 7).

### PLA-02 — Falta motivo
```
│ Motivo de consulta *         │
│ [________________________]   │  ← borde rojo
│ ⚠ Indique el motivo de la    │
│   consulta.                  │
```
- No se envía nada (E2). El foco se mueve al campo de motivo.
- Si eligió "Otro" con menos de 10 caracteres: "Describa el motivo (mínimo 10 caracteres)." Tampoco se envía (ADR-0011).

### PLA-03 — Formato no válido
```
│ Placa                        │
│ [ HOLA MUNDO          ]      │  ← borde rojo
│ ⚠ El formato de placa no es  │
│   válido. Formato esperado:  │
│   ABC-123 (3 letras o        │
│   números, guion, 3 números) │
│                  [PA 20]     │
```
- No se envía nada (E4). El mensaje muestra el formato esperado mientras el PA 20 siga abierto (ADR-0011). Si faltan el motivo y el formato a la vez, se muestran los dos mensajes juntos.

### PLA-04 — Consultando
```
│        ◌  Consultando…       │
│   Placa ABC-123              │
```
- El botón se desactiva para que no se envíe dos veces.

### PLA-05 — Placa con requisitoria
```
┌──────────────────────────────┐
│ ←  Resultado                 │
├──────────────────────────────┤
│ ┌──────────────────────────┐ │
│ │ ■ ROJO                    │ │
│ │  ABC-123                  │ │
│ │  TIENE REQUISITORIA       │ │
│ └──────────────────────────┘ │
│ ┌ - - - - - - - - - - - - -┐ │
│ │ Datos adicionales  PA 15 │ │
│ │ (campos por definir)     │ │
│ └ - - - - - - - - - - - - -┘ │
│ Motivo: <texto ingresado>    │
│ Consultado: 18/11/2026 10:42 │
│                              │
│  [     NUEVA CONSULTA     ]  │
└──────────────────────────────┘
```
- El bloque PA 15 se ve solo en la variante "Estado + datos". En "Solo estado" no aparece.
- No hay botones de acción operativa (llamar, alertar, etc.).

### PLA-06 — Sin requisitoria registrada (E5)
```
│ ┌──────────────────────────┐ │
│ │ ■ GRIS NEUTRO            │ │
│ │  DEF-456                 │ │
│ │  Sin requisitoria        │ │
│ │  registrada en la fuente │ │
│ │  consultada              │ │
│ └──────────────────────────┘ │
│ [Datos adicionales — PA 15]  │
│ Motivo / fecha-hora          │
│  [     NUEVA CONSULTA     ]  │
```
- Sin verde ni ✓ (E5: nada que se lea como "vehículo limpio"). Texto literal de E5. La consulta queda en la bitácora.

### PLA-07 — No se pudo completar
```
│            ⚠                 │
│ No se pudo completar la      │
│ consulta; intente nuevamente │
│                              │
│  [       REINTENTAR       ]  │  ← conserva placa y motivo
│  [ Volver ]                  │
```
- Texto literal de E3. Nunca dice "sin requisitoria". Ícono y color distintos a los de un resultado.
- El error queda en la bitácora (backend).

### PLA-08 — Placa no registrada (agregada el 2026-11-19)
```
┌──────────────────────────────┐
│ ←  Resultado                 │
├──────────────────────────────┤
│ ┌──────────────────────────┐ │
│ │ ■ GRIS AZULADO NEUTRO    │ │
│ │  XYZ-999                 │ │
│ │  Placa no registrada en  │ │
│ │  la fuente consultada.   │ │
│ │  Verifique la placa.     │ │
│ └──────────────────────────┘ │
│ Motivo: <texto ingresado>    │
│ Consultado: 19/11/2026 10:42 │
│                              │
│  [         VOLVER         ]  │  → PLA-01 con placa y motivo cargados
└──────────────────────────────┘
```
- La API responde `200` con `resultado = placa_no_registrada` (la fuente devolvió `404`). Texto literal del contrato.
- **No es "sin requisitoria" ni un error de fuente** (regla 7): el texto es distinto al de PLA-06, no hay ícono de advertencia ni "Reintentar" como en PLA-07, y no se usa verde, ✓ ni rojo. El tono es gris azulado neutro, como "No concluyente", para que no se confunda con el gris de PLA-06.
- La única acción es "Volver": regresa a PLA-01 con la placa y el motivo cargados, para corregir la placa y consultar de nuevo. La flecha ← hace lo mismo.
- La consulta queda en la bitácora como `CONSULTA_PLACA` con ese resultado (backend).
- No muestra el bloque PA 15: no hay datos que mostrar de una placa que la fuente no conoce.

## Decisiones de diseño
- Placa y motivo en el mismo formulario (E2 parte de "ingresó una placa").
- "Reintentar" conserva lo escrito, para no obligar a repetir el motivo.

## Elementos no solicitados (aprobados el 2026-11-18)
- PLA-06 y su redacción.
- "Nueva consulta" en los resultados.
- Placas sintéticas `DEF-456` y `GHI-789`.
- (2026-11-19) Placa sintética `XYZ-999`, no registrada. En el prototipo, cualquier placa con formato válido que no esté en la lista también da PLA-08.

## Puntos abiertos que afectan el diseño
- PA 15: datos visibles en el resultado (bloque marcado).
- PA 20: formatos de placa. Validación provisional `AAA-999` (ADR-0011, no verificada contra la normativa). De la respuesta depende dónde va el guion automático. Riesgo aceptado en CONTRATO-HU-13 §5: quien escriba `AB1234` verá `AB1-234`.
- PA 21: motivo, provisional según ADR-0011 (catálogo configurable + "Otro").
- PA 4: tiempo máximo de respuesta. No hay timeout visual definido; el simulador responde en unos 1,5 s.

## Fuera de alcance respetado
- Fuentes reales; consultas en lote.
