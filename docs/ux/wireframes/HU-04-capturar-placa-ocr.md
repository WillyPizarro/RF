# Wireframes — HU-04: Capturar la placa con la cámara

## Proyecto / herramienta
- Herramienta: texto estructurado; prototipo vía `../bolt-prompt.md` (pendiente PA 14)
- Canal/formato: app móvil Android (referencia, ADR-0010), vertical

## Pantallas

| # | Pantalla / Estado | Escenario Gherkin | ID |
|---|---|---|---|
| 1 | Visor de cámara | E1 (When) | OCR-01 |
| 2 | Confirmar o corregir lectura | E1 (Then) | OCR-02 |
| 3 | Lectura fallida | E2 La placa no se puede leer | OCR-03 |
| 4 | Sin permiso de cámara | E3 El usuario negó el permiso | OCR-04 |
| 5 | Explicación de ML Kit a pedido (sobre el visor) | E4 (CONTRATO-HU-04 v9: botón ⓘ, sin aviso automático) | OCR-01 · explicación |

### OCR-01 — Visor de cámara (CONTRATO-HU-04 v9)
```
┌──────────────────────────────┐
│ ✕  Leer placa                │
├──────────────────────────────┤
│░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░│
│░░░░┌──────────────────┐░░░░░░│
│░░░░│   marco de placa │░░░░░░│
│░░░░└──────────────────┘░░░░░░│
│░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░│
│ Encuadre la placa y toque    │
│ Capturar                     │
│ ┌────┐ ┌───────────────────┐ │
│ │ ⓘ  │ │    ◉ CAPTURAR     │ │  ← ⓘ 56 × 56, mismo alto que Capturar
│ └────┘ └───────────────────┘ │
│   Ingresar manualmente       │
└──────────────────────────────┘
```
- Se lee **una sola** imagen, solo al tocar "Capturar". No hay lectura continua (fuera de alcance).
- **Sin aviso automático (v9, PA #31):** al abrir OCR-01 no aparece ninguna tarjeta ni texto fijo sobre ML Kit, en ningún caso, y "Capturar" está activo desde el principio.
- **Botón ⓘ:** a la izquierda de "Capturar", en la misma fila (decisión 6). Etiqueta de accesibilidad `Datos que usa ML Kit`; al dejarlo presionado muestra esa misma etiqueta. Cuadrado de 56 × 56, borde `primario` y fondo transparente (estilo secundario); "Capturar" ocupa el resto de la fila. El ícono es de tamaño fijo: no crece con la letra del sistema.
- Está en el panel de abajo, no sobre el visor: no tapa el marco ni depende de la imagen de la cámara para verse.

### OCR-01 · explicación — Datos que usa ML Kit, a pedido (CONTRATO-HU-04 v9)
```
┌──────────────────────────────┐
│ DATOS SINTÉTICOS · PROTOTIPO │
│ ✕  Leer placa                │
├──────────────────────────────┤
│ ░░░░░ visor (atenuado) ░░░░░ │
│ ┌──────────────────────────┐ │
│ │ Antes de leer la placa   │▐│  ← barra de desplazamiento visible
│ │                          │ │
│ │ Para leer la placa, la   │ │
│ │ app usa ML Kit, una      │ │
│ │ herramienta de Google…   │ │
│ │                          │ │
│ │ [      ENTENDIDO       ] │ │
│ └──────────────────────────┘ │
│ ┌────┐ ┌───────────────────┐ │
│ │ ⓘ  │ │ ◉ Capturar (gris) │ │  ← los dos sin responder mientras se ve
│ └────┘ └───────────────────┘ │
│  [ Ingresar manualmente   ]  │  ← sigue activo
└──────────────────────────────┘
```
- **Textos exactos** (CONTRATO-HU-04 v8, sin cambios en la v9):
  - Título: `Antes de leer la placa`
  - Cuerpo: `Para leer la placa, la app usa ML Kit, una herramienta de Google que funciona en este teléfono. Según Google, ML Kit no le envía la foto ni la placa leída, pero sí le envía datos técnicos del teléfono y de uso, y un código de esta instalación.`
  - Botón: `Entendido`
- **Cuándo aparece:** solo al tocar ⓘ, cada vez que se toca, y nunca sola. No hay marca de "visto" en memoria ni en el teléfono, ni solicitud a la API, ni evento en la bitácora. No aparece en OCR-02, OCR-03 ni OCR-04 (OCR-04 tampoco tiene el ⓘ).
- **Cómo se cierra:** "Entendido" o "atrás" del sistema; la app sigue en OCR-01 con el visor y "Capturar" activos (decisión 7). Tocar fuera no hace nada (decisión 8). "Ingresar manualmente" sale de OCR-01, como antes.
- **Presentación:** tarjeta de información (`colores.info`), no ámbar ni rojo. Al abrirla, el foco del lector de pantalla va al título; al cerrarla, vuelve al ⓘ. "Entendido" mide al menos 48 × 48. Con la letra al máximo, la tarjeta se desplaza con la barra siempre visible y "Entendido" se alcanza.
- Revisión del botón: `../revisiones/PA-31-boton-ml-kit.md`. Motivos de la redacción: `../revisiones/HU-04.md`, sección "Aviso de telemetría de ML Kit en OCR-01".

### OCR-02 — Confirmar o corregir
```
│ Placa leída                  │
│ [ ABC-123            ] ✎     │  ← campo editable
│ Confirme o corrija la placa  │
│ antes de consultar.          │
│                              │
│  [    USAR ESTA PLACA     ]  │  → PLA-01 con la placa cargada
│  [ Volver a capturar ]       │
```
- No muestra la foto de la placa (no se guarda, por el supuesto de minimización).
- "Usar esta placa" **no consulta**: devuelve al formulario PLA-01, donde falta el motivo y el toque en "Consultar".

### OCR-03 — Lectura fallida
```
│            ⚠                 │
│ No se pudo leer la placa.    │
│ Pruebe de frente y con más   │
│ luz.                         │
│  [   VOLVER A INTENTAR    ]  │
│  [ Ingresar manualmente ]    │
```
- No se envía ninguna consulta (E2).

### OCR-04 — Sin permiso de cámara
```
│            📷✕               │
│ La app no tiene permiso para │
│ usar la cámara.              │
│ Para darlo: Ajustes ›        │
│ Aplicaciones › Movil Buscador│
│ › Permisos › Cámara.         │
│  [     ABRIR AJUSTES      ]  │
│  [ Ingresar manualmente ]    │
```
- Ruta de ajustes de Android (ADR-0010: Android de referencia, provisional hasta el PA 12).

## Decisiones de diseño
- Disparo manual con botón grande, por la regla de no hacer lectura continua.
- "Ingresar manualmente" está siempre visible, como salida.

## Elementos no solicitados (aprobados el 2026-11-18)
- Botón "Abrir ajustes" (E3 dice "explica cómo"; el botón facilita hacerlo).

## Puntos abiertos que afectan el diseño
- PA 4: precisión mínima de la lectura.
- PA 16: conservar o no la imagen de la placa. Hoy no se guarda.
- PA 12: dispositivos (provisional: Android, ADR-0010).
- PA 31: telemetría de ML Kit. En el MVP el envío se mantiene y se informa con el botón ⓘ (OCR-01 · explicación) y una línea escrita en el acta o la guía de uso (decisión A, 2026-11-30); para producción queda abierto.

## Fuera de alcance respetado
- Lectura continua o automática; carga desde galería.
