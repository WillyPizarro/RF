# HU-11: Revisar coincidencias en una página web, con alarmas

> **POSTERGADA por el humano el 2026-12-16 (PRD f8204f4): sin desarrollo hasta nueva orden.** El contenido se conserva como fue aprobado. El aviso al agente (Escenario 3) y lo que toca a la app en los Escenarios 4, 5 y 6 pasan a [HU-12](HU-12-avisos-en-la-app.md), que es la que rige. El corte del 2026-12-23 ya no aplica a esta HU.

**Estado antes de postergarla:** aprobada por el humano el 2026-12-16 (vía PM), con los valores por defecto y el aviso previo al cierre por inactividad (Escenario 8). **Corte: 2026-12-23**; si no está probada para entonces, no entra en la demo y queda como propuesta para el piloto.

## Historia de usuario
Como revisor humano de coincidencias
Quiero revisar los casos en una página web que me avise cuando entra uno, y que el agente reciba un aviso en su app cuando su caso se cierra
Para que una posible coincidencia no quede esperando porque nadie la vio

## Contexto
PRD › Alcance — Incluye › Componente 2 › "Revisor en web y alarmas" (decisión del humano, 2026-12-16; excepción al alcance congelado) y PA #39.

La revisión es la de HU-06: mismas reglas, decisiones, textos y registro en la bitácora. Esta HU solo agrega la página y los avisos. La revisión en la app se mantiene como respaldo.

## Criterios de aceptación (Gherkin)

### Escenario 1 — Camino feliz: revisar en la web
```gherkin
# language: es
Característica: Revisor en web con alarmas
  Escenario: El revisor decide un caso desde la página web
    Dado que hay una posible coincidencia pendiente de revisión
    Cuando el revisor inicia sesión en la página web
    Entonces ve la lista de pendientes
    Cuando abre el caso
    Entonces ve la captura y la foto de referencia lado a lado, con el motivo de la consulta original
    Cuando elige "Confirmar", "Descartar" o "No concluyente", escribe el motivo y guarda
    Entonces la decisión queda registrada en la bitácora igual que en HU-06
    Y el caso sale de la lista de pendientes
```

### Escenario 2 — Alarma del revisor
```gherkin
  Escenario: Entra un caso con la página abierta
    Dado que el revisor tiene la página abierta y la sesión activa
    Cuando entra un caso nuevo que puede revisar
    Entonces la página emite un sonido y actualiza el número de pendientes, sin que el revisor la recargue
    Y el aviso no muestra nombres ni fotos
    Y no se abre ni se decide ningún caso de forma automática
```

### Escenario 3 — Alarma del agente
```gherkin
  Esquema del escenario: El caso del agente se cierra con la app abierta
    Dado que el agente tiene la app abierta, la sesión activa y una verificación "Pendiente de revisión"
    Cuando la verificación <cierre>
    Entonces el teléfono vibra y la app avisa que esa verificación <cierre>
    Y el aviso no muestra la decisión, nombres ni fotos
    Cuando el agente toca el aviso
    Entonces ve el detalle de esa verificación con los textos de resultado ya aprobados en HU-06

    Ejemplos:
      | cierre               |
      | ya fue revisada      |
      | venció sin revisión  |
```

### Escenario 4 — Error: la consulta automática falla
```gherkin
  Esquema del escenario: No se puede saber si hay novedades
    Dado que <usuario> tiene abierta <pantalla> con la sesión activa
    Cuando la consulta automática falla
    Entonces se avisa de forma visible que la información no se está actualizando, con la hora de la última actualización correcta
    Y no se muestra "No hay coincidencias pendientes", un número de pendientes en cero ni un cambio de estado que el servidor no haya confirmado
    Cuando una consulta posterior responde bien
    Entonces el aviso desaparece y se muestran los datos actuales
    Y se avisa de los casos que entraron o se cerraron durante la falla

    Ejemplos:
      | usuario    | pantalla       |
      | el revisor | la página web  |
      | el agente  | la app         |
```

### Escenario 5 — Caso borde: sesión inactiva
```gherkin
  Esquema del escenario: La consulta automática no mantiene viva la sesión
    Dado que <usuario> tiene abierta <pantalla>, que sigue consultando sola
    Cuando pasa el tiempo máximo de inactividad sin ninguna acción de la persona
    Entonces la sesión se cierra, también en el servidor, y se piden credenciales de nuevo
    Y no quedan visibles casos, fotos ni número de pendientes
    Y la consulta automática se detiene

    Ejemplos:
      | usuario    | pantalla       |
      | el revisor | la página web  |
      | el agente  | la app         |
```

### Escenario 6 — Caso borde: su propia consulta
```gherkin
  Escenario: El revisor hizo la consulta que originó el caso
    Dado que un caso pendiente viene de una consulta hecha por el mismo usuario que revisa
    Cuando ese usuario tiene abierta la página web
    Entonces el caso no aparece en su lista, no suma en su número de pendientes y no hace sonar su alarma
    Cuando intenta abrirlo o decidirlo por otra vía
    Entonces el servidor lo rechaza, no entrega las fotos y registra el intento en la bitácora
    Y el caso sigue pendiente para otro revisor
```

### Escenario 7 — Caso borde: otro rol en la web
```gherkin
  Escenario: Un agente o un supervisor intenta entrar a la página web
    Dado que un usuario tiene credenciales válidas, pero no el rol revisor
    Cuando intenta entrar a la página web
    Entonces la página le indica que su rol no tiene acceso y no muestra ningún caso
    Y el intento queda registrado en la bitácora
```

### Escenario 8 — Aviso antes de cerrar la sesión por inactividad (solo la web)
```gherkin
  Escenario: El revisor responde al aviso
    Dado que el revisor tiene la página web abierta y no ha hecho ninguna acción
    Cuando falta 1 minuto para el cierre por inactividad
    Entonces la página emite un sonido y muestra "¿Sigue ahí?" con un botón para continuar
    Cuando el revisor pulsa el botón
    Entonces cuenta como actividad, el plazo de inactividad empieza de nuevo y los avisos continúan

  Escenario: El revisor no responde al aviso
    Dado que la página web muestra "¿Sigue ahí?"
    Cuando pasa el minuto sin respuesta
    Entonces la sesión se cierra como en el Escenario 5
    Y la pantalla dice que ya no recibirá avisos hasta que inicie sesión de nuevo
```

## Supuestos
- Se heredan sin cambios HU-01 (credenciales incorrectas, bloqueo), HU-02 (control de rol en el servidor) y HU-06 (motivo obligatorio, caso ya decidido o vencido, no decidir sin las dos imágenes, sin score).
- "Página abierta" y "app abierta" significan con la sesión iniciada; la app, además, en primer plano. Con la página o la app cerradas no hay aviso: el estado se ve al volver a entrar.
- La regla "sin nombres ni fotos" es para los avisos. La lista y la comparación muestran lo mismo que hoy muestra HU-06.
- Las fotos no quedan guardadas en el navegador (misma regla que HU-06 en la app, ADR-0008).
- Hoy un usuario tiene un solo rol (ADR-0003), así que el Escenario 6 no debería ocurrir; se comprueba igual, en el servidor.

## Conflictos con otras fuentes (documentados, no resueltos)
- **C8 — HU-06 E3 y CONTRATO-HU-06 ("ninguna alerta", "sin badges, sonidos ni notificaciones").** La decisión del 2026-12-16 es posterior y pide sonido, número y vibración. Lectura propuesta: estos avisos solo informan que hay trabajo pendiente o que un caso se cerró; sigue prohibida toda alerta o acción operativa sobre la persona antes de la revisión. HU-06 no se modifica; LEAD y UX deben ajustar el contrato y los wireframes.
- **C9 — CONTRATO-HU-01 §3:** hoy toda solicitud autenticada y toda renovación de sesión cuentan como actividad. Con eso, la consulta automática mantendría viva la sesión y el Escenario 5 no se cumpliría. LEAD y ARCH deben definir cómo distinguirla.

## Puntos resueltos (aprobados por el humano el 2026-12-16)
Rige lo indicado en cada punto. El plazo de inactividad (PA #18) y los puntos 7 y 8 siguen abiertos para el MININTER; mientras no responda, se aplica lo aprobado.

1. **Inactividad del revisor que espera.** *Decidido:* se mantienen los 10 minutos (PA #18, ADR-0011) y, 1 minuto antes, la web avisa con un sonido y "¿Sigue ahí?" (Escenario 8).
2. ¿Cada cuánto se consultan las novedades? *Por defecto:* cada 15 segundos, configurable, y el aviso de "no se está actualizando" sale desde el primer fallo.
3. ¿Cómo suena la alarma? *Por defecto:* un sonido corto, una vez por cada actualización que traiga casos nuevos, sin repetirse. Los casos que ya estaban pendientes al entrar solo se cuentan.
4. Si el navegador bloquea el sonido, ¿qué ve el revisor? *Por defecto:* el número se actualiza igual y la página muestra que el sonido está desactivado, con un botón para activarlo.
5. ¿Con qué textos nuevos se avisa? *Por defecto, a validar por UX:* "Nuevo caso pendiente de revisión", "Su verificación V-xxxx ya fue revisada", "Su verificación V-xxxx venció sin revisión" y "No se está actualizando. Última actualización: hh:mm".
6. Si un caso se cierra con la app en segundo plano, ¿se avisa al volver? *Por defecto:* sí, una vez, si la sesión sigue activa; si hay que iniciar sesión de nuevo, no se avisa y el estado se ve en "Mis verificaciones".
7. PRD PA #39: ¿el MININTER exige Angular u otra pantalla web? *Por defecto:* página simple, solo para el revisor.
8. PRD PA #2: ¿quién revisa y debe hacerlo en tiempo real? *Por defecto:* revisor separado (ADR-0003); los avisos no comprometen un tiempo de respuesta.

## Fuera de alcance
- Notificaciones push, correo, SMS o cualquier aviso con la página o la app cerradas.
- Otros roles en la web (consulta de placas o rostros, supervisión, bitácora) y la administración de usuarios.
- Cambios en los textos de resultado ya aprobados, y quitar la revisión de la app.
