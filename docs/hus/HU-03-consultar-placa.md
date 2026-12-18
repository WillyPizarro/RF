# HU-03: Consultar si una placa tiene requisitoria

## Historia de usuario
Como usuario autorizado (personal en campo)
Quiero ingresar una placa y el motivo de la consulta, y ver un resultado controlado
Para saber al instante si el vehículo tiene requisitoria

## Contexto
PRD › Alcance — Incluye › Componente 2 › Consulta de placas: "ingreso manual (…), consulta a la fuente habilitada o simulador y visualización controlada del resultado". Trazabilidad: "motivo de consulta" y "gestión de errores" (reglas transversales, validadas aquí como escenarios borde).

## Criterios de aceptación (Gherkin)

### Escenario 1 — Camino feliz
```gherkin
# language: es
Característica: Consulta de placa
  Escenario: Placa con requisitoria en el simulador
    Dado que un usuario en campo inició sesión
    Y que el simulador tiene la placa sintética "ABC-123" con requisitoria vigente
    Cuando ingresa la placa "ABC-123" y el motivo de consulta
    Entonces la app muestra que la placa tiene requisitoria
    Y la consulta queda registrada en la bitácora con usuario, fecha, hora, motivo y resultado
```

### Escenario 2 — Caso borde: sin motivo
```gherkin
  Escenario: El usuario no indica el motivo
    Dado que un usuario en campo ingresó una placa
    Cuando intenta consultar sin indicar el motivo
    Entonces la app no envía la consulta y pide el motivo
```

### Escenario 3 — Caso borde: fuente no disponible
```gherkin
  Escenario: El simulador o la fuente no responde
    Dado que la fuente de placas no responde
    Cuando el usuario envía una consulta válida
    Entonces la app muestra "No se pudo completar la consulta; intente nuevamente"
    Y no muestra "sin requisitoria"
    Y el error queda registrado en la bitácora
```

### Escenario 4 — Caso borde: formato inválido
```gherkin
  Escenario: La placa no tiene un formato válido
    Dado que un usuario ingresa un texto que no corresponde a una placa
    Cuando intenta consultar
    Entonces la app indica que el formato no es válido y no envía la consulta
```

### Escenario 5 — Caso borde: sin requisitoria registrada (agregado tras revisión UX, aprobado el 2026-11-18)
```gherkin
  Escenario: La placa no tiene requisitoria en la fuente consultada
    Dado que el simulador tiene la placa sintética "DEF-456" sin requisitoria
    Cuando el usuario consulta esa placa con motivo
    Entonces la app muestra "Sin requisitoria registrada en la fuente consultada"
    Y no usa colores ni íconos que se lean como "vehículo limpio"
    Y la consulta queda registrada en la bitácora
```

### Escenario 6 — Guion automático al escribir (decisión del humano, 2026-12-17; redacción pendiente de aprobación)
```gherkin
  Esquema del escenario: El usuario escribe la placa a mano
    Dado que el usuario está en el campo de la placa
    Y que el formato aceptado es 3 letras o números, guion y 3 números
    Cuando escribe "<escrito>"
    Entonces el campo muestra "<mostrado>" antes de consultar

    Ejemplos:
      | escrito | mostrado | caso                                  |
      | ABC123  | ABC-123  | la app pone el guion                  |
      | ABC-123 | ABC-123  | ya tenía guion: no se duplica         |
      | AB1234  | AB1-234  | cumple el formato con el guion puesto |

  Escenario: El texto no corresponde a un formato aceptado
    Dado que el usuario escribe "ABCDEF"
    Cuando intenta consultar
    Entonces la app no cambia, quita ni completa letras o números
    Y se aplica el Escenario 4: indica que el formato no es válido y no envía la consulta

  Escenario: El usuario corrige la placa
    Dado que el campo muestra "ABC-123" con el guion puesto por la app
    Cuando el usuario borra o cambia caracteres
    Entonces puede corregir cualquiera, también el guion, sin perder el resto de lo escrito
    Y la app no vuelve a poner el guion mientras está borrando

  Escenario: Falta el guion al consultar
    Dado que el campo muestra "ABC123" porque el usuario borró el guion
    Cuando pulsa "Consultar" con un motivo válido
    Entonces el campo muestra "ABC-123" y se consulta esa placa

  Escenario: La placa viene de la cámara
    Dado que el usuario leyó la placa con la cámara (HU-04)
    Cuando la placa leída llega al campo
    Entonces la lectura y su confirmación funcionan igual que antes
```

## Supuestos
- (MVP) La consulta va contra un simulador con placas sintéticas (integración real excluida del MVP).
- "ABC-123" es solo un ejemplo de placa sintética.
- (Escenario 6) El guion se pone según el formato configurado (ADR-0011, provisional por el PA #20), no en una posición fija. Hoy hay un solo formato y la posición es única. Si se aceptan otros y el texto admite el guion en más de un lugar, la app no lo pone y el usuario lo escribe.
- (Escenario 6) Solo cambia la ayuda al escribir en la app. El servidor sigue validando el formato completo, con guion.

## Puntos abiertos
- PRD PA #15: ¿qué se muestra en la "visualización controlada": solo con/sin requisitoria, o también datos del propietario y del vehículo?
- PRD PA #20: ¿qué formatos de placa debe aceptar la validación (vehículos particulares, motos, placas antiguas, diplomáticas, temporales)? De la respuesta depende dónde va el guion (Escenario 6). Riesgo: si existe una placa AB-1234 (formato que hoy se rechaza) y el usuario escribe AB1234, la app mostraría AB1-234, que es otra placa. *Mientras tanto:* el usuario ve la placa con guion antes de consultar y puede corregirla.
- ¿El motivo de consulta es texto libre o una lista cerrada de motivos? Si es lista, ¿cuáles?
- PRD PA #4: ¿cuál es el tiempo máximo de respuesta aceptable?

## Fuera de alcance (explícitamente excluido en el PRD)
- Integración con fuentes reales de placas o requisitorias (MVP con simuladores).
