# Wireframes — HU-05: Verificar un rostro y recibir posibles coincidencias

## Proyecto / herramienta
- Herramienta: texto estructurado; prototipo vía `../bolt-prompt.md` (pendiente PA 14)
- Canal/formato: app móvil Android (referencia, ADR-0010), vertical

## Pantallas

| # | Pantalla / Estado | Escenario Gherkin | ID |
|---|---|---|---|
| 1 | Motivo de la verificación | E1 (Dado: indicó el motivo) | ROS-01 |
| 2 | Captura de rostro | E1 (When) | ROS-02 |
| 2b | Explicación de ML Kit a pedido (botón ⓘ) | CONTRATO-HU-05 v1.7 §6 (PA #31) | ROS-02 · explicación |
| 3 | Captura rechazada con motivo | E2 No pasa el control de calidad | ROS-03 |
| 4 | Comparando | Transición | ROS-04 |
| 5 | Posible coincidencia — requiere revisión | E1 (Then) | ROS-05 |
| 6 | No concluyente | E3 Banda intermedia | ROS-06 |
| 7 | Sin coincidencia en la lista consultada | E4 | ROS-07 |
| 8 | No se pudo completar | E5 El servicio de comparación no responde (y HU-08 E3) | ROS-08 |
| 9 | Sin permiso de cámara | E6 El usuario negó el permiso; E7 El permiso se retiró antes de capturar | ROS-09 |
| 10 | Elija un rostro (foto con varias personas) | E8, E9 y E10 (aprobados 2026-11-20; sin desarrollo) | ROS-10, en [HU-05-variante-varias-personas.md](HU-05-variante-varias-personas.md) |

### ROS-01 — Motivo (paso 1 de 2)
```
┌──────────────────────────────┐
│ ←  Verificar rostro   1 de 2 │
├──────────────────────────────┤
│ Motivo de consulta * [PA 21] │
│ [ mismo componente PLA-01 ]  │
│                              │
│ ┌ - - - - - - - - - - - - -┐ │
│ │ PA 7 · solo variante 1:1 │ │
│ │ Identidad declarada      │ │
│ │ [______________________] │ │
│ │ (tipo de dato por definir│ │
│ └ - - - - - - - - - - - - -┘ │
│                              │
│  [  CONTINUAR A CÁMARA    ]  │
└──────────────────────────────┘
```
- Sin motivo: mismo error que PLA-02 y la cámara no se abre.

### ROS-02 — Captura (paso 2 de 2; CONTRATO-HU-05 v1.7)
```
┌──────────────────────────────┐
│ ←  Verificar rostro   2 de 2 │
├──────────────────────────────┤
│░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░│
│░░░░░░░░╭──────────╮░░░░░░░░░░│
│░░░░░░░░│  óvalo   │░░░░░░░░░░│
│░░░░░░░░│  guía    │░░░░░░░░░░│
│░░░░░░░░╰──────────╯░░░░░░░░░░│
│ Rostro de frente, buena luz. │
│ ┌────┐ ┌───────────────────┐ │
│ │ ⓘ  │ │    ◉ CAPTURAR     │ │  ← ⓘ 56 × 56, mismo alto que Capturar
│ └────┘ └───────────────────┘ │
└──────────────────────────────┘
```
- Cámara trasera. Una captura por toque. Sin video ni galería.
- El texto "Si hay varias personas, después elegirá una." **no** aparece en el MVP: E8 no se construye (CONTRATO-HU-05, decisión 10). Vuelve con la variante ([HU-05-variante-varias-personas.md](HU-05-variante-varias-personas.md)).
- **Sin aviso automático (v1.7, PA #31):** al abrir ROS-02 no aparece ninguna tarjeta ni texto fijo sobre ML Kit, y "Capturar" está activo desde el principio.
- **Botón ⓘ:** igual que en OCR-01 ([HU-04](HU-04-capturar-placa-ocr.md)): a la izquierda de "Capturar", en la misma fila, etiqueta de accesibilidad `Datos que usa ML Kit` (también al dejarlo presionado), 56 × 56, estilo secundario e ícono de tamaño fijo. No está en ROS-09.
- PA 25 (aviso a la persona fotografiada) sigue abierto. La zona reservada no se construye en el MVP, porque CONTRATO-HU-05 §6 no la incluye. Si se decide que el aviso es un paso previo, iría entre ROS-01 y ROS-02.

### ROS-02 · explicación — Datos que usa ML Kit, a pedido (CONTRATO-HU-05 v1.7)
```
┌──────────────────────────────┐
│ ←  Verificar rostro   2 de 2 │
├──────────────────────────────┤
│ ░░░░░ visor (atenuado) ░░░░░ │
│ ┌──────────────────────────┐ │
│ │ Antes de capturar el     │▐│  ← barra de desplazamiento visible
│ │ rostro                   │ │
│ │                          │ │
│ │ Para revisar la calidad  │ │
│ │ de la foto, la app usa   │ │
│ │ ML Kit, una herramienta… │ │
│ │                          │ │
│ │ [      ENTENDIDO       ] │ │
│ └──────────────────────────┘ │
│ ┌────┐ ┌───────────────────┐ │
│ │ ⓘ  │ │ ◉ Capturar (gris) │ │  ← los dos sin responder mientras se ve
│ └────┘ └───────────────────┘ │
└──────────────────────────────┘
```
- **Textos exactos** (CONTRATO-HU-05, decisión 12, sin cambios en la v1.7):
  - Título: `Antes de capturar el rostro`
  - Cuerpo: `Para revisar la calidad de la foto, la app usa ML Kit, una herramienta de Google que funciona en este teléfono. Según Google, ML Kit no le envía la foto del rostro ni los datos de la detección, pero sí le envía datos técnicos del teléfono y de uso, y un código de esta instalación.`
  - Botón: `Entendido`
- **Cuándo aparece:** solo al tocar ⓘ, cada vez que se toca, y nunca sola. Sin marca de "visto" en memoria ni en el teléfono, sin solicitud a la API y sin evento en la bitácora.
- **Cómo se cierra:** "Entendido" o "atrás" del sistema; la app sigue en ROS-02 con el mismo motivo. Tocar fuera no hace nada.
- **Presentación:** la misma tarjeta de información que OCR-01. Foco al título al abrir y de vuelta al ⓘ al cerrar. Con la letra al máximo, desplazamiento con la barra siempre visible, como OCR-01 (obs. 5 de la M-15; hoy ROS-02 no la tiene).
- Revisión del botón: `../revisiones/PA-31-boton-ml-kit.md`.

### ROS-03 — Captura rechazada
```
│            ⚠                 │
│  Mire de frente              │  ← motivo concreto, grande
│                              │
│  La captura no se envió a    │
│  comparar.                   │
│  [   REPETIR CAPTURA      ]  │
```
- Motivos posibles (de E2 y de la skill de biometría): "Mire de frente", "Más luz", "Imagen borrosa", "No se detectó un rostro". Desde el 2026-11-20 (E8 y E10) ya no se rechaza por "más de un rostro"; se agregan "Hay más de 5 personas en la foto" y "Los rostros están muy juntos" (ver la variante).
- No muestra la foto rechazada.

### ROS-04 — Comparando
```
│     ◌  Comparando con la     │
│        lista de prueba…      │
```

### ROS-05 — Posible coincidencia — requiere revisión
```
┌──────────────────────────────┐
│ ←  Resultado                 │
├──────────────────────────────┤
│ ┌──────────────────────────┐ │
│ │ ■ ÁMBAR                  │ │
│ │ Posible coincidencia —   │ │
│ │ requiere revisión        │ │
│ └──────────────────────────┘ │
│ Esto no es una identificación│
│ Un revisor debe validar la   │
│ coincidencia.                │
│                              │
│ Estado: ⏳ Pendiente de      │
│         revisión             │
│ [Datos del candidato PA 15/22│
│  — no se muestran por ahora] │
│ Motivo / fecha-hora / ID     │
│                              │
│ Var. A: [ VER EN MIS VERIF. ]│
│ Var. B: [  REVISAR AHORA   ] │  ← PA 2 · requiere reabrir ADR-0003
│  [   NUEVA VERIFICACIÓN   ]  │
└──────────────────────────────┘
```
- La palabra "identificado" no aparece. No se muestra el score. Sin alertas ni acciones automáticas.

### ROS-06 — No concluyente
```
│ ┌──────────────────────────┐ │
│ │ ■ GRIS/AZUL              │ │
│ │ No concluyente —         │ │
│ │ verifique por otros      │ │
│ │ medios                   │ │
│ └──────────────────────────┘ │
│  [   NUEVA VERIFICACIÓN   ]  │
```

### ROS-07 — Sin coincidencia en la lista consultada
```
│ ┌──────────────────────────┐ │
│ │ ■ GRIS NEUTRO            │ │
│ │ Sin coincidencia en la   │ │
│ │ lista consultada         │ │
│ └──────────────────────────┘ │
│ La comparación se hizo solo  │
│ contra la lista disponible.  │  ← propuesta
│                     [PA 7]   │
│  [   NUEVA VERIFICACIÓN   ]  │
```
- Nunca dice "persona sin requisitoria". Sin verde.

### ROS-08 — No se pudo completar
```
│            ⚠                 │
│ No se pudo completar la      │
│ verificación; intente        │
│ nuevamente                   │
│  [ REPETIR CAPTURA ] [Volver]│
```
- Texto literal de E5. No muestra ninguno de los tres resultados faciales. El error queda en la bitácora.

### ROS-09 — Sin permiso de cámara (E6 y E7, agregada el 2026-11-19)
```
│            📷                │
│ La app no tiene permiso para │
│ usar la cámara.              │
│ Sin ese permiso no se puede  │
│ verificar el rostro.         │
│ Para darlo: Ajustes ›        │
│ Aplicaciones › Movil Buscador│
│ › Permisos › Cámara.         │
│  [     ABRIR AJUSTES      ]  │
│  [ Volver al inicio ]        │
│ ┌ - - - - - - - - - - - - -┐ │
│ │ ¿Se conserva el motivo al│ │
│ │ volver de ajustes? PA 30 │ │
│ │ ¿Se registra el intento  │ │
│ │ en la bitácora?    PA 29 │ │
│ └ - - - - - - - - - - - - -┘ │
```
- Análoga a OCR-04, con ruta de ajustes de Android. Aparece al tocar "Continuar a cámara" sin permiso (E6), o al volver a la captura o tocar "Capturar" si el permiso se retiró antes de capturar (E7).
- Sin "Ingresar manualmente" ni galería: el rostro no tiene otra vía de captura. No se envía nada a comparar ni muestra ninguno de los tres resultados faciales.
- No se registra ninguna comparación. Si el intento se registra o no es el PA 29; en el prototipo no se registra nada.
- "Volver al inicio" no decide el PA 30. Si al volver de ajustes se conserva el motivo queda marcado como pendiente.

## Decisiones de diseño
- El motivo va antes de la cámara: no se fotografía a nadie sin un motivo registrado.
- Los tres textos de resultado son literales de la HU, en el tamaño más grande de la pantalla.
- Los colores no comunican "limpio" (sin verde).

## Elementos no solicitados (aprobados el 2026-11-18)
- Subtítulos de ROS-05 y ROS-07.
- ROS-08.
- Indicador de pasos "1 de 2 / 2 de 2".

## Puntos abiertos que afectan el diseño
- PA 7: 1:1 o lista (campo "Identidad declarada" y textos de ROS-05/07).
- PA 2: botón posterior en ROS-05. La variante A (revisor separado) es la de ADR-0003; la variante B requiere reabrir ADR-0003.
- PA 15 / PA 22: datos y número de candidatos visibles para el agente. Por defecto no se ven.
- PA 21: motivo (provisional, ADR-0011: catálogo + "Otro").
- PA 25: aviso a la persona fotografiada. Sigue abierto; no va en el MVP: ni la app ni el prototipo tienen una zona reservada en ROS-02 (CONTRATO-HU-05 §6). Si se decide que el aviso es un paso previo, iría entre ROS-01 y ROS-02.
- PA 4 y PA 16: umbrales y conservación de imágenes. Sin impacto visual hoy.

## Fuera de alcance respetado
- Identificación masiva, video continuo, comparación sin motivo, fuentes biométricas reales.
