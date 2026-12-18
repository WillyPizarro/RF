# HU-13: Ver la foto de referencia tras la confirmación del revisor

**Estado:** **aprobada por el humano el 2026-12-17 (vía PM)**, como excepción acotada al alcance congelado. Contrato: `docs/contratos/CONTRATO-HU-13.md`. **Corte: 2026-12-23**; si no está probada el 2026-12-22, no entra en la demo.

## Historia de usuario
Como agente (usuario en campo) que hizo una verificación de rostro
Quiero ver en el detalle de "Mis verificaciones" la foto de referencia de la persona de la lista, con su código y su nombre, cuando el revisor confirma la posible coincidencia
Para reconocer a qué persona corresponde esa verificación y comprobar su identidad antes de actuar

## Contexto
PRD › Alcance — Incluye › Componente 2 › "Ajustes acotados" (decisión del humano, 2026-12-17). Hoy el agente solo ve el número V-xxxx, la hora y la decisión; si hizo varias verificaciones, no sabe a cuál de sus capturas corresponde. La captura ya no existe: se borra al decidir (regla 5 de `AGENTS.md`, ADR-0008).

Depende de HU-06 (la decisión y el detalle, VER-02), HU-07 (bitácora) y HU-08 (simulador, de donde sale la foto). Convive con HU-09 (el aviso al 105 se pulsa en el mismo detalle) y HU-12 (el aviso que lleva a ese detalle).

## Criterios de aceptación (Gherkin)

### Escenario 1 — Camino feliz: confirmada, con foto
```gherkin
# language: es
Característica: Foto de referencia para el agente tras la confirmación
  Escenario: El agente abre una verificación confirmada
    Dado que el agente hizo una verificación con un solo candidato
    Y que el revisor eligió "Confirmar coincidencia"
    Cuando el agente abre el detalle de esa verificación en "Mis verificaciones"
    Entonces ve el código de requisitoria y el nombre sintético de la persona de la lista, con la opción "Ver foto de referencia"
    Y ve el texto "Posible coincidencia confirmada por el revisor. Verifique la identidad con el DNI antes de actuar.", en lugar de "Revisión: coincidencia confirmada por el revisor"
    Y no ve su captura, el score, el motivo ni el nombre del revisor
    Y en ningún caso aparece la palabra "identificado"
    Cuando toca "Ver foto de referencia"
    Entonces ve la foto de referencia de esa persona
    Y la apertura queda en la bitácora con usuario, rol, fecha, hora e ID de la consulta, sin la foto

  Escenario: Cada apertura de la foto es un registro
    Dado que el agente ya vio la foto de referencia de una verificación confirmada
    Cuando sale del detalle, vuelve y toca otra vez "Ver foto de referencia"
    Entonces esa apertura también queda en la bitácora, como un registro aparte

  Escenario: Sin tocar la foto no hay apertura
    Dado que el agente tiene abierto el detalle de una verificación confirmada
    Cuando no toca "Ver foto de referencia", aunque la app actualice sola el detalle (HU-12)
    Entonces la foto no se carga y no se registra ninguna apertura
```

### Escenario 2 — Caso borde: sin confirmación no hay foto
```gherkin
  Esquema del escenario: La verificación no fue confirmada
    Dado que una verificación del agente está <situación>
    Cuando el agente abre su detalle
    Entonces ve los mismos textos que hoy (HU-06)
    Y no ve foto, código ni nombre de ninguna persona, ni un espacio que sugiera que existen
    Cuando intenta obtenerlos por otra vía
    Entonces el servidor lo rechaza y no entrega ningún dato de la persona

    Ejemplos:
      | situación                              |
      | descartada por el revisor              |
      | marcada "No concluyente" por el revisor |
      | pendiente de revisión                  |
      | vencida sin revisión                   |
```

### Escenario 3 — Caso borde: solo el agente que hizo la consulta
```gherkin
  Esquema del escenario: Otro usuario intenta ver la foto
    Dado que una verificación fue confirmada
    Cuando <otro usuario> intenta ver su foto de referencia, código o nombre por la vía del agente
    Entonces el servidor lo rechaza y no entrega ningún dato de la persona
    Y no se registra como una apertura de la foto

    Ejemplos:
      | otro usuario                        |
      | un agente que no hizo esa consulta  |
      | el revisor que la confirmó          |
      | el supervisor                       |
```

### Escenario 4 — Error: la foto no se puede cargar
```gherkin
  Escenario: Falla la carga de la foto de referencia
    Dado que una verificación del agente fue confirmada
    Y que la fuente, la red o el servidor falla, o la fuente no tiene la foto
    Cuando el agente toca "Ver foto de referencia"
    Entonces ve "No se pudo cargar la foto de referencia; intente nuevamente", con la opción "Reintentar"
    Y sigue viendo el texto de la confirmación con la indicación de verificar el DNI
    Y no ve "Sin coincidencia en la lista consultada", "No concluyente — verifique por otros medios" ni la foto de otra persona
    Cuando reintenta y la carga responde bien
    Entonces ve la foto y la apertura queda en la bitácora

  Escenario: No se puede registrar la apertura
    Dado que una verificación del agente fue confirmada
    Y que la bitácora no se puede escribir
    Cuando el agente toca "Ver foto de referencia"
    Entonces la foto no se entrega y la app muestra el mismo error de carga
```

### Escenario 5 — Caso borde: el revisor no ve más que antes
```gherkin
  Escenario: El revisor abre un caso pendiente
    Dado que existe una posible coincidencia pendiente de revisión
    Cuando el revisor la abre
    Entonces ve lo mismo que hoy: la captura y la foto de referencia lado a lado
    Y no ve el código de requisitoria, el nombre de la persona ni el score
```

### Escenario 6 — Caso borde: la captura se sigue borrando
```gherkin
  Escenario: El revisor confirma y la captura se borra
    Dado que una posible coincidencia está pendiente de revisión
    Cuando el revisor elige "Confirmar coincidencia" y guarda su motivo
    Entonces la captura del agente se borra y su eliminación queda en la bitácora, igual que hoy
    Y el agente solo puede ver la foto de referencia, nunca la captura
```

### Escenario 7 — Caso borde: más de un candidato
```gherkin
  Escenario: La verificación confirmada tiene dos o tres candidatos
    Dado que el revisor confirmó una verificación con más de un candidato
    Cuando el agente abre su detalle
    Entonces ve todos los candidatos en su orden, cada uno con "Candidato n de N", su código, su nombre y su propia opción "Ver foto de referencia"
    Y la app le dice que son varias posibles coincidencias y que el revisor no señaló cuál
    Y ninguna aparece destacada como la confirmada
    Y cada foto que abre queda en la bitácora con el número de candidato
```

## Supuestos
Decisiones del humano (2026-12-17):

- Con 2 o 3 candidatos el agente los ve todos, sin destacar ninguno (Escenario 7).
- La foto se abre con un toque, no sola al entrar al detalle: así cada registro de la bitácora es una apertura real. El código y el nombre se ven sin tocar nada y no generan ese registro.
- En el prototipo no hay plazo para ver la foto; cada apertura queda en la bitácora.
- Se acepta sin opinión del área legal, solo en el prototipo.
- El texto del DNI reemplaza al que mostraba el detalle de una verificación confirmada.
- El consentimiento firmado de P2, integrante del equipo, cubre que su foto se muestre al agente con un código y un nombre ficticios. Lo confirmó el humano; el BA no revisó el documento. No alcanza a otras personas.

Los marcados *(BA)* no venían en el encargo y quedaron aprobados con esta HU.

- *(BA)* La historia dice "comprobar su identidad antes de actuar" en lugar de "a quién debo detener", como decía el encargo: una posible coincidencia no basta para detener a alguien, y el propio texto de la pantalla pide verificar el DNI primero.
- *(BA)* La foto solo se muestra en pantalla: no se guarda en el teléfono y deja de estar visible al salir del detalle o al cerrarse la sesión.
- *(BA)* Pendiente y vencida se tratan como descartada: sin foto. El encargo solo nombraba descartar y no concluyente.
- *(BA)* Si la apertura no se puede registrar, la foto no se entrega. Es la regla que ya rige para la captura que ve el revisor (`CAPTURA_VISTA`).
- El nombre y el código son sintéticos. La foto puede ser de un integrante del equipo con consentimiento (ADR-0008).

## Conflictos con otras fuentes
- **C10 — HU-06 y CONTRATO-HU-06.** El §4 dice que ninguna respuesta al agente trae candidatos ni imagen. Esta HU hace la excepción: solo el agente que consultó y solo tras confirmar. La recoge el LEAD en CONTRATO-HU-13 §6; lo que ve el revisor no cambia.
- **C11 — Redacción de la coincidencia confirmada. Resuelto para el prototipo** (humano, 2026-12-17): en el detalle, el texto del DNI reemplaza a "Revisión: coincidencia confirmada por el revisor". HU-12 E2 remite a los textos de HU-06; para la confirmada vale el nuevo. El aviso al 105 (HU-09) sigue con "Posible coincidencia — requiere revisión". La redacción definitiva depende del PA #28.
- **C12 — PRD PA #2, opción F.** Dice que, para que el agente vea la foto de referencia, "hace falta la opinión del área legal y la evaluación de impacto (dato biométrico)". El humano aceptó mostrarla sin esa opinión solo en el prototipo; queda como brecha para un piloto. No es la opción F: la foto llega después de la decisión del revisor, no antes.
- **HU-09:** sin choque. El aviso al 105 sigue sin llevar fotos y se pulsa igual.
- **HU-12:** sin choque con los avisos, que siguen sin decisión, nombres ni fotos. La foto solo aparece en el detalle.

## Puntos abiertos
1. Para un piloto: con 2 o 3 candidatos, ¿el revisor debe señalar a cuál confirma? Hoy confirma la consulta, así que el agente puede ver fotos de personas que el revisor quizá no reconoció. *Mientras tanto:* todos, sin destacar ninguno (aprobado).
2. Para un piloto: ¿hasta cuándo puede el agente ver la foto de una verificación confirmada: siempre, por un plazo, o mientras la requisitoria siga vigente? *Mientras tanto:* sin plazo (aprobado).
3. PRD PA #2 (opción F) y PA #15: ¿el área legal acepta que el agente vea la foto, el código y el nombre de la persona de la lista? *Mientras tanto:* solo en el prototipo, con nombres y códigos sintéticos (aprobado).
4. PRD PA #28: ¿con qué redacción definitiva se comunica la coincidencia confirmada? Falta la validación del área legal. *Mientras tanto:* el texto del Escenario 1 (aprobado).
5. PRD PA #27: ¿el agente ve el motivo de la decisión del revisor? *Mientras tanto:* no. Al mostrar la foto, el agente puede preguntar por qué se confirmó.
6. PRD PA #26: ¿el revisor ve el score? *Mientras tanto:* ni el revisor ni el agente lo ven. Esta HU no lo cambia.

## Fuera de alcance
- Conservar o mostrar la captura del agente después de la decisión.
- Mostrar la foto de referencia antes de la decisión del revisor (PA #2, opción F).
- Descargar, compartir o enviar la foto, o incluirla en los avisos de HU-09 o HU-12.
- Cualquier alerta o acción automática a partir de la confirmación.
- Cambios en la pantalla del revisor.
