# HU-04: Capturar la placa con la cámara

## Historia de usuario
Como usuario autorizado (personal en campo)
Quiero apuntar la cámara a una placa y que la app la lea por mí
Para consultar más rápido y sin errores de digitación

## Contexto
PRD › Alcance — Incluye › Componente 2 › Consulta de placas: "captura de la placa con la cámara del dispositivo (OCR)". La consulta posterior sigue las reglas de HU-03.

## Criterios de aceptación (Gherkin)

### Escenario 1 — Camino feliz
```gherkin
# language: es
Característica: Lectura de placa por cámara
  Escenario: La cámara lee la placa y el usuario confirma
    Dado que un usuario en campo abrió la captura de placa
    Cuando apunta la cámara a una placa legible
    Entonces la app muestra el texto leído en un campo editable
    Y el usuario confirma o corrige la placa antes de consultar
```

### Escenario 2 — Caso borde: lectura fallida
```gherkin
  Escenario: La placa no se puede leer
    Dado que la placa está sucia, en ángulo o con poca luz
    Cuando la app no logra leerla
    Entonces la app ofrece reintentar o pasar al ingreso manual
    Y no envía ninguna consulta automática
```

### Escenario 3 — Caso borde: sin permiso de cámara
```gherkin
  Escenario: El usuario negó el permiso de cámara
    Dado que la app no tiene permiso de cámara
    Cuando el usuario elige capturar la placa
    Entonces la app explica cómo dar el permiso y ofrece el ingreso manual
```

### Escenario 4 — Explicación de datos técnicos de ML Kit a pedido (PA #31, decisión del humano y respuesta del MININTER, 2026-11-30; reemplaza el aviso automático aprobado el 2026-11-20)
```gherkin
  Escenario: Al abrir la lectura de placa no aparece ningún aviso
    Dado que un usuario en campo inició sesión y la app tiene permiso de cámara
    Cuando abre la lectura de placa, sea la primera vez o cualquier otra
    Entonces la app no muestra ningún aviso ni texto fijo sobre ML Kit
    Y "Capturar" funciona desde que se abre el visor
    Y a la izquierda de "Capturar", en la misma fila, hay un botón con el ícono ⓘ

  Escenario: El usuario pide la explicación con el botón
    Dado que el usuario está en la lectura de placa
    Cuando toca el botón ⓘ
    Entonces la app muestra la explicación "Antes de leer la placa" con el botón "Entendido"
    Y "Capturar" no funciona mientras se ve la explicación
    Y "Ingresar manualmente" sigue disponible
    Y al tocar "Entendido" o "atrás" la explicación se cierra y la app sigue en la lectura de placa

  Escenario: La explicación solo aparece a pedido
    Dado que el usuario ya abrió y cerró la explicación
    Cuando vuelve a la lectura de placa, en esta sesión o en otra
    Entonces la app no muestra la explicación sola
    Y la muestra de nuevo cada vez que toca el botón ⓘ
    Y no guarda en el teléfono, en el servidor ni en la bitácora que la explicación fue vista
```
El texto de la explicación y el detalle para la guía de probadores están en `anexos/HU-04-aviso-telemetria-mlkit.md`. El agente recibe además la información por escrito al recibir el teléfono y firma el acta de entrega (texto aprobado en el PRD, PA #31; está en el anexo, sección 3). El envío de datos técnicos de ML Kit a Google se mantiene (PA #31, decisión A). El botón no aparece en la pantalla sin permiso (Escenario 3), porque ahí no se lee nada. Comportamiento observable: CONTRATO-HU-04 v9 §3; pantalla: `docs/ux/revisiones/PA-31-boton-ml-kit.md`.

## Supuestos
- La lectura se hace en el dispositivo; la foto de la placa no se guarda (minimización del enfoque MVP).
- Nunca se consulta sin que el usuario confirme el texto leído.
- (2026-11-20) Según Google, ML Kit procesa la foto en el teléfono y no envía a Google ni la foto ni el texto leído, pero sí envía métricas técnicas y un código por instalación. No hay opción oficial para apagarlo (evaluación ARCH). El equipo no lo verificó con tráfico de red.

## Puntos abiertos
- PRD PA #4: ¿qué precisión mínima de lectura se exige y en qué condiciones se mide (día/noche, distancia)?
- PRD PA #16: ¿se debe conservar la imagen de la placa? Si es así, ¿cuánto tiempo?
- PRD PA #12: ¿qué dispositivos se usarán (afecta la calidad de cámara)?
- ~~Validación legal del texto del aviso~~ — resuelto por el humano (vía PM, 2026-11-20): queda como brecha de producción en `docs/contratos/PENDIENTES.md`.
- ~~Constancia de "Entendido"~~ — resuelto por el humano (vía PM, 2026-11-20): en el MVP no se guarda en la bitácora; se decide en producción junto con la validación legal.
- PRD PA #31 (abierto para producción): ¿el botón más la información por escrito bastan para cumplir el deber de informar de la Ley N.º 29733? Lo responde Legal del MININTER. Para producción, ¿se mantiene así, se pide consentimiento escrito al agente, se corta el envío o se cambia de motor?

## Fuera de alcance (explícitamente excluido en el PRD)
- Lectura continua de placas sin acción del usuario (sería vigilancia indiscriminada).
